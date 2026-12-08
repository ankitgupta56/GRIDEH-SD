# Cleaning and split methodology

Run both commands from the workspace root after the data-use and privacy prerequisites
are satisfied. The OCR command uses Windows PowerShell and the installed en-US language.

```powershell
& .\scripts\screen_privacy.ps1
& .\.venv\Scripts\python.exe -m scripts.prepare_dataset
```

Preparation verifies the raw path set, byte lengths, recorded file SHA-256 hashes and
screening coverage against the audit. It quarantines flagged and conflicting-label groups
and retains the lexicographically first path in each remaining decoded-pixel group.
Byte-identical copies and alternate encodings are classified relative to that representative.

Five disjoint pHash blocks index all pairs within four Hamming bits. For matching aspect
ratios, secondary verification uses SSIM and mean absolute pixel difference on 128×128
in-memory grayscale previews. High-confidence pairs require SSIM ≥ 0.99 and MAE ≤ 3
intensity levels. Ambiguous pairs require SSIM ≥ 0.97 and MAE ≤ 6. These conservative
thresholds favor aligned, nearly identical images. Both categories form connected
components for split isolation. Neither category removes images. The method can miss
geometric changes, scans with a greater hash distance and different scans from one patient.

Seed 42 orders equal-size groups reproducibly. In descending size order, assign each
whole group to the partition that minimally increases class-normalized squared deviation
from the target class counts at 80:10:10. The historical folders supply provenance only.
The pipeline checks full coverage, excludes ineligible paths, rejects cross-split path,
file hash, pixel hash and group overlap, and checks that ambiguous and high-confidence
pairs remain together. A second run on reversed input must produce byte-identical CSVs.
Private manifests and fingerprints are stored under the ignored data directories.

Use training data to fit preprocessing, statistics and model parameters. Use validation
data for early stopping, tuning and model selection. Freeze research settings, thresholds
and class policies before independent test evaluation. Use test data for final evaluation
and integrity checks only.
