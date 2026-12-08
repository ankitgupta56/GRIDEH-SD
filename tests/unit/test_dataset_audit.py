import csv
import shutil

from PIL import Image
from PIL.PngImagePlugin import PngInfo

from grideh.data.audit import audit


def test_audit_distinguishes_byte_and_pixel_overlap(tmp_path):
    raw = tmp_path / "raw"
    for folder in ("A", "train/A", "val/B"):
        (raw / folder).mkdir(parents=True)
    original = raw / "A/image.png"
    image = Image.new("L", (12, 8), color=75)
    image.save(original)
    shutil.copyfile(original, raw / "train/A/copy.png")
    metadata = PngInfo()
    metadata.add_text("fixture", "different encoding")
    image.save(raw / "val/B/reencoded.png", pnginfo=metadata)
    (raw / "A/corrupt.png").write_bytes(b"invalid")
    (raw / "A/empty.png").touch()
    (raw / "notes.txt").touch()

    inventory = tmp_path / "inventory.csv"
    exceptions = tmp_path / "exceptions.csv"
    result = audit(raw, inventory, exceptions)
    assert result["counts"]["status"] == {"valid": 3, "invalid": 2, "unsupported": 1}
    assert result["counts"]["dimensions"] == {"12x8": 3}
    assert result["exact_overlap"]["file_hash"]["extra_occurrences"] == 1
    assert result["exact_overlap"]["pixel_hash"] == {
        "repeated_groups": 1,
        "extra_occurrences": 2,
        "cross_partition_groups": 1,
        "unpartitioned_vs_partitioned_groups": 1,
        "conflicting_label_groups": 1,
        "multiple_encodings_groups": 1,
    }
    with inventory.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 6
    assert sum(bool(row["phash"]) for row in rows) == 3
    assert original.is_file()
