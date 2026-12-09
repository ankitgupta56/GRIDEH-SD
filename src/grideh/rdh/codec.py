"""Map-based PEE with reversible metadata in a lossless PNG text chunk."""

import base64
import binascii
import hashlib
import hmac
import json
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, PngImagePlugin

from grideh.preprocessing.checkerboard import checkerboard

MAGIC = b"GRDH\x01"
KEY = "GRIDEH-RDH"
MAX_PIXELS = 16_000_000
MAX_CHUNK = 3_000_000
REGIONS = ("LIA", "MIA", "HIA")
CLASSES = ("Glioma", "Meningioma", "Pituitary tumor", "unknown")


class CapacityError(ValueError):
    """Requested bytes cannot be encoded under the configured policy."""


@dataclass(frozen=True)
class Policy:
    name: str
    label: str
    thresholds: tuple

    def __post_init__(self):
        if self.label not in CLASSES or self.name not in {"uniform", "region", "class"}:
            raise ValueError("Unsupported policy metadata")
        if len(self.thresholds) != 3 or any(
            type(t) is not int or not -1 <= t <= 8 for t in self.thresholds
        ):
            raise ValueError("Thresholds must be integers from -1 (disabled) through 8")


def policy_for(mode, label="unknown", t=3, hia=False):
    label = label if label in CLASSES else "unknown"
    if mode == "uniform":
        pair = (t, t)
    elif mode == "region":
        pair = (t, max(0, t - 2))
    elif mode == "class":
        offset = {"Glioma": 1, "Meningioma": -1, "Pituitary tumor": 0, "unknown": 0}[label]
        pair = (min(8, max(0, t + offset)), max(0, t - 2 + min(offset, 0)))
    else:
        raise ValueError("Unknown mode")
    return Policy(mode, label, (*pair, t if hia else -1))


def expand(pixel, prediction, bit):
    return prediction + 2 * (pixel - prediction) + bit


def invert(pixel, prediction):
    expanded = pixel - prediction
    return prediction + expanded // 2, expanded % 2


def checked_cover(cover):
    if cover.ndim != 2 or cover.dtype != np.uint8 or not 1 <= cover.size <= MAX_PIXELS:
        raise ValueError("Expected a bounded nonempty two-dimensional uint8 cover")


def sha(content):
    return hashlib.sha256(content).hexdigest()


