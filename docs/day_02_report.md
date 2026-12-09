# Day 2 report

The frozen Day 1 manifests matched their approved fingerprints. Train and validation
file bytes matched the original audit. The test manifest was checked for fingerprint,
path containment and overlap. The Day 2 research loader did not open test images.

| Task | Outcome |
|---|---|
| EDA-01 | Frozen manifests, mask access guard, development inputs and hardware verified. |
| EDA-02–07 | Full-training composition, intensity, quality and RDH diagnostics. Texture and spectral work used a fixed class-balanced group-aware sample. |
| PRE-01 | Native uint8 covers, deterministic patches and explicit fixed-reference parity. |
| FEAT-01 | 163 numeric EDA columns, with offline descriptors separated from invariant reference statistics. |
| CLUST-01 | Training-only k=2–10 sweep selected k=3. |
| CNN-01 | Implemented a 3,385-parameter dual-branch reference-only predictor. |
| CNN-02 | Trained 20 epochs from random initialization and reloaded the epoch-17 checkpoint. |
| CNN-03 | Three controlled validation-only learning-rate trials completed. |
| CNN-04 | Evaluated three classical predictors and a trained local-only baseline on identical targets. |
| VAL-01 | Checkpoint reload, optimizer/scheduler state, full-size integer invariance and untouched development input hashes verified. |
| DOC-01 | Reproduction instructions, aggregate results and limitations documented. |

The EDA pass processed 14,318 images in 718.72 seconds and the final exploratory
figure inventory contains 56 PNGs and two selected SVG exports. See the [EDA results](eda_report.md),
[figure index](eda_figure_index.md), [statistical analysis](statistical_analysis.md),
and [clustering results](clustering_methodology.md).

## Primary model

The pilot took 4.43 seconds for 256 training and 256 validation patches. The
primary run completed 20 epochs in 774.59 seconds of epoch wall time and covered
14,209 training images in 13,448 groups. The measured peak tensor allocation was
46.19 MiB and the maximum sampled process working set was 2.20 GiB. These values
exclude CUDA driver allocations and are specific to this configuration.

The epoch-17 checkpoint minimized integer validation MAE. Its normalized train
and validation Smooth L1 losses were 0.0014821 and 0.0015565. On 1,893,820 fixed
validation targets, integer MAE was 0.93665, MSE 10.12236, RMSE 3.18157, signed
error entropy 2.09010 bits, exact prediction 61.39696%, and within-three
prediction 94.77537%. Continuous-domain MAE was 1.00275 and RMSE was 3.17227.
All prediction error magnitudes are in native intensity levels.

Class breakdown MAE was 0.309 for Glioma, 1.561 for Meningioma and 0.976 for
Pituitary tumor. The highest-contrast training cluster had validation MAE 3.465
compared with 0.188 and 0.475 for the other clusters. Validation patches with
standard deviation ≥24 had MAE 2.459 versus 0.477 for the rest. These are
appearance strata and do not establish clinical effects. The 256×256
resolution stratum contained only 11 patches.

The checkpoint and logs stay under the ignored paths
`artifacts/checkpoints/day2/dual-main/best.pt` and
`artifacts/results/day2/dual-main/`. See the [architecture](cnn_architecture.md),
[preprocessing protocol](preprocessing_methodology.md), and [training protocol](training_protocol.md).

## Learning-rate sensitivity

| Run | Learning rate | Epochs | Training patches per epoch | Best integer MAE | Epoch wall seconds |
|---|---:|---:|---:|---:|---:|
| tune-1 | 0.0005 | 3 | 1,024 | 2.14100 | 13.54 |
| tune-2 | 0.0010 | 3 | 1,024 | 1.64976 | 13.62 |
| tune-3 | 0.0020 | 3 | 1,024 | 1.75131 | 19.57 |

The three controlled trials used identical validation patches and seed. The
lowest three-epoch MAE was at 0.001, the same learning rate used by the primary
run. This short sweep does not establish that value as a global optimum.

## Baselines

The dual model outperformed the best classical MAE by 5.20%. The fresh local-only
CNN achieved MAE 0.91718 after 20 epochs and outperformed the dual model by 2.08%
on the same validation patches. Its run took 243.22 seconds of epoch wall time
and peaked at 32.65 MiB of tensor allocations. Validation caching and wider
system load differed from the dual run, so epoch times do not isolate model
compute. See the [baseline comparisons](baseline_comparison.md).
The [branch ablation](ablation_study.md) compared all three architectures over
the first eight epochs. The context-only model reached MAE 1.17776. Thirteen
aggregate training PNGs and two SVG exports are in
`artifacts/figures/day2_training/`. Six medical-image examples remain in the
separate ignored private example directory.

## Verification and readiness

Fourteen tests passed. Ruff lint and format passed, pip found no broken
requirements, and the synchronized CUDA tensor/convolution test passed.
On synthetic 256, 307, 512 and 614 square covers, all three reloaded checkpoints
produced identical rounded integer outputs after changing only target pixels.
The smaller synthetic CPU/GPU comparison found no differences for these
checkpoints, without establishing cross-platform equivalence.

For the next controlled PEE experiment, the local-only model is the lead
candidate on the observed validation MAE, size and latency. Keep the dual and
classical variants as controls. Freeze the canonical full-cover inference
procedure and prove overflow handling, metadata recovery and exact round-trip
behavior before drawing reversible embedding conclusions. No Day 3 work was run.

The [research limitations](research_limitations.md) apply to every result. Dataset
permission remains owner-attested, patient-level independence is unverified, and
Day 2 evaluated no embedding or recovery protocol.
