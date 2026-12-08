"""Read-only PNG inventory and exact overlap diagnostics."""

import csv
import hashlib
import os
from collections import Counter, defaultdict
from pathlib import Path

import imagehash
from PIL import Image

FIELDS = (
    "path",
    "partition",
    "label",
    "bytes",
    "extension",
    "status",
    "reason",
    "width",
    "height",
    "format",
    "mode",
    "bit_depth",
    "metadata_present",
    "file_hash",
    "pixel_hash",
    "phash",
)
PARTITIONS = {"train", "val", "validation", "test"}


def inventory(root):
    """Yield one row per regular file, without following links or junctions."""
    for directory, children, names in os.walk(root):
        folder = Path(directory)
        children[:] = sorted(
            name
            for name in children
            if not (folder / name).is_symlink() and not (folder / name).is_junction()
        )
        for name in sorted(names):
            path = folder / name
            if path.is_symlink() or not path.is_file():
                continue
            relative = path.relative_to(root)
            parts = relative.parts[:-1]
            partition = parts[0].lower() if parts and parts[0].lower() in PARTITIONS else ""
            labels = parts[1:] if partition else parts
            yield inspect_file(path, relative.as_posix(), partition, labels[0] if labels else "")


def inspect_file(path, relative, partition, label):
    row = dict(
        path=relative,
        partition=partition or "unpartitioned",
        label=label,
        bytes=path.stat().st_size,
        extension=path.suffix.lower(),
    )
    if row["extension"] != ".png":
        return row | {"status": "unsupported", "reason": "extension"}
    if not row["bytes"]:
        return row | {"status": "invalid", "reason": "empty"}

    try:
        with path.open("rb") as stream:
            row["file_hash"] = hashlib.file_digest(stream, "sha256").hexdigest()
            stream.seek(0)
            header = stream.read(29)
            stream.seek(0)
            with Image.open(stream, formats=["PNG"]) as image:
                image.verify()
        with Image.open(path, formats=["PNG"]) as image:
            image.load()
            row.update(
                width=image.width,
                height=image.height,
                format=image.format,
                mode=image.mode,
                bit_depth=header[24],
                metadata_present=bool(image.info),
            )
            if getattr(image, "n_frames", 1) != 1:
                return row | {"status": "invalid", "reason": "multiple_frames"}
            if image.mode not in {"1", "L", "LA", "P", "RGB", "RGBA", "I;16"}:
                return row | {"status": "invalid", "reason": "unexpected_mode"}
            # Resolve palettes and transparency into decoded samples for hashing only.
            pixels = (
                image.convert("RGBA")
                if image.mode == "P"
                or (image.mode in {"L", "RGB"} and "transparency" in image.info)
                else image
            )
            digest = hashlib.sha256(f"{pixels.mode}:{image.width}:{image.height}:".encode())
            digest.update(pixels.tobytes())
            row["pixel_hash"] = digest.hexdigest()
            row["phash"] = str(imagehash.phash(image))
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        return row | {"status": "invalid", "reason": type(error).__name__}
    return row | {"status": "valid", "reason": ""}


def audit(root, inventory_path, exceptions_path):
    counts = defaultdict(Counter)
    matches = {"file_hash": defaultdict(list), "pixel_hash": defaultdict(list)}
    total_bytes = 0
    for output in (inventory_path, exceptions_path):
        output.parent.mkdir(parents=True, exist_ok=True)
    with (
        inventory_path.open("w", newline="", encoding="utf-8") as all_rows,
        exceptions_path.open("w", newline="", encoding="utf-8") as exceptions,
    ):
        writer, rejected = (csv.DictWriter(stream, FIELDS) for stream in (all_rows, exceptions))
        writer.writeheader()
        rejected.writeheader()
        for row in inventory(root):
            writer.writerow(row)
            total_bytes += row["bytes"]
            counts["extension"][row["extension"]] += 1
            counts["status"][row["status"]] += 1
            counts["files_by_partition"][row["partition"]] += 1
            if row["status"] != "valid":
                rejected.writerow(row)
                counts["exclusion_reason"][row["reason"]] += 1
                continue
            counts["dimensions"][f"{row['width']}x{row['height']}"] += 1
            for field in ("partition", "label", "format", "mode", "bit_depth", "metadata_present"):
                counts[field][str(row[field])] += 1
            counts["partition_label"][f"{row['partition']}/{row['label']}"] += 1
            for name, groups in matches.items():
                groups[row[name]].append((row["partition"], row["label"], row["file_hash"]))

    overlap = {}
    for name, groups in matches.items():
        repeats = [group for group in groups.values() if len(group) > 1]
        overlap[name] = {
            "repeated_groups": len(repeats),
            "extra_occurrences": sum(len(group) - 1 for group in repeats),
            "cross_partition_groups": sum(len({r[0] for r in group}) > 1 for group in repeats),
            "unpartitioned_vs_partitioned_groups": sum(
                "unpartitioned" in {r[0] for r in group} and len({r[0] for r in group}) > 1
                for group in repeats
            ),
            "conflicting_label_groups": sum(
                len({r[1] for r in group if r[1]}) > 1 for group in repeats
            ),
            "multiple_encodings_groups": sum(len({r[2] for r in group}) > 1 for group in repeats),
        }
    return {"logical_bytes": total_bytes, "counts": dict(counts), "exact_overlap": overlap}
