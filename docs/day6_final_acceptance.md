# Day 6 final acceptance

**Complete.** The Render Free deployment is reachable at
[grideh-sd-demo.onrender.com](https://grideh-sd-demo.onrender.com).
Public HTTPS, independent exact recovery, browser and security regressions,
and GitHub Actions verification passed.

| Acceptance gate | Evidence |
|---|---|
| Frozen research integrity | All three split and three checkpoint fingerprints matched |
| Container and resource checks | Rebuilt image ran locally as UID 10001 and excluded private assets |
| Secure API policy and exact recovery | Passed local and hosted production smoke |
| Public HTTPS, browser and hosted recovery | HTTP redirects to HTTPS. Both hosted Chromium scenarios passed and all three procedural payloads recovered exactly |
| GitHub Actions | [Public demo verification passed](https://github.com/ankitgupta56/GRIDEH-SD/actions/runs/48509729662) for the deployed commit |
| Hosted performance | Endpoint timings, five warm health probes, and three concurrent probes recorded |

The deployed commit was `35f852d1219ec96e610b22f9f731973a12b94c3d`.
The Render instance type was Free. No paid service was initiated.
Hosted cold-start, platform CPU, and platform memory metrics were unavailable
in the verification run.

Day 7 is outside the current scope.
