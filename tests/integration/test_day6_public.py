"""Production boundary, using only procedural assets and in-process HTTPS."""

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.security import File, Problem, Store

ORIGIN = "https://demo.example.test"
BASE = "/api/v1"


@pytest.fixture
def production(monkeypatch):
    monkeypatch.setenv("GRIDEH_PRODUCTION", "1")
    monkeypatch.setenv("GRIDEH_APP_MODE", "demo")
    monkeypatch.setenv("GRIDEH_DEVICE", "cpu")
    monkeypatch.setenv("GRIDEH_ORIGINS", ORIGIN)


def test_public_origin_and_profiles(production):
    with TestClient(create_app(), base_url=ORIGIN) as client:
        response = client.get(BASE + "/capabilities")
        assert response.json()["mode"] == "demo"
        for disabled in ("gemini", "uploads", "arbitrary_extraction"):
            assert not response.json()[disabled]
        cookie = response.headers["set-cookie"].lower()
        assert all(flag in cookie for flag in ("secure", "httponly", "samesite=strict"))
        report = BASE + "/reports/generate"
        assert client.post(report, json={}).status_code == 403
        assert (
            client.post(report, headers={"Origin": "https://outside.invalid"}, json={}).status_code
            == 403
        )
        assert (
            client.post(
                report,
                headers={"Origin": ORIGIN},
                json={"provider": "gemini", "consent": True},
            ).status_code
            == 403
        )
        assert client.post(report, headers={"Origin": ORIGIN}, json={}).is_success
        assert {m["id"] for m in client.get(BASE + "/models").json() if m["available"]} == {
            "mean",
            "median",
            "directional",
        }
        assert len(client.get(BASE + "/research/figures").json()) == 12
        assert client.get(BASE + "/research/figure/d5-landing").status_code == 404
        assert client.get("/docs").status_code == 404


def test_production_rejects_local_profile_and_insecure_origin(production, monkeypatch):
    with pytest.raises(ValueError, match="CPU synthetic demo"):
        create_app("local")
    monkeypatch.setenv("GRIDEH_ORIGINS", "http://demo.example.test")
    with pytest.raises(ValueError, match="HTTPS origin"):
        create_app()


def test_artifact_byte_budget_and_expiration():
    moment = [0]
    store = Store(max_bytes=9, maximum=10, ttl=2, clock=lambda: moment[0])
    file = File(b"12345", "application/octet-stream", "test.bin")
    token = store.put("owner", file)
    second = store.put("owner", file)
    assert store.bytes == 5
    with pytest.raises(Problem, match="unavailable"):
        store.get("owner", token, File)
    with pytest.raises(Problem, match="unavailable"):
        store.get("other", second, File)
    moment[0] = 3
    with pytest.raises(Problem, match="unavailable"):
        store.get("owner", second, File)
    assert store.bytes == 0
