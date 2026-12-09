"""Compute group-level exploratory comparisons from cached training features."""

import json
from itertools import combinations
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from grideh.features.day2 import THRESHOLDS

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FEATURES = ("mean", "entropy", "foreground", "sharpness", "mean_mae", "mean_safe_bpp_3")


def compare(frame):
    mixed = frame.groupby("group").label.nunique()
    clean = frame[frame.group.isin(mixed[mixed == 1].index)]
    grouped = clean.groupby(["group", "label"])[list(FEATURES)].median().reset_index()
    rng = np.random.default_rng(42)
    contrasts, omnibus = [], []
    classes = sorted(grouped.label.unique())
    for feature in FEATURES:
        samples = {
            label: grouped[grouped.label == label][feature].dropna().to_numpy() for label in classes
        }
        if len(np.unique(np.concatenate(list(samples.values())))) > 1:
            fit = kruskal(*samples.values())
            omnibus.append({"feature": feature, "H": float(fit.statistic), "p": float(fit.pvalue)})
        for a, b in combinations(classes, 2):
            x, y = samples[a], samples[b]
            fit = mannwhitneyu(x, y, alternative="two-sided")
            differences = [
                np.median(rng.choice(x, size=len(x), replace=True))
                - np.median(rng.choice(y, size=len(y), replace=True))
                for _ in range(250)
            ]
            contrasts.append(
                {
                    "feature": feature,
                    "class_a": a,
                    "class_b": b,
                    "groups_a": len(x),
                    "groups_b": len(y),
                    "rank_biserial": float(2 * fit.statistic / (len(x) * len(y)) - 1),
                    "median_difference": float(np.median(x) - np.median(y)),
                    "bootstrap_ci": np.percentile(differences, [2.5, 97.5]).tolist(),
                    "p": float(fit.pvalue),
                }
            )
    for family in (omnibus, contrasts):
        running = 0.0
        for rank, result in enumerate(sorted(family, key=lambda item: item["p"])):
            running = max(running, result["p"] * (len(family) - rank))
            result["holm_p"] = min(1.0, running)
    return {
        "groups": len(grouped),
        "mixed_groups_excluded": int((mixed > 1).sum()),
        "omnibus": omnibus,
        "contrasts": contrasts,
    }


def main():
    results = Path("artifacts/results/eda")
    figures = Path("artifacts/figures/eda")
    frame = pd.read_csv(results / "features.csv")
    summary = compare(frame)
    (results / "group_statistics.json").write_text(json.dumps(summary, indent=2))

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(figures / f"{name}.png", dpi=220)
        plt.close(fig)

    data = frame[list(FEATURES)]
    pca = PCA().fit(StandardScaler().fit_transform(data))
    fig, ax = plt.subplots()
    ax.bar(np.arange(1, len(FEATURES) + 1), pca.explained_variance_ratio_)
    ax.plot(
        np.arange(1, len(FEATURES) + 1), np.cumsum(pca.explained_variance_ratio_), color="black"
    )
    ax.set(title="Training PCA variance", xlabel="Principal component", ylabel="Variance fraction")
    save(fig, "pca_variance")
    for method in ("pearson", "spearman"):
        fig, ax = plt.subplots(figsize=(8, 7))
        image = ax.imshow(data.corr(method=method), cmap="coolwarm", vmin=-1, vmax=1)
        ax.set(
            xticks=range(len(FEATURES)),
            yticks=range(len(FEATURES)),
            xticklabels=FEATURES,
            yticklabels=FEATURES,
            title=f"{method.title()} correlation",
        )
        ax.tick_params(axis="x", labelrotation=45)
        fig.colorbar(image, ax=ax)
        save(fig, f"correlation_{method}")
    for key, label in (
        ("safe_bpp", "Gross theoretical bits per cover pixel"),
        ("risk", "Unsafe candidate fraction of target pixels"),
        ("near", "Fraction of target errors within threshold"),
    ):
        fig, ax = plt.subplots()
        for estimator in ("mean", "median", "directional"):
            columns = [f"{estimator}_{key}_{t}" for t in THRESHOLDS]
            ax.plot(THRESHOLDS, frame[columns].mean(), marker="o", label=estimator)
        ax.set(title=f"Training {key}", xlabel="Absolute prediction error threshold", ylabel=label)
        ax.legend()
        save(fig, f"rdh_threshold_{key}")
    print(f"Group-level comparisons used {summary['groups']} single-label similarity groups")


if __name__ == "__main__":
    main()
