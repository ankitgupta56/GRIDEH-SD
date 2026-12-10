# GRIDEH-SD

GRIDEH-SD is a research software project for investigating reversible data hiding (RDH) in medical images using multi-branch convolutional neural networks and class-aware spatial-domain embedding.

## Live synthetic demo

Try the [GRIDEH-SD demo](https://grideh-sd-demo.onrender.com) on Render Free.
The same-origin Docker service runs a CPU-only synthetic profile behind
Nginx. It supports Unicode text, procedural RGB secrets, offline fictional
reports, computational region maps, and reviewed research dashboards.
The hosted smoke test independently recovered all 102,400 cover pixels
for each fixture and recorded zero report, text, and image bit errors.

The public service disables arbitrary PNG uploads, CNN inference, Gemini,
and private historical assets. Recovery requires preserving the PNG
metadata. Computational regions have no validated role in tumour
segmentation, and the dataset does not establish patient-level independence.
See the [deployment report](docs/day_06_report.md) and
[private local research setup](docs/local_setup.md).

## Project status

Day 1 is complete. The Windows CUDA environment, read-only audit, logical cleaning, and
reproducible group-aware splits are implemented. Of 19,226 valid PNGs, 17,897 were eligible
after cleaning. The private manifests assign 14,318 images to training, 1,790 to validation,
and 1,789 to testing. Patient-level independence remains unverified. Modeling, RDH, and the
application remain planned. See the [Day 1 report](docs/day_01_report.md) for verified
results and limitations.

No research results or performance claims are available at this stage.

## Planned objectives

- Audit and clean medical MRI datasets, detect duplicates, and reduce leakage risk.
- Produce reproducible 80:10:10 train, validation, and test splits, using patient-level separation where reliable identifiers permit it.
- Explore and preprocess image data for reproducible experiments.
- Train and independently evaluate a dual-branch CNN for pixel prediction.
- Investigate prediction error expansion (PEE), adaptive thresholds, and class-aware spatial-domain embedding.
- Support reversible text payloads, generated synthetic medical reports, user-entered text, and lossless image payloads when measured capacity permits.
- Recover cover-image pixels and embedded payloads exactly, subject to future implementation and validation.
- Evaluate MSE, PSNR, SSIM, embedding capacity, bits per pixel, execution time, and recovery accuracy without fabricating results.
- Provide a FastAPI backend, a React/TypeScript research dashboard, automated tests, documentation, containers, and public deployment.

## Proposed architecture

```text
configs/                 Experiment and application configuration
data/                    Local raw, interim, processed, and split data (ignored)
notebooks/               Exploratory research notebooks
src/grideh/              Installable Python research package
  data/                  Dataset ingestion, auditing, and split logic
  preprocessing/         Image preprocessing transforms
  features/              Feature construction
  models/                Planned model definitions
  training/              Planned training and tuning workflows
  evaluation/            Independent evaluation workflows
  rdh/                   Planned reversible data-hiding algorithms
  payloads/              Planned payload encoding and decoding
  metrics/               Research metrics
  utils/                 Shared utilities
scripts/                 Reproducible command-line entry points
experiments/             Experiment definitions and metadata
artifacts/               Generated checkpoints, logs, figures, and results (ignored)
backend/                 Planned FastAPI application
frontend/                Planned React and TypeScript application
tests/                   Unit, integration, and regression tests
docs/                    Research and engineering documentation
deployment/              Planned container and deployment definitions
.github/workflows/        Planned CI workflows
```

The `src` layout keeps importable research code separate from notebooks, scripts, tests, and generated outputs. Data and generated artifacts are separated by lifecycle so they can be governed and reproduced without being committed to source control.

## Data and safety policy

Use the existing local dataset at `data/raw/New folder (6)/` as the sole dataset input. Treat the raw images as read-only and write derived files outside `data/raw/`. Verify counts, class distributions, image dimensions, and data quality during the dedicated dataset audit. Create the reproducible 80:10:10 split only after duplicate detection and leakage checks.

Keep raw data and generated medical images out of the public repository. Store generated medical images under the ignored `artifacts/results/` directory.

Datasets, medical images, model weights, generated artifacts, credentials, and environment files are excluded from version control by default. Only data that is properly authorized and appropriately de-identified should ever be used. Secret images must not be silently resized or compressed with lossy methods.

## Development roadmap

Develop all components independently in this workspace. The previous project at `D:\grideh` is out of scope for access, inspection, and reuse. Train the planned CNN from randomly initialized weights and produce every research metric and experimental result through fresh execution.

Work proceeds as separately approved tasks. Likely next phases include project metadata and reproducibility conventions, dataset governance and auditing, preprocessing, model research, RDH implementation, evaluation, application development, testing, and deployment. These phases remain planned.

## Licensing

No open-source license has been assigned. Licensing must be reviewed before public distribution or reuse terms are stated.

## Day 2 research

The training-only EDA analyzed 14,318 images with a group-aware texture and frequency
sample of 360. On 1.89 million fixed validation targets, the fresh dual-branch
model reached integer MAE 0.937, the local-only CNN 0.917, and the classical
reference median 0.988. See the [Day 2 report](docs/day_02_report.md) and
[EDA report](docs/eda_report.md). These validation experiments did not open
test images or perform reversible embedding.

## Day 3 research

The GRDH PNG protocol recovered the original pixel array and payload bytes
from all 1,176 accepted validation embeddings. Another 24 requests were
rejected for capacity. The recovery map is carried in PNG metadata. The
[Day 3 report](docs/day_03_report.md) describes the matched comparisons,
measured overhead, frozen policy and limitations.
