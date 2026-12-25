"""Send allowlisted public build inputs to Docker over standard input."""

import argparse
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRET = re.compile(
    rb"(?:AIza|AQ\.)[A-Za-z0-9_-]{30,}|github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,}"
    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
AGGREGATES = ("comparison", "dataset", "day3", "evaluation", "overview", "registry", "training")


def files():
    sources = (
        "Dockerfile",
        ".dockerignore",
        "backend/public_mri.png",
        "deployment/demo.requirements.txt",
        "deployment/nginx.conf",
        "deployment/start.sh",
        "frontend/index.html",
        "frontend/package.json",
        "frontend/package-lock.json",
        "frontend/tsconfig.json",
        "frontend/vite.config.ts",
    )
    paths = [ROOT / name for name in sources]
    paths.extend((ROOT / "backend").glob("*.py"))
    paths.extend(ROOT / "backend/research_data" / f"{name}.json" for name in AGGREGATES)
    paths.extend((ROOT / "src/grideh").rglob("*.py"))
    paths.extend(
        path
        for path in (ROOT / "frontend/src").rglob("*")
        if path.suffix in {".ts", ".tsx", ".css"}
    )
    for path in sorted(paths):
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f"Invalid build input: {path.name}")
        if SECRET.search(path.read_bytes()):
            raise ValueError(f"Credential pattern in build input: {path.relative_to(ROOT)}")
        yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="grideh-sd-day6:local")
    parser.add_argument("--list", action="store_true", help="List verified inputs without building")
    args = parser.parse_args()
    paths = list(files())
    if args.list:
        print("\n".join(path.relative_to(ROOT).as_posix() for path in paths))
        return
    with subprocess.Popen(
        ["docker", "build", "--progress", "plain", "-f", "Dockerfile", "-t", args.tag, "-"],
        stdin=subprocess.PIPE,
    ) as process:
        with tarfile.open(fileobj=process.stdin, mode="w|gz", format=tarfile.GNU_FORMAT) as archive:
            for path in paths:
                archive.add(path, arcname=path.relative_to(ROOT).as_posix(), recursive=False)
        process.stdin.close()
        raise SystemExit(process.wait())


if __name__ == "__main__":
    main()
