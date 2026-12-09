"""Count accepted and rejected full predictor/PNG round trips on synthetic covers."""

import json
from pathlib import Path

import numpy as np

from grideh.preprocessing.checkerboard import checkerboard
from grideh.rdh.codec import CapacityError, embed, policy_for, prepare, recover_png
from grideh.rdh.predictor_adapter import RUNS, CanonicalPredictor
from grideh.rdh.regions import RegionModel


def main():
    root = Path("artifacts/results/day3")
    region = RegionModel(**json.loads((root / "region_16.json").read_text()))
    dest = Path("artifacts/figures/day3/synthetic")
    dest.mkdir(parents=True, exist_ok=True)
    y, x = np.indices((63, 71))
    attempts, accepted, exact, rejected = 0, 0, 0, 0
    for variant in ("mean", "median", "directional", *RUNS):
        predictor = CanonicalPredictor(variant)
        for seed in (42, 43, 44):
            rng = np.random.default_rng(seed)
            covers = (
                np.zeros(x.shape, np.uint8),
                np.full(x.shape, 255, np.uint8),
                np.full(x.shape, 128, np.uint8),
                (x + y + seed).astype(np.uint8),
                rng.integers(0, 256, x.shape, dtype=np.uint8),
            )
            for index, cover in enumerate(covers):
                prepared = prepare(cover, predictor, region)
                policy = policy_for("region", t=8)
                limit = prepared.capacity(policy)[2]["guaranteed_payload_bytes"]
                for payload in (b"", b"\x00\xff\xaa", rng.bytes(limit), bytes(limit + 1)):
                    attempts += 1
                    if len(payload) > limit:
                        try:
                            embed(prepared, payload, policy)
                        except CapacityError:
                            rejected += 1
                        else:
                            raise AssertionError(
                                "Oversized synthetic payload unexpectedly accepted"
                            )
                        continue
                    encoded = embed(prepared, payload, policy)
                    accepted += 1
                    path = dest / "latest_synthetic.png"
                    encoded.save_png(path)
                    recovered, restored = recover_png(path, predictor, region)
                    invariant = checkerboard(cover.shape) | (prepared.regions == 2)
                    if not (
                        np.array_equal(recovered, cover)
                        and restored == payload
                        and np.array_equal(cover[invariant], encoded.pixels[invariant])
                        and np.array_equal(region.classify(encoded.pixels), prepared.regions)
                    ):
                        raise AssertionError("Synthetic PNG round trip or invariant failed")
                    exact += 1
                    if variant == "local" and seed == 42 and index == 3 and len(payload) == 3:
                        encoded.save_png(dest / "example_local.png")
    summary = {"attempts": attempts, "accepted": accepted, "rejected": rejected, "exact": exact}
    (root / "synthetic_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
