"""Build an offline gallery from measured Day 6 results."""

import csv
import html
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS = Path("artifacts/results/day6")
FIGURES = Path("artifacts/figures/day6")


def main():
    smoke = json.loads((RESULTS / "rebuilt-local-smoke.json").read_text(encoding="utf-8"))
    local = json.loads((RESULTS / "performance/observations.json").read_text(encoding="utf-8-sig"))
    recovery = smoke["recovery"]
    performance = RESULTS / "performance"
    FIGURES.mkdir(parents=True, exist_ok=True)
    index = []

    def save(name, title, figure, vector=False):
        figure.tight_layout()
        figure.savefig(FIGURES / f"{name}.png", dpi=300)
        if vector:
            for extension in ("svg", "pdf"):
                figure.savefig(FIGURES / f"{name}.{extension}")
        plt.close(figure)
        index.append({"id": name, "title": title, "file": name + ".png"})

    def bars(name, title, labels, values, unit, vector=False):
        figure, ax = plt.subplots(figsize=(8, 3.8))
        ax.barh(labels, values, color="#168475")
        ax.set(xlabel=unit, title=title)
        ax.bar_label(ax.containers[0], fmt="%.2f", padding=3)
        ax.margins(x=0.2)
        save(name, title, figure, vector)

    def flow(name, title, nodes):
        figure, ax = plt.subplots(figsize=(12, 2.4))
        ax.axis("off")
        positions = [0.08 + 0.84 * i / (len(nodes) - 1) for i in range(len(nodes))]
        for i, (position, node) in enumerate(zip(positions, nodes, strict=True)):
            ax.text(
                position,
                0.46,
                node,
                ha="center",
                va="center",
                transform=ax.transAxes,
                bbox={"boxstyle": "round,pad=.6", "fc": "#d4eee8", "ec": "#168475"},
            )
            if i:
                ax.annotate(
                    "",
                    xy=(position - 0.065, 0.46),
                    xytext=(positions[i - 1] + 0.065, 0.46),
                    xycoords="axes fraction",
                    arrowprops={"arrowstyle": "->", "color": "#315469"},
                )
        ax.set_title(title)
        save(name, title, figure, vector=True)

    flow(
        "architecture",
        "Render deployment architecture (planned)",
        [
            "Browser",
            "Render TLS",
            "Nginx :8080",
            "Loopback API",
            "CPU demo",
        ],
    )
    flow(
        "ci",
        "GitHub Actions verification pipeline",
        [
            "Commit",
            "CPU tests",
            "Frontend build",
            "Audits",
            "Container smoke",
        ],
    )
    flow(
        "security",
        "Public demo request and storage boundaries",
        [
            "HTTPS origin",
            "Body and rate limits",
            "Signed session",
            "Bounded worker",
            "Expiring data",
        ],
    )
    stages = ("capacity", "embed", "extract")
    fig, ax = plt.subplots(figsize=(8, 4))
    for kind in recovery:
        ax.plot(
            stages,
            [smoke["timings_ms"][f"{kind}_{stage}"] for stage in stages],
            marker="o",
            label=kind,
        )
    ax.legend()
    ax.set(ylabel="Milliseconds", title="Local container workflow times (one round trip each)")
    save("workflow-times", "Local workflow times", fig, vector=True)
    bars(
        "capacity",
        "Local payload capacity utilization",
        list(recovery),
        [100 * value["capacity_utilization"] for value in recovery.values()],
        "Percent",
    )
    bars(
        "stego-psnr",
        "Local stego PSNR by payload",
        list(recovery),
        [value["stego_psnr_db"] for value in recovery.values()],
        "dB",
    )
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.axis("off")
    rows = [
        [
            kind,
            f"{row['cover_pixel_mismatches']} / {row['cover_pixels']}",
            f"{row['payload_bit_errors']} / {row['payload_bits']}",
            row["recovered_ssim"],
            row["recovered_mse"],
            "∞",
        ]
        for kind, row in recovery.items()
    ]
    table = ax.table(
        cellText=rows,
        colLabels=["Payload", "Pixel errors", "Bit errors", "SSIM", "MSE", "PSNR"],
        cellLoc="center",
        loc="center",
    )
    table.scale(1, 1.9)
    ax.set_title("Independent local cover and payload recovery")
    save("exact-recovery", "Independent exact recovery", fig)
    bars(
        "demo-assets",
        "Public profile asset inventory",
        ["Interactive aggregates", "Procedural panels"],
        [79, 12],
        "Count",
    )
    bars(
        "container-memory",
        "Local container memory snapshot",
        ["Observed", "Compose limit"],
        [local["memory_mib"], local["memory_limit_mib"]],
        "MiB",
    )
    bars(
        "warm-health",
        "Local warm health probes, sequential",
        [f"Probe {i + 1}" for i in range(len(local["warm_health_ms"]))],
        local["warm_health_ms"],
        "Milliseconds",
    )
    hosted_file = RESULTS / "deployment/public-smoke.json"
    if hosted_file.is_file():
        hosted = json.loads(hosted_file.read_text(encoding="utf-8"))
        operations = [f"{kind}_{stage}" for kind in recovery for stage in stages]
        figure, ax = plt.subplots(figsize=(10, 4.4))
        offsets = list(range(len(operations)))
        ax.bar(
            [i - 0.18 for i in offsets],
            [smoke["timings_ms"][key] for key in operations],
            width=0.36,
            label="Local container",
            color="#168475",
        )
        ax.bar(
            [i + 0.18 for i in offsets],
            [hosted["timings_ms"][key] for key in operations],
            width=0.36,
            label="Render HTTPS",
            color="#315469",
        )
        ax.set_xticks(
            offsets, [key.replace("_", " ") for key in operations], rotation=30, ha="right"
        )
        ax.set(
            ylabel="Milliseconds", title="One measured round trip for each payload and environment"
        )
        ax.legend()
        save("local-hosted-operations", "Local and hosted operation times", figure, vector=True)
        hosted_observations = performance / "hosted-observations.json"
        if hosted_observations.is_file():
            values = json.loads(hosted_observations.read_text(encoding="utf-8"))
            bars(
                "hosted-warm-health",
                "Render warm health probes",
                [f"Probe {i + 1}" for i in range(len(values["warm_health_ms"]))],
                values["warm_health_ms"],
                "Milliseconds",
            )
    with (performance / "operations.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("endpoint", "local_ms"))
        writer.writerows(smoke["timings_ms"].items())
    (FIGURES / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    entries = "\n".join(
        f'<figure><img loading="lazy" src="{item["file"]}" alt="{html.escape(item["title"])}">'
        f"<figcaption>{html.escape(item['title'])}</figcaption></figure>"
        for item in index
    )
    (FIGURES / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Day 6 verification figures</title>'
        "<style>body{max-width:1200px;margin:auto;font:18px system-ui;background:#f5f8f8}"
        "main{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}"
        "figure{background:white;padding:1rem}img{width:100%}</style>"
        f"<h1>Day 6 verification figures</h1><p>Local measurements and planned topology.</p>"
        f"<main>{entries}</main>",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
