# Day 6 readiness

The Day 5 code supports a separate synthetic profile and a reproducible
frontend production build. Local research remains loopback-only. Public
hosting is outside Day 5.

Before exposing a service, configure TLS, a production reverse proxy,
same-origin routing, network isolation and deployment-specific rate
limits and supervision. Require authentication if any private mode is
ever exposed. Keep research assets and medical examples off the public
deployment. Confirm hosting resource limits and the accepted provider
policy before enabling external generation.

The in-memory session store is process-local. Multiple workers require
a revised session architecture or deliberately sticky single-worker
routing. A frontend build alone cannot run the Python inference service.

Historical figure PNGs remain local assets. A deployment inventory would
require a separate publication review and authorization. The deployment
build should exclude research-only screenshot assets and disable external
generation in the synthetic profile.
