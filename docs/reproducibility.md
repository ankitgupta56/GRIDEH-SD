# Day 2 reproduction

Use the recorded Windows Python and CUDA environment from
[environment setup](environment_setup.md), the original local read-only images,
and the frozen Day 1 manifests. Run from the project root in PowerShell:

```powershell
$p = ".\.venv\Scripts\python.exe"
& $p -m scripts.run_eda
& $p -m scripts.summarize_eda
& $p -m scripts.day2_examples
& $p -m scripts.run_clustering
& $p -m scripts.run_day2_models
& $p -m scripts.plot_training
& $p -m scripts.day2_examples --validation
& $p -m scripts.benchmark_day2
& $p -m scripts.verify_day2
& $p -m pytest
& $p -m ruff check
& $p -m ruff format --check
& $p -m pip check
& $p -m scripts.check_environment
```

Seed 42 controls the EDA sample, patch selection, model initialization and primary
clustering fit. Seed 43 is a clustering sensitivity check. The EDA runner reuses
the completed feature and array cache. Cluster fits and training results are
stored locally. The experiment runner skips completed run IDs and resumes
incomplete runs with an available last checkpoint and matching configuration.
Use a new run ID for a different training configuration.

The test manifest is read for fingerprint, path and overlap verification.
Test images are excluded from the Day 2 loader allowlist. Train and validation
file bytes are checked against the original audit by the EDA runner.

## Day 3

Run from the project root using the same virtual environment and the private
Day 2 checkpoints:

```powershell
& $p -m pytest tests/unit/test_rdh.py
& $p -m scripts.verify_day2
& $p -m scripts.fit_region_classifier
& $p -m scripts.run_rdh_synthetic
& $p -m scripts.run_rdh_validation
& $p -m scripts.plot_day3
```

Use the approved validation manifest and config from the repository.
The region models, frozen selected policy and checkpoint fingerprints are
saved under the ignored Day 3 results directory. The fit runner uses only
training images. The validation runner checks test-manifest isolation
without opening test images.

## Day 4

Use the same environment and private installed assets. In PowerShell from
the repository root, run the gate, freeze the protocol, and only then open
the approved test split:

```powershell
$p = ".\.venv\Scripts\python.exe"
& $p -m pytest
& $p -m scripts.verify_day2
& $p -m scripts.run_day4_payloads
& $p -m scripts.run_day4_test_evaluation --freeze
& $p -m scripts.run_day4_test_evaluation
& $p -m scripts.build_day4_examples
& $p -m scripts.summarize_day4
& $p -m scripts.plot_day4
```

Stop at any failed command. The private frozen record must stay unchanged
for resume. Do not overwrite the developmental gate artifacts during an
active frozen test run. If rerunning development after completion, archive
the original independent experiment separately first.
