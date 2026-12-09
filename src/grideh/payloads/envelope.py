"""Bounded typed payloads nested inside unchanged GRDH PNG v1 bytes."""

import hashlib
import hmac
import json
import struct
import zlib
from dataclasses import dataclass

import numpy as np

MAGIC = b"GRPL"
HEADER = struct.Struct(">4sBBBBIII")
MAX_CONTENT = 16 * 1024 * 1024
MAX_META = 1024
TYPES = {"binary": 0, "text": 1, "image": 2, "report": 3}
CHANNELS = {"L": 1, "RGB": 3, "RGBA": 4}


def canonical_json(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


@dataclass(frozen=True)
class Content:
    kind: str
    raw: bytes
    metadata: dict
    stored_bytes: int

    def value(self):
        if self.kind == "text":
            return self.raw.decode("utf-8", errors="strict")
        if self.kind == "image":
            return np.frombuffer(self.raw, dtype=np.uint8).reshape(self.metadata["shape"])
        if self.kind == "report":
            from grideh.payloads.reports import Report

            return Report(**json.loads(self.raw))
        return self.raw


def validate(kind, raw, metadata):
    if not isinstance(metadata, dict):
        raise ValueError("Metadata must be an object")
    if kind != "image":
        if metadata:
            raise ValueError("Unexpected type metadata")
        if kind == "text":
            raw.decode("utf-8", errors="strict")
        elif kind == "report":
            from grideh.payloads.reports import Report

            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("Invalid report object")
            try:
                Report(**data)
            except TypeError as error:
                raise ValueError("Invalid report fields") from error
        return
    if set(metadata) != {"mode", "shape", "dtype"} or metadata["dtype"] != "uint8":
        raise ValueError("Unsupported image metadata")
    mode, shape = metadata["mode"], metadata["shape"]
    if not isinstance(mode, str) or mode not in CHANNELS or not isinstance(shape, list):
        raise ValueError("Unsupported image mode or shape")
    if any(type(n) is not int or not 1 <= n <= 8192 for n in shape):
        raise ValueError("Invalid image dimensions")
    channels = CHANNELS[mode]
    if len(shape) != (2 if channels == 1 else 3) or (channels > 1 and shape[2] != channels):
        raise ValueError("Shape and image mode disagree")
    if shape[0] * shape[1] * channels != len(raw):
        raise ValueError("Declared image dimensions disagree with bytes")


def serialize(kind, raw, metadata=None, *, compress=False):
    if kind not in TYPES or not isinstance(raw, bytes) or len(raw) > MAX_CONTENT:
        raise ValueError("Unsupported payload type or size")
    metadata = {} if metadata is None else metadata
    validate(kind, raw, metadata)
    meta = canonical_json(metadata)
    if len(meta) > MAX_META:
        raise ValueError("Payload metadata limit exceeded")
    packed = zlib.compress(raw, level=9) if compress else raw
    compressed = int(compress and len(packed) < len(raw))
    stored = packed if compressed else raw
    header = HEADER.pack(MAGIC, 1, TYPES[kind], compressed, 0, len(meta), len(raw), len(stored))
    body = header + meta + stored
    return body + hashlib.sha256(body).digest()


def deserialize(blob):
    if not isinstance(blob, bytes) or not HEADER.size + 32 <= len(blob) <= (
        HEADER.size + MAX_META + MAX_CONTENT + 32
    ):
        raise ValueError("Invalid envelope size")
    magic, version, kind_id, compression, reserved, meta_len, raw_len, length = HEADER.unpack_from(
        blob
    )
    kind = next((key for key, number in TYPES.items() if number == kind_id), None)
    if magic != MAGIC or version != 1 or kind is None or reserved or compression not in (0, 1):
        raise ValueError("Unsupported payload envelope")
    if meta_len > MAX_META or raw_len > MAX_CONTENT or length > MAX_CONTENT:
        raise ValueError("Envelope bounds exceeded")
    if len(blob) != HEADER.size + meta_len + length + 32:
        raise ValueError("Truncated envelope or trailing bytes")
    body, checksum = blob[:-32], blob[-32:]
    if not hmac.compare_digest(hashlib.sha256(body).digest(), checksum):
        raise ValueError("Envelope checksum mismatch")
    metadata = json.loads(
        body[HEADER.size : HEADER.size + meta_len].decode("utf-8", errors="strict")
    )
    stored = body[HEADER.size + meta_len :]
    if compression:
        reader = zlib.decompressobj()
        try:
            raw = reader.decompress(stored, raw_len + 1)
        except zlib.error as error:
            raise ValueError("Invalid compressed payload") from error
        if not reader.eof or reader.unused_data or reader.unconsumed_tail:
            raise ValueError("Truncated, trailing or oversized compressed content")
    else:
        raw = stored
    if len(raw) != raw_len:
        raise ValueError("Content length mismatch")
    validate(kind, raw, metadata)
    return Content(kind, raw, metadata, length)


def text_payload(text, *, compress=True):
    return serialize("text", text.encode("utf-8", errors="strict"), compress=compress)


def image_payload(array, *, compress=True):
    if not isinstance(array, np.ndarray) or array.dtype != np.uint8:
        raise ValueError("Only uint8 image pixels are supported")
    if array.ndim == 2:
        mode = "L"
    elif array.ndim == 3 and array.shape[2] in (3, 4):
        mode = "RGB" if array.shape[2] == 3 else "RGBA"
    else:
        raise ValueError("Only L, RGB, and RGBA modes are supported")
    if array.size > MAX_CONTENT:
        raise ValueError("Image payload exceeds size bound")
    return serialize(
        "image",
        array.tobytes(),
        {
            "mode": mode,
            "shape": list(array.shape),
            "dtype": "uint8",
        },
        compress=compress,
    )
