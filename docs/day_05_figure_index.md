# Day 5 figure index

Chromium captured 27 application screenshots. They are local files under
`artifacts/figures/day5/`. The manifest, including captured dimensions, is
`artifacts/results/day5/screenshot-manifest.json`.

| Coverage | PNG basenames |
|---|---|
| Landing and overview | landing, light-landing, overview, tablet-overview |
| Text | text-exact, text-extracted, native-upload-verified |
| Image | image-embedded, image-recovered |
| Reports | report-reviewed, report-extracted |
| Validation | capacity, capacity-rejected, corrupt-rejected |
| Analysis and models | computed-regions, bounded-intensity-surface, models, dual-cnn-recovery |
| Research | dataset, training, evaluation, gallery, methods |
| Modes and responsive layout | public-demo, settings, mobile-navigation, mobile-text |

The application inputs are synthetic. Research dashboard captures use
reviewed aggregates from Days 2–4.

## Completion captures

The 19 new captures are under `artifacts/figures/day5/completion/`. They
cover historical EDA and training, Day 3 RDH, Day 4 image quality, gallery
filters, fullscreen and download, file errors, chart exports, the region
legend and procedural recovery, responsive layouts, themes, offline report
review and extraction, and exact Unicode recovery. The new manifest is
`artifacts/results/day5/completion/screenshot-manifest.json`.

The `gemini-live-followup/` subdirectory contains two Chromium evidence
renders. One displays the validated report presented for review. The other
shows the actual original, stego, and recovered procedural images alongside
the measured recovery metrics.
