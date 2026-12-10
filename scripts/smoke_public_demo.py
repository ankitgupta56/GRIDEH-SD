"""Verify the public demo from a fresh session with procedural fixtures only."""

import argparse
import io
import json
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity

from grideh.payloads.envelope import canonical_json


def smoke(url, origin):
    parsed = urlsplit(url)
    local = parsed.scheme == "http" and parsed.hostname == "127.0.0.1"
    if not local and (parsed.scheme != "https" or origin != url):
        raise ValueError("Remote smoke testing requires a matching HTTPS origin")
    timings = {}
    with httpx.Client(base_url=url, timeout=45, trust_env=False) as client:

        def request(method, path, key=None, **kwargs):
            time.sleep(0.11)
            start = time.perf_counter()
            response = client.request(method, path, **kwargs)
            if key:
                timings[key] = round((time.perf_counter() - start) * 1000, 2)
            return response.raise_for_status()

        home = request("GET", "/", "homepage")
        assert "content-security-policy" in home.headers
        assert "strict-transport-security" in home.headers
        assert client.get("/.env").status_code == 404
        assert client.get("/artifacts/checkpoints/").status_code == 404
        assert client.get("/api/v1/research/figure/%2e%2e%2f.env").status_code == 404
        caps = request("GET", "/api/v1/capabilities", "capabilities")
        assert caps.json()["mode"] == "demo"
        assert all(not caps.json()[key] for key in ("uploads", "gemini", "arbitrary_extraction"))
        cookie = caps.headers["set-cookie"].lower()
        assert all(flag in cookie for flag in ("secure", "httponly", "samesite=strict"))
        if local:
            # The local proxy has no TLS terminator. Reuse the signed cookie explicitly.
            client.headers["Cookie"] = "grideh_session=" + caps.cookies["grideh_session"]
        assert client.post("/api/v1/reports/generate", json={}).status_code == 403
        assert (
            client.post(
                "/api/v1/reports/generate", headers={"Origin": "https://outside.invalid"}, json={}
            ).status_code
            == 403
        )
        client.headers["Origin"] = origin
        assert (
            client.post("/api/v1/reports/generate", content=b" " * (129 * 1024)).status_code == 413
        )
        assert (
            client.post("/api/v1/reports/generate", json={"provider": "gemini"}).status_code == 403
        )
        assert (
            client.post(
                "/api/v1/images/inspect",
                files={"cover": ("bad.png", b"bad")},
            ).status_code
            == 403
        )
        assert client.get("/api/v1/research/figure/d5-landing").status_code == 404
        assert len(request("GET", "/api/v1/research/figures").json()) == 12
        models = request("GET", "/api/v1/models").json()
        assert {model["id"] for model in models if model["available"]} == {
            "mean",
            "median",
            "directional",
        }

        def pixels(path):
            return np.asarray(Image.open(io.BytesIO(request("GET", path).content)))

        cover = pixels("/api/v1/demo/samples/smooth")
        secret = pixels("/api/v1/demo/secrets/color")
        report = request("POST", "/api/v1/reports/generate", json={"scenario": "banded"}).json()
        approval = request(
            "POST",
            "/api/v1/reports/approve",
            json={"report_id": report["report_id"], "confirmed": True},
        ).json()["approval_id"]
        text = "Synthetic Unicode recovery — नमस्ते"
        expected = {"text": text.encode(), "report": canonical_json(report["report"])}
        results = {}
        for kind, data in (
            ("text", {"text": text}),
            ("image", {"secret_sample": "color"}),
            ("report", {"approval_id": approval}),
        ):
            form = data | {"sample": "smooth"}
            capacity = request(
                "POST", f"/api/v1/capacity/{kind}", f"{kind}_capacity", data=form
            ).json()
            assert capacity["success"]
            embedded = request("POST", f"/api/v1/embed/{kind}", f"{kind}_embed", data=form).json()
            assert embedded["exact"]
            recovered = request(
                "POST",
                "/api/v1/extract",
                f"{kind}_extract",
                data={"artifact": embedded["stego_id"]},
            ).json()
            assert recovered["checksum_consistent"]
            with httpx.Client(base_url=url, timeout=10, trust_env=False) as unrelated:
                assert unrelated.get(recovered["artifacts"]["recovered_cover"]).status_code == 404
            cover_out = pixels(recovered["artifacts"]["recovered_cover"])
            if kind == "image":
                original = secret.tobytes()
                payload = pixels(recovered["artifacts"]["payload"]).tobytes()
            else:
                original = expected[kind]
                payload = request("GET", recovered["artifacts"]["payload"]).content
            assert len(payload) == len(original)
            errors = sum((a ^ b).bit_count() for a, b in zip(original, payload, strict=True))
            mismatches = int(np.count_nonzero(cover != cover_out))
            assert not errors and not mismatches
            results[kind] = {
                "cover_pixel_mismatches": mismatches,
                "cover_pixels": int(cover.size),
                "payload_bit_errors": errors,
                "payload_bits": len(original) * 8,
                "recovered_mse": float(np.mean((cover.astype(float) - cover_out) ** 2)),
                "recovered_ssim": float(structural_similarity(cover, cover_out, data_range=255)),
                "recovered_psnr_infinite": True,
                "stego_psnr_db": embedded["psnr"],
                "capacity_utilization": embedded["capacity_utilization"],
            }
    return {
        "scope": "local container" if local else "deployed HTTPS",
        "url": url,
        "timings_ms": timings,
        "recovery": results,
        "security_checks_passed": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--origin")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    url = args.url.rstrip("/")
    result = json.dumps(smoke(url, args.origin or url), indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
