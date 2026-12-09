# Exploratory texture clustering

K-Means minimizes the within-cluster squared Euclidean distance
`Σᵢ ||zᵢ − μ[label(i)]||²`. The input features are training image intensity mean,
standard deviation, entropy, foreground occupancy, robust contrast, Laplacian
variance, and border mean. Median imputation and unit-variance scaling are fit
on training features. The runner rejects constant features.

The sweep covers k=2 to 10 with ten initializations per fit. The silhouette
coefficient is `(b − a) / max(a, b)`, where `a` is mean within-cluster distance
and `b` is the smallest mean distance to another cluster. Estimate it with a
fixed uniform sample of up to 1,500 training images. Davies–Bouldin,
Calinski–Harabasz, inertia, occupancy and adjusted Rand agreement between seeds
42 and 43 are secondary diagnostics. Select the highest silhouette after excluding
solutions with any cluster under 3% share, using stability to break a tie.

These offline features can depend on target pixels. Cluster labels describe
image appearance and cannot be supplied to a decoder without an independently
reproducible design or explicitly accounted side information.

## Results

The sweep took 9.71 seconds. The selected k=3 had silhouette 0.5700,
Davies–Bouldin 0.6595, Calinski–Harabasz 14,766.75 and adjusted Rand agreement
1.0 between the two tested seeds. The k=2 silhouette was 0.5646.

| Cluster | Images | Mean intensity | Mean classical MAE | Gross safe BPP at t=3 |
|---|---:|---:|---:|---:|
| 0 | 2,106 | 8.76 | 0.175 | 0.4922 |
| 1 | 9,834 | 51.49 | 0.645 | 0.4834 |
| 2 | 2,378 | 118.91 | 3.934 | 0.3405 |

Cluster 2 contains only Meningioma and Pituitary tumor labels and has much greater
average contrast and Laplacian variance. This illustrates confounding between
appearance, class and predictability. The seven features and selected sample
define the clustering result.
