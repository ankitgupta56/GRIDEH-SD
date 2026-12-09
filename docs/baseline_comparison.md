# Fixed-validation predictor comparison

All rows use the same 1,893,820 odd-parity interior targets from one fixed 48×48
patch for each of the 1,790 validation images. The classical rules see the same four
cardinal reference neighbors. Errors are signed original minus clipped, quantized
prediction. The safe fraction counts targets for which `|e| ≤ 3` and both
hypothetical expanded bit values fit the cover range.

| Predictor | MAE | MSE | RMSE | Exact | Within 1 | Safe fraction at t=3 | Error entropy |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reference mean | 1.17769 | 12.31173 | 3.50881 | 55.77% | 82.38% | 92.61% | 2.39474 |
| Reference median | 0.98805 | 11.53008 | 3.39560 | 60.07% | 85.42% | 94.35% | 2.15255 |
| Directional reference mean | 1.02419 | 12.67015 | 3.55952 | 59.50% | 84.93% | 94.15% | 2.18616 |
| Dual branch | 0.93665 | 10.12236 | 3.18157 | 61.40% | 87.53% | 94.65% | 2.09010 |
| Local-only CNN | 0.91718 | 9.95515 | 3.15518 | 61.83% | 88.03% | 94.78% | 2.05936 |

The dual branch reduced MAE by 5.20% relative to the best classical MAE (median)
and increased the hypothetical safe target fraction by 0.30 percentage points.
These are validation results and theoretical candidate fractions, with no
embedded payload, metadata accounting or recovery evidence.

The local-only CNN gave the best MAE after the matched 20-epoch budget. It
reduced MAE by 2.08% relative to the dual branch, used 1,705 rather than 3,385
parameters, and had a 0.13 percentage point higher safe target fraction.
The dual-branch architecture did not improve this checkpoint comparison.

## Synchronized CUDA microbenchmark

Each measurement averaged 50 post-warmup iterations on the same resident
64 × 48 × 48 validation batch. Latency excludes file decode and host-to-device
transfer. Memory is incremental PyTorch-allocated memory above the loaded
batch and model, with driver overhead excluded.

| Predictor | Parameters | Milliseconds per batch | Incremental MiB |
|---|---:|---:|---:|
| Reference mean | 0 | 0.220 | 1.97 |
| Reference median | 0 | 0.796 | 8.16 |
| Directional reference mean | 0 | 0.511 | 2.40 |
| Dual branch | 3,385 | 1.597 | 42.06 |
| Local-only CNN | 1,705 | 1.223 | 28.56 |
| Context-only CNN | 1,705 | 0.863 | 28.56 |
