#!/bin/bash
set -euo pipefail
export GRIDEH_APP_MODE=demo GRIDEH_PRODUCTION=1 GRIDEH_DEVICE=cpu
export GRIDEH_ORIGINS="${GRIDEH_ORIGINS:-${RENDER_EXTERNAL_URL:-}}"
unset GEMINI_API_KEY GRIDEH_GEMINI_MODEL
if [[ -z "$GRIDEH_ORIGINS" ]]; then
    echo "An explicit HTTPS origin or Render external URL is required" >&2
    exit 1
fi
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1 \
    --no-access-log --no-proxy-headers &
backend=$!
nginx -c /app/nginx.conf -g 'daemon off;' &
edge=$!
shutdown() {
    kill -QUIT "$edge" 2>/dev/null || true
    kill -TERM "$backend" 2>/dev/null || true
    wait "$edge" "$backend" || true
}
trap shutdown EXIT
trap 'exit 0' TERM INT
wait -n "$backend" "$edge"
