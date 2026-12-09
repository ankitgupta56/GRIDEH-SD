"""Invariant checkerboard inputs in original cover coordinates."""

import numpy as np


def checkerboard(shape, origin=(0, 0)):
    row, col = np.ogrid[: shape[0], : shape[1]]
    return (row + col + sum(origin)) % 2 == 0


def model_input(image, origin=(0, 0)):
    reference = checkerboard(image.shape, origin)
    masked = np.where(reference, image, 0).astype(np.float32) / 255.0
    return np.stack((masked, reference.astype(np.float32)))


def reference_statistics(image):
    """Optional decoder-reproducible descriptors, separate from offline EDA."""
    pixels = image[checkerboard(image.shape)].astype(np.float32)
    return np.array([pixels.mean(), pixels.std(), (pixels > 8).mean()], dtype=np.float64)


def patch(image, size, seed):
    height, width = image.shape
    if size < 3 or size > min(height, width):
        raise ValueError("Patch must fit the cover and include an interior")
    rng = np.random.default_rng(seed)
    row = int(rng.integers(height - size + 1))
    col = int(rng.integers(width - size + 1))
    cover = image[row : row + size, col : col + size]
    features = model_input(cover, (row, col))
    target = features[1] == 0
    target[[0, -1], :] = False
    target[:, [0, -1]] = False
    return features, cover.copy(), target
