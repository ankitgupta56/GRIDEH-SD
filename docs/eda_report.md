# Training-only exploratory analysis

The streaming pass analyzed all 14,318 training images in 718.72 seconds including
pre-flight byte verification and plotting. The cache contains 163 numeric columns,
including composition fields, repeated threshold diagnostics and sampled descriptors.
The expensive texture and frequency analyses used 360 images, with 120 per class
and no repeated similarity group across the sample. Seed 42 determined selection.

The training set contains 13,548 similarity groups. Glioma accounts for 4,924
images, Meningioma for 4,655 and Pituitary tumor for 4,739. The resolution counts
are 11,265 at 512×512, 2,976 at 614×614, 63 at 256×256 and 14 at 307×307. Group
assignment incorporated 644 images from the historical validation folder.
Of the similarity groups, 12,828 are singletons, 720 are multi-image groups and
the largest has 30 images. The maximum-to-minimum class count ratio is 1.058.

| Class | Mean intensity | Entropy (bits) | Laplacian variance | Mean-predictor MAE | Safe candidate BPP at t=3 |
|---|---:|---:|---:|---:|---:|
| Glioma | 41.658 | 4.357 | 13.179 | 0.433 | 0.4910 |
| Meningioma | 65.264 | 4.986 | 379.059 | 1.696 | 0.4387 |
| Pituitary tumor | 63.006 | 5.348 | 156.399 | 1.275 | 0.4517 |

These are image-weighted averages. The high average Laplacian variance for
Meningioma warrants attention to its skewed distribution and acquisition confounding.
Three-IQR fences flagged 2,815 sharpness values, 1,712 contrast values, 1,513
foreground-occupancy values and 260 intensity standard deviations. Flags can
overlap and were not used as additional exclusions.
There were no constant images. There were 221 with standard deviation below
one intensity level, 469 with less than 1% foreground, and 111 with more than
half their pixels exactly zero. There were 1,217 images with mean intensity
below 10 and none with mean above 245 or more than 1% of pixels at 255.

In the sampled texture and frequency analyses, horizontal correlation means
were 0.9877, 0.9869 and 0.9859 in table order. Mean Sobel edge densities were
4.46%, 14.69% and 13.02%. Mean high-band power fractions above 0.25 cycles per
pixel were 0.003876, 0.006365 and 0.002855. Edge density and high-band power
measure different properties. These differences motivate validation strata
without establishing diagnostic meaning or acquisition equivalence.

The four-neighbor median had the smallest image-weighted MAE among the tested
classical predictors in each class: 0.388, 1.352 and 1.081. The provisional gross
candidate rates use only the defined bit-expansion bound. They omit all overhead
and do not demonstrate embedding, net capacity or recovery.
At threshold three, mean gross safe candidate BPP was 0.4610, 0.4702 and
0.4693 for mean, median and directional predictors. The corresponding unsafe
fractions among all interior target locations were 0.176%, 0.109% and 0.106%.

The core pass produced 41 aggregate PNGs. The modular runners write private
per-image features and quality flags plus aggregate arrays, correlations and
class summaries under `artifacts/results/eda/`. See the
[figure index](eda_figure_index.md) and [feature definitions](feature_engineering.md).
