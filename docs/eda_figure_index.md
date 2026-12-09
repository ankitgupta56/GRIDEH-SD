# Day 2 exploratory figure index

Files are PNGs under the ignored `artifacts/figures/eda/` directory. The full
machine-readable list of core figure IDs and sample counts is in the ignored
`artifacts/results/eda/summary.json`. All charts below use training data.

| Figure IDs | Images | Finding and relevance | Limitation |
|---|---:|---|---|
| `class_composition`, `group_sizes` | 14,318 | Three labels have similar counts. The sample represents 13,548 similarity groups, fewer than the image count. | Groups do not identify patients. |
| `distribution_width`, `distribution_height`, `distribution_pixels`, `distribution_bytes`, `scatter_pixels_bytes` | 14,318 | Four sizes occur and 512×512 dominates. File sizes vary within sizes, so byte count and pixel count are distinct. | PNG byte size also reflects encoding. |
| `distribution_sharpness`, `distribution_contrast`, `distribution_foreground`, `distribution_border_mean` | 14,318 | Sharpness generated the most three-IQR flags. Compare potential predictors of residual magnitude. | Flags are descriptive, not evidence of defect. |
| `distribution_mean`, `distribution_median`, `distribution_std`, `distribution_entropy`, `distribution_skewness`, `distribution_kurtosis`, `distribution_zero`, `distribution_saturated` | 14,318 | Mean intensity and entropy differ by class. Glioma has the lowest means for both. | Magnitudes are uncalibrated file intensities. |
| `histogram_intensity`, `histogram_foreground`, `histogram_intensity_cdf` | 14,318 | Aggregate histograms show intensity and background differences. | Larger covers receive more weight. |
| `scatter_contrast_entropy`, `scatter_foreground_entropy`, `scatter_entropy_mean_safe_bpp_3` | 14,318 | Intensity spread and foreground context provide complementary descriptions of candidate capacity. | Associations are exploratory and confounded. |
| `distribution_glcm_contrast`, `distribution_glcm_homogeneity`, `distribution_lbp_entropy`, `distribution_edge_density`, `distribution_gradient_mean`, `distribution_local_variance_7`, `distribution_corr_h` | 360 | High adjacency correlation coexists with distinct average edge densities. | One seeded, class-balanced subset. |
| `distribution_high_frequency`, `distribution_spectral_entropy`, `radial_spectra`, `scatter_high_frequency_mean_mae` | 360 | Meningioma shows the highest mean high-band fraction in the subset. | Native spectral bands describe pixels rather than physical spatial frequency. |
| `distribution_mean_mae`, `rdh_mean_error`, `rdh_median_error`, `rdh_directional_error`, `scatter_local_variance_7_mean_safe_bpp_3` | 14,318, except the last plot uses 360 | Median prediction gives the lowest image-weighted MAE of the three classical rules in each class. | Whole-cover interiors differ from validation patches. |
| `rdh_threshold_safe_bpp`, `rdh_threshold_risk`, `rdh_threshold_near` | 14,318 | Threshold curves separate near-zero concentration from safe candidate yield. | Gross candidate rates omit metadata and recovery overhead. |
| `pca_variance`, `correlation_pearson`, `correlation_spearman` | 14,318 | These plots expose redundancy and changes between linear and rank associations. | Standardized features and selected descriptors define the result. |
| `cluster_inertia`, `cluster_silhouette`, `cluster_davies_bouldin`, `cluster_stability_ari`, `cluster_pca` | 14,318, with 1,500 for silhouette | k=3 has the highest eligible sampled silhouette and its smallest cluster contains 14.7% of the images. | The fixed feature set and similarity structure shape the result. |
| `cluster_occupancy`, `cluster_class_mix`, `cluster_rdh`, `cluster_centers` | 14,318 | The highest-contrast cluster has no Glioma-label images and the lowest mean provisional safe BPP. | Clustering and labels can share acquisition confounds. |

Individual examples stay under `artifacts/figures/private_examples/` and may
contain original image content. They are excluded from the public repository.
