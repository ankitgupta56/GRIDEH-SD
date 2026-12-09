"""Generate numerical summaries and an offline scientific figure gallery."""

import ast
import html
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS = Path("artifacts/results/day4")
FIGURES = Path("artifacts/figures/day4")
REGIONS = ("LIA", "MIA", "HIA")
PALETTE = ("#008449", "#E69F00", "#C73E42")


class Figures:
    def __init__(self):
        self.entries = []

    def save(self, fig, category, name, data, metrics, source, caption, vector=False):
        folder = FIGURES / category
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{name}.png"
        fig.tight_layout()
        fig.savefig(path, dpi=300)
        if vector:
            fig.savefig(path.with_suffix(".svg"))
            fig.savefig(path.with_suffix(".pdf"))
        plt.close(fig)
        self.entries.append(
            {
                "id": f"D4-{len(self.entries) + 1:03d}",
                "file": path.relative_to(FIGURES).as_posix(),
                "category": category,
                "source": source,
                "observations": len(data),
                "metrics": metrics,
                "command": "python -m scripts.plot_day4",
                "interpretation": caption,
                "privacy": "aggregate",
            }
        )

    def curve(
        self, category, frame, x, y, group=None, *, title=None, source, caption, vector=False
    ):
        cols = [x, y, *([group] if group else [])]
        sample = frame[cols].replace([np.inf, -np.inf], np.nan).dropna()
        if sample.empty:
            return
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for key, rows in sample.groupby(group) if group else [(None, sample)]:
            values = rows.groupby(x)[y].mean()
            ax.plot(values.index, values, marker="o", markersize=3, label=key)
        ax.set(
            xlabel=x.replace("_", " "),
            ylabel=y.replace("_", " "),
            title=title or f"{y.replace('_', ' ').title()} by {x.replace('_', ' ')}",
        )
        if group:
            ax.legend(fontsize=8)
        ax.tick_params(axis="x", labelrotation=15)
        self.save(
            fig,
            category,
            f"{y}_by_{x}" + (f"_{group}" if group else ""),
            sample,
            cols,
            source,
            caption,
            vector,
        )

    def scatter(self, category, frame, x, y, source, caption, group=None):
        cols = [x, y, *([group] if group else [])]
        sample = frame[cols].replace([np.inf, -np.inf], np.nan).dropna()
        if sample.empty:
            return
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for key, rows in sample.groupby(group) if group else [(None, sample)]:
            ax.scatter(rows[x], rows[y], s=8, alpha=0.45, label=key)
        if group:
            ax.legend(fontsize=8)
        ax.set(
            title=f"{y.replace('_', ' ').title()} versus {x.replace('_', ' ')}",
            xlabel=x.replace("_", " "),
            ylabel=y.replace("_", " "),
        )
        self.save(fig, category, f"scatter_{x}_{y}", sample, cols, source, caption)

    def distribution(self, category, frame, metric, source, caption, group=None, ecdf=False):
        sample = frame[np.isfinite(frame[metric])]
        if sample.empty:
            return
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for key, rows in sample.groupby(group) if group else [(None, sample)]:
            values = np.sort(rows[metric].to_numpy())
            if ecdf:
                ax.step(
                    values, np.arange(1, len(values) + 1) / len(values), where="post", label=key
                )
            else:
                ax.hist(values, bins=30, histtype="step", label=key)
        ax.set(
            title=f"Distribution of {metric.replace('_', ' ')}",
            xlabel=metric.replace("_", " "),
            ylabel="Empirical cumulative fraction" if ecdf else "Observations",
        )
        if group:
            ax.legend(fontsize=8)
        self.save(
            fig,
            category,
            f"{'ecdf' if ecdf else 'hist'}_{metric}",
            sample,
            [metric],
            source,
            caption,
        )

    def gallery(self, panels, synthetic):
        for filename, category, privacy in [
            *((name, "private_examples", "private medical image") for name in panels),
            *((name, "synthetic_examples", "synthetic") for name in synthetic),
        ]:
            self.entries.append(
                {
                    "id": f"D4-{len(self.entries) + 1:03d}",
                    "file": f"{category}/{filename}",
                    "category": category,
                    "source": "payload_cases.csv",
                    "observations": 1,
                    "metrics": ["original", "stego", "recovered", "region", "distortion"],
                    "command": "python -m scripts.run_day4_payloads",
                    "privacy": privacy,
                    "interpretation": "Saved validation PNG round trip with computational regions.",
                }
            )
        (RESULTS / "figure_manifest.json").write_text(json.dumps(self.entries, indent=2))
        blocks = []
        for category in dict.fromkeys(entry["category"] for entry in self.entries):
            blocks.append(f"<h2>{html.escape(category.replace('_', ' ').title())}</h2><section>")
            for entry in (item for item in self.entries if item["category"] == category):
                link = html.escape(entry["file"], quote=True)
                blocks.append(
                    f'<figure><a href="{link}"><img loading="lazy" src="{link}" alt=""></a>'
                    f"<figcaption>{entry['id']} · {html.escape(Path(link).stem)} · "
                    f"{html.escape(entry['interpretation'])}</figcaption></figure>"
                )
            blocks.append("</section>")
        opening = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>GRIDEH-SD Day 4 research gallery</title><style>
