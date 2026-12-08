"""Logical cleaning, similarity grouping and deterministic split assignment."""

import hashlib
import random
from collections import Counter, defaultdict
from functools import lru_cache

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity

SPLITS = {"train": 0.8, "validation": 0.1, "test": 0.1}


def clean_exact(rows, flags):
    groups = defaultdict(list)
    clean, excluded = [], []
    for row in rows:
        if row["status"] == "valid":
            groups[row["pixel_hash"]].append(row)
        else:
            excluded.append(row | {"exclusion": row["status"]})
    for key, records in sorted(groups.items()):
        ordered = sorted(records, key=lambda row: row["path"])
        labels = {row["label"] for row in records}
        if flags[key] != "clear":
            reason = "privacy_quarantine"
        elif len(labels) != 1 or "" in labels:
            reason = "label_quarantine"
        else:
            clean.append(ordered[0])
            representative = ordered.pop(0)
            for row in ordered:
                reason = (
                    "byte_duplicate"
                    if row["file_hash"] == representative["file_hash"]
                    else "pixel_duplicate"
                )
                excluded.append(row | {"exclusion": reason})
            continue
        excluded.extend(row | {"exclusion": reason} for row in ordered)
    return clean, excluded


def phash_candidates(rows):
    """Index five disjoint bit blocks, guaranteeing recall within four bit flips."""
    blocks = ((0, 13), (13, 13), (26, 13), (39, 13), (52, 12))
    index = defaultdict(list)
    hashes = []
    for right, row in enumerate(rows):
        value = int(row["phash"], 16)
        keys = [(shift, (value >> shift) & ((1 << width) - 1)) for shift, width in blocks]
        candidates = {left for key in keys for left in index[key]}
        for left in sorted(candidates):
            distance = (hashes[left] ^ value).bit_count()
            if distance <= 4:
                yield left, right, distance
        hashes.append(value)
        for key in keys:
            index[key].append(right)


def classify_similarity(left, right):
    """Classify pixel-aligned similarity without discarding any image."""
    score = float(structural_similarity(left, right, data_range=255))
    mae = float(np.abs(left.astype(np.float32) - right).mean())
    if score >= 0.99 and mae <= 3:
        return "high_confidence", score, mae
    if score >= 0.97 and mae <= 6:
        return "ambiguous", score, mae
    return "rejected", score, mae


def similarity_groups(rows, root):
    parent = list(range(len(rows)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    @lru_cache(maxsize=512)
    def preview(index):
        with Image.open(root / rows[index]["path"], formats=["PNG"]) as image:
            return np.asarray(image.resize((128, 128), Image.Resampling.LANCZOS))

    evidence = []
    for left, right, distance in phash_candidates(rows):
        a, b = rows[left], rows[right]
        if int(a["width"]) * int(b["height"]) != int(b["width"]) * int(a["height"]):
            category, score, mae = "aspect_mismatch", None, None
        else:
            category, score, mae = classify_similarity(preview(left), preview(right))
        if category in {"high_confidence", "ambiguous"}:
            u, v = sorted((find(left), find(right)))
            parent[v] = u
        evidence.append(
            dict(
                left=a["path"],
                right=b["path"],
                distance=distance,
                category=category,
                ssim=score,
                mae=mae,
                conflicting_label=a["label"] != b["label"],
            )
        )
    groups = [
        row | {"group": hashlib.sha256(rows[find(i)]["pixel_hash"].encode()).hexdigest()}
        for i, row in enumerate(rows)
    ]
    return groups, evidence


def assign_splits(rows, seed=42):
    groups = defaultdict(list)
    target = Counter(row["label"] for row in rows)
    for row in sorted(rows, key=lambda record: record["path"]):
        groups[row["group"]].append(row)
    rng = random.Random(seed)
    ordered = [groups[key] for key in sorted(groups)]
    rng.shuffle(ordered)
    ordered.sort(key=len, reverse=True)
    counts = {name: Counter() for name in SPLITS}
    result = {name: [] for name in SPLITS}
    for group in ordered:
        labels = Counter(row["label"] for row in group)

        def cost(name):
            ratio = SPLITS[name]
            return sum(
                count * (2 * (counts[name][label] - target[label] * ratio) + count) / target[label]
                for label, count in labels.items()
            )

        partition = min(SPLITS, key=cost)
        counts[partition].update(labels)
        result[partition].extend(group)
    return {name: sorted(items, key=lambda row: row["path"]) for name, items in result.items()}


def verify_splits(splits, eligible, excluded, evidence):
    owner = {field: {} for field in ("path", "file_hash", "pixel_hash", "group")}
    expected = {row["path"]: row for row in eligible}
    forbidden = {row["path"] for row in excluded}
    for name, records in splits.items():
        for row in records:
            path = row["path"]
            if path in forbidden or path in owner["path"] or expected.get(path) != row:
                raise ValueError("Unexpected, excluded or repeated split record")
            for key, mapping in owner.items():
                if mapping.setdefault(row[key], name) != name:
                    raise ValueError(f"Cross-split overlap in {key}")
    if set(owner["path"]) != set(expected):
        raise ValueError("Split coverage differs from the clean inventory")
    cross = Counter(
        pair["category"]
        for pair in evidence
        if owner["path"][pair["left"]] != owner["path"][pair["right"]]
    )
    if cross["high_confidence"] or cross["ambiguous"]:
        raise ValueError("Cross-split unresolved similarity relationship")
    return dict(cross)
