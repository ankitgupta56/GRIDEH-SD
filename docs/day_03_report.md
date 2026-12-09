# Day 3 report

**Day 3 complete for the saved-PNG binary RDH protocol and the stated development
validation budget.** No independent test image was opened and no Day 4 work ran.

| Task | Evidence |
|---|---|
| RDH-01 | Day 2 Git checkpoint and frozen manifest fingerprints matched. Raw train and validation bytes matched their audit. |
| RDH-02 | Six canonical predictors checked for repeated and checkpoint-reload integer invariance after changes to target pixels. |
| ROI-01 | Training-only invariant region models for sides 8, 16 and 32. The validation probe selected side 8. |
| ROI-02 | Uniform, region-aware and class-aware policies compared with an explicit unknown fallback and HIA ablation. |
| RDH-03, RDH-04, RDH-05 | Signed invertible PEE with an explicit expansion map, range-safe states and deterministic region traversal. |
| RDH-06, RDH-07, RDH-08 | Checked PNG bootstrap, separately measured metadata, actual capacity, and exact binary recovery. |
| RDH-09 | Exhaustive scalar inversion and 360 synthetic PNG requests across six predictors. |
| RDH-10 | 1,200 requests on 24 distinct validation groups across all classes and nine configurations. |
| MET-01, EXP-01, EXP-02 | Distortion, capacity, allocation, recovery and runtime measurements, matched predictor comparisons and frozen selection. |
| VIS-01 | 27 aggregate PNGs, three SVG exports, and local private examples. |
| TEST-01 | Full test suite, lint, format, dependency and CUDA checks passed. |
| DOC-01, GIT-01 | Methodology, correctness argument and actual aggregate results published after staged-file review. |

Synthetic trials accepted 234 of 360 requests. All accepted synthetic round
trips recovered exactly. All 1,176 accepted validation requests recovered
exactly. The other 24 validation requests were capacity rejections. Zero
reference pixels changed. Disabled HIA was preserved in all 1,128 applicable
accepted validation cases. HIA-enabled cases are labeled separately.

The [validation results](rdh_validation_results.md) include region shares,
runtime and metadata overhead. The [matched comparison](rdh_baseline_comparison.md)
documents the main trade-off. At requested 0.10 BPP, median uniform produced
59.74 dB mean PSNR and 0.07008 mean MSE. Local class-aware had more protected
capacity, 0.43954 versus 0.41276 mean user BPP, with higher distortion.

The frozen development choice is GRDH PNG v1, classical median, side-8 trained
regions, uniform thresholds (1,1,disabled), and HIA protection. The selected
configuration and asset references are in the Day 3 YAML. The recovery map
and header travel in the PNG, with no separate per-image sidecar. The chosen
policy reflects the six-cover validation probe and is not independently tested.

Local outputs are under `artifacts/results/day3/` and
`artifacts/figures/day3/`. See the [figure index](day_03_figure_index.md),
[reproduction commands](reproducibility.md), [algorithm](pee_algorithm.md),
and [proof assumptions](reversibility_proof.md). Matching installed global
region and predictor assets are required. Only the public-safe code, tests,
configuration and documentation are published.

Binary embedding is ready for Day 4 text and image serialization work, subject
to capacity, and for independent evaluation of the frozen configuration.
Neither serialization nor held-out evaluation is part of this report. The
dataset's exact source and license remain independently unverified. English
OCR screening cannot guarantee de-identification. Similarity groups cannot
establish patient independence. The format does not establish clinical value,
authentication, cross-platform CNN bit equality or source PNG file-byte recovery.
