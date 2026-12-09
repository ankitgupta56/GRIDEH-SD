"""Write paper tables with explicit acceptance denominators and strata."""

import ast
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("artifacts/results/day4")
NUMERIC = (
    "max_user_bpp",
    "psnr",
    "ssim",
    "mse",
    "metadata_bpp",
    "metadata_png_bytes",
    "file_growth_bytes",
    "embed_seconds",
    "extract_seconds",
    "prediction_mae",
)


def main():
    results = pd.read_csv(ROOT / "independent_test/cases.csv", low_memory=False)
    typed = pd.read_csv(ROOT / "payload_cases.csv", low_memory=False)
    primary = results[results.method == "A"]
    matched = results[results.matched_subset]
    accepted = results[results.accepted]
    main = primary[primary.rate == "0.1"]
    summaries = []
    for scope, frame in (("full_primary", primary), ("matched", matched)):
        for (method, rate, label), group in frame.groupby(["method", "rate", "class"]):
            valid = group[group.accepted]
            row = {
                "scope": scope,
                "method": method,
                "rate": rate,
                "class": label,
                "attempts": len(group),
                "accepted": int(group.accepted.sum()),
                "exact": int(group.exact.sum()),
                "rejected": int((~group.accepted).sum()),
            }
            for metric in NUMERIC:
                values = (group if metric in ("max_user_bpp", "prediction_mae") else valid)[metric]
                values = values.dropna()
                if values.empty:
                    continue
                bounds = values.quantile([0.05, 0.25, 0.75, 0.95])
                row |= {
                    f"{metric}_n": len(values),
                    f"{metric}_mean": values.mean(),
                    f"{metric}_median": values.median(),
                    f"{metric}_sd": values.std(),
                    f"{metric}_min": values.min(),
                    f"{metric}_max": values.max(),
                    f"{metric}_p05": bounds[0.05],
                    f"{metric}_p95": bounds[0.95],
                    f"{metric}_iqr": bounds[0.75] - bounds[0.25],
                }
            summaries.append(row)
    pd.DataFrame(summaries).to_csv(ROOT / "descriptive_by_method_rate_class.csv", index=False)
    accepted_regions = accepted[accepted.rate == "0.1"].copy()
    region_records = []
    fields = (
        "area_by_region",
        "eligible_by_region",
        "safe_by_region",
        "payload_by_region",
        "modified_by_region",
        "mae_by_region",
        "mse_by_region",
        "prediction_mae_by_region",
    )
    for field in fields:
        normalized = pd.DataFrame(
            accepted_regions[field].map(ast.literal_eval).tolist(), columns=["LIA", "MIA", "HIA"]
        )
        normalized[["method", "class"]] = accepted_regions[["method", "class"]].to_numpy()
        for (method, label), values in normalized.groupby(["method", "class"]):
            for region in ("LIA", "MIA", "HIA"):
                region_records.append(
                    {
                        "metric": field,
                        "method": method,
                        "class": label,
                        "region": region,
                        "mean": values[region].mean(),
                        "observations": int(values[region].count()),
                    }
                )
    pd.DataFrame(region_records).to_csv(ROOT / "region_summary.csv", index=False)
    rng = np.random.default_rng(42)
    intervals = []
    for label, subset in [("all", main), *list(main.groupby("class"))]:
        for name, frame, metric in (
            ("acceptance", subset, "accepted"),
            ("psnr", subset[subset.accepted], "psnr"),
            ("capacity", subset, "max_user_bpp"),
        ):
            means = frame.groupby("group")[metric].mean().dropna().to_numpy()
            draws = rng.integers(len(means), size=(2000, len(means)))
            estimates = means[draws].mean(axis=1)
            intervals.append(
                {
                    "class": label,
                    "metric": name,
                    "groups": len(means),
                    "mean_group_weighted": means.mean(),
                    "lower": np.quantile(estimates, 0.025),
                    "upper": np.quantile(estimates, 0.975),
                }
            )
    pd.DataFrame(intervals).to_csv(ROOT / "primary_bootstrap.csv", index=False)
    typed_report = {}
    for name, group in typed.groupby("kind"):
        valid = group[group.success]
        typed_report[name] = {
            "requests": len(group),
            "accepted": len(valid),
            "rejected": len(group) - len(valid),
            "exact": int(valid.exact.eq(True).sum()),
            "max_raw_bytes": int(valid.raw_bytes.max()),
            "max_envelope_bytes": int(valid.required_bytes.max()),
            "measured_mean": valid[
                ["psnr", "ssim", "mse", "metadata_png_bytes", "embed_seconds", "extract_seconds"]
            ]
            .mean()
            .to_dict(),
        }
    reference = int(accepted.references_preserved.eq(True).sum())
    protected = accepted[~accepted.hia_enabled]
    overview = {
        "typed": typed_report,
        "accepted_reference_exact": reference,
        "protected_hia_cases": len(protected),
        "protected_hia_exact": int(protected.hia_preserved.eq(True).sum()),
        "pixel_mismatches": int(accepted.pixel_mismatches.sum()),
        "payload_bit_error_rate": float(accepted.payload_bit_error_rate.max()),
    }
    (ROOT / "overview.json").write_text(json.dumps(overview, indent=2))
    print(json.dumps(overview, indent=2))


if __name__ == "__main__":
    main()
