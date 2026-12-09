# Exploratory statistical analysis

The runner writes class summaries and Pearson and Spearman correlation matrices
from cached training features. Pearson describes linear association and Spearman
describes monotonic rank association. Complete pairs are used for each feature
pair. PCA standardizes features using the training sample only. Scaling and PCA
do not use validation or test data.

For selected class contrasts, the unit of analysis is the median within an
established single-label similarity group. Mixed-label groups are excluded from
these comparisons only. Kruskal–Wallis tests compare group-level rank
distributions. Pairwise Mann–Whitney tests report rank-biserial effect sizes
`2U/(n₁n₂)−1`, median differences, and percentile intervals from 250 group
bootstrap draws. Holm adjustment is applied separately to omnibus and pairwise
p-value families. The intervals are exploratory and are not family-wise adjusted.

Similarity groups do not establish independent patients. These results describe
this dataset and cannot support diagnostic or confirmatory clinical inference.

The comparison used 13,545 single-label similarity groups and omitted three
mixed-label groups from inference. The largest absolute rank-biserial effect
among the selected comparisons was Glioma versus Pituitary tumor entropy
(−0.537, median difference −1.134 bits). The numerical p-value underflowed
in the software output. The effect is descriptive and may reflect source,
acquisition, background or preprocessing differences.
