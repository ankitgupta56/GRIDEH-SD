import json
from io import BytesIO

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.assets import Registry
from backend.main import create_app
from backend.security import File, Problem, Store
from grideh.payloads.service import png_bytes

BASE = "/api/v1"


@pytest.mark.parametrize("kind", ["text", "image"])
def test_synthetic_brain_mri_cover_round_trip(kind):
    with TestClient(create_app("demo")) as client:
        response = client.get(BASE + "/demo/samples")
        samples = {item["id"]: item for item in response.json()}
        selected = samples["brain-mri"]
        assert selected["title"] == "Synthetic brain MRI"
        assert {"rings", "smooth", "blocks"} <= samples.keys()

        source = client.get(selected["image"])
        assert source.headers["content-type"] == "image/png"
        with Image.open(BytesIO(source.content)) as cover:
            assert cover.mode == "L"
            assert cover.size == (320, 320)
            original = np.array(cover)
        assert np.ptp(original) > 100

        data = {"sample": "brain-mri"}
        if kind == "text":
            data["text"] = "Synthetic MRI\nExact recovery"
        else:
            data["secret_sample"] = "color"
        inspect = client.post(BASE + "/images/inspect", data=data)
        assert (inspect.json()["width"], inspect.json()["height"]) == (320, 320)
        assert client.post(f"{BASE}/capacity/{kind}", data=data).json()["success"]
        embedded = client.post(f"{BASE}/embed/{kind}", data=data)
        assert embedded.is_success, embedded.text
        assert embedded.json()["exact"]

        recovered = client.post(BASE + "/extract", data={"artifact": embedded.json()["stego_id"]})
        assert recovered.is_success, recovered.text
        result = recovered.json()
        assert result["checksum_consistent"]
        recovered_cover = client.get(result["artifacts"]["recovered_cover"])
        with Image.open(BytesIO(recovered_cover.content)) as cover:
            np.testing.assert_array_equal(np.array(cover), original)
        if kind == "text":
            assert result["text"] == data["text"]
        else:
            recovered_secret = client.get(result["artifacts"]["payload"])
            original_secret = client.get(BASE + "/demo/secrets/color")
            with (
                Image.open(BytesIO(recovered_secret.content)) as secret,
                Image.open(BytesIO(original_secret.content)) as expected,
            ):
                np.testing.assert_array_equal(np.array(secret), np.array(expected))


def test_demo_text_and_session_isolation():
    app = create_app("demo")
    second = TestClient(app)
    with TestClient(app) as first:
        assert first.get(BASE + "/health").json()["mode"] == "demo"
        assert not first.get(BASE + "/capabilities").json()["uploads"]
        assert not next(m for m in first.get(BASE + "/models").json() if m["id"] == "dual")[
            "available"
        ]
        result = first.post(
            BASE + "/embed/text",
            data={"text": "नमस्ते\n🧪", "sample": "smooth"},
        ).json()
        assert result["exact"] and result["hia_preserved"]
        assert result["recovered_psnr"] is None and result["recovered_psnr_infinite"]
        assert second.get(result["artifacts"]["stego"]).status_code == 404
        assert first.get(result["artifacts"]["stego"]).content.startswith(b"\x89PNG")
        recovered = first.post(BASE + "/extract", data={"artifact": result["stego_id"]}).json()
        assert recovered["text"] == "नमस्ते\n🧪" and recovered["checksum_consistent"]
        assert recovered["independent_cover_match"] is None


