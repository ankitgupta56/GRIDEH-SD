"""Render aggregate training and predictor comparison plots from actual logs."""

import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def main():
    logs = Path("artifacts/results/day2")
    output = Path("artifacts/figures/day2_training")
    output.mkdir(parents=True, exist_ok=True)
    names = ("dual-main", "local-baseline")
    runs = {
        name: json.loads((logs / name / "result.json").read_text())
        for name in names
        if (logs / name / "result.json").is_file()
    }
    primary = runs["dual-main"]
    history = json.loads((logs / "dual-main/history.json").read_text())

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(output / f"{name}.png", dpi=220)
        if name in {"loss", "residual_histograms"}:
            fig.savefig(output / f"{name}.svg")
        plt.close(fig)

    epochs = [row["epoch"] for row in history]
    for name, series, unit in (
        (
            "loss",
            {
                "train": [r["train_loss"] for r in history],
                "validation": [r["validation"]["loss"] for r in history],
            },
            "Smooth L1",
        ),
        ("mae", {"validation": [r["validation"]["mae"] for r in history]}, "Intensity levels"),
        ("rmse", {"validation": [r["validation"]["rmse"] for r in history]}, "Intensity levels"),
        ("learning_rate", {"AdamW": [r["lr"] for r in history]}, "Learning rate"),
        ("epoch_seconds", {"wall time": [r["seconds"] for r in history]}, "Seconds"),
        ("gpu_memory", {"allocated peak": [r["gpu_bytes"] / 2**20 for r in history]}, "MiB"),
    ):
        fig, ax = plt.subplots()
        for label, values in series.items():
            ax.plot(epochs, values, marker="o", label=label)
        ax.set(title=f"Dual-branch run: {name}", xlabel="Epoch", ylabel=unit)
        ax.legend()
        save(fig, name)

    metrics = {"dual": primary["metrics"]["cnn"]}
    hist = {"dual": primary["histograms"]["cnn"]}
    if "local-baseline" in runs:
        metrics["single_branch"] = runs["local-baseline"]["metrics"]["cnn"]
        hist["single_branch"] = runs["local-baseline"]["histograms"]["cnn"]
    for method in ("mean", "median", "directional"):
        metrics[method] = primary["metrics"][method]
        hist[method] = primary["histograms"][method]
    for field in ("mae", "rmse", "zero", "within_3", "safe_fraction_t3"):
        fig, ax = plt.subplots()
        ax.bar(list(metrics), [row[field] for row in metrics.values()])
        ax.set(title=f"Fixed-validation predictor comparison: {field}", ylabel=field)
        ax.tick_params(axis="x", labelrotation=20)
        save(fig, f"comparison_{field}")
    fig, ax = plt.subplots()
    for name, data in hist.items():
        series = np.array(data)
        ax.plot(np.arange(-255, 256), series / series.sum(), label=name)
    ax.set(
        title="Fixed-validation signed errors",
        xlabel="Intensity levels",
        ylabel="Target fraction",
        xlim=(-30, 30),
    )
    ax.legend()
    save(fig, "residual_histograms")
    fig, ax = plt.subplots()
    for name, data in hist.items():
        series = np.asarray(data)
        absolute = series[255:].copy()
        absolute[1:] += series[:255][::-1]
        ax.plot(np.arange(256), absolute.cumsum() / absolute.sum(), label=name)
    ax.set(
        title="Fixed-validation cumulative absolute errors",
        xlabel="Absolute error",
        ylabel="Cumulative target fraction",
        xlim=(0, 30),
    )
    ax.legend()
    save(fig, "cumulative_errors")
    (logs / "predictor_comparison.json").write_text(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
