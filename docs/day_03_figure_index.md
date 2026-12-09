# Day 3 figures

The 27 aggregate PNGs and three selected SVGs are saved under
`artifacts/figures/day3/`. The generated JSON figure index is
`artifacts/results/day3/figure_index.json`. Aggregate charts include:

| Family | IDs |
|---|---|
| Region fit and coverage | region_proportions, region_class_proportions, training_cluster_counts, cluster_centroids, geometry_silhouette, geometry_stability |
| Region prediction and embedding | region_prediction_error, region_allocation, region_modifications, region_distortion, region_safe_counts |
| Rate and runtime curves | rate_psnr, rate_ssim, rate_mse, rate_metadata_png_bytes, rate_accepted, rate_embed_seconds, rate_extract_seconds |
| Capacity and robustness | max_capacity, max_metadata, max_compression, max_overhead_bpp, hia_preservation, exact_recovery, maximum_rejection |
| Policy trade-offs | threshold_capacity, pareto |

Private validation examples under `private_examples/` show original pixels,
reference mask, colored computational regions, prediction, error, changed
locations, stego, distortion, recovery and recovery difference. Synthetic
examples are under `synthetic/`. Generated assets stay ignored by Git.
