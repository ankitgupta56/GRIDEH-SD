# Day 5 testing report

Verified on 10 December 2026 using local loopback services. The browser
workflows use procedural inputs and previously computed research aggregates.

| Check | Result |
|---|---|
| Existing research preflight | 42 passed |
| Full Python suite | 47 passed, including five new API tests |
| Frontend unit tests | 3 passed |
| Playwright Chromium | 8 passed, 0 skipped, 31.1 seconds |
| All six predictors through the local API | Exact synthetic cover and text recovery |
| TypeScript, ESLint and production build | Passed |
| Pinned API dependency audit and npm audit | 0 known vulnerabilities reported in each |
| Local and demo Windows launchers | HTTP readiness and managed shutdown verified for both |

Browser coverage includes Unicode text, RGB image and fictional report round
trips, approval, malformed and oversized input rejection, computed region
maps, real dual CNN inference, native PNG upload, keyboard navigation, both
themes, desktop, tablet and mobile viewports, and chart PNG download. API checks also cover
session isolation, expiry, invalid options, origin checks and independent
cover and image payload comparison.

Machine-readable results are kept locally in `artifacts/results/day5/`.
The synthetic screenshot manifest is in that directory and the PNGs are
in `artifacts/figures/day5/`. The production build reports a chunk-size
warning for chart libraries, including the lazy-loaded Plotly bundle.
Python reports an upstream TestClient deprecation warning.

Browser execution covered Chromium. Live Gemini requires a separately
configured key and explicit consent. The offline provider and demo
provider restriction were exercised.

## Final completion pass

| Check | Result |
|---|---|
| Python | 56 passed, 0 failed, 0 skipped |
| Frontend unit | 3 passed, 0 failed, 0 skipped |
| Chromium | 11 passed, 0 failed, 0 skipped, 28.2 seconds |
| Ruff lint and format, pip check | Passed |
| TypeScript, ESLint and production build | Passed |
| Full-size gallery API | 228 verified local PNG responses and 201 verified demo PNG responses, including 12 procedural panels in each profile |
| Predictor sweep | All six predictors recovered synthetic text and cover exactly |

New tests cover profile restrictions, checksum enforcement, containment,
missing files, thumbnails, figure navigation, fullscreen, downloads,
computational region terminology, mock provider failures and chart exports.
The final machine-readable reports are under
`artifacts/results/day5/completion/`.

The subsequent single authorized live Gemini test returned HTTP 502
(`REPORT_PROVIDER`). The app exposed no underlying provider status or
transport details. Since generation returned no report, the remaining
live-report steps were not run. The offline report round trip remains
verified. See `gemini-live/verification.json` under the completion results.

## Authorized Gemini follow-up

One request using `gemini-3.5-flash-lite` returned HTTP 200. After schema
and disclaimer validation and the user's explicit approval, the report
was embedded in a 320 × 320 procedural cover and extracted.

| Measurement | Value |
|---|---:|
| Recovered cover pixel mismatches | 0 / 102,400 |
| Recovered report bit errors and bit error rate | 0 / 3,912 and 0 |
| Stego PSNR, SSIM, MSE versus original | 66.059 dB, 0.999804, 0.016113 |
| Recovered cover PSNR, SSIM, MSE versus original | Infinite, 1.000000, 0 |
| Capacity | 421 / 6,315 bytes (6.67%) |
| Generation | 1,494.73 ms |
| Approval, capacity, embedding, extraction | 4.38, 18.96, 37.75, 38.11 ms |
| Sum of measured API operations, excluding review wait | 1,593.93 ms |

The final regression run passed 62 Python, 3 frontend unit, and 11 Chromium
tests. Ruff, pip check, ESLint, TypeScript, and the production build passed.
The live workflow evidence is in
`artifacts/results/day5/completion/gemini-live-followup/`.
