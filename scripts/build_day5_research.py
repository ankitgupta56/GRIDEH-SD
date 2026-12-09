"""Export only allowlisted aggregate measurements from completed Day 1–4 runs."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path("artifacts/results")
OUT = Path("backend/research_data")
SECTIONS = {
    key: [] for key in ("overview", "dataset", "training", "evaluation", "comparison", "day3")
}


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def emit(section, identifier, title, source, scope, rows, series, unit, chart="bar"):
    clean = json.loads(pd.DataFrame(rows).to_json(orient="records", double_precision=8))
    SECTIONS[section].append(
        {
            "id": identifier,
            "title": title,
            "source": source,
            "scope": scope,
            "rows": clean,
            "series": series,
            "unit": unit,
            "chart": chart,
            "privacy": "reviewed aggregate",
            "export": "aggregate CSV and chart PNG",
        }
    )


def series_chart(
    section, identifier, title, source, scope, frame, axis, columns, unit, chart="bar"
):
    data = frame.reset_index(drop=True)[[axis, *columns]].rename(columns={axis: "name"})
    emit(
        section,
        identifier,
        title,
        source,
        scope,
        data.to_dict(orient="records"),
        columns,
        unit,
        chart,
    )


def dataset_charts():
    split = json.loads(Path("data/splits/split_summary.json").read_text(encoding="utf-8"))
    counts = split["split_counts"]
    class_rows = [
        {"name": name, **{key: counts[key][name] for key in ("train", "validation", "test")}}
        for name in split["eligible_classes"]
    ]
    emit(
        "dataset",
        "split-by-class",
        "Dataset split by supplied label",
        "docs/day_01_report.md",
        "17,897 eligible images",
        class_rows,
        ["train", "validation", "test"],
        "images",
        "stack",
    )
    emit(
        "dataset",
        "eligible-class",
        "Eligible covers by class",
        "docs/day_01_report.md",
        "17,897 eligible images",
        [{"name": k, "images": v} for k, v in split["eligible_classes"].items()],
        ["images"],
        "images",
        "donut",
    )
    emit(
        "dataset",
        "cleaning",
        "Logical exclusions by reason",
        "docs/day_01_report.md",
        "1,333 exclusions",
        [{"name": k.replace("_", " "), "images": v} for k, v in split["excluded"].items()],
        ["images"],
        "images",
    )
    eda = load("eda/summary.json")
    for field, title in (
        ("resolutions", "Training cover resolution"),
        ("historical", "Historical partition"),
        ("quality_flags", "Training quality flags"),
    ):
        emit(
            "dataset",
            field,
            title,
            "docs/eda_report.md",
            "14,318 training covers",
            [{"name": str(k).replace("outlier_", ""), "images": v} for k, v in eda[field].items()],
            ["images"],
            "images",
        )
    classes = pd.DataFrame.from_dict(eda["class_means"], orient="index").reset_index()
    for metric, title, unit in (
        ("mean", "Class average intensity", "intensity"),
        ("entropy", "Class entropy", "bits"),
        ("sharpness", "Class Laplacian variance", "variance"),
        ("foreground", "Class foreground occupancy", "fraction"),
        ("corr_h", "Horizontal adjacent-pixel correlation", "correlation"),
        ("edge_density", "Sobel edge density", "fraction"),
        ("high_frequency", "High-band spectral power", "power fraction"),
        ("mean_mae", "Classical reference-mean MAE", "intensity levels"),
        ("median_mae", "Classical reference-median MAE", "intensity levels"),
        ("mean_safe_bpp_3", "Theoretical safe targets at threshold 3", "candidate BPP"),
    ):
        series_chart(
            "dataset",
            f"class-{metric}",
            title,
            "docs/eda_report.md",
            "360 group-aware samples"
            if metric in ("corr_h", "edge_density", "high_frequency")
            else "14,318 training covers",
            classes,
            "index",
            [metric],
            unit,
        )
    spectrum = load("eda/arrays.json")[2]
    rows = [
        {"name": round(i * (0.5**0.5) / 32, 3), **{key: data[i] for key, data in spectrum.items()}}
        for i in range(32)
    ]
    emit(
        "dataset",
        "spectra",
        "Radial training spectra",
        "docs/eda_report.md",
        "120 training covers per class",
        rows,
        list(spectrum),
        "relative energy",
        "line",
    )
    cluster = load("day2/clustering/summary.json")
    for key, unit in (
        ("silhouette", "score"),
        ("inertia", "sum of squared distances"),
        ("davies_bouldin", "index"),
        ("stability_ari", "adjusted Rand index"),
    ):
        series_chart(
            "dataset",
            f"cluster-{key}",
            f"Training K-means {key.replace('_', ' ')}",
            "docs/clustering_methodology.md",
            "14,318 training covers; silhouette sample 1,500",
            pd.DataFrame(cluster["scores"]),
            "k",
            [key],
            unit,
            "line",
        )
    emit(
        "dataset",
        "cluster-share",
        "Training texture cluster occupancy",
        "docs/clustering_methodology.md",
        "14,318 training covers",
        [{"name": k, "images": v} for k, v in cluster["counts"].items()],
        ["images"],
        "images",
        "donut",
    )
    emit(
        "dataset",
        "pca",
        "Training PCA explained variance",
        "docs/eda_report.md",
        "14,318 training covers",
        [{"name": i + 1, "fraction": v} for i, v in enumerate(eda["pca_variance"])],
        ["fraction"],
        "fraction",
    )


def training_charts():
    hist = load("day2/dual-main/history.json")
    rows = [row | {f"val_{k}": v for k, v in row["validation"].items()} for row in hist]
    for key, columns, title, unit in (
        ("loss", ["train_loss", "val_loss"], "Dual CNN training and validation loss", "Smooth L1"),
        ("mae", ["val_mae"], "Dual CNN validation integer MAE", "intensity levels"),
        ("rmse", ["val_rmse"], "Dual CNN validation integer RMSE", "intensity levels"),
        ("lr", ["lr"], "Learning rate by epoch", "AdamW rate"),
        ("time", ["seconds"], "Epoch runtime", "seconds"),
        ("gpu", ["gpu_bytes"], "Peak GPU tensor allocations", "bytes"),
        ("coverage", ["training_images_cumulative"], "Cumulative training coverage", "images"),
        ("exact", ["val_zero"], "Validation exact pixel predictions", "fraction"),
    ):
        series_chart(
            "training",
            f"train-{key}",
            title,
            "docs/day_02_report.md",
            "Dual CNN: 20 epochs; validation minimum MAE at epoch 17",
            pd.DataFrame(rows),
            "epoch",
            columns,
            unit,
            "line",
        )
    tuning = pd.DataFrame(load("day2/tuning.json"))
    series_chart(
        "training",
        "lr-tuning",
        "Controlled learning-rate trials",
        "docs/day_02_report.md",
        "Three trials, 3 epochs each; fixed validation patches",
        tuning,
        "lr",
        ["mae"],
        "MAE",
    )
    comparisons = load("day2/predictor_comparison.json")
    predictors = pd.DataFrame.from_dict(comparisons, orient="index").reset_index()
    for key, unit in (
        ("mae", "intensity levels"),
        ("rmse", "intensity levels"),
        ("zero", "fraction"),
        ("within_3", "fraction"),
        ("safe_fraction_t3", "fraction"),
        ("error_entropy", "bits"),
    ):
        series_chart(
            "training",
            f"predictor-{key}",
            f"Validation {key.replace('_', ' ')}",
            "docs/baseline_comparison.md",
            "1,893,820 fixed validation targets",
            predictors,
            "index",
            [key],
            unit,
        )
    benchmark = pd.DataFrame.from_dict(
        load("day2/benchmark.json")["metrics"], orient="index"
    ).reset_index()
    series_chart(
        "training",
        "gpu-latency",
        "Synchronized predictor latency",
        "docs/baseline_comparison.md",
        "50 post-warmup iterations; 64 resident patches",
        benchmark,
        "index",
        ["milliseconds_per_batch"],
        "ms/batch",
    )


def test_charts():
    path = ROOT / "day4/independent_test/cases.csv"
    usecols = [
        "method",
        "rate",
        "class",
        "accepted",
        "exact",
        "matched_subset",
        "psnr",
        "ssim",
        "mse",
        "rmse",
        "max_user_bpp",
        "user_bpp",
        "metadata_bpp",
        "file_growth_bytes",
        "embed_seconds",
        "extract_seconds",
        "prediction_mae",
        "prediction_rmse",
        "prediction_entropy",
        "metadata_png_bytes",
        "hia_preserved",
        "references_preserved",
        "payload_bit_error_rate",
        "pixel_mismatches",
    ]
    data = pd.read_csv(path, usecols=usecols, low_memory=False)
    primary = data[data.method.eq("A")].copy()
    primary["acceptance"] = primary.accepted.astype(float)
    counts = primary.groupby("rate", as_index=False).mean(numeric_only=True)
    counts["order"] = pd.to_numeric(counts.rate, errors="coerce").fillna(1)
    counts = counts.sort_values("order")
    rate_metrics = (
        ("acceptance", "Acceptance by requested payload rate", "fraction"),
        ("psnr", "Primary rate–distortion: PSNR", "dB"),
        ("ssim", "Primary rate–distortion: SSIM", "SSIM"),
        ("mse", "Primary rate–distortion: MSE", "intensity²"),
        ("rmse", "Primary rate–distortion: RMSE", "intensity"),
        ("user_bpp", "Realized user BPP", "bits/pixel"),
        ("metadata_bpp", "Recovery metadata cost", "bits/pixel"),
        ("file_growth_bytes", "Actual PNG file growth", "bytes"),
        ("embed_seconds", "Embedding runtime", "seconds"),
        ("extract_seconds", "Reopened PNG recovery runtime", "seconds"),
    )
    for key, title, unit in rate_metrics:
        series_chart(
            "evaluation",
            f"rate-{key}",
            title,
            "docs/independent_test_results.md",
            "1,789 primary requests per rate; quality conditional on acceptance",
            counts,
            "rate",
            [key],
            unit,
            "line",
        )
    fixed = primary[primary.rate.eq("0.1")]
    for key, title, unit in (
        ("max_user_bpp", "Primary capacity by class", "bits/pixel"),
        ("psnr", "PSNR by class", "dB"),
        ("ssim", "SSIM by class", "SSIM"),
        ("mse", "MSE by class", "intensity²"),
        ("metadata_png_bytes", "Metadata by class", "bytes"),
        ("acceptance", "Acceptance by class", "fraction"),
    ):
        frame = fixed.groupby("class", as_index=False)[key].mean()
        series_chart(
            "evaluation",
            f"heldout-class-{key}",
            title,
            "docs/day4_classwise_analysis.md",
            "1,789 primary covers at 0.10 user BPP",
            frame,
            "class",
            [key],
            unit,
        )
    accepted = data[data.accepted]
    emit(
        "overview",
        "request-acceptance",
        "Independent embedding requests",
        "docs/independent_test_results.md",
        "20,482 requests across primary and matched methods",
        [
            {"name": "Accepted and recovered", "requests": int(data.accepted.sum())},
            {"name": "Capacity rejected", "requests": int((~data.accepted).sum())},
        ],
        ["requests"],
        "requests",
        "donut",
    )
    emit(
        "overview",
        "integrity",
        "Independent recovery checks",
        "docs/day_04_report.md",
        "19,032 accepted requests; HIA count applies to protected policies only",
        [
            {"name": "Exact cover and payload", "requests": int(accepted.exact.sum())},
            {
                "name": "Reference preserved",
                "requests": int(accepted.references_preserved.eq(True).sum()),
            },
            {
                "name": "Protected HIA preserved",
                "requests": int(accepted[accepted.method.ne("I")].hia_preserved.eq(True).sum()),
            },
        ],
        ["requests"],
        "requests",
    )
    matched = data[data.matched_subset & data.rate.eq("0.1") & data.accepted].copy()
    for key, unit in (
        ("max_user_bpp", "bits/pixel"),
        ("psnr", "dB"),
        ("ssim", "SSIM"),
        ("mse", "intensity²"),
        ("metadata_png_bytes", "bytes"),
        ("prediction_mae", "intensity levels"),
        ("prediction_rmse", "intensity levels"),
        ("prediction_entropy", "bits"),
        ("embed_seconds", "seconds"),
        ("extract_seconds", "seconds"),
        ("file_growth_bytes", "bytes"),
    ):
        values = matched.groupby("method", as_index=False)[key].mean()
        series_chart(
            "comparison",
            f"matched-{key}",
            f"Matched {key.replace('_', ' ')}",
            "docs/day4_predictor_comparison.md",
            "36 matched covers per method at 0.10 user BPP",
            values,
            "method",
            [key],
            unit,
        )
    intervals = pd.read_csv(ROOT / "day4/paired_statistics.csv")
    mse = intervals[intervals.metric.eq("mse")]
    series_chart(
        "comparison",
        "paired-mse",
        "Paired MSE difference and bootstrap bounds",
        "docs/day4_statistical_analysis.md",
        "36 matched similarity groups; 2,000 bootstrap draws",
        mse,
        "method",
        ["mean_difference", "lower", "upper"],
        "intensity²",
    )
    region = pd.read_csv(ROOT / "day4/region_summary.csv")
    for key, unit in (
        ("area_by_region", "pixels"),
        ("mae_by_region", "intensity"),
        ("safe_by_region", "bits"),
        ("payload_by_region", "bits"),
        ("modified_by_region", "pixels"),
        ("prediction_mae_by_region", "intensity"),
    ):
        view = region[region.method.eq("A") & region.metric.eq(key)]
        grouped = view.pivot(index="class", columns="region", values="mean").reset_index()
        series_chart(
            "evaluation",
            f"regions-{key}",
            f"Primary {key.replace('_', ' ')}",
            "docs/day4_regionwise_analysis.md",
            "Accepted primary requests at 0.10 user BPP",
            grouped,
            "class",
            ["LIA", "MIA", "HIA"],
            unit,
        )


def day3_charts():
    data = pd.read_csv(ROOT / "day3/method_summary.csv")
    for metric, title, unit in (
        ("psnr", "Development method PSNR", "dB"),
        ("ssim", "Development method SSIM", "SSIM"),
        ("metadata_bytes", "Development PNG recovery overhead", "bytes"),
    ):
        series_chart(
            "day3",
            f"day3-{metric}",
            title,
            "docs/rdh_baseline_comparison.md",
            "24 development validation covers per method at requested 0.10 BPP",
            data[data.rate.eq("0.1")],
            "method",
            [metric],
            unit,
        )
    series_chart(
        "day3",
        "day3-region-fit",
        "Reference-only region fit silhouette",
        "docs/region_classification.md",
        "5,760 training blocks per fitted size",
        pd.DataFrame(load("day3/fit_summary.json")),
        "side",
        ["silhouette"],
        "silhouette",
        "line",
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dataset_charts()
    training_charts()
    test_charts()
    day3_charts()
    for key, charts in SECTIONS.items():
        summary = {"charts": charts}
        if key == "overview":
            summary["counts"] = {
                "eligible": 17897,
                "train": 14318,
                "validation": 1790,
                "test": 1789,
                "requests": 20482,
                "accepted": 19032,
                "rejected": 1450,
                "research_tests": 42,
                "matched_covers": 36,
            }
        (OUT / f"{key}.json").write_text(
            json.dumps(summary, indent=2, allow_nan=False), encoding="utf-8"
        )
    registry = [dict(chart, page=key) for key, charts in SECTIONS.items() for chart in charts]
    # Store metadata only in the visualization registry, not a second copy of chart arrays.
    (OUT / "registry.json").write_text(
        json.dumps(
            [{key: value for key, value in chart.items() if key != "rows"} for chart in registry],
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Exported {len(registry)} distinct aggregate chart definitions")


if __name__ == "__main__":
    main()
