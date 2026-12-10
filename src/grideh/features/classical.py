"""Fixed-reference classical prediction, shared with the offline feature audit."""

import numpy as np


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
