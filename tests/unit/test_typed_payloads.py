import io
from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from grideh.payloads.envelope import deserialize, image_payload, serialize, text_payload
from grideh.payloads.reports import approve, generate_synthetic_report, report_payload
from grideh.payloads.service import Assets, Config, embed_typed, extract_and_recover
from grideh.rdh.codec import embed, policy_for, prepare, recover_png
from grideh.rdh.predictor_adapter import CanonicalPredictor
from grideh.rdh.regions import RegionModel


@pytest.fixture
def setup():
    assets = Assets(
        CanonicalPredictor("median"),
        RegionModel(8, [0, 0, 0], [1, 1, 1], [[0, 0, 0], [10, 10, 1], [30, 30, 1]]),
    )
    return np.full((96, 104), 100, np.uint8), Config(assets, policy_for("uniform", t=1))


@pytest.mark.parametrize("value", ["", "हिन्दी\nEmoji 🤖\x00", "U\u0301 \n", "x" * 600])
def test_unicode_roundtrip(setup, value):
    cover, config = setup
    result, png = embed_typed(cover, text_payload(value), config)
    assert result["exact"] and result["hia_preserved"] and result["regions_preserved"]
    recovered, text, _ = extract_and_recover(png, config.assets, "text")
    assert text == value and np.array_equal(cover, recovered)


@pytest.mark.parametrize("shape", [(7, 8), (7, 8, 3), (7, 8, 4)])
def test_image_roundtrip(setup, shape):
    cover, config = setup
    secret = np.random.default_rng(42).integers(0, 256, shape, dtype=np.uint8)
    result, png = embed_typed(cover, image_payload(secret), config)
    assert result["exact"]
    recovered, image, _ = extract_and_recover(png, config.assets, "image")
    assert np.array_equal(secret, image) and image.dtype == secret.dtype
    assert np.array_equal(cover, recovered)


def test_bounded_and_malformed_envelopes():
    with pytest.raises(ValueError):
        serialize("text", b"\xff")
    with pytest.raises(ValueError):
        image_payload(np.zeros((3, 4), np.uint16))
    with pytest.raises(ValueError):
        serialize("image", bytes(3), {"dtype": "uint8", "shape": [100000, 1], "mode": "L"})
    with pytest.raises(ValueError):
        serialize("report", b"{}")
    payload = text_payload("a" * 1000)
    assert deserialize(payload).stored_bytes < 1000
    for invalid in (
        payload[:-1],
        payload + b"\x00",
        payload[:4] + b"\xff" + payload[5:],
        payload[:-1] + bytes([payload[-1] ^ 1]),
    ):
        with pytest.raises(ValueError):
            deserialize(invalid)


def test_review_exact_and_provider_off(setup):
    cover, config = setup
    report = generate_synthetic_report(generated_at="2026-12-09T00:00:00+00:00")
    assert report.method == "offline_template"
    with pytest.raises(PermissionError):
        report_payload(report)
    with pytest.raises(PermissionError):
        approve(report, confirmed=False)
    approved = approve(report, confirmed=True)
    with pytest.raises(PermissionError):
        report_payload(replace(approved, report=replace(report, findings="Changed")))
    with pytest.raises(PermissionError):
        generate_synthetic_report(provider="gemini")
    result, png = embed_typed(cover, report_payload(approved), config)
    assert result["exact"]
    assert extract_and_recover(png, config.assets, "report")[1] == report


def test_legacy_and_atomic_failures(setup):
    cover, config = setup
    before = cover.copy()
    result, png = embed_typed(cover, serialize("binary", bytes(800)), config)
    assert (
        result["error_code"] == "PIXEL_CAPACITY" and png is None and np.array_equal(cover, before)
    )
    assets = config.assets
    legacy = embed(prepare(cover, assets.predictor, assets.regions), b"\x00old\xff", config.policy)
    stream = io.BytesIO()
    legacy.save_png(stream)
    assert recover_png(stream, assets.predictor, assets.regions)[1] == b"\x00old\xff"
    with pytest.raises(ValueError):
        extract_and_recover(stream.getvalue(), assets)
    with pytest.raises(ValueError):
        recover_png(stream, assets.predictor, replace(assets.regions, side=4))
    stripped = io.BytesIO()
    Image.fromarray(legacy.pixels).save(stripped, format="PNG")
    with pytest.raises(ValueError):
        extract_and_recover(stripped.getvalue(), assets)
