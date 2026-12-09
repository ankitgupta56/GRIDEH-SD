"""Reference-only spatial features and frozen nearest-centroid assignment."""

import hashlib
import json
from dataclasses import asdict, dataclass

import numpy as np


def region_features(cover, side):
    if not 2 <= side <= 64:
        raise ValueError("Region side must be between 2 and 64")
    h, w = cover.shape
    rows, cols = (h + side - 1) // side, (w + side - 1) // side
    yy, xx = np.ogrid[:h, :w]
    blocks = yy // side * cols + xx // side
    reference = (yy + xx) % 2 == 0
    ids, pixels = blocks[reference], cover[reference].astype(np.float64)
    size = rows * cols
    n = np.bincount(ids, minlength=size)
    mean = np.bincount(ids, weights=pixels, minlength=size) / np.maximum(n, 1)
    variance = np.maximum(
        0, np.bincount(ids, weights=pixels**2, minlength=size) / np.maximum(n, 1) - mean**2
    )
    # Diagonally adjacent positions share parity and must lie in the same block.
    pairs = reference[:-1, :-1] & (blocks[:-1, :-1] == blocks[1:, 1:])
    delta = np.abs(cover[:-1, :-1][pairs].astype(np.int16) - cover[1:, 1:][pairs].astype(np.int16))
    pair_ids = blocks[:-1, :-1][pairs]
    contrast = np.bincount(pair_ids, weights=delta, minlength=size) / np.maximum(
        np.bincount(pair_ids, minlength=size), 1
    )
    occupancy = np.bincount(ids, weights=pixels > 8, minlength=size) / np.maximum(n, 1)
    return np.column_stack((np.sqrt(variance), contrast, occupancy)), (rows, cols)


@dataclass(frozen=True)
class RegionModel:
    side: int
    mean: list
    scale: list
    centers: list

    @property
    def identity(self):
        encoded = json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(b"reference-regions-v1:" + encoded).hexdigest()

    def classify(self, cover):
        features, shape = region_features(cover, self.side)
        z = (features - self.mean) / self.scale
        distances = ((z[:, None, :] - np.asarray(self.centers)[None]) ** 2).sum(axis=2)
        # Centroids are already ordered low to high complexity. First wins ties.
        labels = distances.argmin(axis=1).reshape(shape).astype(np.uint8)
        rows, cols = np.ogrid[: cover.shape[0], : cover.shape[1]]
        return labels[rows // self.side, cols // self.side]
