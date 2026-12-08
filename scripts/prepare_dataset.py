"""Validate the audit and privacy results before preparing private manifests."""

import csv
import hashlib
import io
import json
import os
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path, PurePosixPath
from time import perf_counter, process_time

import psutil
import yaml

from grideh.data.preparation import (
    SPLITS,
    assign_splits,
    clean_exact,
    similarity_groups,
    verify_splits,
)


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def csv_bytes(rows, fields):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def validate_inventory(root, rows, prior):
    if Counter(row["status"] for row in rows) != prior["counts"]["status"]:
        raise ValueError("Audit status counts differ from inventory")
    if sum(int(row["bytes"]) for row in rows) != prior["logical_bytes"]:
        raise ValueError("Audit byte count differs from inventory")
    expected = {row["path"]: row for row in rows}
    if len(expected) != len(rows):
        raise ValueError("Repeated audit path")
    discovered = set()
    for directory, folders, names in os.walk(root):
        base = Path(directory)
        if any((base / name).is_symlink() or (base / name).is_junction() for name in folders):
            raise ValueError("Unexpected linked dataset directory")
        for name in names:
            path = base / name
            key = path.relative_to(root).as_posix()
            if path.is_symlink() or key not in expected:
                raise ValueError("Unexpected dataset path")
            row = expected[key]
            if path.stat().st_size != int(row["bytes"]):
                raise ValueError("Dataset file size differs from audit")
            if row["file_hash"] and fingerprint(path) != row["file_hash"]:
                raise ValueError("Dataset file hash differs from audit")
            if row["status"] == "valid":
                label = PurePosixPath(key).parts[-2]
                if label != row["label"] or row["mode"] != "L":
                    raise ValueError("Unsupported image labeling or mode")
            discovered.add(key)
    if discovered != set(expected):
        raise ValueError("Dataset inventory path coverage differs")


def main():
    project = Path(__file__).resolve().parents[1]
    interim = project / "data/interim"
    output = project / "data/splits"
    if any((output / f"{name}.csv").exists() for name in ("train", "validation", "test")):
        raise ValueError("Existing split manifests require review before replacement")
    config = yaml.safe_load((project / "configs/base.yaml").read_text(encoding="utf-8"))
    root = (project / config["dataset"]["raw_dir"]).resolve(strict=True)
    if (project / "data/raw").resolve() not in root.parents:
        raise ValueError("Dataset path is outside the raw input directory")
    audit_path = interim / "image_inventory.csv"
    start, cpu = perf_counter(), process_time()
    rows = read_csv(audit_path)
    prior = json.loads((project / "artifacts/results/dataset_audit.json").read_text())
    audit_hash = fingerprint(audit_path)
    screening = read_csv(interim / "privacy_screen.csv")
    flags = {row["pixel_hash"]: row["flag"] for row in screening}
    expected = {row["pixel_hash"] for row in rows if row["status"] == "valid"}
    if (
        len(flags) != len(screening)
        or set(flags) != expected
        or {row["inventory_sha256"] for row in screening} != {audit_hash}
        or not set(flags.values()) <= {"clear", "text_candidate", "possible_identifier"}
    ):
        raise ValueError("Privacy screening coverage does not match the audit")
    privacy = dict(Counter(flags.values()))
    print(f"Privacy screen groups: {privacy}", flush=True)
    if privacy.get("possible_identifier"):
        raise ValueError("Potential identifiers require local privacy review before preparation")
    validate_inventory(root, rows, prior)
    print("Inventory reconciled with raw paths, byte lengths, and image SHA-256", flush=True)
    clean, excluded = clean_exact(rows, flags)
    if len(clean) + len(excluded) != len(rows):
        raise ValueError("Inventory counts do not reconcile")
    grouped, evidence = similarity_groups(clean, root)
    cleaning_seconds = perf_counter() - start
    manifests = assign_splits(grouped, seed=config["seed"])
    cross = verify_splits(manifests, grouped, excluded, evidence)
    fields = ("path", "label", "group")
    split_blobs = {name: csv_bytes(items, fields) for name, items in manifests.items()}
    rerun = assign_splits(list(reversed(grouped)), seed=config["seed"])
    if {name: csv_bytes(items, fields) for name, items in rerun.items()} != split_blobs:
        raise ValueError("Split manifests are not deterministic")

    exclusion_fields = ("path", "label", "partition", "exclusion")
    candidate_fields = ("left", "right", "distance", "category", "ssim", "mae", "conflicting_label")
    clean_bytes = csv_bytes(grouped, fields + ("file_hash", "pixel_hash", "partition"))
    (interim / "clean_manifest.csv").write_bytes(clean_bytes)
    (interim / "excluded_images.csv").write_bytes(csv_bytes(excluded, exclusion_fields))
    (interim / "near_duplicate_candidates.csv").write_bytes(csv_bytes(evidence, candidate_fields))
    output.mkdir(parents=True, exist_ok=True)
    for name, content in split_blobs.items():
        (output / f"{name}.csv").write_bytes(content)
    memory = psutil.Process().memory_info()
    sizes = Counter(row["group"] for row in grouped)
    summary = {
        "seed": config["seed"],
        "target_ratios": SPLITS,
        "algorithm": "largest-first groups with seeded order and normalized class error",
        "grouping_policy": "exact-pixel representatives and high-confidence/ambiguous components",
        "software": {"python": platform.python_version()}
        | {
            package: version(package)
            for package in ("numpy", "Pillow", "scikit-image", "ImageHash")
        },
        "privacy": privacy,
        "eligible": len(grouped),
        "excluded": dict(Counter(row["exclusion"] for row in excluded)),
        "eligible_classes": dict(Counter(row["label"] for row in grouped)),
        "similarity_candidates": dict(Counter(pair["category"] for pair in evidence)),
        "conflicting_label_candidates": sum(pair["conflicting_label"] for pair in evidence),
        "candidate_cross_split": cross,
        "groups": len(sizes),
        "non_singleton_groups": sum(count > 1 for count in sizes.values()),
        "max_group_size": max(sizes.values()),
        "split_counts": {
            name: dict(Counter(row["label"] for row in items)) for name, items in manifests.items()
        },
        "split_percentages": {
            name: round(100 * len(items) / len(grouped), 4) for name, items in manifests.items()
        },
        "verified_zero_overlap": ["path", "file_hash", "pixel_hash", "group"],
        "patient_overlap": "NOT VERIFIABLE",
        "reproducible": True,
        "inventory_sha256": audit_hash,
        "clean_sha256": hashlib.sha256(clean_bytes).hexdigest(),
        "manifest_sha256": {
            name: hashlib.sha256(content).hexdigest() for name, content in split_blobs.items()
        },
        "cleaning_seconds": round(cleaning_seconds, 2),
        "total_seconds": round(perf_counter() - start, 2),
        "cpu_seconds": round(process_time() - cpu, 2),
        "peak_working_set_bytes": memory.peak_wset,
    }
    payload = json.dumps(summary, sort_keys=True, indent=2) + "\n"
    (output / "split_summary.json").write_text(payload, encoding="utf-8")
    print(payload, end="")


if __name__ == "__main__":
    main()
