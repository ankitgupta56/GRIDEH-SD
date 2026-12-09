"""Measure synchronized batch inference latency and incremental device memory."""

import json
from pathlib import Path

import torch
from torch.nn import functional as F

from grideh.data.day2 import Day2Dataset
from grideh.models.predictor import Predictor, integer_prediction
from scripts.train_predictor import Patches, loader


def classical(input_tensor, rule):
    raw = (input_tensor[:, 0] * 255 + 0.5).to(torch.int16)
    up = F.pad(raw[:, :-1], (0, 0, 1, 0))
    down = F.pad(raw[:, 1:], (0, 0, 0, 1))
    left = F.pad(raw[:, :, :-1], (1, 0))
    right = F.pad(raw[:, :, 1:], (0, 1))
    if rule == "mean":
        return (up + down + left + right + 2) // 4
    if rule == "median":
        ordered = torch.stack((up, down, left, right)).sort(dim=0).values
        return (ordered[1] + ordered[2] + 1) // 2
    return torch.where(
        (up - down).abs() <= (left - right).abs(), (up + down + 1) // 2, (left + right + 1) // 2
    )


@torch.inference_mode()
def measure(operation):
    for _ in range(10):
        operation()
    torch.cuda.synchronize()
    baseline = torch.cuda.memory_allocated()
    torch.cuda.reset_peak_memory_stats()
    start = torch.cuda.Event(enable_timing=True)
    end = torch.cuda.Event(enable_timing=True)
    start.record()
    for _ in range(50):
        operation()
    end.record()
    end.synchronize()
    return {
        "milliseconds_per_batch": start.elapsed_time(end) / 50,
        "incremental_allocated_bytes": torch.cuda.max_memory_allocated() - baseline,
    }


def main():
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.allow_tf32 = False
    dataset = Day2Dataset()
    x, _, _, _ = next(iter(loader(Patches(dataset, "validation", 48, 64, 0), 64)))
    x = x.cuda()
    results = {
        name: measure(lambda: classical(x, name)) for name in ("mean", "median", "directional")
    }
    for name in ("dual-main", "local-baseline", "context-ablation"):
        path = Path("artifacts/checkpoints/day2") / name / "best.pt"
        if not path.is_file():
            continue
        saved = torch.load(path, map_location="cpu", weights_only=True)
        model = Predictor(saved["config"]["width"], saved["config"]["variant"]).cuda().eval()
        model.load_state_dict(saved["model"])
        results[name] = measure(lambda model=model: integer_prediction(model(x)))
        del model
    result = {"batch": 64, "patch": 48, "iterations": 50, "metrics": results}
    encoded = json.dumps(result, indent=2)
    Path("artifacts/results/day2/benchmark.json").write_text(encoded)
    print(encoded)


if __name__ == "__main__":
    main()
