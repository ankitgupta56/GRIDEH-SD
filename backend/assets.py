"""Allowlisted predictors and procedural demo covers."""

import hashlib
import json
import threading
from pathlib import Path

import numpy as np

from grideh.payloads.service import Assets, Config, png_bytes
from grideh.rdh.codec import Policy, policy_for
from grideh.rdh.predictor_adapter import RUNS, CanonicalPredictor
from grideh.rdh.regions import RegionModel

from .schemas import DemoSample
from .security import Problem

ROOT = Path(__file__).resolve().parents[1]
NAMES = {
    "mean": "Reference mean",
    "median": "Classical median",
    "directional": "Directional mean",
    "local": "Local CNN",
    "dual": "Dual-Branch CNN",
    "context": "Context CNN",
}
SAMPLES: dict[DemoSample, str] = {
    "brain-mri": "Synthetic brain MRI",
    "smooth": "Smooth reference field",
    "rings": "Ring phantom",
    "blocks": "Textured blocks",
}
DEMO_REGIONS = RegionModel(8, [0, 0, 0], [1, 1, 1], [[2, 2, 0.8], [10, 9, 0.8], [28, 22, 0.8]])


def _brain_mri(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Draw a deterministic, T1-style axial phantom using synthetic anatomy."""
    x = (x - 159.5) / 160
    y = (y - 157.5) / 160

    def inside(distance, edge):
        return np.clip(0.5 + (1 - distance) / edge, 0, 1)

    def ellipse(dx, dy, rx, ry, edge=0.08):
        return inside(np.hypot(dx / rx, dy / ry), edge)

    def blend(base, intensity, mask):
        return base + (intensity - base) * mask

    # Concentric scalp, fat, dark skull and intracranial boundary.
    image = blend(5, 88, ellipse(x, y, 0.81, 0.90, 0.026))
    image = blend(image, 160, ellipse(x, y, 0.785, 0.875, 0.024))
    image = blend(image, 24, ellipse(x, y, 0.747, 0.837, 0.027))
    image = blend(image, 45, ellipse(x, y, 0.702, 0.791, 0.024))

    # Vary the cortical edge and the depth of the underlying white matter.
    u, v = x / 0.69, (y - 0.012) / 0.775
    theta = np.arctan2(v, u)
    radial = np.hypot(u, v)
    folds = 0.027 * np.sin(19 * theta + 0.5) + 0.019 * np.cos(29 * theta)
    sulci = ((1 + np.sin(14 * theta + 2.4 * radial)) / 2) ** 7 * np.clip(
        (radial - 0.68) / 0.21, 0, 1
    )
    cortex = inside(radial / (0.974 + folds - 0.085 * sulci), 0.035)
    white = inside(radial / (0.84 + 1.4 * folds - 0.095 * sulci), 0.075)
    tissue = 133 + 43 * white + 7 * np.cos(3 * y) - 8 * x + 4 * np.sin(14 * x + 6 * y)
    image = blend(image, tissue, cortex)

    # Add paired deep gray structures and curved, darker ventricles.
    for side in (-1, 1):
        lateral = side * x
        deep_gray = ellipse(lateral - 0.19, y + 0.015, 0.097, 0.157, 0.42)
        image = blend(image, 130, 0.72 * deep_gray)
        curve = 0.064 + 1.05 * (y + 0.03) ** 2 + 0.032 * y
        body = ellipse(lateral - curve, y + 0.03, 0.045, 0.178, 0.18)
        front = ellipse(lateral - 0.103 - 0.36 * (y + 0.17), y + 0.17, 0.064, 0.064, 0.16)
        rear = ellipse(lateral - 0.116 + 0.46 * (y - 0.112), y - 0.112, 0.058, 0.073, 0.17)
        image = blend(image, 43, np.maximum.reduce((body, front, rear)))

    # The interhemispheric fissure is stronger toward the cortical edge.
    fissure = np.exp(-(((x - 0.008 * np.sin(8 * y)) / 0.013) ** 2))
    fissure *= cortex * np.clip((np.abs(y) - 0.30) / 0.24, 0, 1)
    image = blend(image, 51, 0.85 * fissure)
    texture = 2 * np.sin(51 * x + 19 * y) * np.cos(27 * y - 11 * x)
    return np.rint(image + cortex * texture)


def sample(name):
    if name not in SAMPLES:
        raise Problem("SAMPLE", "Unknown synthetic cover.", "Choose a listed sample.", 404)
    y, x = np.indices((320, 320))
    if name == "brain-mri":
        image = _brain_mri(x, y)
    elif name == "smooth":
        image = 54 + x // 8 + y // 10 + ((x // 48 + y // 54) % 2 == 0) * 4
    elif name == "rings":
        radius = np.hypot(x - 160, y - 160)
        image = np.where(radius < 119, 58 + 18 * np.cos(radius / 14), 26 + (x + y) / 37)
    else:
        region = (x > 210) & (y > 100)
        image = 50 + x // 12 + y // 14 + 33 * region * ((x // 2 + y // 2) % 2)
    return image.astype(np.uint8)


def secret_sample(name):
    if name not in ("glyph", "color"):
        raise Problem("SAMPLE", "Unknown synthetic secret.", "Choose a listed secret.", 404)
    y, x = np.indices((24, 24))
    grid = (((x - 12) ** 2 + (y - 12) ** 2) < 75).astype(np.uint8) * 220
    return grid if name == "glyph" else np.stack((grid, x.astype(np.uint8) * 8, grid // 2), axis=-1)


class Registry:
    def __init__(self, mode, root=ROOT, device="cuda"):
        self.mode, self.root, self.device = mode, root, device
        self.lock = threading.RLock()
        self.predictors = {}
        self.invalid = set()
        self.regions = DEMO_REGIONS if mode == "demo" else None
        self.frozen = {}
        if mode == "local":
            try:
                prior = root / "artifacts/results/day3"
                self.frozen = json.loads((prior / "experiment_summary.json").read_text())
                fitted = RegionModel(**json.loads((prior / "region_8.json").read_text()))
                if fitted.side == 8 and fitted.identity == self.frozen["selected_region"]:
                    self.regions = fitted
            except (OSError, ValueError, KeyError, TypeError):
                pass

    def checkpoint(self, name):
        return self.root / "artifacts/checkpoints/day2" / RUNS[name][0] / "best.pt"

    def status(self, name):
        if self.regions is None:
            return "region_asset_missing"
        if name in self.invalid:
            return "incompatible_asset"
        if name in self.predictors:
            return "ready"
        if name not in RUNS:
            return "available"
        if self.mode == "demo":
            return "disabled_in_demo"
        if self.device == "cuda":
            import torch

            if not torch.cuda.is_available():
                return "device_unavailable"
        if not self.checkpoint(name).is_file():
            return "checkpoint_missing"
        return "available"

    def list_models(self):
        return [
            {
                "id": key,
                "name": label,
                "status": self.status(key),
                "available": self.status(key) in ("ready", "available"),
                "role": "primary architecture"
                if key == "dual"
                else "frozen default"
                if key == "median"
                else "comparison",
                "device": self.device if key in RUNS else "cpu",
            }
            for key, label in NAMES.items()
        ]

    def expected_identity(self, name):
        base = f"grideh-full-v1:{name}"
        if name in RUNS:
            expected = self.frozen.get("checkpoint_sha256", {}).get(name)
            if not expected:
                return ""
            base += f":{self.device}:{expected}"
        return hashlib.sha256(base.encode()).hexdigest()

    def assets(self, name):
        with self.lock:
            if name not in NAMES or self.status(name) not in ("ready", "available"):
                raise Problem(
                    "MODEL_UNAVAILABLE",
                    "The requested model or region asset is unavailable.",
                    "Select an installed compatible predictor.",
                    409,
                )
            if name not in self.predictors:
                try:
                    if name in RUNS:
                        actual = hashlib.sha256(self.checkpoint(name).read_bytes()).hexdigest()
                        if actual != self.frozen.get("checkpoint_sha256", {}).get(name):
                            raise ValueError("Checkpoint differs from the recorded digest")
                    model = CanonicalPredictor(
                        name, self.root / "artifacts/checkpoints/day2", self.device
                    )
                    if model.identity != self.expected_identity(name):
                        raise ValueError("Predictor identity differs")
                    self.predictors[name] = model
                except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
                    self.invalid.add(name)
                    raise Problem(
                        "MODEL_UNAVAILABLE",
                        "The installed model failed validation.",
                        "Check the local research asset installation.",
                        409,
                    ) from error
            return Assets(self.predictors[name], self.regions)

    def config(self, options):
        assets = self.assets(options.predictor)
        policy = policy_for(options.policy, options.label, options.threshold, hia=options.allow_hia)
        if options.thresholds is not None:
            policy = Policy(policy.name, policy.label, tuple(options.thresholds))
        return Config(assets, policy)

    def from_header(self, header):
        if self.regions is None or header.get("regions") != self.regions.identity:
            raise Problem(
                "ASSET_MISMATCH",
                "The required region model does not match this instance.",
                "Use the application mode and installed assets used to embed it.",
                409,
            )
        for key in NAMES:
            if self.status(key) in ("available", "ready") and (
                header.get("predictor") == self.expected_identity(key)
            ):
                return self.assets(key)
        raise Problem(
            "ASSET_MISMATCH",
            "The required predictor or inference device is unavailable.",
            "Open the PNG with the original compatible asset and device.",
            409,
        )


def sample_png(name):
    return png_bytes(sample(name))
