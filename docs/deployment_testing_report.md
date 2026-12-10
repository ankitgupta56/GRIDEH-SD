# Day 6 deployment verification

The resumed image passed the same-origin HTTP smoke check through Nginx.
The workstation suite passed 65 Python and three frontend unit tests.
Ruff, dependency compatibility, ESLint, TypeScript, the production build,
and the npm dependency audit passed. Python emitted the known upstream
TestClient deprecation warning.

| Procedural fixture | Recovered cover pixel errors | Payload bit errors |
|---|---:|---:|
| Unicode text | 0 / 102,400 | 0 / 392 |
| RGB image | 0 / 102,400 | 0 / 13,824 |
| Offline fictional report | 0 / 102,400 | 0 / 4,912 |

The independent comparisons checked every byte or pixel after extraction.
All recovered covers had MSE zero, SSIM one and infinite PSNR. The checks
used the frozen research software and existing procedural assets. No
independent MRI image was opened. Results are in
`artifacts/results/day6/rebuilt-local-smoke.json`.

Both production Chromium scenarios passed in 25.4 seconds through a
loopback TLS proxy. They covered the three embedding and recovery paths,
capacity rejection, all fifteen pages, both themes, responsive navigation,
chart downloads and computational region figures. This exercised the
actual Nginx CSP and Secure-cookie behavior. The test certificate was
local only. Public HTTPS verification remains separate.

The subsequent shutdown-focused image also passed exact-recovery smoke.
Its stop returned exit code zero, and Uvicorn logged application shutdown
completion. That run is stored as `artifacts/results/day6/final-local-smoke.json`.

To run the earlier browser workflows while keeping Day 6 evidence
separate, set these variables from `frontend` before `npm.cmd run e2e`.

```powershell
$env:GRIDEH_BROWSER_RESULTS = '../artifacts/results/day6/testing/research-browser'
$env:GRIDEH_BROWSER_SCREENSHOTS = '../artifacts/figures/day6/screenshots/research-regression'
```

The redirected regression run passed all eleven scenarios in 44.0 seconds,
including synthetic input through the real local Dual-Branch CNN. It wrote
its report and screenshots only to the configured Day 6 directories.

The Render HTTPS API passed the same production smoke checks. The
three procedural fixtures each recovered with the exact cover and payload
counts in the table above. The HTTPS run tested cross-origin rejection,
oversized request rejection, session isolation, and disabled Gemini, CNN
and arbitrary-upload features. The result is saved as
`artifacts/results/day6/deployment/public-smoke.json`.

Both hosted Chromium scenarios passed in 49.8 seconds. The initial hosted
run passed round-trip recovery but exceeded the gallery image deadline.
The rerun gave the hosted figure time to decode and independently checked
its native width. Its browser report and 27 screenshots are stored in the
hosted evidence directories.
