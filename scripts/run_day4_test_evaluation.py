"""Freeze, gate and execute independent Day 4 test evaluation."""

import argparse
import base64
import hashlib
import io
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import psutil
import torch
import yaml
from PIL import Image

from grideh.data.day2 import EXPECTED, Day2Dataset, digest, read_csv, safe_path
from grideh.features.day2 import entropy
from grideh.metrics.rdh import distortion
from grideh.payloads.envelope import deserialize, serialize
from grideh.payloads.service import png_bytes
from grideh.preprocessing.checkerboard import checkerboard
from grideh.rdh.codec import (
    KEY,
    CapacityError,
    decode_header,
    embed,
    policy_for,
    recover_pixels,
)
from grideh.rdh.predictor_adapter import CanonicalPredictor
from grideh.rdh.regions import RegionModel
from scripts.fit_region_classifier import balanced

PATH = Path("artifacts/results/day4")
ROOT = PATH / "independent_test"
CONFIG = Path("configs/day4.yaml")
REGION = Path("artifacts/results/day3/region_8.json")
MANIFEST = Path("data/splits/test.csv")
CODE = tuple(
    Path(name)
    for name in (
        "scripts/run_day4_test_evaluation.py",
        "scripts/fit_region_classifier.py",
        "src/grideh/data/day2.py",
        "src/grideh/rdh/codec.py",
        "src/grideh/rdh/regions.py",
        "src/grideh/rdh/predictor_adapter.py",
        "src/grideh/metrics/rdh.py",
        "src/grideh/payloads/envelope.py",
        "src/grideh/payloads/service.py",
        "src/grideh/preprocessing/checkerboard.py",
        "src/grideh/models/predictor.py",
        "src/grideh/features/day2.py",
    )
)
CHECKPOINTS = tuple(
    Path("artifacts/checkpoints/day2") / run / "best.pt"
    for run in ("local-baseline", "dual-main", "context-ablation")
)
ENVELOPE_OVERHEAD = len(serialize("binary", b""))


def atomic_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, sort_keys=True, indent=2), encoding="utf-8")
    temporary.replace(path)


def configuration():
    selected = yaml.safe_load(CONFIG.read_text())
    if selected["methods"]["A"] != ["median", "uniform", 1, False]:
        raise ValueError("Frozen primary method differs from Day 3")
    if digest(MANIFEST) != EXPECTED["test"]:
        raise ValueError("Unapproved test manifest")
    gate = json.loads((PATH / "development_gate.json").read_text())
    if (
        gate["typed_csv_sha256"] != digest(PATH / "payload_cases.csv")
        or set(gate["by_type"]) != {"text", "image", "report"}
        or any(not r["accepted"] or r["accepted"] != r["exact"] for r in gate["by_type"].values())
    ):
        raise ValueError("Development recovery gate is unsatisfied")
    return selected, {
        "config": selected,
        "manifests": EXPECTED,
        "files": {
            str(path): digest(path)
            for path in (
                CONFIG,
                REGION,
                *CHECKPOINTS,
                *CODE,
                Path("data/interim/image_inventory.csv"),
                PATH / "development_gate.json",
            )
        },
        "torch": str(torch.__version__),
        "cuda": torch.version.cuda,
        "device": torch.cuda.get_device_name(0),
    }


def open_test(row, index, dataset):
    audit = dataset.audit[row["path"]]
    target = safe_path(dataset.root, row["path"])
    if target not in dataset._test_paths or audit["label"] != row["label"]:
        raise PermissionError("Path is outside the approved frozen test split")
    (ROOT / "access").mkdir(exist_ok=True)
    # Record foreseeable failed reads as accesses as well.
    (ROOT / "access" / f"{index:04d}.txt").touch()
    data = target.read_bytes()
    if hashlib.sha256(data).hexdigest() != audit["file_hash"]:
        raise ValueError("Test image bytes differ from Day 1 audit")
    with Image.open(io.BytesIO(data), formats=["PNG"]) as image:
        if image.mode != "L":
            raise ValueError("Non-native grayscale test cover")
        return np.asarray(image), len(data)