def encode_header(header, bitmap):
    raw = np.packbits(bitmap, bitorder="big").tobytes()
    compressed = zlib.compress(raw, level=9)
    content = json.dumps(
        header | {"raw_map_bytes": len(raw), "map_bytes": len(compressed)},
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    body = MAGIC + struct.pack(">H", len(content)) + content + compressed
    encoded = base64.b64encode(body + hashlib.sha256(body).digest()).decode("ascii")
    if len(encoded) > MAX_CHUNK:
        raise CapacityError("Recovery metadata exceeds protocol limit")
    return encoded, len(raw), len(compressed)


def decode_header(metadata):
    if not isinstance(metadata, str) or len(metadata) > MAX_CHUNK:
        raise ValueError("Missing or oversized RDH metadata")
    try:
        packed = base64.b64decode(metadata, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ValueError("Invalid RDH metadata encoding") from error
    if len(packed) < 39 or packed[:5] != MAGIC:
        raise ValueError("Unsupported or truncated RDH header")
    body, checksum = packed[:-32], packed[-32:]
    if not hmac.compare_digest(hashlib.sha256(body).digest(), checksum):
        raise ValueError("Header checksum mismatch")
    size = struct.unpack_from(">H", body, 5)[0]
    if size > 4096 or 7 + size > len(body):
        raise ValueError("Invalid header length")
    header = json.loads(body[7 : 7 + size])
    if not isinstance(header, dict):
        raise ValueError("Invalid header object")
    compressed = body[7 + size :]
    if header.get("map_bytes") != len(compressed):
        raise ValueError("Invalid compressed map length")
    return header, compressed


def decode_map(compressed, extent, expected_bytes):
    length = (extent + 7) // 8
    if not 0 <= extent <= MAX_PIXELS or expected_bytes != length:
        raise ValueError("Invalid raw map length")
    reader = zlib.decompressobj()
    try:
        raw = reader.decompress(compressed, length + 1)
    except zlib.error as error:
        raise ValueError("Invalid compressed map") from error
    if len(raw) != length or not reader.eof or reader.unused_data or reader.unconsumed_tail:
        raise ValueError("Truncated, trailing, or oversized map")
    padded = np.unpackbits(np.frombuffer(raw, dtype=np.uint8), bitorder="big")
    if padded[extent:].any():
        raise ValueError("Nonzero bitmap padding")
    return padded[:extent].astype(bool)


@dataclass
class Prepared:
    cover: np.ndarray
    prediction: np.ndarray
    regions: np.ndarray
    predictor_id: str
    region_id: str

    def traversal(self, policy):
        target = ~checkerboard(self.cover.shape)
        target[[0, -1], :] = False
        target[:, [0, -1]] = False
        regions = self.regions.ravel()
        positions = (
            np.concatenate(
                [
                    np.flatnonzero(target.ravel() & (regions == region))
                    for region, threshold in enumerate(policy.thresholds)
                    if threshold >= 0
                ]
            )
            if any(t >= 0 for t in policy.thresholds)
            else np.empty(0, dtype=np.intp)
        )
        return positions

    def capacity(self, policy):
        positions = self.traversal(policy)
        x = self.cover.ravel()[positions].astype(np.int16)
        p = self.prediction.ravel()[positions].astype(np.int16)
        region = self.regions.ravel()[positions]
        within = np.abs(x - p) <= np.asarray(policy.thresholds)[region]
        value = expand(x, p, 0)
        safe = within & (value >= 0) & (value <= 254)
        totals = {
            "gross_candidates": int(within.sum()),
            "safe_bits": int(safe.sum()),
            "guaranteed_payload_bytes": int(safe.sum()) // 8,
            "eligible_by_region": np.bincount(region, minlength=3).tolist(),
            "candidates_by_region": np.bincount(region[within], minlength=3).tolist(),
            "safe_by_region": np.bincount(region[safe], minlength=3).tolist(),
        }
        return positions, safe, totals


def prepare(cover, predictor, regions):
    checked_cover(cover)
    snapshot = cover.copy(order="C")
    snapshot.flags.writeable = False
    return Prepared(
        snapshot,
        predictor(snapshot),
        regions.classify(snapshot),
        predictor.identity,
        regions.identity,
    )


@dataclass
class Embedded:
    pixels: np.ndarray
    metadata: str
    accounting: dict

    def save_png(self, path: Path):
        info = PngImagePlugin.PngInfo()
        info.add_text(KEY, self.metadata, zip=False)
        Image.fromarray(self.pixels).save(path, format="PNG", pnginfo=info)


def embed(prepared, payload, policy):
    if not isinstance(payload, bytes):
        raise TypeError("Payload must be bytes")
    if len(payload) > prepared.cover.size // 8:
        raise CapacityError("Payload exceeds cover size bound")
    positions, safe, totals = prepared.capacity(policy)
    bits = np.unpackbits(np.frombuffer(payload, dtype=np.uint8), bitorder="big")
    if len(bits) > totals["safe_bits"]:
        raise CapacityError("Insufficient safe target capacity")
    selected = np.flatnonzero(safe)[: len(bits)]
    extent = int(selected[-1]) + 1 if len(selected) else 0
    bitmap = np.zeros(extent, dtype=np.uint8)
    bitmap[selected] = 1
    header = {
        "shape": list(prepared.cover.shape),
        "predictor": prepared.predictor_id,
        "regions": prepared.region_id,
        "mode": policy.name,
        "label": policy.label,
        "thresholds": policy.thresholds,
        "payload_type": "binary",
        "payload_bytes": len(payload),
        "extent": extent,
        "payload_sha256": sha(payload),
        "cover_sha256": sha(prepared.cover.tobytes()),
    }
    metadata, raw_size, map_size = encode_header(header, bitmap)
    changed = positions[selected]
    pixels = prepared.cover.copy(order="C")
    original = pixels.ravel()[changed].astype(np.int16)
    prediction = prepared.prediction.ravel()[changed].astype(np.int16)
    transformed = expand(original, prediction, bits.astype(np.int16))
    if np.any((transformed < 0) | (transformed > 255)):
        raise AssertionError("Capacity and expansion checks disagreed")
    pixels.ravel()[changed] = transformed.astype(np.uint8)
    # Recover once from the exact serialization before accepting the encode.
    recovered, recovered_payload = recover_pixels(pixels, metadata, prepared)
    if not np.array_equal(recovered, prepared.cover) or recovered_payload != payload:
        raise AssertionError("Embedded result failed exact verification")
    return Embedded(
        pixels,
        metadata,
        totals
        | {
            "payload_bits": len(bits),
            "gross_pixel_bits": len(bits),
            "raw_map_bytes": raw_size,
            "compressed_map_bytes": map_size,
            "metadata_png_bytes": 12 + len(KEY) + 1 + len(metadata),
            "bootstrap_pixel_bits": 0,
            "payload_by_region": np.bincount(
                prepared.regions.ravel()[changed], minlength=3
            ).tolist(),
        },
    )


def recover_pixels(pixels, metadata, prepared):
    header, compressed = decode_header(metadata)
    try:
        if (
            header["shape"] != list(pixels.shape)
            or header["predictor"] != prepared.predictor_id
            or header["regions"] != prepared.region_id
            or header["payload_type"] != "binary"
        ):
            raise ValueError("Wrong cover geometry or protocol assets")
        policy = Policy(header["mode"], header["label"], tuple(header["thresholds"]))
        length, extent = header["payload_bytes"], header["extent"]
        if type(length) is not int or type(extent) is not int:
            raise ValueError("Invalid header sizes")
        positions = prepared.traversal(policy)
        if not 0 <= length * 8 <= extent <= len(positions):
            raise ValueError("Map extent or payload length exceeds traversal")
        bitmap = decode_map(compressed, extent, header["raw_map_bytes"])
        if int(bitmap.sum()) != length * 8:
            raise ValueError("Map and payload length disagree")
        mapped = positions[:extent][bitmap]
        original, bits = invert(
            pixels.ravel()[mapped].astype(np.int16),
            prepared.prediction.ravel()[mapped].astype(np.int16),
        )
        if np.any((original < 0) | (original > 255)):
            raise ValueError("Recovered values out of range")
        cover = pixels.copy(order="C")
        cover.ravel()[mapped] = original.astype(np.uint8)
        payload = np.packbits(bits.astype(np.uint8), bitorder="big").tobytes()
        if (
            sha(payload) != header["payload_sha256"]
            or sha(cover.tobytes()) != header["cover_sha256"]
        ):
            raise ValueError("Cover or payload integrity mismatch")
    except (KeyError, TypeError) as error:
        raise ValueError("Malformed recovery header") from error
    return cover, payload


def recover_png(path, predictor, regions):
    with Image.open(path, formats=["PNG"]) as image:
        if image.mode != "L" or image.width * image.height > MAX_PIXELS:
            raise ValueError("Expected bounded grayscale PNG")
        pixels = np.asarray(image)
        metadata = image.info.get(KEY)
    return recover_pixels(pixels, metadata, prepare(pixels, predictor, regions))
