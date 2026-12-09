# Day 5 final acceptance

**Partial.** The gallery, local application, and performance work passed
verification. After confirming ignored, untracked credential configuration,
one authorized live generation attempt returned HTTP 502 with
`REPORT_PROVIDER`. The application had no usable report to verify.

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
| Live Gemini provider | One authorized attempt returned HTTP 502. No report was available for schema validation, review, approval, capacity, embedding or exact recovery. Mocked cases passed |
| Performance | Initial JavaScript fell from 834.48 kB to 315.83 kB. Plotly is lazy-loaded |
| Test suites | 56 Python, 3 frontend unit and 11 Chromium tests passed, zero failures or skips |
| Dependencies and build | pip check, Ruff, TypeScript, ESLint and production build passed |
| Screenshots | 19 completion captures under the ignored artifacts directory |

Machine-readable evidence is in `artifacts/results/day5/completion/`.
The live attempt record is in `gemini-live/verification.json` within that
directory. The application did not expose the underlying provider status
or transport failure. Another live request requires separate authorization.
The application and synthetic demo were tested on the local loopback
profiles. Day 6 and public deployment were outside this pass.
