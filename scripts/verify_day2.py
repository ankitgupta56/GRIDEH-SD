"""Verify frozen inputs and the completed local Day 2 predictor artifacts."""

import json
from pathlib import Path

import numpy as np
import torch

from grideh.data.day2 import EXPECTED, Day2Dataset
from grideh.models.predictor import Predictor, integer_prediction
from grideh.preprocessing.checkerboard import model_input


def main():
    dataset = Day2Dataset()
    dataset.verify_bytes()
    if len(dataset.rows("train")) != 14318 or len(dataset.rows("validation")) != 1790:
        raise ValueError("Unexpected manifest size")
    try:
        dataset.rows("test")
    except PermissionError:
        pass
    else:
        raise ValueError("Test image loader guard failed")

    results = Path("artifacts/results/day2")
    root = Path("artifacts/checkpoints/day2")
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.allow_tf32 = False
    rng = np.random.default_rng(42)
    evidence = {}
    for name in ("dual-main", "local-baseline", "context-ablation"):
        summary = json.loads((results / name / "result.json").read_text())
        checkpoint = torch.load(root / name / "best.pt", weights_only=True, map_location="cpu")
        last = torch.load(root / name / "last.pt", weights_only=True, map_location="cpu")
        if (
            checkpoint["epoch"] != summary["best_epoch"]
            or checkpoint["manifests"] != EXPECTED
            or checkpoint["config"] != summary["config"]
            or not last["optimizer"]["state"]
            or not last["scheduler"]
        ):
            raise ValueError("Checkpoint provenance, resume state or configuration mismatch")
        one = (
            Predictor(checkpoint["config"]["width"], checkpoint["config"]["variant"]).cuda().eval()
        )
        two = (
            Predictor(checkpoint["config"]["width"], checkpoint["config"]["variant"]).cuda().eval()
        )
        for model in (one, two):
            model.load_state_dict(checkpoint["model"])
        sizes = []
        for side in (256, 307, 512, 614):
            cover = rng.integers(0, 256, (side, side), dtype=np.uint8)
            x = model_input(cover)
            cover[x[1] == 0] ^= 255
            altered = model_input(cover)
            if not np.array_equal(x, altered):
                raise ValueError("Target change altered canonical input")
            with torch.inference_mode():
                a = integer_prediction(one(torch.from_numpy(x[None]).cuda()))
                b = integer_prediction(two(torch.from_numpy(altered[None]).cuda()))
            if a.shape != (1, side, side) or not torch.equal(a, b):
                raise ValueError("Full-size integer reload or target invariance failed")
            sizes.append(side)
        evidence[name] = {
            "verified_sides": sizes,
            "checkpoint_epoch": checkpoint["epoch"],
            "last_epoch": last["epoch"],
        }
    torch.cuda.synchronize()
    summary = {
        "train_validation_file_bytes_match_day1": True,
        "test_manifest_verified_without_opening_images": True,
        "checkpoint_and_integer_invariance": evidence,
    }
    (results / "verification.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
