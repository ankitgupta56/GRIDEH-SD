# Primary test class results

The frozen median-uniform primary method evaluated every approved held-out
cover. At requested user rate 0.10 BPP:

| Supplied class | Covers | Accepted | Mean maximum BPP | PSNR (dB) | SSIM | MSE | PNG metadata bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Glioma | 615 | 615 | 0.45215 | 60.065 | 0.999116 | 0.064774 | 2,030 |
| Meningioma | 582 | 579 | 0.37252 | 60.084 | 0.998864 | 0.064653 | 2,868 |
| Pituitary tumor | 592 | 583 | 0.37500 | 59.644 | 0.999045 | 0.071872 | 3,364 |

Capacity averages include all covers. The distortion and metadata averages
are conditional on acceptance. The full private numerical tables stratify
counts, quantiles and quality by method, rate and class. Class differences
are associations in this dataset and may include acquisition differences.
