"""Gallery authorization and provider failure regressions with synthetic fixtures."""

import hashlib
import io
import json
import socket
import ssl

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend import main
from backend.gallery import Gallery
from grideh.payloads import reports

BASE = "/api/v1"


def test_gallery_profile_checksum_and_missing_asset(tmp_path, monkeypatch):
    assets = tmp_path / "artifacts/figures"
    assets.mkdir(parents=True)
    inventory = tmp_path / "backend/research_data/historical.json"
    inventory.parent.mkdir(parents=True)
    image = io.BytesIO()
    Image.new("L", (640, 300)).save(image, format="PNG")
    data = image.getvalue()
    (assets / "known.png").write_bytes(data)
    common = {"path": "known.png", "sha256": hashlib.sha256(data).hexdigest()}
    inventory.write_text(
        json.dumps(
            [
                common | {"id": "aggregate", "profiles": ["local", "demo"]},
                common | {"id": "private", "profiles": ["local"]},
                common | {"id": "missing", "path": "missing.png", "profiles": ["local"]},
                common | {"id": "outside", "path": "../outside.png", "profiles": ["local"]},
            ]
        )
    )
    monkeypatch.setattr(main, "Gallery", lambda mode: Gallery(mode, tmp_path))
    with TestClient(main.create_app("local")) as local, TestClient(main.create_app("demo")) as demo:
        route = BASE + "/research/figure/"
        assert (
            local.get(route + "private?download=true")
            .headers["content-disposition"]
            .startswith("attachment")
        )
        assert demo.get(route + "private").status_code == 404
        assert "private" not in {r["id"] for r in demo.get(BASE + "/research/figures").json()}
        thumbnail = demo.get(route + "aggregate?thumbnail=true")
        assert Image.open(io.BytesIO(thumbnail.content)).width == 360
        for identifier in ("missing", "outside", "unknown", "%2e%2e%2fknown.png"):
            assert local.get(route + identifier).status_code == 404
        (assets / "known.png").write_bytes(b"altered")
        assert local.get(route + "aggregate").status_code == 404


def test_synthetic_regions_and_exact_recovery():
    with TestClient(main.create_app("demo")) as client:
        route = BASE + "/research/figure/synthetic-"
        original = client.get(route + "original").content
        recovered = client.get(route + "recovered").content
        difference = client.get(route + "recovery_difference").content
        assert original == recovered
        assert Image.open(io.BytesIO(difference)).getextrema() == (0, 0)
        assert client.get(route + "overlay?thumbnail=true").status_code == 200


def test_gemini_absent_configuration(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GRIDEH_GEMINI_MODEL", raising=False)
    with TestClient(main.create_app("local")) as client:
        assert not client.get(BASE + "/capabilities").json()["gemini"]
        assert (
            client.post(
                BASE + "/reports/generate", json={"provider": "gemini", "consent": True}
            ).status_code
            == 403
        )


@pytest.mark.parametrize(
    ("case", "status", "stage", "category"),
    [
        (
            b'{"error":{"status":"UNAUTHENTICATED","message":"private-response"}}',
            401,
            "http_status",
            "UNAUTHENTICATED",
        ),
        (b'{"error":{"status":"NOT_FOUND"}}', 404, "http_status", "NOT_FOUND"),
        (b'{"error":{"status":"RESOURCE_EXHAUSTED"}}', 429, "http_status", "RESOURCE_EXHAUSTED"),
        (b'{"error":{"status":"private-response"}}', 503, "http_status", "unclassified"),
        (socket.gaierror("private-response"), None, "dns", "resolution_error"),
        (ssl.SSLError("private-response"), None, "tls", "tls_error"),
        (TimeoutError("private-response"), None, "request", "timeout"),
        (OSError("private-response"), None, "request", "transport_error"),
        (b"private-response", 200, "response_parse", "invalid_response"),
        (b'{"promptFeedback":{"blockReason":"SAFETY"}}', 200, "output", "blocked"),
        (b'{"candidates":[{"content":{"parts":[]}}]}', 200, "output", "invalid_text_length"),
        (b"x" * 128_001, 200, "response_body", "response_too_large"),
    ],
)
def test_gemini_mocked_failures(monkeypatch, caplog, case, status, stage, category):
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-key")
    monkeypatch.setenv("GRIDEH_GEMINI_MODEL", "gemini-fixture")

    class Provider:
        def __init__(self, host, timeout):
            assert host == "generativelanguage.googleapis.com"
            assert timeout == 20

        def request(self, method, path, body, headers):
            assert method == "POST" and path.endswith("gemini-fixture:generateContent")
            assert "fictional" in body.decode()
            assert headers["x-goog-api-key"] == "fixture-key"
            if isinstance(case, OSError):
                raise case

        def getresponse(self):
            return self

        def read(self, _size):
            return case

        def close(self):
            pass

    Provider.status = status
    monkeypatch.setattr(reports.http.client, "HTTPSConnection", Provider)
    with TestClient(main.create_app("local")) as client:
        route = BASE + "/reports/generate"
        request = {"provider": "gemini", "scenario": "banded"}
        assert client.post(route, json=request).status_code == 403
        assert client.post(route, json=request | {"consent": True}).status_code == 502
        assert client.post(route, json={"provider": "offline"}).is_success
    assert f"stage={stage} upstream_http_status={status} category={category}" in caplog.text
    assert "model=gemini-fixture elapsed_ms=" in caplog.text
    for private in ("fixture-key", "private-response", "fictional imaging"):
        assert private not in caplog.text
