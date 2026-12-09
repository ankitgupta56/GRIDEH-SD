"""Measure matched full-cover RDH on a fixed group-aware validation subset."""

import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import matplotlib
import numpy as np
import pandas as pd
import psutil
import torch
import yaml
from PIL import Image

from grideh.data.day2 import Day2Dataset
from grideh.metrics.rdh import distortion
from grideh.preprocessing.checkerboard import checkerboard
from grideh.rdh.codec import CapacityError, embed, policy_for, prepare, recover_png
from grideh.rdh.predictor_adapter import RUNS, CanonicalPredictor
from grideh.rdh.regions import RegionModel, region_features
from scripts.fit_region_classifier import balanced

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path("artifacts/results/day3")
METHODS = {
    "A": ("median", "uniform"),
    "B": ("local", "uniform"),
    "C": ("dual", "uniform"),
    "D": ("median", "region"),
    "E": ("local", "region"),
    "F": ("dual", "region"),
    "G": ("local", "class"),
    "H": ("dual", "class"),
}


def verify_predictors(predictors, region):
    rng = np.random.default_rng(42)
    for shape in ((31, 37), (256, 256), (307, 307), (512, 512), (614, 614)):
        image = rng.integers(0, 256, size=shape, dtype=np.uint8)
        changed = image.copy()
        changed[~checkerboard(shape)] ^= 255
        f, _ = region_features(image, region.side)
        g, _ = region_features(changed, region.side)
        if not np.array_equal(f, g) or not np.array_equal(
            region.classify(image), region.classify(changed)
        ):
            raise AssertionError("Reference region invariance failed")
        for name, predictor in predictors.items():
            reload = CanonicalPredictor(name)
            expected = predictor(image)
            if not np.array_equal(expected, predictor(image)) or not np.array_equal(
                expected, reload(changed)
            ):
                raise AssertionError("Canonical integer prediction invariance failed")


