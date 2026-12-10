# Deploy the synthetic preview on Render

Open the [live synthetic demo](https://grideh-sd-demo.onrender.com).

1. In the [Render dashboard](https://dashboard.render.com/), choose **New**
   then **Blueprint** and select the authorized `ankitgupta56/GRIDEH-SD`
   repository on branch `main`.
2. Review the single `grideh-sd-demo` web service from `render.yaml`.
   Confirm **Free**, Docker runtime, and health path `/api/v1/health`.
   Decline any paid compute or storage. The blueprint adds no secret variables.
3. Apply the blueprint after the GitHub checks pass. On the service page,
   wait for the deploy to go live and copy the exact HTTPS URL displayed by Render.
4. Run the public smoke check against that URL from a fresh session. Keep
   automatic deploys off until changes are reviewed and the checks are green.

```powershell
./.venv/Scripts/python.exe -m scripts.smoke_public_demo https://YOUR-ACTUAL-RENDER-HOST --output artifacts/results/day6/public-smoke.json
```

Render terminates TLS and redirects HTTP. The image reads the Render-provided
`RENDER_EXTERNAL_URL` as its exact browser origin. A custom host requires an
explicit matching HTTPS origin. Set no Gemini or research environment values.

## Hosting comparison

| Provider | Fit for the synthetic preview |
|---|---|
| Render Free | Docker web services, managed HTTPS, 512 MB RAM and 750 free instance hours per workspace each month. Spins down after 15 idle minutes and may take about a minute to wake. Selected for the single-origin container. |
| Railway Free | Docker-compatible service with 0.5 GB RAM and up to 1 vCPU. Its monthly $1 resource allowance can stop the service until renewal. |
| Vercel Hobby | Suitable for the frontend alone. Function lifetimes do not provide a stable home for this demo's process-local sessions across sequential API calls. |
| Cloud Run | Container support and scaling to zero. Billing setup and account authorization require a separate decision. |

[Render Free](https://render.com/docs/free) · [Render HTTPS and Docker](https://render.com/docs/web-services) · [Railway Free](https://docs.railway.com/pricing/free-plan) · [Vercel limits](https://vercel.com/docs/limits) · [Cloud Run billing](https://cloud.google.com/run/docs/configuring/billing-settings)

## Troubleshooting and rollback

If the service is unhealthy, confirm the blueprint still sets port 8080
and uses `/api/v1/health`. An Origin rejection means the browser origin
and configured HTTPS origin must match exactly. On Render's default
domain leave `GRIDEH_ORIGINS` unset so the launcher uses the assigned
origin. A restart clears the process-local session store.

For local shutdown run `docker compose -p grideh-day6 stop` with the same
Compose environment. On Render use the service dashboard to suspend a
preview that should no longer be reachable. Roll back to a previously
verified deploy from that service's deploy history, then rerun the smoke
checks. Free-plan rollback availability depends on retained deploys.
