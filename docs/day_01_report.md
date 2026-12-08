# Day 1 report

**Status: COMPLETE.** The owner attested to checking licensing, privacy, research use,
academic publication, and split conditions and authorized local research use. This
attestation is not independent verification of the dataset terms or provenance.

| Task | Status | Evidence |
|---|---|---|
| GIT-01 | COMPLETE | Git initialized on main with ignore rules and reviewed scaffold. |
| GIT-02 | COMPLETE | Public repository under the verified ankitgupta56 account. |
| GIT-03 | COMPLETE | Initial commit 33fbcea9f4d8120dacd4908cf570286754dc1e8d matched the remote main hash. |
| DATA-01 | COMPLETE | Local inventory and integrity audit ran in 199.35 seconds. |
| DATA-02 | COMPLETE | Offline privacy review and logical cleaning retained 17,897 images. |
| DATA-03 | COMPLETE | Seed-42 group-aware manifests passed leakage and reproducibility checks. |

Public repository: <https://github.com/ankitgupta56/GRIDEH-SD>. Only reviewed project
files are published. Image files, private manifests and the local environment remain local.

## Integrity results

The audit discovered 19,230 files totaling 1,703,319,064 logical bytes. It decoded
19,226 valid 8-bit grayscale PNGs. There were zero invalid PNGs and four unsupported,
empty text files. The top-level class folders contain no PNGs. The image counts below
refer to historical folders and include duplicates.

| Class | Historical train | Historical val | Total |
|---|---:|---:|---:|
| Glioma | 6,301 | 286 | 6,587 |
| Meningioma | 5,951 | 270 | 6,221 |
| Pituitary tumor | 6,146 | 272 | 6,418 |
| Total | 18,398 | 828 | 19,226 |

Dimensions were 512×512 (15,359), 614×614 (3,755), 256×256 (96), and 307×307 (16).
The largest class has 1.06 times the image count of the smallest before deduplication.

| Exact hash method | Repeated groups | Occurrences beyond one per group | Groups spanning train and val | Conflicting-label groups |
|---|---:|---:|---:|---:|
| File SHA-256 | 796 | 979 | 8 | 14 |
| Decoded-pixel SHA-256 | 1,083 | 1,291 | 8 | 14 |

The two rows overlap and must not be summed. There are 312 repeated pixel groups with
multiple file encodings.

## Privacy review and logical cleaning

Offline OCR screened all 17,935 distinct decoded-pixel groups in 225.73 seconds.
It found no identifier-pattern matches and flagged 24 groups for text. All 25 images
in those groups were quarantined. A further 87 images in 14 conflicting-label groups
were quarantined. Relative to eligible representatives, 887 byte-identical copies
and 330 pixel-identical alternate encodings were excluded. With four unsupported
files, this reconciles to 1,333 exclusions and 17,897 eligible images. The largest
cleaned class has approximately 1.06 times the count of the smallest.

The pHash search returned 11,742 pairs. Secondary comparison classified 1,066 as
high-confidence, 123 as ambiguous, and 10,553 as rejected. There were 599 cross-label
pHash candidates across all categories. Both credible and ambiguous relationships
were kept together without deleting images. The grouped inventory had 17,127
components, including 720 non-singletons. The largest contained 30 images.
Preparation took 60.57 seconds, with 60.13 seconds through cleaning and grouping,
58.05 seconds of process CPU time, and 137.15 MiB peak working set.

## Seed-42 split

| Class | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| Glioma | 4,924 | 616 | 615 | 6,155 |
| Meningioma | 4,655 | 582 | 582 | 5,819 |
| Pituitary tumor | 4,739 | 592 | 592 | 5,923 |
| Total | 14,318 | 1,790 | 1,789 | 17,897 |
| Share | 80.0022% | 10.0017% | 9.9961% | 100% |

Every eligible path appears exactly once and no excluded path appears. Cross-split
path, byte hash, pixel hash, and group overlaps were zero. No high-confidence or
ambiguous candidate crossed a split. There were 3,532 cross-split pHash candidates
that failed secondary comparison. Repeating the assignment with reversed input
reproduced the manifest bytes. Patient-level leakage is **NOT VERIFIABLE**.

## Reproduction and verification

Use Python 3.13.7, PyTorch 2.14.1+cu130, and torchvision 0.29.1+cu130 from the
[environment setup guide](environment_setup.md). The CUDA smoke test ran on an RTX
4050 Laptop GPU. Run the local audit with `python -m scripts.audit_dataset` through the
project virtual environment. See [audit methodology](dataset_audit.md).

The full suite passed with nine tests, including synthetic checks for invalid files,
deduplication, quarantine, similarity, leakage and deterministic assignment. Ruff lint
and format checks passed. Pip found no broken requirements. The preparation run
reconciled raw paths, byte sizes and image hashes with the original audit.

The source, exact license, citation, patient identity and original provenance remain
independently unverified. Offline English OCR cannot rule out burned-in identifiers.
Hash and aligned similarity comparisons cannot establish patient independence.
See the [governance policy](data_governance.md) and
[cleaning and split methodology](dataset_preparation.md).

On Day 2, use only training data to fit preprocessing and reserve the independent
test manifest for final evaluation after research settings are frozen.
