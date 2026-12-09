"""Framework-neutral typed embedding, feasibility and exact extraction."""

import base64
import io
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from PIL import Image

from grideh.metrics.rdh import distortion
from grideh.payloads.envelope import deserialize, image_payload, text_payload
from grideh.payloads.reports import report_payload
from grideh.preprocessing.checkerboard import checkerboard
from grideh.rdh.codec import KEY, CapacityError, Policy, decode_header, embed, prepare, recover_png


@dataclass(frozen=True)
class Assets:
    predictor: object
    regions: object


@dataclass(frozen=True)
class Config:
    assets: Assets
    policy: Policy


def png_bytes(array):
    stream = io.BytesIO()
    Image.fromarray(array).save(stream, format="PNG")
    return stream.getvalue()


def fit_payload(cover, envelope, config, *, prepared=None):
    content = deserialize(envelope)
    prepared = (
        prepared
        if prepared is not None
        else prepare(cover, config.assets.predictor, config.assets.regions)
    )
    _, _, capacity = prepared.capacity(config.policy)
    result = {
        "kind": content.kind,
        "required_bytes": len(envelope),
        "available_pixel_bytes": capacity["guaranteed_payload_bytes"],
        "raw_bytes": len(content.raw),
        "stored_bytes": content.stored_bytes,
        "predictor_identity": prepared.predictor_id,
        "policy": config.policy.name,
        "label": config.policy.label,
    }
    try:
        marked = embed(prepared, envelope, config.policy)
    except CapacityError:
        reason = (
            "PIXEL_CAPACITY"
            if len(envelope) > result["available_pixel_bytes"]
            else "METADATA_LIMIT"
        )
        return result | {"success": False, "error_code": reason}, None, content, prepared
    return (
        result | marked.accounting | {"success": True, "error_code": None},
        marked,
        content,
        prepared,
    )


def estimate_text_capacity(cover, text, config, *, compress=True):
    return fit_payload(cover, text_payload(text, compress=compress), config)[0]


def estimate_image_capacity(cover, image, config, *, compress=True):
    return fit_payload(cover, image_payload(image, compress=compress), config)[0]


def extract_and_recover(png, assets, expected=None):
    recovered, envelope = recover_png(io.BytesIO(png), assets.predictor, assets.regions)
    typed = deserialize(envelope)
    if expected is not None and typed.kind != expected:
        raise ValueError("Recovered envelope has a different payload type")
    return recovered, typed.value(), envelope


def embed_typed(cover, envelope, config, *, original_size=None, prepared=None):
    start = perf_counter()
    result, marked, content, prepared = fit_payload(cover, envelope, config, prepared=prepared)
    result["embed_seconds"] = perf_counter() - start
    if marked is None:
        return result, None
    stream = io.BytesIO()
    marked.save_png(stream)
    png = stream.getvalue()
    start = perf_counter()
    recovered, value, decoded = extract_and_recover(png, config.assets, content.kind)
    result["extract_seconds"] = perf_counter() - start
    invariant = checkerboard(cover.shape)
    reference_ok = np.array_equal(marked.pixels[invariant], cover[invariant])
    hia = prepared.regions == 2
    hia_ok = np.array_equal(marked.pixels[hia], cover[hia])
    region_ok = np.array_equal(config.assets.regions.classify(marked.pixels), prepared.regions)
    expected = content.value()
    typed_ok = np.array_equal(value, expected) if content.kind == "image" else value == expected
    if not (
        np.array_equal(recovered, cover)
        and recovered.dtype == cover.dtype
        and decoded == envelope
        and typed_ok
        and reference_ok
        and region_ok
        and (hia_ok or config.policy.thresholds[2] != -1)
    ):
        raise AssertionError("Critical typed PNG recovery or invariant failure")
    if original_size is None:
        original_size = len(png_bytes(cover))
    header, compressed = decode_header(marked.metadata)
    binary_size = len(base64.b64decode(marked.metadata))
    result |= distortion(cover, marked.pixels, prepared.regions) | {
        "user_bpp": 8 * len(content.raw) / cover.size,
        "embedded_bpp": 8 * len(envelope) / cover.size,
        "metadata_bpp": 8 * result["metadata_png_bytes"] / cover.size,
        "original_png_bytes": original_size,
        "stego_png_bytes": len(png),
        "recovered_png_bytes": len(png_bytes(recovered)),
        "file_growth_bytes": len(png) - original_size,
        "header_bytes": binary_size - len(compressed),
        "base64_expansion_bytes": len(marked.metadata) - binary_size,
        "capacity_utilization": len(envelope) / result["available_pixel_bytes"],
        "exact": True,
        "pixel_mismatches": 0,
        "payload_bit_error_rate": 0.0,
        "recovered_mse": 0.0,
        "recovered_ssim": 1.0,
        "recovered_psnr": float("inf"),
        "references_preserved": reference_ok,
        "hia_preserved": hia_ok,
        "regions_preserved": region_ok,
        "protocol_payload_bytes": header["payload_bytes"],
    }
    return result, png


def embed_text(cover, text, config, *, compress=True):
    return embed_typed(cover, text_payload(text, compress=compress), config)


def embed_image(cover, secret, config, *, compress=True):
    return embed_typed(cover, image_payload(secret, compress=compress), config)


def embed_report(cover, approved, config, *, compress=True):
    return embed_typed(cover, report_payload(approved, compress=compress), config)


def extract_text_and_recover(png, assets):
    return extract_and_recover(png, assets, "text")


def extract_image_and_recover(png, assets):
    return extract_and_recover(png, assets, "image")


def extract_report_and_recover(png, assets):
    return extract_and_recover(png, assets, "report")


def inspect_stego_metadata(png):
    with Image.open(io.BytesIO(png), formats=["PNG"]) as image:
        header, _ = decode_header(image.info.get(KEY))
    fields = ("shape", "mode", "label", "thresholds", "payload_bytes", "map_bytes", "raw_map_bytes")
    return {key: header[key] for key in fields}
