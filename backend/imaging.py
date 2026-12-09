"""Derived previews and measurements. Original PNG bytes remain separate."""

import io

import numpy as np
from PIL import Image

from grideh.payloads.service import png_bytes
from grideh.preprocessing.checkerboard import checkerboard
from grideh.rdh.codec import prepare
from grideh.rdh.regions import region_features

from .security import File

COLORS = np.asarray([[19, 175, 105], [246, 184, 57], [230, 79, 92]], dtype=np.uint8)


def file_png(data, name, purpose="download"):
    return File(data, "image/png", f"{name}.png", purpose)


def details(array, mode, size):
    return {
        "width": array.shape[1],
        "height": array.shape[0],
        "mode": mode,
        "dtype": "uint8",
        "file_bytes": size,
        "raw_bytes": array.nbytes,
    }


def analyze(cover, config):
    prepared = prepare(cover, config.assets.predictor, config.assets.regions)
    _, _, capacity = prepared.capacity(config.policy)
    feature, shape = region_features(cover, config.assets.regions.side)
    target = ~checkerboard(cover.shape)
    target[[0, -1], :] = False
    target[:, [0, -1]] = False
    error = np.abs(cover.astype(np.int16) - prepared.prediction.astype(np.int16))
    labels = prepared.regions
    result = {
        "success": True,
        "side": config.assets.regions.side,
        "shape": list(cover.shape),
        "blocks": {"rows": shape[0], "cols": shape[1], "features": feature.round(4).tolist()},
        "regions": [],
    }
    previews = {"original": png_bytes(cover), "overlay": png_bytes(COLORS[labels])}
    for index, name in enumerate(("LIA", "MIA", "HIA")):
        mask = labels == index
        locations = mask & target
        previews[name] = png_bytes((mask * 255).astype(np.uint8))
        result["regions"].append(
            {
                "region": name,
                "pixels": int(mask.sum()),
                "candidates": capacity["candidates_by_region"][index],
                "safe_bits": capacity["safe_by_region"][index],
                "mae": float(error[locations].mean()) if locations.any() else None,
                "protected": config.policy.thresholds[index] < 0,
            }
        )
    return result, previews


def change_metrics(cover, marked, regions, prediction):
    with Image.open(io.BytesIO(marked), formats=["PNG"]) as image:
        stego = np.asarray(image)
    delta = stego.astype(np.int16) - cover.astype(np.int16)
    reference = checkerboard(cover.shape)
    absolute = np.abs(delta)
    signed = np.stack(
        [
            np.clip(delta * 16, 0, 255),
            np.zeros_like(delta),
            np.clip(-delta * 16, 0, 255),
        ],
        axis=-1,
    ).astype(np.uint8)
    stride = max(1, int(np.ceil(max(cover.shape) / 64)))
    target = ~reference
    target[[0, -1], :] = False
    target[:, [0, -1]] = False
    error = cover.astype(np.int16) - prediction.astype(np.int16)
    return {
        "histogram": {
            "original": np.bincount(cover.ravel(), minlength=256).tolist(),
            "stego": np.bincount(stego.ravel(), minlength=256).tolist(),
        },
        "prediction_error": np.bincount(error[target] + 255, minlength=511).tolist(),
        "preview": {
            "stride": stride,
            "original": cover[::stride, ::stride].tolist(),
            "stego": stego[::stride, ::stride].tolist(),
        },
    }, {
        "difference": png_bytes(np.clip(absolute * 16, 0, 255).astype(np.uint8)),
        "signed": png_bytes(signed),
        "modified": png_bytes(((delta != 0) * 255).astype(np.uint8)),
        "reference": png_bytes((reference * 255).astype(np.uint8)),
        "protected_hia": png_bytes(((regions == 2) * 255).astype(np.uint8)),
    }