def prepared_cover(cover, predictor, classifier, regions, region_time):
    start = perf_counter()
    estimate = predictor(cover)
    seconds = perf_counter() - start
    from grideh.rdh.codec import Prepared

    prepared = Prepared(cover, estimate, regions, predictor.identity, classifier.identity)
    reference = checkerboard(cover.shape)
    target = ~reference
    target[[0, -1], :] = False
    target[:, [0, -1]] = False
    errors = cover.astype(np.int16) - estimate.astype(np.int16)
    signed = errors[target]
    hist = np.bincount(signed + 255, minlength=511)
    return (
        prepared,
        reference,
        {
            "predict_seconds": seconds,
            "region_seconds": region_time,
            "prediction_mae": float(np.abs(signed).mean()),
            "prediction_rmse": float(np.sqrt(np.square(signed, dtype=np.int32).mean())),
            "prediction_entropy": entropy(hist),
            "prediction_mae_by_region": [
                float(np.abs(errors[target & (regions == i)]).mean())
                if np.any(target & (regions == i))
                else None
                for i in range(3)
            ],
        },
    )


def evaluate_method(
    cover, size, prepared, reference, diagnostics, config, code, index, row, recovered_size
):
    _, mode, threshold, hia = config["methods"][code]
    policy = policy_for(mode, row["label"], threshold, hia=hia)
    start = perf_counter()
    _, _, capacity = prepared.capacity(policy)
    estimate_time = perf_counter() - start
    maximum = max(0, capacity["guaranteed_payload_bytes"] - ENVELOPE_OVERHEAD)
    rates = config["ablation_rates"] if code == "I" else config["rates"]
    for rate in rates:
        length = maximum if rate == "max" else int(cover.size * rate) // 8
        content = np.random.default_rng([config["seed"], index]).bytes(length)
        envelope = serialize("binary", content)
        record = (
            diagnostics
            | capacity
            | {
                "index": index,
                "class": row["label"],
                "group": row["group"],
                "method": code,
                "rate": str(rate),
                "pixels": cover.size,
                "height": cover.shape[0],
                "width": cover.shape[1],
                "raw_bytes": length,
                "stored_bytes": length,
                "serialized_bytes": len(envelope),
                "original_png_bytes": size,
                "capacity_seconds": estimate_time,
                "max_user_bpp": 8 * maximum / cover.size,
                "accepted": False,
                "exact": False,
                "hia_enabled": hia,
                "area_by_region": np.bincount(prepared.regions.ravel(), minlength=3).tolist(),
            }
        )
        start = perf_counter()
        try:
            marked = embed(prepared, envelope, policy)
        except CapacityError:
            yield record | {
                "error": "PIXEL_CAPACITY"
                if len(envelope) > capacity["guaranteed_payload_bytes"]
                else "METADATA_LIMIT"
            }
            continue
        embed_seconds = perf_counter() - start
        stream = io.BytesIO()
        marked.save_png(stream)
        stego_size = stream.tell()
        stream.seek(0)
        start = perf_counter()
        with Image.open(stream, formats=["PNG"]) as image:
            stego, metadata = np.asarray(image), image.info.get(KEY)
        reference_ok = np.array_equal(stego[reference], cover[reference])
        if not reference_ok:
            raise AssertionError("Frozen predictor/region input changed")
        # Cache only invariant state. The decoder receives stego geometry/pixels.
        recovered, extracted = recover_pixels(stego, metadata, replace(prepared, cover=stego))
        typed = deserialize(extracted)
        extract_time = perf_counter() - start
        hia_map = prepared.regions == 2
        hia_ok = np.array_equal(stego[hia_map], cover[hia_map])
        if not (
            np.array_equal(recovered, cover)
            and recovered.dtype == cover.dtype
            and extracted == envelope
            and typed.raw == content
            and (hia or hia_ok)
        ):
            raise AssertionError("Critical independent PNG recovery failure")
        binary_meta = len(base64.b64decode(metadata))
        _, compressed = decode_header(metadata)
        yield (
            record
            | distortion(cover, stego, prepared.regions)
            | marked.accounting
            | {
                "accepted": True,
                "exact": True,
                "error": None,
                "pixel_mismatches": 0,
                "payload_bit_error_rate": 0.0,
                "recovered_mse": 0.0,
                "recovered_psnr": float("inf"),
                "recovered_ssim": 1.0,
                "references_preserved": reference_ok,
                "hia_preserved": hia_ok,
                "user_bpp": 8 * length / cover.size,
                "embedded_bpp": 8 * len(envelope) / cover.size,
                "metadata_bpp": 8 * marked.accounting["metadata_png_bytes"] / cover.size,
                "header_bytes": binary_meta - len(compressed),
                "base64_expansion_bytes": len(metadata) - binary_meta,
                "stego_png_bytes": stego_size,
                "file_growth_bytes": stego_size - size,
                # Exact recovery was just proved; the same PNG encoder on the cover is equivalent.
                "recovered_png_bytes": recovered_size,
                "embed_seconds": embed_seconds,
                "extract_seconds": extract_time,
            }
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    config, lock = configuration()
    ROOT.mkdir(parents=True, exist_ok=True)
    frozen = ROOT / "frozen_protocol.json"
    if args.freeze:
        if frozen.exists() and json.loads(frozen.read_text()) != lock:
            raise ValueError("A different independent protocol is already frozen")
        if not frozen.exists():
            atomic_json(frozen, lock)
        print("Frozen protocol recorded. No test image opened.")
        return
    if not frozen.is_file() or json.loads(frozen.read_text()) != lock:
        raise ValueError("Independent protocol or assets differ from the frozen record")
    if (ROOT / "critical_failure.json").exists():
        raise ValueError("Critical failure from this frozen protocol requires review")
    dataset = Day2Dataset()
    rows = read_csv(MANIFEST)
    by_class = Counter(row["label"] for row in rows)
    if by_class != {"Glioma": 615, "Meningioma": 582, "Pituitary tumor": 592}:
        raise ValueError("Unexpected approved held-out class counts")
    chosen = {row["path"] for row in balanced(rows, config["secondary_per_class"], config["seed"])}
    classifier = RegionModel(**json.loads(REGION.read_text()))
    predictors = {name: CanonicalPredictor(name) for name in ("median", "local", "dual")}
    case_dir = ROOT / "completed_covers"
    case_dir.mkdir(exist_ok=True)
    start = perf_counter()

    def evaluate(index, methods):
        cache = case_dir / f"{index:04d}_{','.join(methods)}.json"
        if cache.exists():
            return json.loads(cache.read_text())
        row = rows[index]
        try:
            cover, size = open_test(row, index, dataset)
            recovered_size = len(png_bytes(cover))
            region_start = perf_counter()
            regions = classifier.classify(cover)
            region_seconds = perf_counter() - region_start
            prepared = {}
            cases = []
            for code in methods:
                name = config["methods"][code][0]
                if name not in prepared:
                    prepared[name] = prepared_cover(
                        cover, predictors[name], classifier, regions, region_seconds
                    )
                pack, reference, timings = prepared[name]
                cases.extend(
                    evaluate_method(
                        cover,
                        size,
                        pack,
                        reference,
                        timings,
                        config,
                        code,
                        index,
                        row,
                        recovered_size,
                    )
                )
            atomic_json(cache, cases)
            return cases
        except (AssertionError, ValueError, OSError) as error:
            atomic_json(
                ROOT / f"critical_failure_{index:04d}.json",
                {"index": index, "error": type(error).__name__},
            )
            raise

    if list(ROOT.glob("critical_failure_*.json")):
        raise ValueError("Critical failure from this frozen protocol requires review")
    records = []
    selected = [i for i, row in enumerate(rows) if row["path"] in chosen]
    for index in selected:
        records.extend(evaluate(index, list(config["methods"])))
    print(f"Matched comparisons finished on {len(selected)} covers", flush=True)
    other = [i for i, row in enumerate(rows) if row["path"] not in chosen]
    with ThreadPoolExecutor(max_workers=config["primary_workers"]) as pool:
        for done, cases in enumerate(pool.map(lambda i: evaluate(i, ["A"]), other), 1):
            records.extend(cases)
            if done % 100 == 0:
                print(f"Primary evaluation: {len(selected) + done}/{len(rows)} covers", flush=True)
    frame = pd.DataFrame(records)
    frame["matched_subset"] = frame["index"].isin(selected)
    frame.to_csv(ROOT / "cases.csv", index=False)
    summary = {
        "primary_images": int(frame[frame.method == "A"]["index"].nunique()),
        "primary_groups": int(frame[frame.method == "A"].group.nunique()),
        "available_groups": len({row["group"] for row in rows}),
        "matched_images": len(selected),
        "matched_classes": dict(Counter(rows[i]["label"] for i in selected)),
        "requests": len(frame),
        "accepted": int(frame.accepted.sum()),
        "exact": int(frame.exact.sum()),
        "opened_images": len(list((ROOT / "access").glob("*.txt"))),
        "seconds": round(perf_counter() - start, 2),
        "peak_gpu_bytes": torch.cuda.max_memory_allocated(),
        "peak_ram_bytes": psutil.Process().memory_info().peak_wset,
    }
    atomic_json(ROOT / "summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
