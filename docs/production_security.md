# Production security boundary

The managed TLS edge redirects plain HTTP and terminates HTTPS. The backend is
bound to container loopback. Nginx and Uvicorn ignore caller-supplied forwarded
identity for security decisions. State-changing requests require the exact
configured HTTPS Origin. Signed cookies use Secure, HttpOnly and SameSite
Strict. API responses are no-store. Nginx adds HSTS, CSP, framing, referrer and
permissions headers. Inline styles support the chart libraries.

The proxy caps request bodies at 128 KiB and applies a shared API request
budget. The worker independently enforces body limits, eight concurrent
requests, two processing slots and response deadlines. The process-local
artifact store bounds both bytes and item count and expires items after ten
minutes. Restarts invalidate sessions. Production API reference routes and
historical raster delivery are disabled.

Uploads and arbitrary extraction inputs are disabled for the public profile.
The API serves procedural images and explicitly allowed aggregates. Private
data, checkpoints, original imagery, historical rasters and credentials
are excluded from the image and build context.
