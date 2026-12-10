"""Canonical full-cover predictors for the reversible protocol."""

import hashlib
from pathlib import Path

import numpy as np

from grideh.features.classical import classical_predictions
from grideh.preprocessing.checkerboard import model_input

RUNS = {
    "local": ("local-baseline", "local"),
    "dual": ("dual-main", "dual"),
    "context": ("context-ablation", "context"),
}


class CanonicalPredictor:
    def __init__(self, name, root=Path("artifacts/checkpoints/day2"), device="cuda"):
        self.name, self.model, self.device = name, None, device
        fingerprint = f"grideh-full-v1:{name}"
        if name in RUNS:
            import torch

            from grideh.data.day2 import EXPECTED
            from grideh.models.predictor import Predictor

            run, variant = RUNS[name]
            checkpoint = root / run / "best.pt"
            with checkpoint.open("rb") as stream:
                self.checkpoint_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
            state = torch.load(checkpoint, map_location="cpu", weights_only=True)
            if (
                state["config"]["variant"] != variant
                or state["manifests"] != EXPECTED
                or state["seed"] != 42
                or state["config"]["run"] != run
                or not state["optimizer"]["state"]
                or not state["scheduler"]
            ):
                raise ValueError("Unrecognized predictor checkpoint provenance")
            torch.backends.cudnn.benchmark = False
            torch.backends.cudnn.deterministic = True
            torch.backends.cudnn.allow_tf32 = False
            torch.backends.cuda.matmul.allow_tf32 = False
            self.model = Predictor(state["config"]["width"], variant).to(device).eval()
            self.model.load_state_dict(state["model"])
            fingerprint += f":{device}:{self.checkpoint_sha256}"
        elif name not in {"mean", "median", "directional"}:
            raise ValueError("Unknown predictor")
        self.identity = hashlib.sha256(fingerprint.encode()).hexdigest()

    def __call__(self, cover):
        if cover.dtype != np.uint8 or cover.ndim != 2:
            raise ValueError("Expected a 2-D uint8 cover")
        if self.model is None:
            result = np.zeros(cover.shape, dtype=np.int16)
            if min(cover.shape) >= 3:
                interior = result[1:-1, 1:-1]
                mask = np.indices(interior.shape).sum(axis=0) % 2 == 1
                _, estimates = classical_predictions(cover)
                interior[mask] = estimates[self.name]
            return result
        import torch

        from grideh.models.predictor import integer_prediction

        data = torch.from_numpy(model_input(cover)[None]).to(self.device)
        with torch.inference_mode(), torch.autocast(self.device, enabled=False):
            return integer_prediction(self.model(data))[0].cpu().numpy()
