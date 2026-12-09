"""Render aggregate-only Day 3 plots from measured local tables."""

import ast
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS = Path("artifacts/results/day3")
OUTPUT = Path("artifacts/figures/day3")
NAMES = ("LIA", "MIA", "HIA")
COLORS = ("#008449", "#E69F00", "#C73E42")


def main():
    frame = pd.read_csv(RESULTS / "validation_cases.csv")
    regions = pd.read_csv(RESULTS / "region_validation.csv")
    probe = pd.read_csv(RESULTS / "policy_rank.csv")
    fit = json.loads((RESULTS / "fit_summary.json").read_text())
    summary = json.loads((RESULTS / "experiment_summary.json").read_text())
    chosen = next(row for row in fit if row["side"] == summary["selected_probe"]["side"])
    valid = frame[frame.accepted].copy()
    fixed = frame[frame.rate != "max"].copy()
    fixed["rate"] = fixed.rate.astype(float)
    figures = []
    OUTPUT.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(OUTPUT / f"{name}.png", dpi=210)
        if name in ("rate_psnr", "region_class_proportions", "pareto"):
            fig.savefig(OUTPUT / f"{name}.svg")
        plt.close(fig)
        figures.append(name)

    def bars(name, title, ylabel, values, colors=None):
        fig, ax = plt.subplots()
        ax.bar(values.index.astype(str), values, color=colors)
        ax.set(title=title, ylabel=ylabel)
        ax.tick_params(axis="x", labelrotation=15)
        save(fig, name)

    by_region = regions.groupby("region").sum(numeric_only=True)
    proportions = by_region.area / by_region.area.sum()
    bars(
        "region_proportions",
        "Validation area share",
        "Pixel fraction",
        pd.Series(proportions.to_numpy(), index=NAMES),
        COLORS,
    )
    cross = regions.pivot_table(index="label", columns="region", values="area", aggfunc="sum")
    shares = cross.div(cross.sum(axis=1), axis=0)
    fig, ax = plt.subplots()
    shares.rename(columns=dict(enumerate(NAMES))).plot.bar(stacked=True, color=COLORS, ax=ax)
    ax.set(
        title="Validation region shares by supplied MRI label", ylabel="Pixel fraction", xlabel=""
    )
    save(fig, "region_class_proportions")
    bars(
        "region_prediction_error",
        "Local CNN full-cover validation error by region",
        "Integer MAE",
        pd.Series((by_region.error_abs_sum / by_region.targets).values, index=NAMES),
        COLORS,
    )
    bars(
        "training_cluster_counts",
        "Training region-model occupancy",
        "Sampled blocks",
        pd.Series(chosen["cluster_counts"], index=NAMES),
        COLORS,
    )
    centers = np.asarray(chosen["centers_raw"])
    fig, ax = plt.subplots(figsize=(7, 4))
    heat = ax.imshow(centers / np.maximum(centers.max(axis=0), 1e-9), cmap="viridis")
    for i in range(3):
        for j in range(3):
            ax.text(
                j,
                i,
                f"{centers[i, j]:.2f}",
                color="white" if centers[i, j] < centers[:, j].max() / 2 else "black",
                ha="center",
                va="center",
            )
    ax.set(
        xticks=range(3),
        xticklabels=("Reference SD", "Diagonal MAE", "Occupancy"),
        yticks=range(3),
        yticklabels=NAMES,
        title="Reference-only cluster centroids",
    )
    fig.colorbar(heat, ax=ax, label="Fraction of column maximum")
    save(fig, "cluster_centroids")
    bars(
        "geometry_silhouette",
        "Region geometry training silhouette",
        "Silhouette",
        pd.Series({str(row["side"]): row["silhouette"] for row in fit}),
    )
    bars(
        "geometry_stability",
        "Region geometry seed stability",
        "Adjusted Rand index",
        pd.Series({str(row["side"]): row["stability_ari"] for row in fit}),
    )

    for metric, label in (
        ("psnr", "Mean PSNR (dB)"),
        ("ssim", "Mean SSIM"),
        ("mse", "Mean MSE"),
        ("metadata_png_bytes", "Mean metadata (bytes)"),
        ("accepted", "Acceptance fraction"),
        ("embed_seconds", "Mean embedding (seconds)"),
        ("extract_seconds", "Mean decode/recovery (seconds)"),
    ):
        fig, ax = plt.subplots(figsize=(8, 5))
        for method, rows in fixed.groupby("method"):
            line = rows.groupby("rate")[metric].mean()
            ax.plot(line.index, line, marker="o", label=method)
        ax.set(
            title=f"Validation rate response: {metric.replace('_', ' ')}",
            xlabel="Requested user BPP",
            ylabel=label,
        )
        ax.legend(ncol=3)
        save(fig, f"rate_{metric}")

    max_rows = valid[valid.rate == "max"].copy()
    per = max_rows.groupby("method")
    bars("max_capacity", "Maximum user-payload capacity", "Mean user BPP", per.net_bpp.mean())
    bars(
        "max_metadata",
        "Maximum-load PNG metadata",
        "Mean PNG chunk bytes",
        per.metadata_png_bytes.mean(),
    )
    bars(
        "max_compression",
        "Expansion-map compression at maximum load",
        "Compressed / raw bytes",
        (max_rows.compressed_map_bytes / max_rows.raw_map_bytes).groupby(max_rows.method).mean(),
    )
    bars(
        "max_overhead_bpp",
        "Metadata cost outside the pixel plane",
        "Mean metadata bits / pixel",
        (max_rows.metadata_png_bytes * 8 / max_rows.pixels).groupby(max_rows.method).mean(),
    )
    bars(
        "hia_preservation",
        "HIA preserved among accepted marks",
        "Image fraction",
        valid.groupby("method").hia_preserved.mean(),
    )
    bars(
        "exact_recovery",
        "Exact recovery among accepted marks",
        "Image fraction",
        valid.groupby("method").exact.mean(),
    )
    bars(
        "maximum_rejection",
        "Capacity rejection across all requests",
        "Request fraction",
        1 - frame.groupby("method").accepted.mean(),
    )

    for field, name, label in (
        ("payload_by_region", "region_allocation", "Mean payload bits"),
        ("modified_by_region", "region_modifications", "Mean changed pixels"),
        ("mae_by_region", "region_distortion", "Mean absolute distortion"),
        ("safe_by_region", "region_safe_counts", "Mean safe candidates"),
    ):
        expanded = pd.DataFrame(valid[field].map(ast.literal_eval).tolist(), columns=NAMES)
        expanded["method"] = valid.method.to_numpy()
        fig, ax = plt.subplots(figsize=(8, 5))
        expanded.groupby("method")[list(NAMES)].mean().plot.bar(color=COLORS, ax=ax)
        ax.set(title=name.replace("_", " ").title(), ylabel=label, xlabel="Method")
        save(fig, name)

    fig, ax = plt.subplots(figsize=(8, 5))
    for (predictor, mode), rows in probe[probe.side == chosen["side"]].groupby(
        ["predictor", "mode"]
    ):
        rows = rows.sort_values("threshold")
        ax.plot(rows.threshold, rows.safe_bpp, marker=".", label=f"{predictor}/{mode}")
    ax.set(
        title="Threshold policy probe", xlabel="Base threshold", ylabel="Mean safe candidate BPP"
    )
    ax.legend(ncol=2, fontsize=8)
    save(fig, "threshold_capacity")

    fig, ax = plt.subplots(figsize=(8, 5))
    accepted = (
        valid[valid.method != "I"]
        .groupby(["method", "rate"], as_index=False)
        .agg(bpp=("net_bpp", "mean"), psnr=("psnr", "mean"))
    )
    for method, rows in accepted.groupby("method"):
        ax.scatter(rows.bpp, rows.psnr, label=method, s=18)
    ordered = accepted.dropna().sort_values(["bpp", "psnr"], ascending=False)
    best, frontier = -np.inf, []
    for row in ordered.itertuples():
        if row.psnr > best:
            best = row.psnr
            frontier.append((row.bpp, row.psnr))
    if frontier:
        fx, fy = zip(*frontier, strict=True)
        ax.plot(fx, fy, color="black", linestyle="--", label="Nondominated means")
    ax.set(
        title="Conditional validation rate-distortion frontier",
        xlabel="Mean realized user BPP",
        ylabel="Mean PSNR (dB)",
    )
    ax.legend(ncol=3)
    save(fig, "pareto")
    (RESULTS / "figure_index.json").write_text(json.dumps(figures, indent=2))
    print(f"Generated {len(figures)} aggregate plots and three SVG exports")


if __name__ == "__main__":
    main()
