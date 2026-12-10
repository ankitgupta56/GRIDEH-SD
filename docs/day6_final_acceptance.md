# Day 6 final acceptance

**Partial.** The production-profile container and exact procedural recovery
passed local smoke checks. A public deployment is mandatory and requires
the Render dashboard action and actual HTTPS verification.

| Acceptance gate | Evidence |
|---|---|
| Frozen research integrity | All three split and three checkpoint fingerprints matched |
| Container and resource checks | Rebuilt image ran locally as UID 10001 and excluded private assets |
| Secure API policy and exact recovery | Passed local production smoke |
| Public HTTPS, browser and hosted recovery | Pending a Render service URL |
| GitHub Actions | Check the run on the published Day 6 commit |
| Hosted performance | Pending an actual service |

Day 7 is outside the current scope.
