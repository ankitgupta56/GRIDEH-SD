"""Fit exploratory K-Means on training-only, full-cover descriptors."""

import json
from pathlib import Path
from time import perf_counter

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FEATURES = ("mean", "std", "entropy", "foreground", "contrast", "sharpness", "border_mean")


def fit_clusters(frame):
    inputs = frame[list(FEATURES)]
    if (inputs.nunique() < 2).any():
        raise ValueError("Clustering feature is constant or missing")
    scale = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    values = scale.fit_transform(inputs)
    sample = np.random.default_rng(42).choice(
        len(values), size=min(1500, len(values)), replace=False
    )
    scores, models = [], {}
    for k in range(2, 11):
        model = KMeans(k, n_init=10, random_state=42).fit(values)
        second = KMeans(k, n_init=10, random_state=43).fit(values)
        labels = model.labels_
        scores.append(
            {
                "k": k,
                "inertia": float(model.inertia_),
                "silhouette": float(silhouette_score(values[sample], labels[sample])),
                "davies_bouldin": float(davies_bouldin_score(values, labels)),
                "calinski_harabasz": float(calinski_harabasz_score(values, labels)),
                "stability_ari": float(adjusted_rand_score(labels, second.labels_)),
                "min_share": float(np.bincount(labels).min() / len(labels)),
            }
        )
        models[k] = model
    eligible = [score for score in scores if score["min_share"] >= 0.03]
    chosen = max(eligible or scores, key=lambda row: (row["silhouette"], row["stability_ari"]))
    return scale, values, scores, models[chosen["k"]]


def main():
    start = perf_counter()
    path = Path("artifacts/results/eda/features.csv")
    frame = pd.read_csv(path)
    from grideh.data.day2 import Day2Dataset

    rows = Day2Dataset().rows("train")
    if len(frame) != len(rows) or set(frame.path) != {row["path"] for row in rows}:
        raise ValueError("Clustering input must match the approved training cache")
    with threadpool_limits(limits=4):
        scale, values, scores, model = fit_clusters(frame)
        coords = PCA(n_components=2).fit_transform(values)
    output = Path("artifacts/results/day2/clustering")
    output.mkdir(parents=True, exist_ok=True)
    figures = Path("artifacts/figures/eda")
    figures.mkdir(parents=True, exist_ok=True)
    frame["cluster"] = model.labels_
    joblib.dump((scale, model), output / "model.joblib")
    frame[["path", "cluster"]].to_csv(output / "assignments.csv", index=False)
    comparison = (
        frame.groupby("cluster")[[*FEATURES, "mean_mae", "mean_safe_bpp_3"]].mean().round(6)
    )
    summary = {
        "selected": model.n_clusters,
        "scores": scores,
        "features": FEATURES,
        "counts": frame.cluster.value_counts().sort_index().to_dict(),
        "classes": pd.crosstab(frame.cluster, frame.label).to_dict(orient="index"),
        "cluster_means": comparison.to_dict(orient="index"),
    }
    for key in ("inertia", "silhouette", "davies_bouldin", "stability_ari"):
        fig, ax = plt.subplots()
        ax.plot([row["k"] for row in scores], [row[key] for row in scores], marker="o")
        ax.set(title=f"Training clustering {key}", xlabel="Clusters", ylabel=key)
        fig.tight_layout()
        fig.savefig(figures / f"cluster_{key}.png", dpi=220)
        plt.close(fig)
    fig, ax = plt.subplots()
    plot = ax.scatter(coords[:, 0], coords[:, 1], c=model.labels_, s=5, cmap="viridis")
    ax.set(title="Training clusters in PCA space", xlabel="PC1", ylabel="PC2")
    fig.colorbar(plot, ax=ax, label="Descriptive cluster")
    fig.tight_layout()
    fig.savefig(figures / "cluster_pca.png", dpi=220)
    plt.close(fig)
    summary["seconds"] = round(perf_counter() - start, 2)
    (output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"Selected k={model.n_clusters} in {summary['seconds']} seconds", flush=True)


if __name__ == "__main__":
    main()
