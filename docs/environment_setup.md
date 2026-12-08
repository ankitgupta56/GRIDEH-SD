# Windows development environment

Run the commands from the project root in PowerShell. This setup targets 64-bit Python
3.13. INIT-03 used Python 3.13.7 because the Python launcher listed no 3.12 interpreter.

```powershell
py -3.13 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install --upgrade "pip==26.3"
& $python -m pip install -r requirements.txt
& $python -m pip install --no-deps --no-build-isolation -e .
& $python -m pip check
& $python -m scripts.check_environment
& $python -m pytest
& $python -m ruff check
& $python -m ruff format --check
```

`pyproject.toml` declares direct research dependencies, development and future API extras,
and project tooling. `requirements.txt` records the resolved Windows development environment,
including transitive dependencies and CUDA wheels sourced from
[PyTorch's official CUDA 13.0 index](https://download.pytorch.org/whl/cu130).
Install from the snapshot for reproducible setup. Regenerate it from a verified clean
environment when changing dependency requirements.

Check `nvidia-smi` before choosing wheels for another machine. The driver-reported CUDA
version and PyTorch's bundled CUDA runtime describe different parts of the setup.
Use the [official PyTorch version and wheel guidance](https://pytorch.org/get-started/previous-versions/).
The smoke test requires CUDA and verifies numerical results from a synchronized
tensor operation and convolution forward and backward pass.

VS Code is configured to discover the project's Windows interpreter. If this workspace
already has a selected interpreter, select `.venv\Scripts\python.exe` explicitly.

Resolve the dataset path in `configs/base.yaml` relative to the project root and treat
the directory as read-only. Future research runs should record seed 42 alongside the
configuration. Use `cuda` for GPU runs and explicitly select `cpu` for CPU runs.
A requested CUDA run should fail clearly if CUDA is unavailable.
