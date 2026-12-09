# Day 5 final acceptance

**Complete.** The gallery, local application, performance and security checks,
and live Gemini round trip passed verification. The initial authorized
attempt returned HTTP 502 with `REPORT_PROVIDER`. One separately authorized
request using `gemini-3.5-flash-lite` returned HTTP 200 and produced a valid
fictional report.

| Requirement | Verification |
|---|---|
| Application routes | All 15 pages exercised in Chromium |
| Interactive gallery | 79 aggregate chart entries, with browser-verified PNG and CSV downloads |
| Historical gallery | 216 historical PNGs, with browse, search, filters, thumbnails, fullscreen, download and missing-file handling |
| Privacy boundary | 189 historical aggregate or synthetic PNGs in both profiles, 27 local-only screenshots, medical example images withheld |
| Computational region gallery | 12 synthetic panels. Recovered cover identical to original and difference map all zero |
| Inference and recovery | All six predictors passed exact synthetic text and cover recovery. Chromium verified real Dual-Branch CNN inference |
| Other recovered payloads | RGB PNG and approved fictional report workflows passed |
| Offline report provider | Browser generation, review, approval, embedding and extraction passed |
| Live Gemini provider | Schema and synthetic disclaimer validated. The user explicitly approved the exact report. Capacity, embedding, extraction and independent exact recovery passed |
| Performance | Initial JavaScript fell from 834.48 kB to 315.83 kB. Plotly is lazy-loaded |
| Test suites | 62 Python, 3 frontend unit and 11 Chromium tests passed, zero failures or skips |
| Dependencies and build | pip check, Ruff, TypeScript, ESLint and production build passed |
| Screenshots | 19 completion captures plus two Chromium evidence renders for the live report and recovery under the ignored artifacts directory |

Machine-readable evidence is in `artifacts/results/day5/completion/`.
The initial failure and subsequent success are recorded separately in
`gemini-live/verification.json` and `gemini-live-followup/verification.json`.
The approved report recovered with zero bit errors across 489 bytes.
The recovered procedural cover matched all 102,400 pixels. The report
envelope used 421 of 6,315 available bytes (6.67%).
The application and synthetic demo were tested on the local loopback
profiles. Day 6 and public deployment were outside this pass.
