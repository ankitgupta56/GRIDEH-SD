"""Fresh CUDA pixel predictor training on the frozen Day 2 development splits."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import psutil
import torch
from threadpoolctl import threadpool_limits
from torch.nn import functional as F
from torch.utils.data import DataLoader, Dataset

from grideh.data.day2 import EXPECTED, Day2Dataset
from grideh.features.day2 import entropy, image_features
from grideh.models.predictor import Predictor, integer_prediction
from grideh.preprocessing.checkerboard import model_input, patch
from scripts.run_clustering import FEATURES

SEED = 42


class Patches(Dataset):
    def __init__(self, dataset, split, size, count, epoch):
        rows = dataset.rows(split)
        fixed_epoch = epoch if split == "train" else 0
        rng = np.random.default_rng([SEED, fixed_epoch, int(split == "validation")])
        self.rows = [rows[i] for i in rng.permutation(len(rows))[:count]]
        self.dataset, self.size = dataset, size
        self.seeds = rng.integers(2**32, size=len(self.rows))
        self.cluster_model = None
        self.validation_cache = {} if split == "validation" else None

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        cache = self.validation_cache if self.cluster_model is None else None
        if cache is not None and index in cache:
            return cache[index]
        row = self.rows[index]
        image = self.dataset.load(row["path"])
        x, y, mask = patch(image, self.size, int(self.seeds[index]))
        metadata = {
            "label": row["label"],
            "resolution": f"{image.shape[1]}x{image.shape[0]}",
            "cluster": "unassigned",
        }
        if self.cluster_model is not None:
            scale, model = self.cluster_model
            values, _, _ = image_features(image)
            inputs = pd.DataFrame([[values[key] for key in FEATURES]], columns=list(FEATURES))
            metadata["cluster"] = str(model.predict(scale.transform(inputs))[0])
        result = x, y, mask, metadata
        if cache is not None:
            cache[index] = result
        return result


def loader(patches, batch):
    return DataLoader(patches, batch_size=batch, num_workers=0, pin_memory=True)


def masked_loss(output, pixels, mask):
    return F.smooth_l1_loss(output[mask], pixels[mask].float() / 255, beta=0.025)


def classics(x):
    raw = (x[:, 0] * 255 + 0.5).to(torch.int16)
    up = F.pad(raw[:, :-1], (0, 0, 1, 0))
    down = F.pad(raw[:, 1:], (0, 0, 0, 1))
    left = F.pad(raw[:, :, :-1], (1, 0))
    right = F.pad(raw[:, :, 1:], (0, 1))
    ordered = torch.stack((up, down, left, right)).sort(dim=0).values
    return {
        "mean": (up + down + left + right + 2) // 4,
        "median": (ordered[1] + ordered[2] + 1) // 2,
        "directional": torch.where(
            (up - down).abs() <= (left - right).abs(), (up + down + 1) // 2, (left + right + 1) // 2
        ),
    }


def summarize(hist):
    values = np.arange(-255, 256)
    total = int(hist.sum())
    mae = float(np.abs(values) @ hist / total)
    mse = float(values**2 @ hist / total)
    return {
        "targets": total,
        "mae": mae,
        "mse": mse,
        "rmse": mse**0.5,
        "zero": float(hist[255] / total),
        "within_1": float(hist[254:257].sum() / total),
        "within_3": float(hist[252:259].sum() / total),
        "error_entropy": entropy(hist),
    }


@torch.inference_mode()
def evaluate(model, batches, compare=False):
    model.eval()
    histograms = defaultdict(lambda: np.zeros(511, dtype=np.int64))
    loss, count, absolute, squared = 0.0, 0, 0.0, 0.0
    timings, safe_counts = defaultdict(float), defaultdict(int)
    for x, y, mask, metadata in batches:
        x, y, mask = (tensor.cuda(non_blocking=True) for tensor in (x, y, mask))
        torch.cuda.synchronize()
        start = perf_counter()
        out = model(x)
        rounded = integer_prediction(out)
        torch.cuda.synchronize()
        timings["cnn"] += perf_counter() - start
        n = int(mask.sum())
        residual = out[mask].clamp(0, 1) * 255 - y[mask].float()
        absolute += float(residual.abs().sum())
        squared += float(residual.square().sum())
        loss += float(masked_loss(out, y, mask)) * n
        count += n
        predictions = {"cnn": rounded}
        if compare:
            torch.cuda.synchronize()
            start = perf_counter()
            predictions |= classics(x)
            torch.cuda.synchronize()
            timings["classical_total"] += perf_counter() - start
        for name, prediction in predictions.items():
            error = y.to(torch.int16) - prediction
            expanded = prediction + 2 * error
            safe_counts[name] += int(
                (mask & (error.abs() <= 3) & (expanded >= 0) & (expanded < 255)).sum()
            )
            valid = error[mask].cpu().numpy()
            histograms[name] += np.bincount(valid + 255, minlength=511)
            if compare and name == "cnn":
                errors_cpu, masks_cpu, targets = (
                    tensor.cpu().numpy() for tensor in (error, mask, y)
                )
                for i, (errors, selection, cover) in enumerate(
                    zip(errors_cpu, masks_cpu, targets, strict=True)
                ):
                    histogram = np.bincount(errors[selection] + 255, minlength=511)
                    histograms[metadata["label"][i]] += histogram
                    for field in ("resolution", "cluster"):
                        histograms[f"{field}:{metadata[field][i]}"] += histogram
                    complexity = "low" if cover.std() < 24 else "high"
                    histograms[f"patch_std:{complexity}"] += histogram
    metrics = {name: summarize(counts) for name, counts in histograms.items()}
    metrics["cnn"] |= {
        "loss": loss / count,
        "float_mae": absolute / count,
        "float_mse": squared / count,
        "float_rmse": (squared / count) ** 0.5,
    }
    for name, total in safe_counts.items():
        metrics[name]["safe_fraction_t3"] = total / count
    return metrics, dict(timings), {key: val.tolist() for key, val in histograms.items()}


def save(path, state):
    temporary = path.with_suffix(".tmp")
    torch.save(state, temporary)
    temporary.replace(path)


def verify_model(model, device):
    cover = np.random.default_rng(SEED).integers(0, 256, (41, 45), dtype=np.uint8)
    original = model_input(cover)
    changed = cover.copy()
    changed[original[1] == 0] ^= 255
    assert np.array_equal(original, model_input(changed))
    with torch.inference_mode():
        a = integer_prediction(model(torch.from_numpy(original[None]).to(device)))
        b = integer_prediction(model(torch.from_numpy(model_input(changed)[None]).to(device)))
    if not torch.equal(a, b):
        raise ValueError("Integer prediction invariance failed")
    return a.cpu()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    parser.add_argument("--variant", choices=("dual", "local", "context"), default="dual")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--budget", type=int, default=4096)
    parser.add_argument("--validation", type=int, default=1790)
    parser.add_argument("--patch", type=int, default=48)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--width", type=int, default=12)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if not args.run.replace("-", "").isalnum():
        raise ValueError("Run name must contain letters, numbers or dashes")
    configuration = vars(args).copy()
    configuration.pop("resume")
    dataset = Day2Dataset()
    torch.manual_seed(SEED)
    torch.set_num_threads(4)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.allow_tf32 = False
    model = Predictor(args.width, args.variant).cuda()
    inputs = torch.randn((2, 2, args.patch, args.patch), device="cuda")
    model(inputs).square().mean().backward()
    model.zero_grad(set_to_none=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=2, factor=0.5)
    out = Path("artifacts/checkpoints/day2") / args.run
    out.mkdir(parents=True, exist_ok=True)
    logs = Path("artifacts/results/day2") / args.run
    logs.mkdir(parents=True, exist_ok=True)
    if (out / "last.pt").exists() and not args.resume:
        raise FileExistsError("Run already exists, use --resume or a different run ID")
    first, best, best_epoch, history = 1, float("inf"), 0, []
    covered_images, covered_groups = set(), set()
    if args.resume:
        saved = torch.load(out / "last.pt", map_location="cpu", weights_only=True)
        if saved["config"] != configuration or saved["manifests"] != EXPECTED:
            raise ValueError("Resume settings differ from checkpoint")
        model.load_state_dict(saved["model"])
        optimizer.load_state_dict(saved["optimizer"])
        scheduler.load_state_dict(saved["scheduler"])
        first, best, best_epoch = saved["epoch"] + 1, saved["best"], saved["best_epoch"]
        history = saved["history"]
        for epoch in range(1, first):
            rows = Patches(dataset, "train", args.patch, args.budget, epoch).rows
            covered_images.update(row["path"] for row in rows)
            covered_groups.update(row["group"] for row in rows)

    validation = Patches(dataset, "validation", args.patch, args.validation, 0)
    fixed = loader(validation, args.batch)
    n_parameters = sum(p.numel() for p in model.parameters())
    stop_epoch = args.epochs + 1 if first - 1 - best_epoch < 5 else first
    for epoch in range(first, stop_epoch):
        start = perf_counter()
        torch.cuda.reset_peak_memory_stats()
        model.train()
        training = Patches(dataset, "train", args.patch, args.budget, epoch)
        covered_images.update(row["path"] for row in training.rows)
        covered_groups.update(row["group"] for row in training.rows)
        loss_sum = 0.0
        for x, y, mask, _ in loader(training, args.batch):
            x, y, mask = (tensor.cuda(non_blocking=True) for tensor in (x, y, mask))
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                result = model(x)
                loss = masked_loss(result.float(), y, mask)
            if not bool(torch.isfinite(loss)):
                raise ValueError("Non-finite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
            optimizer.step()
            loss_sum += float(loss.detach()) * len(x)
        metrics, _, _ = evaluate(model, fixed)
        score = metrics["cnn"]["mae"]
        scheduler.step(score)
        improved = score < best
        if improved:
            best, best_epoch = score, epoch
        seconds = perf_counter() - start
        report = {
            "epoch": epoch,
            "train_loss": loss_sum / len(training),
            "validation": metrics["cnn"],
            "seconds": seconds,
            "gpu_bytes": torch.cuda.max_memory_allocated(),
            "process_bytes": psutil.Process().memory_info().rss,
            "lr": optimizer.param_groups[0]["lr"],
            "training_patches": len(training),
            "patches_per_second_including_validation": len(training) / seconds,
            "training_images_cumulative": len(covered_images),
            "training_groups_cumulative": len(covered_groups),
        }
        history.append(report)
        state = {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "scheduler": scheduler.state_dict(),
            "config": configuration,
            "manifests": EXPECTED,
            "seed": SEED,
            "epoch": epoch,
            "best": best,
            "best_epoch": best_epoch,
            "history": history,
        }
        if improved:
            save(out / "best.pt", state)
        save(out / "last.pt", state)
        (logs / "history.json").write_text(json.dumps(history, indent=2))
        print(json.dumps(report), flush=True)
        if epoch - best_epoch >= 5:
            break

    checkpoint = torch.load(out / "best.pt", map_location="cpu", weights_only=True)
    model.load_state_dict(checkpoint["model"])
    model.eval()
    expected = verify_model(model, torch.device("cuda"))
    clone = Predictor(args.width, args.variant).cuda().eval()
    clone.load_state_dict(checkpoint["model"])
    if not torch.equal(expected, verify_model(clone, torch.device("cuda"))):
        raise ValueError("Reload changed canonical integer predictions")
    cpu = Predictor(args.width, args.variant).eval()
    cpu.load_state_dict(checkpoint["model"])
    cross_device = int((verify_model(cpu, torch.device("cpu")) != expected).sum())
    clustering = Path("artifacts/results/day2/clustering/model.joblib")
    if args.run == "dual-main" and clustering.is_file():
        validation.cluster_model = joblib.load(clustering)
    with threadpool_limits(limits=4):
        metrics, timings, histograms = evaluate(clone, fixed, compare=True)
    final = {
        "config": configuration,
        "epochs": len(history),
        "best_epoch": best_epoch,
        "parameters": n_parameters,
        "validation_images": len(validation),
        "metrics": metrics,
        "predict_seconds": timings,
        "histograms": histograms,
        "seed": SEED,
        "total_epoch_seconds": sum(row["seconds"] for row in history),
        "peak_gpu_bytes": max(row["gpu_bytes"] for row in history),
        "peak_process_bytes_at_epoch_end": max(row["process_bytes"] for row in history),
        "integer_reload_equal": True,
        "target_invariant": True,
        "synthetic_cpu_gpu_integer_differences": cross_device,
    }
    (logs / "result.json").write_text(json.dumps(final, indent=2))
    print(f"Verified checkpoint at epoch {best_epoch}; integer MAE {best:.6f}", flush=True)


if __name__ == "__main__":
    main()
