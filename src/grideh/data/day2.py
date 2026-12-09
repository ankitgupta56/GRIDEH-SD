"""Read-only access to the frozen Day 1 dataset for Day 2."""

import csv
import hashlib
from pathlib import Path, PurePosixPath

import numpy as np
import yaml
from PIL import Image

EXPECTED = {
    "train": "11de63d56bf85240bcd3c539b9e5bd620d50e0a35603fd50980da3c5955a595d",
    "validation": "084daa2688adbff8f3e264a50b104c3104a0e74f2b690415db2d663c14857d35",
    "test": "d6a7780fee15fd6d287b223c88923b79d8c69fa8b1ef696d30df934e8f24f8a8",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def safe_path(root, relative):
    parsed = PurePosixPath(relative)
    if parsed.is_absolute() or ".." in parsed.parts or ":" in relative or "\\" in relative:
        raise ValueError("Invalid dataset path")
    path = (root / relative).resolve(strict=True)
    if root not in path.parents or not path.is_file():
        raise ValueError("Dataset path escapes raw root")
    return path


class Day2Dataset:
    def __init__(self, project=Path.cwd()):
        config = yaml.safe_load((project / "configs/base.yaml").read_text(encoding="utf-8"))
        self.root = (project / config["dataset"]["raw_dir"]).resolve(strict=True)
        if (project / "data/raw").resolve() not in self.root.parents:
            raise ValueError("Dataset root violates raw directory boundary")
        self._splits = {}
        self._test_paths = set()
        self._allowed_paths = {}
        self.audit = {
            row["path"]: row for row in read_csv(project / "data/interim/image_inventory.csv")
        }
        owners = {key: {} for key in ("path", "group", "file_hash", "pixel_hash")}
        resolved = set()
        for name, fingerprint in EXPECTED.items():
            path = project / "data/splits" / f"{name}.csv"
            if digest(path) != fingerprint:
                raise ValueError(f"Frozen {name} manifest fingerprint mismatch")
            rows = read_csv(path)
            if name != "test":
                self._splits[name] = rows
            for row in rows:
                record = self.audit[row["path"]]
                actual = safe_path(self.root, row["path"])
                if actual in resolved:
                    raise ValueError("Multiple manifest records resolve to the same path")
                resolved.add(actual)
                if record["status"] != "valid" or record["label"] != row["label"]:
                    raise ValueError("Manifest row disagrees with audit")
                for key, index in owners.items():
                    value = (record | row)[key]
                    if index.setdefault(value, name) != name:
                        raise ValueError(f"Cross-split {key} overlap")
                if name == "test":
                    self._test_paths.add(actual)
                else:
                    self._allowed_paths[row["path"]] = actual

    def rows(self, split):
        if split not in ("train", "validation"):
            raise PermissionError("Day 2 does not allow test image access")
        return self._splits[split]

    def path(self, relative):
        if relative not in self._allowed_paths:
            raise PermissionError("Path is outside the Day 2 train/validation allowlist")
        path = safe_path(self.root, relative)
        if path != self._allowed_paths[relative] or path in self._test_paths:
            raise PermissionError("Path changed after manifest verification")
        return path

    def load(self, relative):
        with Image.open(self.path(relative), formats=["PNG"]) as image:
            if image.mode != "L":
                raise ValueError("Expected original grayscale PNG")
            array = np.asarray(image)
        if array.dtype != np.uint8 or array.ndim != 2:
            raise ValueError("Expected an original 2-D uint8 cover")
        return array

    def verify_bytes(self):
        for relative in self._allowed_paths:
            if digest(self.path(relative)) != self.audit[relative]["file_hash"]:
                raise ValueError("Approved train/validation input changed since Day 1")