def test_demo_uploads_capacity_options_and_region_map():
    with TestClient(create_app("demo")) as client:
        rejection = client.post(BASE + "/images/inspect", files={"cover": ("scan.png", b"x")})
        assert rejection.json()["error"]["code"] == "DEMO_UPLOAD_DISABLED"
        high = client.post(
            BASE + "/capacity/text",
            data={
                "text": "A" * 20000,
                "options": json.dumps({"compress": False}),
            },
        ).json()
        assert not high["success"] and high["error_code"] == "PIXEL_CAPACITY"
        assert (
            client.post(
                BASE + "/embed/text",
                data={"options": '{"threshold":9}'},
            ).json()["error"]["code"]
            == "INVALID_OPTIONS"
        )
        assert (
            client.post(
                BASE + "/embed/text",
                data={"options": '{"label":"invalid"}'},
            ).json()["error"]["code"]
            == "INVALID_OPTIONS"
        )
        region = client.post(BASE + "/regions/analyze", data={"sample": "blocks"}).json()
        assert sum(r["pixels"] for r in region["regions"]) == 320**2
        assert client.get(region["artifacts"]["overlay"]).headers["content-type"] == "image/png"
        assert (
            client.post(
                BASE + "/embed/text", headers={"Origin": "https://other.invalid"}
            ).status_code
            == 403
        )


def test_report_requires_session_approval_and_keeps_content():
    app = create_app("demo")
    other = TestClient(app)
    with TestClient(app) as client:
        item = client.post(
            BASE + "/reports/generate", json={"scenario": "banded", "sample": "brain-mri"}
        ).json()
        assert item["report"]["method"] == "offline_template"
        assert not client.post(BASE + "/embed/report", data={}).is_success
        assert (
            other.post(
                BASE + "/reports/approve",
                json={
                    "confirmed": True,
                    "report_id": item["report_id"],
                },
            ).status_code
            == 404
        )
        edited = client.post(
            BASE + "/reports/edit",
            json={
                "report_id": item["report_id"],
                "findings": "Fictional findings for the synthetic MRI demo.",
                "sample": "brain-mri",
            },
        )
        assert edited.is_success, edited.text
        item = edited.json()
        approval = client.post(
            BASE + "/reports/approve",
            json={
                "confirmed": True,
                "report_id": item["report_id"],
            },
        ).json()["approval_id"]
        output = client.post(
            BASE + "/embed/report",
            data={
                "sample": "brain-mri",
                "approval_id": approval,
            },
        ).json()
        restored = client.post(BASE + "/extract", data={"artifact": output["stego_id"]}).json()
        assert restored["report"] == item["report"]
        assert (
            client.post(BASE + "/reports/generate", json={"provider": "gemini"}).status_code == 403
        )


def test_local_uploads_wrong_assets_and_exact_comparison():
    cover = png_bytes(np.full((160, 160), 75, dtype=np.uint8))
    secret = png_bytes(np.zeros((8, 8, 4), dtype=np.uint8))
    with TestClient(create_app("local", registry=Registry("demo"))) as client:
        output = client.post(
            BASE + "/embed/image",
            files={
                "cover": ("cover.png", cover),
                "secret": ("secret.png", secret),
            },
        ).json()
        assert output["exact"]
        data = client.get(output["artifacts"]["stego"]).content
        result = client.post(
            BASE + "/extract",
            files={
                "stego": ("marked.png", data),
                "cover": ("cover.png", cover),
                "secret": ("secret.png", secret),
            },
        ).json()
        assert result["independent_cover_match"] and result["independent_payload_match"]
        assert (
            client.post(
                BASE + "/extract",
                files={"stego": ("ordinary.png", cover)},
            ).json()["error"]["code"]
            == "MISSING_METADATA"
        )
        assert (
            client.post(BASE + "/images/inspect", files={"cover": ("bad.png", b"oops")}).status_code
            == 400
        )
        assert (
            client.post(BASE + "/images/inspect", files={"cover": ("mode.png", secret)}).json()[
                "error"
            ]["code"]
            == "IMAGE_MODE"
        )


def test_expiry():
    now = [100.0]
    store = Store(ttl=2, clock=lambda: now[0])
    token = store.put("session", File(b"demo", "text/plain", "demo.txt"))
    assert store.get("session", token, File).data == b"demo"
    now[0] += 3
    try:
        store.get("session", token, File)
    except Problem as error:
        assert error.code == "ITEM_UNAVAILABLE"
    else:
        raise AssertionError("Expired item must be unavailable")
