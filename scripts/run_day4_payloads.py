"""Typed payload experiments on synthetic and validation covers only."""

import hashlib
import json
from pathlib import Path
from time import perf_counter

import matplotlib
import numpy as np
import pandas as pd
from PIL import Image

from grideh.data.day2 import Day2Dataset
from grideh.payloads.envelope import image_payload, text_payload
from grideh.payloads.reports import approve, generate_synthetic_report, report_payload
from grideh.payloads.service import Assets, Config, embed_typed, extract_and_recover
from grideh.rdh.codec import policy_for, prepare
from grideh.rdh.predictor_adapter import CanonicalPredictor
from grideh.rdh.regions import RegionModel
from scripts.fit_region_classifier import balanced

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path("artifacts/results/day4")
FIG = Path("artifacts/figures/day4")


def fixtures(rng, cover, other):
    for length in (0, 32, 128, 256, 512, 1024, 2048, 4096, 8192, 16384):
        for pattern in ("repeated", "random"):
            text = (
                "A" * length
                if pattern == "repeated"
                else "".join(rng.choice(list("abcdefghijklmnopqrstuvwxyz0123456789"), length))
            )
            for zipped in (False, True):
                yield (
                    text_payload(text, compress=zipped),
                    {
                        "pattern": pattern,
                        "characters": len(text),
                        "compressed_requested": zipped,
                    },
                    None,
                )
    text = "नमस्ते • Unicode 🧪\nDecomposed: e\u0301\r\n"
    yield text_payload(text), {"pattern": "unicode", "characters": len(text)}, None
    for side in (8, 16, 32, 64, 128, 256):
        y, x = np.indices((side, side))
        smooth = ((x + y) // 2).astype(np.uint8)
        binary = ((x // 4 + y // 4) % 2 * 255).astype(np.uint8)
        random = rng.integers(0, 256, (side, side), dtype=np.uint8)
        variants = {
            "smooth_L": smooth,
            "pattern_L": binary,
            "random_L": random,
            "structured_RGB": np.stack((smooth, binary, smooth), axis=-1),
            "structured_RGBA": np.stack(
                (smooth, binary, smooth, np.full_like(smooth, 255)), axis=-1
            ),
        }
        for pattern, secret in variants.items():
            for zipped in (False, True):
                yield (
                    image_payload(secret, compress=zipped),
                    {
                        "pattern": pattern,
                        "side": side,
                        "channels": 1 if secret.ndim == 2 else secret.shape[2],
                        "secret_pixels": side**2,
                        "compressed_requested": zipped,
                    },
                    secret,
                )
    for pattern, secret in (("same_size_L", cover), ("private_MRI_L", other)):
        for zipped in (False, True):
            yield (
                image_payload(secret, compress=zipped),
                {
                    "pattern": pattern,
                    "side": secret.shape[0],
                    "channels": 1,
                    "secret_pixels": secret.size,
                    "compressed_requested": zipped,
                },
                secret,
            )
    for length in (1, 3, 8, 16, 24):
        start = perf_counter()
        report = generate_synthetic_report(
            "banded", length=length, generated_at="2026-12-09T00:00:00+05:30"
        )
        elapsed = perf_counter() - start
        approved = approve(report, confirmed=True)  # predetermined fictional fixture
        for zipped in (False, True):
            yield (
                report_payload(approved, compress=zipped),
                {
                    "pattern": report.method,
                    "characters": len(report.review_text()),
                    "generation_seconds": elapsed,
                    "compressed_requested": zipped,
                },
                None,
            )


def panel(path, cover, marked, recovered, regions, secret=None, extracted=None):
    colors = np.array([[0, 140, 65], [255, 183, 0], [205, 40, 50]], dtype=np.uint8)
    difference = np.abs(cover.astype(np.int16) - marked.astype(np.int16))
    scenes = [
        ("Original cover", cover, None),
        ("Stego cover", marked, None),
        ("Recovered cover", recovered, None),
        ("LIA / MIA / HIA", colors[regions], None),
        ("Absolute distortion ×8", difference * 8, 255),
        ("Recovery absolute difference", np.abs(cover.astype(int) - recovered), 255),
    ]
    if secret is not None:
        scenes += [
            ("Original secret", secret, None),
            ("Extracted secret", extracted, None),
            ("Secret recovery difference", np.abs(secret.astype(int) - extracted), 255),
        ]
    fig, axes = plt.subplots(1, len(scenes), figsize=(3.2 * len(scenes), 3.6), layout="constrained")
    for ax, (title, image, limit) in zip(axes, scenes, strict=True):
        ax.imshow(image, cmap="gray", vmin=0 if limit else None, vmax=limit)
        ax.set_title(title)
        ax.axis("off")
    fig.savefig(path, dpi=300)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assets = Assets(
        CanonicalPredictor("median"),
        RegionModel(**json.loads(Path("artifacts/results/day3/region_8.json").read_text())),
    )
    dataset = Day2Dataset()
    rows = balanced(dataset.rows("validation"), 2)
    records, panels = [], []
    for index, row in enumerate(rows):
        cover = dataset.load(row["path"])
        other = dataset.load(rows[(index + 2) % len(rows)]["path"])
        original_size = dataset.path(row["path"]).stat().st_size
        config = Config(assets, policy_for("uniform", row["label"], 1))
        prepared = prepare(cover, assets.predictor, assets.regions)
        capacity = prepared.capacity(config.policy)[2]["guaranteed_payload_bytes"]
        rng = np.random.default_rng(42 + index)
        trials = list(fixtures(rng, cover, other))
        max_text = max(0, capacity - len(text_payload("", compress=False)))
        trials.append(
            (
                text_payload("x" * max_text, compress=False),
                {"pattern": "maximum_plain_text", "characters": max_text},
                None,
            )
        )
        shown = set()
        for envelope, info, secret in trials:
            result, png = embed_typed(
                cover, envelope, config, prepared=prepared, original_size=original_size
            )
            records.append(result | info | {"cover_index": index, "cover_pixels": cover.size})
            kind = result["kind"]
            illustrative = (
                (kind == "image" and info["side"] == 32 and info["pattern"] == "structured_RGB")
                or info["pattern"] == "unicode"
                or kind == "report"
            )
            if png and illustrative and kind not in shown and index % 2 == 0:
                shown.add(kind)
                dest = FIG / "private_examples"
                dest.mkdir(parents=True, exist_ok=True)
                path = dest / f"validation_{index}_{kind}"
                path.with_suffix(".stego.png").write_bytes(png)
                reopened = path.with_suffix(".stego.png").read_bytes()
                recovered, value, _ = extract_and_recover(reopened, assets, kind)
                with Image.open(path.with_suffix(".stego.png")) as marked:
                    panel(
                        path.with_suffix(".png"),
                        cover,
                        np.asarray(marked),
                        recovered,
                        prepared.regions,
                        secret,
                        value if secret is not None else None,
                    )
                panels.append(path.with_suffix(".png").name)
        print(f"Typed validation covers {index + 1}/{len(rows)}", flush=True)
    frame = pd.DataFrame(records)
    frame.to_csv(OUT / "payload_cases.csv", index=False)
    summary = {
        "covers": len(rows),
        "attempts": len(frame),
        "accepted": int(frame.success.sum()),
        "typed_csv_sha256": hashlib.sha256((OUT / "payload_cases.csv").read_bytes()).hexdigest(),
        "private_panels": panels,
        "by_type": {
            key: {
                "attempted": len(group),
                "accepted": int(group.success.sum()),
                "exact": int(group.exact.eq(True).sum()),
            }
            for key, group in frame.groupby("kind")
        },
    }
    (OUT / "development_gate.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
