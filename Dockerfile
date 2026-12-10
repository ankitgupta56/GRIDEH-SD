FROM node:24-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src ./src
RUN npm run build

FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3 AS demo
ENV GRIDEH_APP_MODE=demo GRIDEH_PRODUCTION=1 GRIDEH_DEVICE=cpu \
    PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN apt-get update && apt-get install --no-install-recommends -y nginx tini \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 app && useradd --uid 10001 --gid 10001 --no-create-home app
WORKDIR /app
COPY deployment/demo.requirements.txt /app/requirements.txt
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY backend /app/backend
COPY src/grideh /app/src/grideh
COPY deployment/nginx.conf deployment/start.sh /app/
COPY --from=frontend /build/dist /app/www
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=4s --start-period=20s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/v1/health', timeout=3).close()"]
ENTRYPOINT ["/usr/bin/tini", "-g", "--", "/bin/bash", "/app/start.sh"]
