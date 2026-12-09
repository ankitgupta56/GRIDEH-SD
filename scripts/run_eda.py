"""Run the bounded-memory training-only Day 2 exploratory analysis."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

import matplotlib
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from grideh.data.day2 import Day2Dataset
from grideh.features.day2 import image_features, rdh_features, spectral_features, texture_features

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SEED = 42


def sample_paths(rows, per_class=120):
    rng = np.random.default_rng(SEED)
    sampled, groups = set(), set()
    for label in sorted({row["label"] for row in rows}):
        candidates = [row for row in rows if row["label"] == label]
        count = 0
        for index in rng.permutation(len(candidates)):
            row = candidates[index]
            if row["group"] in groups:
                continue
            groups.add(row["group"])
            sampled.add(row["path"])
            count += 1
            if count == per_class:
                break
    return sampled


def extract(dataset):
    rows = dataset.rows("train")
    sample = sample_paths(rows)
    records, hist, errors, spectra = (
        [],
        defaultdict(Counter),
        defaultdict(Counter),
        defaultdict(list),
    )
    for index, row in enumerate(rows, 1):
        path, label = row["path"], row["label"]
        image = dataset.load(path)
        audit = dataset.audit[path]
        features, counts, foreground = image_features(image)
        rdh, residuals = rdh_features(image)
        for name, array in (("intensity", counts), ("foreground", foreground)):
            hist[(label, name)].update(dict(enumerate(array.tolist())))
        for name, array in residuals.items():
            errors[(label, name)].update(dict(enumerate(array.tolist(), -255)))
        record = (
            row
            | features
            | rdh
            | {
                "width": image.shape[1],
                "height": image.shape[0],
                "pixels": image.size,
                "bytes": int(audit["bytes"]),
                "aspect": image.shape[1] / image.shape[0],
                "historical": audit["partition"],
                "sampled_texture": path in sample,
            }
        )
        if path in sample:
            spectral, radial = spectral_features(image)
            spectra[label].append(radial)
            record |= spectral | texture_features(image)
        records.append(record)
        if index % 2000 == 0:
            print(f"Processed {index}/{len(rows)} training images", flush=True)
    return (
        pd.DataFrame.from_records(records),
        {f"{k[0]}:{k[1]}": dict(v) for k, v in hist.items()},
        {f"{k[0]}:{k[1]}": dict(v) for k, v in errors.items()},
        {k: np.mean(v, axis=0).tolist() for k, v in spectra.items()},
    )


def plot_all(frame, hist, errors, spectra, root):
    root.mkdir(parents=True, exist_ok=True)
    colors = dict(zip(sorted(frame.label.unique()), ("#0072B2", "#D55E00", "#009E73"), strict=True))
    figures = []

    def save(fig, name, size):
        fig.tight_layout()
        fig.savefig(root / f"{name}.png", dpi=220)
        plt.close(fig)
        figures.append({"id": name, "split": "train", "images": int(size)})

    counts = frame.label.value_counts().sort_index()
    fig, ax = plt.subplots()
    ax.bar(counts.index, counts, color=[colors[x] for x in counts.index])
    ax.set(title="Training composition", ylabel="Images")
    save(fig, "class_composition", len(frame))
    fig, ax = plt.subplots()
    group_sizes = frame.groupby("group").size().value_counts().sort_index()
    ax.bar(group_sizes.index, group_sizes)
    ax.set(
        title="Training similarity-group sizes",
        xlabel="Images per group",
        ylabel="Groups",
        yscale="log",
    )
    save(fig, "group_sizes", len(frame))
    for feature in (
        "bytes",
        "width",
        "height",
        "pixels",
        "mean",
        "median",
        "std",
        "entropy",
        "skewness",
        "kurtosis",
        "contrast",
        "foreground",
        "sharpness",
        "border_mean",
        "zero",
        "saturated",
        "glcm_contrast",
        "glcm_homogeneity",
        "lbp_entropy",
        "edge_density",
        "gradient_mean",
        "local_variance_7",
        "corr_h",
        "high_frequency",
        "spectral_entropy",
        "mean_mae",
    ):
        fig, ax = plt.subplots()
        total = 0
        data = frame[feature].dropna()
        bins = np.histogram_bin_edges(data, bins=30)
        for label, group in frame.groupby("label"):
            values = group[feature].dropna()
            total += len(values)
            ax.hist(
                values, bins=bins, histtype="step", density=True, label=label, color=colors[label]
            )
        ax.set(
            title=f"Training distribution of {feature.replace('_', ' ')}",
            xlabel=feature.replace("_", " "),
            ylabel="Density",
        )
        ax.legend()
        save(fig, f"distribution_{feature}", total)
    for a, b in (
        ("pixels", "bytes"),
        ("contrast", "entropy"),
        ("foreground", "entropy"),
        ("entropy", "mean_safe_bpp_3"),
        ("high_frequency", "mean_mae"),
        ("local_variance_7", "mean_safe_bpp_3"),
    ):
        fig, ax = plt.subplots()
        valid = frame.dropna(subset=[a, b])
        for label, group in valid.groupby("label"):
            ax.scatter(group[a], group[b], s=4, alpha=0.3, color=colors[label], label=label)
        ax.set(xlabel=a, ylabel=b, title=f"Training {b} versus {a}")
        ax.legend()
        save(fig, f"scatter_{a}_{b}", len(valid))
    for kind in ("intensity", "foreground", "intensity_cdf"):
        fig, ax = plt.subplots()
        for label, color in colors.items():
            key = f"{label}:{kind.removesuffix('_cdf')}"
            series = np.array(list(hist[key].values()), dtype=float)
            series /= max(series.sum(), 1)
            ax.plot(
                np.arange(256),
                series.cumsum() if kind.endswith("_cdf") else series,
                label=label,
                color=color,
            )
        ax.set(xlabel="8-bit intensity", ylabel="Pixel probability", title=f"Training {kind}")
        ax.legend()
        save(fig, f"histogram_{kind}", len(frame))
    fig, ax = plt.subplots()
    for label, color in colors.items():
        ax.plot(np.arange(32) / 32 * np.sqrt(0.5), spectra[label], label=label, color=color)
    ax.set(
        xlabel="Radial frequency (cycles/pixel)",
        ylabel="Relative energy per bin",
        title="Training sample radial spectra",
    )
    ax.legend()
    save(fig, "radial_spectra", sum(frame.sampled_texture))
    for name in ("mean", "median", "directional"):
        fig, ax = plt.subplots()
        for label, color in colors.items():
            series = np.array(list(errors[f"{label}:{name}"].values()), dtype=float)
            ax.plot(np.arange(-255, 256), series / series.sum(), label=label, color=color)
        ax.set(
            xlabel="Signed error (intensity levels)",
            ylabel="Target fraction",
            title=f"Training {name} predictor errors",
            xlim=(-35, 35),
        )
        ax.legend()
        save(fig, f"rdh_{name}_error", len(frame))
    return figures


def main():
    start = perf_counter()
    dataset = Day2Dataset()
    print("Verified approved manifests, path boundary and split hash/group isolation", flush=True)
    dataset.verify_bytes()
    print("Verified train and validation bytes against original image SHA-256", flush=True)
    output = Path("artifacts/results/eda")
    output.mkdir(parents=True, exist_ok=True)
    cache = output / "features.csv"
    arrays_path = output / "arrays.json"
    if cache.is_file() and arrays_path.is_file():
        frame = pd.read_csv(cache)
        hist, errors, spectra = json.loads(arrays_path.read_text())
        if set(frame.path) != {row["path"] for row in dataset.rows("train")}:
            raise ValueError("EDA cache does not match the frozen training manifest")
    else:
        frame, hist, errors, spectra = extract(dataset)
        frame.to_csv(cache, index=False)
        arrays_path.write_text(json.dumps([hist, errors, spectra]))
    numeric = frame.select_dtypes("number").columns
    frame.groupby("label")[list(numeric)].describe().to_csv(output / "class_summary.csv")
    stats = frame[list(numeric)].copy()
    for method in ("pearson", "spearman"):
        stats.corr(method=method).to_csv(output / f"correlation_{method}.csv")
    for key in ("std", "contrast", "sharpness", "foreground", "border_mean", "mean"):
        q1, q3 = frame[key].quantile([0.25, 0.75])
        frame[f"outlier_{key}"] = (frame[key] < q1 - 3 * (q3 - q1)) | (
            frame[key] > q3 + 3 * (q3 - q1)
        )
    frame[["path"] + [key for key in frame if key.startswith("outlier_")]].to_csv(
        output / "quality_flags.csv", index=False
    )
    cols = ["mean", "std", "entropy", "sharpness", "foreground", "mean_mae", "mean_safe_bpp_3"]
    pca = PCA().fit(StandardScaler().fit_transform(frame[cols]))
    figures = plot_all(frame, hist, errors, spectra, Path("artifacts/figures/eda"))
    summary = {
        "images": len(frame),
        "features": len(numeric),
        "sample": int(frame.sampled_texture.sum()),
        "sample_by_class": frame[frame.sampled_texture].label.value_counts().to_dict(),
        "classes": frame.label.value_counts().to_dict(),
        "groups": int(frame.group.nunique()),
        "resolutions": {str(k): int(v) for k, v in frame.width.value_counts().items()},
        "historical": frame.historical.value_counts().to_dict(),
        "class_means": frame.groupby("label")[
            [
                "mean",
                "entropy",
                "sharpness",
                "foreground",
                "corr_h",
                "edge_density",
                "high_frequency",
                "mean_mae",
                "median_mae",
                "directional_mae",
                "mean_safe_bpp_3",
            ]
        ]
        .mean()
        .round(6)
        .to_dict(orient="index"),
        "quality_flags": {
            key: int(frame[key].sum()) for key in frame if key.startswith("outlier_")
        },
        "pca_variance": pca.explained_variance_ratio_.tolist(),
        "figures": figures,
        "seconds": round(perf_counter() - start, 2),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"Training EDA complete: {len(frame)} images, {len(figures)} figures", flush=True)


if __name__ == "__main__":
    main()