def probe(dataset, rows, regions, predictors, thresholds):
    """Pick geometry and thresholds from actual PNG-independent pixel distortion at 0.10 BPP."""
    results = []
    for row in rows:
        cover = dataset.load(row["path"])
        rng = np.random.default_rng(720 + len(results))
        payload = rng.bytes(int(cover.size * 0.10) // 8)
        for side, region in regions.items():
            for name in ("median", "local", "dual"):
                prepared = prepare(cover, predictors[name], region)
                for threshold in thresholds:
                    for mode in ("uniform", "region", "class"):
                        policy = policy_for(mode, row["label"], threshold)
                        _, _, capacity = prepared.capacity(policy)
                        result = {
                            "side": side,
                            "predictor": name,
                            "mode": mode,
                            "threshold": threshold,
                            "label": row["label"],
                            "safe_bpp": capacity["safe_bits"] / cover.size,
                            "accepted": False,
                            "mse": None,
                            "metadata_bytes": None,
                        }
                        try:
                            encoded = embed(prepared, payload, policy)
                        except CapacityError:
                            pass
                        else:
                            delta = encoded.pixels.astype(np.int16) - cover.astype(np.int16)
                            result["accepted"] = True
                            result["mse"] = float(np.square(delta, dtype=np.int32).mean())
                            result["metadata_bytes"] = encoded.accounting["metadata_png_bytes"]
                        results.append(result)
    frame = pd.DataFrame(results)
    frame.to_csv(ROOT / "policy_probe.csv", index=False)
    summary = frame.groupby(["side", "predictor", "mode", "threshold"], as_index=False).agg(
        accepted=("accepted", "sum"),
        mean_mse=("mse", "mean"),
        safe_bpp=("safe_bpp", "mean"),
        metadata_bytes=("metadata_bytes", "mean"),
    )
    ranked = summary.sort_values(
        ["accepted", "mean_mse", "metadata_bytes", "side", "threshold"],
        ascending=[False, True, True, True, True],
        na_position="last",
    )
    ranked.to_csv(ROOT / "policy_rank.csv", index=False)
    selected = ranked.iloc[0].to_dict()
    side = int(selected["side"])
    best = ranked[ranked.side == side].drop_duplicates(["predictor", "mode"])
    thresholds = {(row.predictor, row.mode): int(row.threshold) for row in best.itertuples()}
    return selected, thresholds


def snapshot_examples(cover, prepared, embedded, recovered, dest):
    dest.mkdir(parents=True, exist_ok=True)
    embedded.save_png(dest / "stego.png")
    Image.fromarray(recovered).save(dest / "recovered.png")
    delta = embedded.pixels.astype(np.int16) - cover.astype(np.int16)
    palette = np.array([[0, 140, 65], [255, 183, 0], [205, 40, 50]], dtype=np.uint8)
    fig, axes = plt.subplots(2, 5, figsize=(15, 6), layout="constrained")
    scenes = [
        ("Original", cover),
        ("Reference mask", checkerboard(cover.shape)),
        ("LIA / MIA / HIA", palette[prepared.regions]),
        ("Prediction", prepared.prediction),
        ("Prediction error", cover.astype(np.int16) - prepared.prediction),
        ("Modified locations", delta != 0),
        ("Stego", embedded.pixels),
        ("Amplified absolute distortion", np.abs(delta)),
        ("Recovered", recovered),
        ("Recovery difference", recovered.astype(np.int16) - cover.astype(np.int16)),
    ]
    for ax, (title, plane) in zip(axes.ravel(), scenes, strict=True):
        ax.imshow(plane, cmap="gray")
        ax.set_title(title)
        ax.axis("off")
    fig.savefig(dest / "roundtrip.png", dpi=180)
    plt.close(fig)


def evaluate(dataset, rows, region, predictors, thresholds, rates):
    output, region_rows = [], []
    temp = ROOT / "roundtrip_private.png"
    all_methods = METHODS | {"I": ("local", "region")}
    resume_dir = ROOT / "resume"
    resume_dir.mkdir(exist_ok=True)
    resume_descriptor = (
        "rdh-v1",
        region.identity,
        sorted((key, p.identity) for key, p in predictors.items()),
        sorted(thresholds.items()),
        rates,
        [row["path"] for row in rows],
    )
    resume_key = sha256(json.dumps(resume_descriptor).encode()).hexdigest()
    for sequence, row in enumerate(rows):
        cache = resume_dir / f"{resume_key}_{sequence:03d}.json"
        if cache.is_file():
            finished = json.loads(cache.read_text())
            output.extend(finished["cases"])
            region_rows.extend(finished["regions"])
            continue
        start_cases, start_regions = len(output), len(region_rows)
        cover = dataset.load(row["path"])
        initial = cover.copy()
        seed = 2042 + sequence
        for name in ("median", "local", "dual"):
            start = perf_counter()
            prepared = prepare(cover, predictors[name], region)
            preparation_time = perf_counter() - start
            if name == "local":
                references = checkerboard(cover.shape)
                error = np.abs(cover.astype(np.int16) - prepared.prediction.astype(np.int16))
                target = ~references
                target[[0, -1], :] = False
                target[:, [0, -1]] = False
                for i in range(3):
                    select = prepared.regions == i
                    region_rows.append(
                        {
                            "label": row["label"],
                            "cover_index": sequence,
                            "region": i,
                            "area": int(select.sum()),
                            "pixels": cover.size,
                            "targets": int((select & target).sum()),
                            "error_abs_sum": int(error[select & target].sum()),
                        }
                    )
            for key, (predictor, mode) in all_methods.items():
                if predictor != name:
                    continue
                threshold = thresholds[(name, mode)]
                policy = policy_for(mode, row["label"], threshold, hia=key == "I")
                start = perf_counter()
                _, _, capacity = prepared.capacity(policy)
                capacity_time = perf_counter() - start
                for rate in rates if key != "I" else (0.1, "max"):
                    limit = capacity["guaranteed_payload_bytes"]
                    size = limit if rate == "max" else max(1, int(cover.size * rate) // 8)
                    result = {
                        "cover_index": sequence,
                        "label": row["label"],
                        "method": key,
                        "rate": str(rate),
                        "threshold": threshold,
                        "pixels": cover.size,
                        "preparation_seconds": preparation_time,
                        "capacity_seconds": capacity_time,
                        "capacity_bpp": limit * 8 / cover.size,
                        "accepted": False,
                        "requested_bits": size * 8,
                        "exact": False,
                        "gross_candidates": capacity["gross_candidates"],
                        "safe_bits": capacity["safe_bits"],
                    }
                    if size > limit or size == 0:
                        output.append(result)
                        continue
                    payload = np.random.default_rng(seed).bytes(size)
                    start = perf_counter()
                    embedded = embed(prepared, payload, policy)
                    embed_seconds = perf_counter() - start
                    embedded.save_png(temp)
                    start = perf_counter()
                    recovered, extracted = recover_png(temp, predictors[name], region)
                    extraction = perf_counter() - start
                    mismatches = int(np.count_nonzero(recovered != cover))
                    preserved = np.array_equal(
                        embedded.pixels[checkerboard(cover.shape)], cover[checkerboard(cover.shape)]
                    )
                    hia = prepared.regions == 2
                    hia_preserved = np.array_equal(embedded.pixels[hia], cover[hia])
                    if (
                        mismatches
                        or payload != extracted
                        or not preserved
                        or (key != "I" and not hia_preserved)
                        or not np.array_equal(region.classify(embedded.pixels), prepared.regions)
                        or not np.array_equal(cover, initial)
                    ):
                        raise AssertionError("Critical accepted recovery or invariance failure")
                    quality = distortion(cover, embedded.pixels, prepared.regions)
                    result |= (
                        quality
                        | embedded.accounting
                        | {
                            "accepted": True,
                            "exact": True,
                            "payload_bit_error_rate": 0.0,
                            "pixel_mismatches": mismatches,
                            "recovered_mse": 0.0,
                            "recovered_ssim": 1.0,
                            "references_preserved": preserved,
                            "hia_preserved": hia_preserved,
                            "net_bpp": size * 8 / cover.size,
                            "embed_seconds": embed_seconds,
                            "extract_seconds": extraction,
                            "png_bytes": temp.stat().st_size,
                        }
                    )
                    output.append(result)
                    if sequence in (0, 8, 16) and key == "G" and rate == 0.05:
                        snapshot_examples(
                            cover,
                            prepared,
                            embedded,
                            recovered,
                            Path("artifacts/figures/day3/private_examples") / f"sample_{sequence}",
                        )
        complete = {"cases": output[start_cases:], "regions": region_rows[start_regions:]}
        temporary = cache.with_suffix(".tmp")
        temporary.write_text(json.dumps(complete))
        temporary.replace(cache)
    return pd.DataFrame(output), pd.DataFrame(region_rows)


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    config = yaml.safe_load(Path("configs/day3.yaml").read_text())
    dataset = Day2Dataset()
    regions = {
        side: RegionModel(**json.loads((ROOT / f"region_{side}.json").read_text()))
        for side in config["region_sides"]
    }
    predictors = {
        name: CanonicalPredictor(name) for name in ("mean", "median", "directional", *RUNS)
    }
    verify_predictors(predictors, regions[16])
    rows = balanced(dataset.rows("validation"), config["validation_images_per_class"], 42)
    start = perf_counter()
    selected, thresholds = probe(
        dataset, [rows[i] for i in (0, 1, 8, 9, 16, 17)], regions, predictors, config["thresholds"]
    )
    print(f"Policy probe selected {selected}", flush=True)
    frame, region_rows = evaluate(
        dataset, rows, regions[int(selected["side"])], predictors, thresholds, config["rates"]
    )
    frame.to_csv(ROOT / "validation_cases.csv", index=False)
    region_rows.to_csv(ROOT / "region_validation.csv", index=False)
    methods = (
        frame.groupby(["method", "rate"])
        .agg(
            attempts=("accepted", "size"),
            accepted=("accepted", "sum"),
            exact=("exact", "sum"),
            net_bpp=("net_bpp", "mean"),
            capacity_bpp=("capacity_bpp", "mean"),
            psnr=("psnr", "mean"),
            ssim=("ssim", "mean"),
            mse=("mse", "mean"),
            metadata_bytes=("metadata_png_bytes", "mean"),
            embed_seconds=("embed_seconds", "mean"),
            extract_seconds=("extract_seconds", "mean"),
        )
        .reset_index()
    )
    methods.to_csv(ROOT / "method_summary.csv", index=False)
    frozen = {
        "selected_probe": selected,
        "evaluated_images": len(rows),
        "attempts": len(frame),
        "accepted": int(frame.accepted.sum()),
        "exact": int(frame.exact.sum()),
        "selected_predictor": predictors[selected["predictor"]].identity,
        "selected_region": regions[int(selected["side"])].identity,
        "thresholds_by_method": {f"{a}:{b}": v for (a, b), v in thresholds.items()},
        "checkpoint_sha256": {name: predictors[name].checkpoint_sha256 for name in RUNS},
        "peak_working_set_bytes": psutil.Process().memory_info().peak_wset,
        "peak_gpu_allocated_bytes": torch.cuda.max_memory_allocated(),
        "seconds": round(perf_counter() - start, 2),
    }
    (ROOT / "experiment_summary.json").write_text(json.dumps(frozen, indent=2))
    print(json.dumps({k: v for k, v in frozen.items() if "sha256" not in k}, indent=2))


if __name__ == "__main__":
    main()
