"""Public provider and administrative controls without external calls."""

import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from backend import main, public_gemini
from grideh.payloads import reports
from grideh.payloads.reports import DISCLAIMER, GeminiFailure

ORIGIN = "https://demo.example.test"
API = "/api/v1"
PASSWORD = "fixture administrator password"
INITIAL = "fixture-initial-credential-123"
CANDIDATE = "AQ." + "fixture-replacement-credential-456"


@pytest.fixture
def production(monkeypatch):
    salt = b"A" * 16
    digest = hashlib.pbkdf2_hmac("sha256", PASSWORD.encode(), salt, 600_000)
    for name, value in {
        "GRIDEH_PRODUCTION": "1",
        "GRIDEH_APP_MODE": "demo",
        "GRIDEH_DEVICE": "cpu",
        "GRIDEH_ORIGINS": ORIGIN,
        "GRIDEH_ADMIN_PASSWORD_HASH": "$".join(("pbkdf2-sha256", salt.hex(), digest.hex())),
        "GRIDEH_PUBLIC_GEMINI": "1",
        "GEMINI_API_KEY": INITIAL,
        "GRIDEH_GEMINI_MODEL": "gemini-3.5-flash-lite",
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(public_gemini, "validate_key", lambda key, model: key == CANDIDATE)


def post(client, path, data):
    return client.post(API + path, json=data, headers={"Origin": ORIGIN})


def test_admin_replacement_validation_and_restart(production, caplog):
    with TestClient(main.create_app(), base_url=ORIGIN) as client:
        assert client.get(API + "/admin/status").status_code == 401
        assert post(client, "/admin/key", {"key": CANDIDATE}).status_code == 401
        assert client.post(API + "/admin/login", json={"password": PASSWORD}).status_code == 403
        login = post(client, "/admin/login", {"password": PASSWORD})
        assert login.is_success and "HttpOnly" in login.headers["set-cookie"]
        first = client.get(API + "/admin/status").json()["key_identifier"]
        invalid = post(
            client, "/admin/key", {"key": "fixture-invalid-credential", "activate": True}
        )
        assert invalid.status_code == 422
        tested = post(client, "/admin/key", {"key": CANDIDATE}).json()
        assert tested["key_identifier"] == first and not tested["activated"]
        changed = post(client, "/admin/key", {"key": CANDIDATE, "activate": True}).json()
        assert changed["key_identifier"] != first and changed["activated"]
        assert post(client, "/admin/provider", {"enabled": False}).json()["state"] == "disabled"
        assert post(client, "/admin/provider", {"enabled": True}).json()["state"] == "available"
        assert post(client, "/admin/logout", {}).is_success
        assert client.get(API + "/admin/status").status_code == 401
        for response in (login.text, invalid.text, str(tested), str(changed), caplog.text):
            assert not any(value in response for value in (PASSWORD, INITIAL, CANDIDATE))
    restarted = public_gemini.PublicGemini()
    assert restarted.key == INITIAL and restarted.enabled


def test_auth_key_startup_and_header_injection_rejection(production, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", CANDIDATE)
    gateway = public_gemini.PublicGemini()
    assert gateway.key == CANDIDATE
    assert gateway.state() == "available"
    monkeypatch.setenv("GEMINI_API_KEY", CANDIDATE + "\r\nInjected")
    assert public_gemini.PublicGemini().state() == "offline"


def test_admin_expiry_and_login_budget(production):
    now = [1.0]
    gateway = public_gemini.PublicGemini(clock=lambda: now[0])
    for _ in range(5):
        with pytest.raises(public_gemini.Problem) as rejected:
            gateway.login("incorrect")
        assert rejected.value.status == 401
    with pytest.raises(public_gemini.Problem) as limited:
        gateway.login(PASSWORD)
    assert limited.value.status == 429
    now[0] += 61
    token = gateway.login(PASSWORD)
    gateway.authorize(token)
    now[0] += public_gemini.ADMIN_TTL + 1
    with pytest.raises(public_gemini.Problem):
        gateway.authorize(token)


def test_public_report_fit_edit_approve_and_exact_recovery(production, monkeypatch):
    sent = []

    def mocked(scenario, length, credentials):
        sent.append((scenario, length))
        assert credentials == (INITIAL, "gemini-3.5-flash-lite")
        return "The fictional checker has amber stripes. नमस्ते"

    monkeypatch.setattr(public_gemini, "_gemini", mocked)
    with TestClient(main.create_app(), base_url=ORIGIN) as client:
        fields = {"provider": "gemini", "scenario": "banded", "sample": "smooth", "length": 9}
        assert post(client, "/reports/generate", fields).status_code == 403
        draft = post(client, "/reports/generate", fields | {"consent": True}).json()
        assert sent == [("banded", 4)]
        assert draft["report"]["disclaimer"] == DISCLAIMER and draft["report"]["method"] == "gemini"
        assert draft["fit"]["fits"]
        assert draft["fit"]["findings_utf8_bytes"] == len(draft["report"]["findings"].encode())
        edit = post(
            client,
            "/reports/edit",
            {
                "report_id": draft["report_id"],
                "sample": "smooth",
                "findings": "Fictional stripes.",
            },
        ).json()
        assert edit["report_id"] != draft["report_id"]
        approval = post(
            client,
            "/reports/approve",
            {
                "report_id": edit["report_id"],
                "confirmed": True,
            },
        ).json()
        embedded = client.post(
            API + "/embed/report",
            data=approval | {"sample": "smooth"},
            headers={"Origin": ORIGIN},
        ).json()
        extracted = client.post(
            API + "/extract",
            data={"artifact": embedded["stego_id"]},
            headers={"Origin": ORIGIN},
        ).json()
        assert extracted["report"] == edit["report"]
        assert (
            client.get(extracted["artifacts"]["recovered_cover"]).content
            == client.get(API + "/demo/samples/smooth").content
        )


@pytest.mark.parametrize(
    "upstream,category,count",
    [
        (429, "RESOURCE_EXHAUSTED", 1),
        (None, "timeout", 1),
        (503, "UNAVAILABLE", 2),
    ],
)
def test_provider_failure_falls_back_and_trips_circuit(
    production,
    monkeypatch,
    upstream,
    category,
    count,
):
    calls = []

    def fail(*_args, **_kwargs):
        calls.append(True)
        error = GeminiFailure("request", category)
        error.status = upstream
        error.retry_after = 0
        raise error

    monkeypatch.setattr(public_gemini, "_gemini", fail)
    with TestClient(main.create_app(), base_url=ORIGIN) as client:
        for _ in range(2):
            draft = post(
                client, "/reports/generate", {"provider": "gemini", "consent": True}
            ).json()
            assert draft["fallback"] and draft["report"]["method"] == "offline_template"
        assert len(calls) == count
        expected = "quota_exhausted" if upstream == 429 else "temporarily_unavailable"
        assert client.get(API + "/capabilities").json()["gemini_state"] == expected


def test_report_shortening_reuses_local_encoder(production, monkeypatch):
    monkeypatch.setattr(public_gemini, "_gemini", lambda *args, **kwargs: "Fictional 🌱 " * 50)
    real_fit = main.fit_payload

    def small_cover(cover, envelope, config, **kwargs):
        fit, *rest = real_fit(cover, envelope, config, **kwargs)
        fit["available_pixel_bytes"] = 550
        fit["success"] = fit["required_bytes"] <= 550
        return (fit, *rest)

    monkeypatch.setattr(main, "fit_payload", small_cover)
    with TestClient(main.create_app(), base_url=ORIGIN) as client:
        draft = post(
            client,
            "/reports/generate",
            {
                "provider": "gemini",
                "consent": True,
                "options": {"compress": False},
            },
        ).json()
        assert draft["fit"]["shortened"] and draft["fit"]["fits"]
        assert draft["fit"]["findings_utf8_bytes"] == len(draft["report"]["findings"].encode())


def test_structured_public_provider_wire_contract(monkeypatch):
    class Connection:
        status = 200

        def __init__(self, host, *, timeout):
            assert host == "generativelanguage.googleapis.com" and timeout == 7

        def request(self, method, path, body, headers):
            assert method == "POST" and path.endswith("gemini-3.5-flash-lite:generateContent")
            assert headers["x-goog-api-key"] == INITIAL
            fields = json.loads(body)
            assert fields["generationConfig"]["maxOutputTokens"] == 192
            assert fields["generationConfig"]["responseMimeType"] == "application/json"
            assert "banded" in fields["contents"][0]["parts"][0]["text"]
            assert INITIAL.encode() not in body

        def getresponse(self):
            return self

        def read(self, _limit):
            return json.dumps(
                {
                    "candidates": [
                        {"content": {"parts": [{"text": '{"findings":"Fictional strips."}'}]}}
                    ],
                }
            ).encode()

        def close(self):
            pass

    monkeypatch.setattr(reports.http.client, "HTTPSConnection", Connection)
    assert (
        reports._gemini("banded", 1, credentials=(INITIAL, "gemini-3.5-flash-lite"))
        == "Fictional strips."
    )
