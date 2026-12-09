"""Save publishable-in-principle synthetic fixtures in ignored local outputs."""

import json
from pathlib import Path

import numpy as np
from PIL import Image

from grideh.payloads.envelope import image_payload, text_payload
from grideh.payloads.reports import approve, generate_synthetic_report, report_payload
from grideh.payloads.service import Assets, Config, embed_typed, extract_and_recover
from grideh.rdh.codec import policy_for
from grideh.rdh.predictor_adapter import CanonicalPredictor
from grideh.rdh.regions import RegionModel
from scripts.run_day4_payloads import panel


def main():
    root = Path("artifacts/results/day4")
    files = Path("artifacts/examples/day4")
    graphs = Path("artifacts/figures/day4/synthetic_examples")
    files.mkdir(parents=True, exist_ok=True)
    graphs.mkdir(parents=True, exist_ok=True)
    assets = Assets(
        CanonicalPredictor("median"),
        RegionModel(**json.loads(Path("artifacts/results/day3/region_8.json").read_text())),
    )
    y, x = np.indices((128, 144))
    cover = (73 + (x + y) // 8).astype(np.uint8)
    secret = np.random.default_rng(42).integers(0, 256, (12, 13, 4), dtype=np.uint8)
    report = generate_synthetic_report(generated_at="2026-12-09T00:00:00+05:30")
    approved = approve(report, confirmed=True)
    config = Config(assets, policy_for("uniform", t=1))
    fixtures = {
        "text": text_payload("Synthetic source · हिंदी · 🧪\n"),
        "image": image_payload(secret),
        "report": report_payload(approved),
    }
    names = []
    Image.fromarray(cover).save(files / "synthetic_cover.png")
    for kind, envelope in fixtures.items():
        status, png = embed_typed(cover, envelope, config)
        if not status["success"]:
            raise AssertionError("Synthetic example unexpectedly rejected")
        file = files / f"{kind}_stego.png"
        file.write_bytes(png)
        recovered, value, _ = extract_and_recover(file.read_bytes(), assets, kind)
        Image.fromarray(recovered).save(files / f"{kind}_recovered_cover.png")
        if kind == "image":
            Image.fromarray(secret).save(files / "original_secret.png")
            Image.fromarray(value).save(files / "recovered_secret.png")
        elif kind == "text":
            (files / "recovered_text.txt").write_bytes(value.encode("utf-8"))
        else:
            (files / "fictional_report.txt").write_text(value.review_text(), encoding="utf-8")
        with Image.open(file) as marked:
            name = f"synthetic_{kind}.png"
            panel(
                graphs / name,
                cover,
                np.asarray(marked),
                recovered,
                assets.regions.classify(cover),
                secret if kind == "image" else None,
                value if kind == "image" else None,
            )
            names.append(name)
    (root / "synthetic_panels.json").write_text(json.dumps(names))
    print(f"Created {len(names)} synthetic panels and verified fixture outputs.")


if __name__ == "__main__":
    main()
