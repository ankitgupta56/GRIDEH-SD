"""Descriptive image statistics and fixed-reference predictor diagnostics."""

import cv2
import numpy as np
from skimage.feature import graycomatrix, graycoprops, local_binary_pattern

THRESHOLDS = (0, 1, 2, 3, 4, 5, 8, 10)


def entropy(counts):
    positive = np.asarray(counts, dtype=np.float64)
    positive = positive[positive > 0]
    if not positive.size:
        return 0.0
    probabilities = positive / positive.sum()
    return float(-np.dot(probabilities, np.log2(probabilities)))


def correlation(a, b):
    if not a.std() or not b.std():
        return None
    return float(np.corrcoef(a.ravel(), b.ravel())[0, 1])


def image_features(image):
    bins = np.bincount(image.ravel(), minlength=256)
    values = np.arange(256)
    cdf = bins.cumsum()
    percentiles = {
        f"p{q}": int(np.searchsorted(cdf, max(1, np.ceil(image.size * q / 100))))
        for q in (1, 5, 10, 25, 50, 75, 90, 95, 99)
    }
    mean = float(values @ bins / image.size)
    centered = values - mean
    variance = float(centered**2 @ bins / image.size)
    std = np.sqrt(variance)
    nonzero = np.flatnonzero(bins)
    foreground = bins.copy()
    foreground[:9] = 0
    laplacian = cv2.Laplacian(image, cv2.CV_32F)
    border = np.concatenate((image[0], image[-1], image[1:-1, 0], image[1:-1, -1]))
    result = {
        "min": int(nonzero[0]),
        "max": int(nonzero[-1]),
        "range": int(nonzero[-1] - nonzero[0]),
        "mean": mean,
        "median": percentiles["p50"],
        "mode": int(bins.argmax()),
        "variance": variance,
        "std": float(std),
        "iqr": percentiles["p75"] - percentiles["p25"],
        "skewness": float(centered**3 @ bins / image.size / std**3) if std else None,
        "kurtosis": float(centered**4 @ bins / image.size / std**4 - 3) if std else None,
        "rms": float(np.sqrt(values**2 @ bins / image.size)),
        "entropy": entropy(bins),
        "zero": float(bins[0] / image.size),
        "saturated": float(bins[-1] / image.size),
        "contrast": (percentiles["p95"] - percentiles["p5"]) / 255,
        "foreground": float(foreground.sum() / image.size),
        "foreground_mean": float(values @ foreground / foreground.sum())
        if foreground.sum()
        else None,
        "sharpness": float(laplacian.var()),
        "border_mean": float(border.mean()),
    }
    return result | percentiles, bins, foreground


def texture_features(image):
    quantized = image // 16
    matrix = graycomatrix(
        quantized, [1, 2, 4], np.arange(4) * np.pi / 4, levels=16, symmetric=True, normed=True
    )
    info = {}
    for metric in ("contrast", "dissimilarity", "homogeneity", "energy", "correlation", "ASM"):
        values = graycoprops(matrix, metric)
        info["glcm_" + metric] = float(values.mean())
        info["glcm_" + metric + "_direction_sd"] = float(values.mean(axis=0).std())
    lbp = local_binary_pattern(image, 8, 1, method="uniform")
    counts = np.bincount(lbp.astype(np.uint8).ravel(), minlength=10)
    info |= {f"lbp_{i}": float(n / image.size) for i, n in enumerate(counts)}
    dx, dy = (cv2.Sobel(image, cv2.CV_32F, *direction, ksize=3) for direction in ((1, 0), (0, 1)))
    gradient = cv2.magnitude(dx, dy)
    pixels = image.astype(np.float32)
    info |= {
        "lbp_entropy": entropy(counts),
        "gradient_mean": float(gradient.mean()),
        "gradient_sd": float(gradient.std()),
        "gradient_p95": float(np.percentile(gradient, 95)),
        "edge_density": float((gradient >= 64).mean()),
        "gradient_x_energy": float(np.square(dx).mean()),
        "gradient_y_energy": float(np.square(dy).mean()),
        "corr_h": correlation(pixels[:, 1:], pixels[:, :-1]),
        "corr_v": correlation(pixels[1:], pixels[:-1]),
        "corr_d": correlation(pixels[1:, 1:], pixels[:-1, :-1]),
        "neighbor_mae": float(np.abs(pixels[:, 1:] - pixels[:, :-1]).mean()),
    }
    for size in (7, 15):
        mean = cv2.blur(pixels, (size, size))
        variance = np.maximum(0, cv2.blur(pixels**2, (size, size)) - mean**2)
        info[f"local_variance_{size}"] = float(variance.mean())
        info[f"smooth_{size}"] = float((variance < 16).mean())
    return info


def spectral_features(image):
    pixels = image.astype(np.float32)
    power = np.abs(np.fft.fft2(pixels - pixels.mean())) ** 2
    power[0, 0] = 0
    frequency = np.hypot(np.fft.fftfreq(image.shape[0])[:, None], np.fft.fftfreq(image.shape[1]))
    radial, _ = np.histogram(frequency, bins=np.linspace(0, np.sqrt(0.5) + 1e-9, 33), weights=power)
    total = power.sum()
    radial = radial / total if total else radial
    return {
        "spectral_entropy": entropy(radial),
        "spectral_centroid": float((frequency * power).sum() / total) if total else 0.0,
        "low_frequency": float(power[frequency < 0.1].sum() / total) if total else 0.0,
        "mid_frequency": float(power[(frequency >= 0.1) & (frequency < 0.25)].sum() / total)
        if total
        else 0.0,
        "high_frequency": float(power[frequency >= 0.25].sum() / total) if total else 0.0,
    }, radial


def classical_predictions(image):
    """Interior odd-parity targets see four cardinal reference neighbors."""
    data = image.astype(np.int16)
    center = data[1:-1, 1:-1]
    target = (np.indices(center.shape).sum(axis=0) % 2) == 1
    neighbors = np.stack((data[:-2, 1:-1], data[2:, 1:-1], data[1:-1, :-2], data[1:-1, 2:]))
    n = neighbors[:, target]
    up, down, left, right = n
    return center[target], {
        "mean": (n.sum(axis=0) + 2) // 4,
        "median": (np.sort(n, axis=0)[1:3].sum(axis=0) + 1) // 2,
        "directional": np.where(
            np.abs(up - down) <= np.abs(left - right), (up + down + 1) // 2, (left + right + 1) // 2
        ),
    }


def rdh_features(image):
    target, predictions = classical_predictions(image)
    metrics, histograms = {}, {}
    for name, prediction in predictions.items():
        error = target - prediction
        absolute = np.abs(error)
        shifted = prediction + 2 * error
        histograms[name] = np.bincount(error + 255, minlength=511)
        metrics |= {
            f"{name}_mae": float(absolute.mean()),
            f"{name}_rmse": float(np.sqrt(np.square(error.astype(np.float32)).mean())),
            f"{name}_bias": float(error.mean()),
            f"{name}_error_sd": float(error.std()),
            f"{name}_error_entropy": entropy(histograms[name]),
        }
        for limit in THRESHOLDS:
            candidate = absolute <= limit
            safe = candidate & (shifted >= 0) & (shifted < 255)
            metrics[f"{name}_near_{limit}"] = float(candidate.mean())
            metrics[f"{name}_safe_bpp_{limit}"] = float(safe.sum() / image.size)
            metrics[f"{name}_risk_{limit}"] = float((candidate & ~safe).mean())
    return metrics, histograms
