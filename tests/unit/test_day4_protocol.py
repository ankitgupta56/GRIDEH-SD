import hashlib
import zlib
from pathlib import Path

import pytest
import yaml

from grideh.payloads.envelope import HEADER, MAGIC, deserialize
from grideh.payloads.reports import generate_synthetic_report


def test_public_protocol_matches_day3_primary():
    prior = yaml.safe_load(Path("configs/day3.yaml").read_text())["frozen_for_day4"]
    plan = yaml.safe_load(Path("configs/day4.yaml").read_text())
    assert plan["primary"] == "A"
    assert plan["protocol"] == prior["protocol"]
    assert plan["region_side"] == prior["region_side"]
    assert plan["methods"]["A"] == [
        prior["predictor"],
        prior["mode"],
        prior["thresholds"][0],
        False,
    ]
    assert plan["methods"]["I"][-1] is True
    assert plan["primary_coverage"] == "all" and plan["seed"] == 42


def test_small_declared_inflate_bound_is_enforced():
    compressed = zlib.compress(bytes(8192))
    body = HEADER.pack(MAGIC, 1, 0, 1, 0, 2, 8, len(compressed)) + b"{}" + compressed
    with pytest.raises(ValueError, match="oversized"):
        deserialize(body + hashlib.sha256(body).digest())


def test_gemini_sends_only_synthetic_scenario(monkeypatch):
    sent = {}

    class Response:
        status = 200

        def read(self, _max):
            return b'{"candidates":[{"content":{"parts":[{"text":"Fictional pattern."}]}}]}'

    class Connection:
        def __init__(self, host, timeout):
            sent.update(host=host, timeout=timeout)

        def request(self, method, path, body, headers):
            sent.update(method=method, path=path, body=body, headers=headers)

        def getresponse(self):
            return Response()

        def close(self):
            pass

    monkeypatch.setattr("grideh.payloads.reports.http.client.HTTPSConnection", Connection)
    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder")
    monkeypatch.setenv("GRIDEH_GEMINI_MODEL", "gemini-test")
    report = generate_synthetic_report("banded", "Glioma", provider="gemini", allow_external=True)
    assert report.method == "gemini"
    assert b"banded" in sent["body"] and b"Glioma" not in sent["body"]
    assert b"test-placeholder" not in sent["body"]
    assert sent["host"] == "generativelanguage.googleapis.com"
