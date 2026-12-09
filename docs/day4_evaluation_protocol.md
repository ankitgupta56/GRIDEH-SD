# Frozen independent evaluation protocol

Day 4 preserves the GRDH PNG v1 core. The primary method is classical median
with side-8 trained regions, policy uniform, thresholds (1, 1, disabled) and
HIA protected. The Day 3 A–I comparison definitions and thresholds are fixed
in the Day 4 YAML. The local and dual CNNs are research comparisons. The
class-aware local method tests the capacity-oriented trade-off.

The primary target is every approved test cover. To bound matched CNN compute,
the secondary cohort selects 12 covers per supplied class, with distinct
similarity groups, from the frozen manifest using seed 42 and the established
group-aware sampling code. Model and policy selection are complete before test
access. The evaluation does not fit or tune anything.

For each cover and requested rate, generate a deterministic seeded binary byte
prefix. Use the GRPL envelope with compression disabled. Methods share the same
content bytes at fixed rates. A maximum-size request is necessarily specific to
each method and is reported separately. Rejections count in acceptance
denominators. Requested rates are 0.01, 0.025, 0.05, 0.10, 0.15, 0.20,
0.25, 0.30, 0.40 and maximum user BPP. The explicit HIA-enabled ablation
uses 0.10 and maximum.

Each opened file must match its original Day 1 SHA-256. Every accepted request
is saved and reopened as a lossless PNG stream. The decode path may reuse
cached predictions and regions only after exact reference equality is checked.
It reads the reopened metadata and verifies exact equality of recovered cover
pixels, the serialized envelope and the original bytes. Check masked HIA
for all protected policies. Report source file size, encoded marked file size,
and the equivalent recovered PNG size under the same encoder.

The private frozen record fingerprints manifests, checkpoints, the region
asset, evaluation source, configuration and passing development results. An
access log records test image indices before reading their bytes. Completed
cover checkpoints are resumable only under the same frozen record. A critical
failure leaves completed cases and a marker for review. It blocks a silent
restart under a changed implementation.

Report acceptance and exact recovery separately. Compare quality on jointly
accepted matched cases. Use cover groups as the bootstrap unit and a
predetermined seed for 2,000 draws. Report conditional metrics and coverage
with every comparison. Held-out outcomes cannot change the primary selection.
