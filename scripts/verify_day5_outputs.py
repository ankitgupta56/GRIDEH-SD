"""Reconcile the final public-safe chart registry and local verification evidence."""

import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path("artifacts/results/day5")
FIGURES = Path("artifacts/figures/day5")


def main():
    registry = json.loads(Path("backend/research_data/registry.json").read_text(encoding="utf-8"))
    assert len({chart["id"] for chart in registry}) == len(registry)
    assert all(chart["privacy"] == "reviewed aggregate" for chart in registry)
    browser = json.loads((ROOT / "browser-report.json").read_text(encoding="utf-8"))["stats"]
    unit = json.loads((ROOT / "frontend-unit.json").read_text(encoding="utf-8"))
    python = ET.parse(ROOT / "python-tests.xml").getroot().find("testsuite").attrib
    assert browser["unexpected"] == 0 and browser["expected"] > 0
    assert unit["success"] and not int(python["failures"]) and not int(python["errors"])
    pictures = []
    for path in sorted(FIGURES.glob("*.png")):
        with Image.open(path) as image:
            width, height = image.size
            image.verify()
        pictures.append(
            {
                "file": path.name,
                "width": width,
                "height": height,
                "source": "Playwright Chromium with synthetic inputs and reviewed aggregates",
            }
        )
    assert len(pictures) >= 25
    assert Path("frontend/dist/index.html").is_file()
    npm = json.loads((ROOT / "npm-audit.json").read_text(encoding="utf-16"))
    audit = json.loads((ROOT / "python-api-audit.json").read_text(encoding="utf-8"))
    summary = {
        "aggregate_charts": len(registry),
        "charts_by_page": dict(Counter(r["page"] for r in registry)),
        "screenshots": len(pictures),
        "browser": browser,
        "frontend_unit_passed": unit["numPassedTests"],
        "python_suite": python,
        "npm_vulnerabilities": npm["metadata"]["vulnerabilities"]["total"],
        "python_api_advisories": sum(len(item["vulns"]) for item in audit["dependencies"]),
        "frontend_index_bytes": Path("frontend/dist/index.html").stat().st_size,
    }
    (ROOT / "screenshot-manifest.json").write_text(json.dumps(pictures, indent=2), encoding="utf-8")
    (ROOT / "verification-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
