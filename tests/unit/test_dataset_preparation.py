from collections import Counter

import numpy as np
import pytest
from PIL import Image

from grideh.data.preparation import (
    assign_splits,
    classify_similarity,
    clean_exact,
    phash_candidates,
    similarity_groups,
    verify_splits,
)


def record(path, pixel, file, label="A", phash="0"):
    return dict(
        path=path,
        pixel_hash=pixel,
        file_hash=file,
        label=label,
        status="valid",
        phash=phash,
        width="128",
        height="128",
        group=pixel,
    )


def test_exact_cleaning_reconciles_and_quarantines():
    records = [
        record("a", "x", "f"),
        record("b", "x", "f"),
        record("c", "x", "g"),
        record("d", "y", "h"),
        record("e", "y", "h", "B"),
        record("f", "z", "i"),
        {"path": "notes", "status": "unsupported"},
    ]
    clean, excluded = clean_exact(
        records[::-1], {"x": "clear", "y": "clear", "z": "text_candidate"}
    )
    assert [row["path"] for row in clean] == ["a"]
    assert Counter(row["exclusion"] for row in excluded) == {
        "byte_duplicate": 1,
        "pixel_duplicate": 1,
        "label_quarantine": 2,
        "privacy_quarantine": 1,
        "unsupported": 1,
    }
    assert len(clean) + len(excluded) == len(records)


def test_candidate_index_and_secondary_filter_preserve_images(tmp_path):
    rows = [
        record(f"{i}.png", str(i), str(i), phash=value)
        for i, value in enumerate(("0", "f", "0", "ffffffffffffffff"))
    ]
    values = np.random.default_rng(42).integers(0, 255, (128, 128), dtype=np.uint8)
    close = values.copy()
    close[0, 0] ^= 1
    arrays = [values, close, 255 - values, np.zeros_like(values)]
    for row, array in zip(rows, arrays, strict=True):
        Image.fromarray(array).save(tmp_path / row["path"])
    snapshot = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    assert list(phash_candidates(rows)) == [(0, 1, 4), (0, 2, 0), (1, 2, 4)]
    grouped, evidence = similarity_groups(rows, tmp_path)
    assert grouped[0]["group"] == grouped[1]["group"]
    assert grouped[2]["group"] != grouped[0]["group"]
    assert Counter(pair["category"] for pair in evidence) == {"high_confidence": 1, "rejected": 2}
    assert classify_similarity(values, arrays[2])[0] == "rejected"
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == snapshot


def test_stratified_groups_and_reproducibility():
    rows = [
        record(f"{label}{i}", f"{label}{i}", f"{label}{i}", label) | {"group": f"{label}{i // 2}"}
        for label in ("A", "B")
        for i in range(40)
    ]
    splits = assign_splits(rows)
    assert splits == assign_splits(rows[::-1])
    assert [len(items) for items in splits.values()] == [64, 8, 8]
    for items, count in zip(splits.values(), (32, 4, 4), strict=True):
        assert Counter(row["label"] for row in items) == {"A": count, "B": count}
    assert verify_splits(splits, rows, [], []) == {}
    moved = splits["train"].pop()
    splits["test"].append(moved)
    with pytest.raises(ValueError, match="group"):
        verify_splits(splits, rows, [], [])


@pytest.mark.parametrize("field", ["file_hash", "pixel_hash", "group"])
def test_cross_split_hash_and_group_leaks_fail(field):
    a, b = record("a", "a", "a"), record("b", "b", "b")
    b[field] = a[field]
    with pytest.raises(ValueError, match=field):
        verify_splits({"train": [a], "test": [b]}, [a, b], [], [])
