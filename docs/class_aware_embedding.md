# Embedding policies

The user or dataset supplies the class label. The protocol does not infer a
diagnosis. An unrecognized label uses the unknown-class fallback. The encoder
records the effective thresholds, class and policy in recoverable per-image
metadata.

Uniform policy gives LIA and MIA the same threshold. Region-aware policy uses
base threshold t for LIA and max(0,t−2) for MIA. Class-aware policy adds an
exploratory class offset to the LIA threshold, clipped to [0,8]. Glioma uses
+1, Meningioma −1, and Pituitary tumor and unknown use zero. The negative
offset also reduces the MIA threshold. These offsets are experimental
configurations for comparison, with no clinical interpretation.

HIA is disabled in all primary matched comparisons. An explicitly labeled
ablation enables HIA at the base threshold and measures the preservation
trade-off separately. Within eligible odd-parity interior locations, the
traversal visits LIA first, MIA second and HIA last, using row-major order
within each category. Thresholds do not change the underlying traversal
except when a region is disabled.

The selection procedure compares acceptance first at requested 0.10 BPP,
then mean MSE and metadata size on accepted validation cases. It evaluates
three geometries and base thresholds 0, 1, 2, 3, 4, 5 and 8.