body{font:16px system-ui;margin:2rem;background:#f6f8fa;color:#12202c}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(265px,1fr));gap:1rem}
figure{margin:0;background:white;border:1px solid #dce2e6;padding:.7rem;border-radius:.45rem}
img{width:100%;height:170px;object-fit:contain}figcaption{font-size:13px}</style>
<h1>GRIDEH-SD Day 4 research gallery</h1>
<p>Local only. The private example section contains medical images.</p>"""
        (FIGURES / "gallery.html").write_text(
            opening + "".join(blocks) + "</html>", encoding="utf-8"
        )


def payload_figures(figs, payload):
    source = "payload_cases.csv"
    payload = payload.copy()
    payload["acceptance"] = payload.success.astype(float)
    payload["rejection"] = 1 - payload.acceptance
    payload["compression_ratio"] = payload.stored_bytes / payload.raw_bytes.replace(0, np.nan)
    payload["size_ratio"] = payload.secret_pixels / payload.cover_pixels
    for kind, category in (
        ("text", "text_embedding"),
        ("image", "image_embedding"),
        ("report", "synthetic_reports"),
    ):
        data = payload[payload.kind == kind].copy()
        success = data[data.success]
        specific = {
            "text": (
                ("characters", "raw_bytes"),
                ("raw_bytes", "required_bytes"),
                ("raw_bytes", "compression_ratio"),
                ("characters", "rejection"),
            ),
            "image": (
                ("side", "required_bytes"),
                ("side", "acceptance"),
                ("channels", "compression_ratio"),
                ("size_ratio", "acceptance"),
                ("secret_pixels", "stored_bytes"),
            ),
            "report": (
                ("characters", "required_bytes"),
                ("raw_bytes", "compression_ratio"),
                ("raw_bytes", "generation_seconds"),
            ),
        }[kind]
        for x, y in specific:
            group = "pattern" if kind != "report" else None
            figs.curve(
                category,
                data,
                x,
                y,
                group=group,
                source=source,
                caption="Mean over the measured development requests; no test covers.",
            )
        for metric in ("psnr", "ssim", "embed_seconds", "extract_seconds", "capacity_utilization"):
            figs.scatter(
                category,
                success,
                "embedded_bpp",
                metric,
                source,
                "Accepted typed requests only; payload size includes the envelope.",
                group="compressed_requested",
            )
    return payload


def statistics(frame):
    source = frame[(frame.rate == "0.1") & frame.accepted & frame.matched_subset]
    results = []
    rng = np.random.default_rng(42)
    for metric in ("mse", "psnr", "max_user_bpp", "metadata_bpp", "extract_seconds"):
        table = source.pivot(index="group", columns="method", values=metric)
        for method in table.columns.drop("A"):
            difference = (table[method] - table.A).dropna().to_numpy()
            if not len(difference):
                continue
            draws = rng.choice(difference, (2000, len(difference)), replace=True).mean(axis=1)
            results.append(
                {
                    "metric": metric,
                    "method": method,
                    "n_groups": len(difference),
                    "mean_difference": float(difference.mean()),
                    "median_difference": float(np.median(difference)),
                    "lower": float(np.quantile(draws, 0.025)),
                    "upper": float(np.quantile(draws, 0.975)),
                }
            )
    data = pd.DataFrame(results)
    data.to_csv(RESULTS / "paired_statistics.csv", index=False)
    return data


def heldout_figures(figs, frame, stats):
    source = "independent_test/cases.csv"
    frame = frame.copy()
    frame["acceptance"] = frame.accepted.astype(float)
    frame["rejection"] = 1 - frame.acceptance
    frame["safe_bpp"] = frame.safe_bits / frame.pixels
    frame["gross_bpp"] = frame.gross_candidates / frame.pixels
    frame["metadata_map_ratio"] = frame.compressed_map_bytes / frame.raw_map_bytes.replace(
        0, np.nan
    )
    frame["utilization"] = frame.serialized_bytes / frame.guaranteed_payload_bytes.replace(
        0, np.nan
    )
    frame["resolution"] = frame.width.astype(str) + "×" + frame.height.astype(str)
    matched = frame[frame.matched_subset].copy()
    valid = matched[matched.accepted]
    primary = frame[frame.method == "A"]
    primary_accepted = primary[primary.accepted]
    fixed = valid[valid.rate == "0.1"]
    primary_fixed = primary_accepted[primary_accepted.rate == "0.1"]
    rate = matched[matched.rate != "max"].copy()
    rate["requested_bpp"] = rate.rate.astype(float)
    all_fixed = frame[frame.rate == "0.1"]
    for value in (
        "psnr",
        "ssim",
        "mse",
        "rmse",
        "mae",
        "modified_fraction",
        "max_absolute",
        "histogram_total_variation",
        "metadata_bpp",
        "embed_seconds",
        "extract_seconds",
        "acceptance",
    ):
        category = (
            "runtime"
            if "seconds" in value
            else "capacity"
            if value == "metadata_bpp"
            else "reversibility"
            if value == "acceptance"
            else "image_quality"
        )
        figs.curve(
            category,
            rate,
            "requested_bpp",
            value,
            "method",
            source=source,
            caption="Matched 36-cover cohort; quality metrics condition on acceptance.",
            vector=value in ("psnr", "ssim", "acceptance"),
        )
    for value in ("psnr", "ssim", "mse", "modified_fraction"):
        figs.distribution(
            "image_quality",
            primary_fixed,
            value,
            source,
            "Primary method at requested 0.10 user BPP.",
            "class",
            ecdf=value == "mse",
        )
    for value in ("max_user_bpp", "psnr", "ssim", "metadata_bpp", "acceptance"):
        subset = primary[primary.rate == "0.1"] if value == "acceptance" else primary_fixed
        figs.curve(
            "classwise",
            subset,
            "class",
            value,
            source=source,
            caption="Primary method at 0.10 BPP; quality is conditional on successful embedding.",
        )
    for value in (
        "prediction_mae",
        "prediction_rmse",
        "prediction_entropy",
        "max_user_bpp",
        "metadata_bpp",
        "file_growth_bytes",
        "extract_seconds",
    ):
        figs.curve(
            "predictor_comparison",
            fixed,
            "method",
            value,
            source=source,
            caption="Same covers and 0.10 BPP requests across frozen methods.",
        )
    for field in (
        "references_preserved",
        "hia_preserved",
        "pixel_mismatches",
        "payload_bit_error_rate",
    ):
        copy = valid.copy()
        copy[field] = copy[field].astype(float)
        figs.curve(
            "reversibility",
            copy,
            "method",
            field,
            source=source,
            caption="Exact invariants and recovery errors among accepted cases.",
        )
    for x, y in (
        ("safe_bpp", "gross_bpp"),
        ("user_bpp", "embedded_bpp"),
        ("original_png_bytes", "stego_png_bytes"),
        ("raw_map_bytes", "compressed_map_bytes"),
        ("metadata_bpp", "max_user_bpp"),
        ("utilization", "file_growth_bytes"),
        ("user_bpp", "extract_seconds"),
        ("pixels", "embed_seconds"),
    ):
        figs.scatter(
            "capacity" if "seconds" not in y else "runtime",
            fixed,
            x,
            y,
            source,
            "Measured 0.10-BPP accepted cases in the matched cohort.",
            "method",
        )
    figs.distribution(
        "capacity",
        primary[primary.rate == "max"],
        "max_user_bpp",
        source,
        "Whole-byte, envelope-adjusted user capacity for the primary method.",
        "class",
        True,
    )
    for value in ("predict_seconds", "region_seconds", "capacity_seconds", "extract_seconds"):
        figs.curve(
            "runtime",
            all_fixed,
            "resolution",
            value,
            "method",
            source=source,
            caption="Observed runtime by native cover resolution at 0.10 BPP.",
        )
    region_fields = (
        "area_by_region",
        "safe_by_region",
        "payload_by_region",
        "modified_by_region",
        "mae_by_region",
        "prediction_mae_by_region",
    )
    for field in region_fields:
        values = pd.DataFrame(fixed[field].map(ast.literal_eval).tolist(), columns=REGIONS)
        values["method"] = fixed.method.to_numpy()
        fig, ax = plt.subplots(figsize=(8, 4.5))
        values.groupby("method")[list(REGIONS)].mean().plot.bar(ax=ax, color=PALETTE)
        ax.set(
            title=field.replace("_", " ").title(),
            xlabel="Frozen method",
            ylabel="Mean per accepted cover",
        )
        figs.save(
            fig,
            "regions",
            field,
            fixed,
            [field],
            source,
            "Computational regions, matched covers and 0.10 BPP.",
        )
    region_area = pd.DataFrame(
        primary_fixed.area_by_region.map(ast.literal_eval).tolist(), columns=REGIONS
    )
    region_area = region_area.div(region_area.sum(axis=1), axis=0)
    region_area["class"] = primary_fixed["class"].to_numpy()
    fig, ax = plt.subplots()
    region_area.groupby("class")[list(REGIONS)].mean().plot.bar(stacked=True, color=PALETTE, ax=ax)
    ax.set(title="Computational region share by supplied class", ylabel="Mean cover fraction")
    figs.save(
        fig,
        "regions",
        "class_area_share",
        primary_fixed,
        list(REGIONS),
        source,
        "Primary accepted covers at requested 0.10 BPP.",
    )
    for metric, group in stats.groupby("metric"):
        fig, ax = plt.subplots()
        ax.hlines(group.method, group.lower, group.upper)
        ax.scatter(group.mean_difference, group.method)
        ax.axvline(0, color="gray", linestyle=":")
        ax.set(
            title=f"Paired {metric.replace('_', ' ')} differences",
            xlabel="Method minus A, 95% interval",
        )
        figs.save(
            fig,
            "statistical_analysis",
            f"paired_{metric}",
            group,
            [metric],
            "paired_statistics.csv",
            "Bootstrap resamples distinct matched cover groups.",
        )
    axes_metrics = (
        ("max_user_bpp", "mse", True, False),
        ("max_user_bpp", "metadata_bpp", True, False),
        ("extract_seconds", "mse", False, False),
        ("max_user_bpp", "hia_preserved", True, True),
    )
    method_points = (
        fixed.assign(hia_preserved=fixed.hia_preserved.astype(float))
        .groupby("method", as_index=False)[
            sorted({field for pair in axes_metrics for field in pair[:2]})
        ]
        .mean()
    )
    for x, y, max_x, max_y in axes_metrics:
        fig, ax = plt.subplots()
        ordered = method_points.sort_values([x, y], ascending=[not max_x, not max_y])
        best, frontier = -np.inf, []
        for _, row in ordered.iterrows():
            score = row[y] if max_y else -row[y]
            if score > best:
                frontier.append((row[x], row[y]))
                best = score
            ax.scatter(row[x], row[y], label=row["method"])
        if frontier:
            a, b = zip(*frontier, strict=True)
            ax.plot(a, b, color="black", linestyle=":", label="Nondominated means")
        ax.set(title=f"Matched trade-off: {x} and {y}", xlabel=x, ylabel=y)
        ax.legend(ncol=3, fontsize=8)
        figs.save(
            fig,
            "statistical_analysis",
            f"pareto_{x}_{y}",
            method_points,
            [x, y],
            source,
            "Nondominated method means at 0.10 BPP, conditional on acceptance.",
        )


def main():
    frame = pd.read_csv(RESULTS / "independent_test/cases.csv", low_memory=False)
    payload = pd.read_csv(RESULTS / "payload_cases.csv", low_memory=False)
    stats = statistics(frame)
    figures = Figures()
    payload_figures(figures, payload)
    heldout_figures(figures, frame, stats)
    dev = json.loads((RESULTS / "development_gate.json").read_text())
    synthetic = json.loads((RESULTS / "synthetic_panels.json").read_text())
    figures.gallery(dev["private_panels"], synthetic)
    counts = pd.Series([entry["category"] for entry in figures.entries]).value_counts().to_dict()
    (RESULTS / "figure_counts.json").write_text(json.dumps(counts, indent=2))
    print(f"Generated {len(figures.entries)} distinct gallery entries: {counts}")


if __name__ == "__main__":
    main()
