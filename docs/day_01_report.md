# Day 1 report

**Status: PARTIAL.** Git initialization, public scaffold publication, and the local
integrity audit are complete. Dataset cleaning and splitting require verified permission
for research use and appropriate privacy review.

| Task | Status | Evidence |
|---|---|---|
| GIT-01 | COMPLETE | Git initialized on main with ignore rules and reviewed scaffold. |
| GIT-02 | COMPLETE | Public repository under the verified ankitgupta56 account. |
| GIT-03 | COMPLETE | Initial commit 33fbcea9f4d8120dacd4908cf570286754dc1e8d matched the remote main hash. |
| DATA-01 | COMPLETE | Local inventory and integrity audit ran in 199.35 seconds. |
| DATA-02 | BLOCKED | Audit measured exact overlap. Near-duplicate search, grouping and cleaning await authorization. |
| DATA-03 | BLOCKED | Split generation requires an authorized and cleaned inventory. |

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
multiple file encodings. No clean count, exclusions from a clean manifest, or split
distributions are available. Patient-level leakage is **NOT VERIFIABLE**. New-split
leakage and reproducibility checks await an actual split.

## Reproduction and verification

Use Python 3.13.7, PyTorch 2.14.1+cu130, and torchvision 0.29.1+cu130 from the
[environment setup guide](environment_setup.md). The CUDA smoke test ran on an RTX
4050 Laptop GPU. Run the local audit with `python -m scripts.audit_dataset` through the
project virtual environment. See [audit methodology](dataset_audit.md).

The full suite passed with three tests, including a synthetic fixture for corrupt files
and exact-overlap detection. Ruff lint and format checks passed, pip found no broken
requirements, and the inventory reconciled with the aggregate and exception counts.

The local audit established neither the dataset source and license nor permission for
research use. Pillow reported no decoder metadata in the audited PNGs. That does not
resolve patient identity or rule out burned-in identifiers. Perceptual hashes were
recorded locally, without asserting near-duplicate or patient relationships.

Close the data-use and privacy prerequisites, finish Day 1 cleaning, and verify an
80:10:10 split before starting Day 2.
