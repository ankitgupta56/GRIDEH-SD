"""Historical gallery allowlist and procedural region demonstration."""

import hashlib
import io
import json
from functools import lru_cache

import numpy as np
from PIL import Image

from grideh.payloads.envelope import serialize
from grideh.payloads.service import embed_typed, png_bytes
from grideh.rdh.codec import prepare, recover_png

from .assets import ROOT, Registry, sample
from .imaging import analyze, change_metrics
from .schemas import Options

PANELS = {
    "original": "Original grayscale cover",
    "reference": "Checkerboard reference mask",
    "overlay": "Colored computational region map",
    "LIA": "LOI / LIA mask",
    "MIA": "MOI / MIA mask",
    "HIA": "HOI / HIA mask",
    "prediction": "Reference-only prediction map",
    "error": "Absolute prediction error map",
    "modified": "Modified pixel locations",
    "stego": "Stego image",
    "recovered": "Recovered cover",
    "recovery_difference": "Recovery difference map",
}


@lru_cache(maxsize=1)
def synthetic_panels():
    config = Registry("demo").config(Options())
    cover = sample("blocks")
    _, panels = analyze(cover, config)
    prepared = prepare(cover, config.assets.predictor, config.assets.regions)
    envelope = serialize("text", b"Procedural region demonstration")
    info, marked = embed_typed(cover, envelope, config, original_size=len(panels["original"]))
    if marked is None or not info["exact"]:
        raise RuntimeError("Synthetic embedding failed")
    recovered, _ = recover_png(io.BytesIO(marked), config.assets.predictor, config.assets.regions)
    _, changes = change_metrics(cover, marked, prepared.regions, prepared.prediction)
    panels.update(
        reference=changes["reference"],
        prediction=png_bytes(np.clip(prepared.prediction, 0, 255).astype(np.uint8)),
        error=png_bytes(np.abs(cover.astype(np.int16) - prepared.prediction).astype(np.uint8)),
        modified=changes["modified"],
        stego=marked,
        recovered=png_bytes(recovered),
        recovery_difference=png_bytes(
            np.abs(cover.astype(np.int16) - recovered.astype(np.int16)).astype(np.uint8)
        ),
    )
    return panels


class Gallery:
    def __init__(self, mode, root=ROOT, production=False):
        self.root = (root / "artifacts/figures").resolve()
        path = root / "backend/research_data/historical.json"
        entries = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
        self.entries = {
            row["id"]: row for row in entries if not production and mode in row["profiles"]
        }
        self.entries.update(
            {
                f"synthetic-{key.lower()}": {
                    "id": f"synthetic-{key.lower()}",
                    "panel": key,
                    "title": title,
                    "day": "Day 5",
                    "category": "Computational regions",
                    "description": "Procedural cover with reference-only median prediction.",
                    "observation": (
                        "A zero difference means every pixel was recovered."
                        if key == "recovery_difference"
                        else "Green, amber and red denote computational interest regions."
                    ),
                    "metric": "Native pixel locations or 8-bit file intensities.",
                    "source": "Day 5 synthetic RDH demonstration",
                    "privacy": "synthetic",
                    "format": "png",
                    "download": True,
                }
                for key, title in PANELS.items()
            }
        )

    def path(self, row):
        path = (self.root / row["path"]).resolve()
        return path if path.is_relative_to(self.root) and path.is_file() else None

    def listing(self):
        return [
            {k: v for k, v in row.items() if k not in {"path", "sha256", "profiles", "panel"}}
            | {"available": "panel" in row or self.path(row) is not None}
            for row in self.entries.values()
        ]

    def image(self, identifier, thumbnail=False):
        row = self.entries.get(identifier)
        if row is None:
            return None
        try:
            if "panel" in row:
                data = synthetic_panels()[row["panel"]]
            else:
                path = self.path(row)
                if path is None or path.stat().st_size > 16 * 1024 * 1024:
                    return None
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != row["sha256"]:
                    return None
            if not thumbnail:
                return data
            with Image.open(io.BytesIO(data), formats=["PNG"]) as image:
                image.thumbnail((360, 220), Image.Resampling.LANCZOS)
                output = io.BytesIO()
                image.save(output, format="PNG")
                return output.getvalue()
        except OSError:
            return None
