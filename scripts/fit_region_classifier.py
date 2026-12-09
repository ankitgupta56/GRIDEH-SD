"""Fit three-way invariant region models using approved training images only."""

import json
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import numpy as np
import yaml
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from grideh.data.day2 import Day2Dataset
from grideh.rdh.regions import RegionModel, region_features


def balanced(rows, count, seed=42):
    rng = np.random.default_rng(seed)
    seen, selected = set(), []
    for label in sorted({row["label"] for row in rows}):
        pool = [row for row in rows if row["label"] == label]
        n = 0
        for index in rng.permutation(len(pool)):
            row = pool[index]
            if row["group"] in seen:
                continue
            selected.append(row)
            seen.add(row["group"])
            n += 1
            if n == count:
                break
    return selected


def main():
    start = perf_counter()
    config = yaml.safe_load(Path("configs/day3.yaml").read_text())
    dataset = Day2Dataset()
    rows = balanced(dataset.rows("train"), config["training_images_per_class"], config["seed"])
    rng = np.random.default_rng(config["seed"])
    samples = {side: [] for side in config["region_sides"]}
    for row in rows:
        image = dataset.load(row["path"])
        for side in samples:
            features, _ = region_features(image, side)
            indices = rng.choice(
                len(features),
                min(config["training_blocks_per_image"], len(features)),
                replace=False,
            )
            samples[side].append(features[indices])
    output = Path("artifacts/results/day3")
    output.mkdir(parents=True, exist_ok=True)
    summaries = []
    for side, blocks in samples.items():
        data = np.concatenate(blocks)
        scale = StandardScaler().fit(data)
        values = scale.transform(data)
        with threadpool_limits(limits=4):
            fit = KMeans(3, n_init=20, random_state=42).fit(values)
            replicate = KMeans(3, n_init=20, random_state=43).fit(values)
            stability = adjusted_rand_score(fit.labels_, replicate.labels_)
            silhouette = silhouette_score(values, fit.labels_, sample_size=1500, random_state=42)
        # Complexity is standardized variability plus standardized diagonal contrast.
        order = sorted(range(3), key=lambda i: (float(fit.cluster_centers_[i, :2].sum()), i))
        ordered = fit.cluster_centers_[order]
        model = RegionModel(side, scale.mean_.tolist(), scale.scale_.tolist(), ordered.tolist())
        (output / f"region_{side}.json").write_text(json.dumps(asdict(model), indent=2))
        summaries.append(
            {
                "side": side,
                "training_images": len(rows),
                "regions": len(data),
                "silhouette": float(silhouette),
                "stability_ari": float(stability),
                "cluster_counts": np.bincount(fit.labels_, minlength=3)[order].tolist(),
                "centers_raw": scale.inverse_transform(ordered).tolist(),
            }
        )
    (output / "fit_summary.json").write_text(json.dumps(summaries, indent=2))
    print(json.dumps(summaries, indent=2))
    print(f"Training region fits finished in {perf_counter() - start:.2f} seconds")


if __name__ == "__main__":
    main()
