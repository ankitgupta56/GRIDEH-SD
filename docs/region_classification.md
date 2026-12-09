# Reference-invariant embedding-interest regions

Blocks use native cover coordinates and may be partial at an image boundary.
For each region, the classifier receives the population standard deviation of
even-parity samples, mean absolute diagonal difference between same-block
even-parity neighbors, and even-parity occupancy above intensity 8. Empty
or insufficient reference samples give deterministic zeros for unavailable
statistics.

Fit a new standard scaler and three-center K-Means for each of the 8, 16, and
32 pixel block sizes. Each fit uses 5,760 blocks from 180 training images,
at most one image per similarity group and 32 blocks per image. The image
sample is balanced across classes. Seeds 42 and 43 measure fit stability.
Twenty initializations are used for each K-Means fit. Day 2 full-cover
clustering is separate from this classifier.

Order the centroids by the sum of standardized reference standard deviation
and standardized diagonal absolute difference. The sorted classes are LIA,
MIA and HIA. Assignment chooses the nearest Euclidean centroid in standardized
space, with the first ordered centroid winning ties. These are computational
interest regions and have no established clinical or anatomical meaning.

| Side | Training silhouette | Two-seed adjusted Rand index | LIA / MIA / HIA sampled blocks |
|---:|---:|---:|---|
| 8 | 0.7330 | 1.0000 | 764 / 4,320 / 676 |
| 16 | 0.7051 | 0.9931 | 750 / 4,111 / 899 |
| 32 | 0.6698 | 1.0000 | 783 / 3,834 / 1,143 |

The validation probe selected 8-pixel blocks. Identical references imply
identical features, labels and traversal in the frozen environment. Reference
invariance and canonical prediction were checked on synthetic target
perturbations at five shapes, and region assignments were checked again
for every accepted validation round trip.
