"""Distortion statistics on original-sized uint8 planes."""

import numpy as np
from skimage.metrics import structural_similarity


def distortion(cover, stego, regions):
    delta = stego.astype(np.int16) - cover.astype(np.int16)
    absolute = np.abs(delta)
    square = np.square(delta, dtype=np.int32)
    mse = float(square.mean())
    a = np.bincount(cover.ravel(), minlength=256)
    b = np.bincount(stego.ravel(), minlength=256)
    return {
        "mse": mse,
        "rmse": mse**0.5,
        "psnr": float(10 * np.log10(255**2 / mse)) if mse else None,
        "ssim": float(structural_similarity(cover, stego, data_range=255))
        if min(cover.shape) >= 7
        else None,
        "mae": float(absolute.mean()),
        "max_absolute": int(absolute.max()),
        "modified": int(np.count_nonzero(delta)),
        "modified_fraction": float((delta != 0).mean()),
        "histogram_total_variation": float(np.abs(a - b).sum() / (2 * cover.size)),
        "area_by_region": np.bincount(regions.ravel(), minlength=3).tolist(),
        "modified_by_region": [int(np.count_nonzero(delta[regions == i])) for i in range(3)],
        "mse_by_region": [
            float(square[regions == i].mean()) if np.any(regions == i) else None for i in range(3)
        ],
        "mae_by_region": [
            float(absolute[regions == i].mean()) if np.any(regions == i) else None for i in range(3)
        ],
        "max_by_region": [
            int(absolute[regions == i].max()) if np.any(regions == i) else None for i in range(3)
        ],
    }
