# Day 4 report

**Day 4 complete.** Typed text, native image and reviewed synthetic report
payloads recovered exactly in all accepted development cases. The frozen
primary test method evaluated 100% of the approved split. Results do not
change the primary method or start Day 5.

| Task | Completed evidence |
|---|---|
| D4-INIT-01 | Matched Day 3 Git checkpoint, frozen manifests, assets, development input hashes and pre-existing tests. |
| D4-EVAL-01 | Recorded the private evaluation lock before opening any test image. |
| D4-RDH-01, D4-PAY-01 | Preserved GRDH PNG v1 and added a bounded GRPL typed envelope. |
| D4-TXT-01, D4-IMG-01 | Exact typed payload and cover recovery from verified PNG round trips. |
| D4-AI-01 | Validated offline fictional generation and content-bound approval. Optional Gemini transport tested with a mock. |
| D4-API-01 | Framework-neutral capacity, embed, extract and metadata services. |
| D4-TEST-01 | Accepted development requests passed exact recovery and preservation gates before test access. |
| D4-EVAL-02 | Full 1,789-cover primary test run and 36-cover matched comparisons. |
| D4-EXP-01, D4-EXP-02 | All A–I comparisons and independent class and region summaries. |
| D4-MET-01, D4-MET-02 | Pixel, file, envelope and metadata overhead plus distortion and exact recovery. |
| D4-STAT-01 | Group bootstrap, descriptive summaries and paired effects. |
| D4-VIS-01, D4-OUT-01 | 100 figures and panels, manifest, and private offline gallery. |
| D4-TEST-02 | 42 tests passed, plus lint, format, dependency and synchronized CUDA checks. |
| D4-CODE-01, D4-DOC-01, D4-GIT-01 | Reviewed source, configuration, tests and aggregate documentation published. |

## Typed development results

| Type | Attempts | Exact accepted | Capacity rejections | Maximum raw bytes | Maximum envelope bytes |
|---|---:|---:|---:|---:|---:|
| Text | 252 | 238 | 14 | 23,006 | 23,060 |
| Image | 384 | 286 | 98 | 262,144 | 16,485 |
| Offline synthetic report | 60 | 60 | 0 | 2,260 | 2,314 |

Maxima are independent of each other. The highest decoded image size
required lossless compression. No same-size cover-as-secret or other-MRI
secret request fit. The PNG outer metadata and its file overhead are
separate from the serialized typed payload.

## Independent results

The primary method accepted 16,599 of 17,890 requests on all 1,789 covers.
Across primary and matched requests, 19,032 of 20,482 were accepted. All
accepted requests recovered exactly, with zero mismatched pixels or bit
errors. References were preserved in all 19,032 accepted requests.
All 18,960 HIA-protected requests preserved HIA pixels. Among the 72
accepted HIA-enabled ablations, 28 modified HIA. All 1,450 rejections
were pixel-capacity rejections. There were no other test failures.

At requested 0.10 BPP, primary mean PSNR was 59.933 dB (group bootstrap
95% interval 59.898–59.968), SSIM 0.999010 and MSE 0.067063 across the
1,777 accepted requests. The mean maximum capacity was 0.400712 user BPP.
Median uniform remained the lowest-distortion method on the matched
cohort. Local class-aware had the greatest HIA-protected mean capacity.
The local CNN exceeded the dual CNN on both capacity and distortion in
each matched policy. This did not change the frozen primary configuration.

See [full results](independent_test_results.md), [matched comparisons](day4_predictor_comparison.md),
[class results](day4_classwise_analysis.md), [region results](day4_regionwise_analysis.md),
[statistics](day4_statistical_analysis.md), and [visualization index](day_04_figure_index.md).

The [Python services](day5_service_interface.md) are ready for backend and
frontend integration. The gallery and raw experiment records stay local.
Live Gemini generation, a pixel-only recovery bootstrap, and full-set
secondary-model evaluation were not performed. No clinical validity,
patient-level independence, cross-platform integer equality, authenticated
payloads, or robustness to PNG metadata loss is established. Dataset source
and license remain independently unverified, and OCR cannot guarantee
de-identification.
