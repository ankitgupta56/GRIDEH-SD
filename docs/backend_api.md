# API v1

Local interactive specification: http://127.0.0.1:8000/docs.

| Method | Route under /api/v1 | Purpose |
|---|---|---|
| GET | /health, /capabilities, /models | Service profile, limits and model availability |
| GET | /demo/samples, /demo/samples/{name}, /demo/secrets/{name} | Procedural covers and secrets |
| POST | /images/inspect, /regions/analyze | Native PNG details and invariant region map |
| POST | /capacity/{kind}, /embed/{kind} | Exact envelope feasibility and verified embedding |
| POST | /reports/generate, /reports/approve | Generate and explicitly approve fictional content |
| POST | /extract | Recover a typed or legacy binary payload and the cover |
| GET | /artifacts/{token} | Download an expiring session-owned item |
| GET | /research/{section} | Allowlisted research aggregate data |
| GET | /research/figures | Historical metadata filtered by active profile |
| GET | /research/figure/{figure_id} | Allowlisted PNG, thumbnail or attachment |

Multipart embed and capacity kinds are text, image and report. Use sample or
cover for the cover source, text, secret or approval_id for the payload, and
options as JSON. The median, uniform, threshold 1, HIA-protected defaults are
used if options are omitted. Extraction accepts an uploaded stego in local
mode or a same-session artifact ID, plus optional original comparison inputs.

Structured errors have code, message and resolution. An infeasible embedding
returns a success=false feasibility result and no stego artifact. Infinite
recovered PSNR uses null and recovered_psnr_infinite=true.
