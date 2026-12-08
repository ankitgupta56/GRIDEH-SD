"""Run the local audit using the configured raw dataset directory."""

import json
from pathlib import Path
from time import perf_counter

import yaml

from grideh.data.audit import audit


def main():
    project = Path(__file__).resolve().parents[1]
    config = yaml.safe_load((project / "configs/base.yaml").read_text(encoding="utf-8"))
    raw_parent = (project / "data/raw").resolve()
    root = (project / config["dataset"]["raw_dir"]).resolve(strict=True)
    if not root.is_dir() or raw_parent not in root.parents:
        raise ValueError("Dataset root must be a directory under data/raw")

    start = perf_counter()
    summary = audit(
        root,
        project / "data/interim/image_inventory.csv",
        project / "data/interim/invalid_images.csv",
    )
    summary["seconds"] = round(perf_counter() - start, 2)
    summary["provenance"] = "unresolved"
    summary["license"] = "unresolved"
    summary["patient_identifiers"] = "not verified"
    output = project / "artifacts/results/dataset_audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Audit finished in {summary['seconds']} seconds")


if __name__ == "__main__":
    main()
