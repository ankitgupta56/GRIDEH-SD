# Public demo container

Build the public image with Docker's Linux engine running. The build helper
streams a tar from explicit source paths, independently of the root workspace
and ignoring Windows cache-directory permissions.

```powershell
./.venv/Scripts/python.exe -m scripts.build_public_image
$env:GRIDEH_DEMO_PORT = '18080'
$env:GRIDEH_ORIGINS = 'https://demo.example.test'
docker compose -p grideh-day6 up -d
./.venv/Scripts/python.exe -m scripts.smoke_public_demo http://127.0.0.1:18080 --origin https://demo.example.test --output artifacts/results/day6/local-smoke.json
docker compose -p grideh-day6 down
```

Compose binds only to loopback. The smoke tool explicitly reuses its signed
cookie for the local HTTP proxy so Chrome's HTTPS behavior can be checked
separately. At Render's HTTPS edge normal Secure-cookie behavior applies.

The public image runs non-root, excludes Torch and CUDA, and uses digest-pinned
base images, an npm lock, and pinned Python runtime packages. Its only
expected writable location is temporary storage. Compose adds read-only
mode, a temporary volume, disabled capabilities, and resource limits.
