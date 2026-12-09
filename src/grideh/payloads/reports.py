"""Fictional report generation with content-bound review."""

import hashlib
import http.client
import json
import os
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from grideh.payloads.envelope import canonical_json, serialize

DISCLAIMER = (
    "SYNTHETIC AI-GENERATED REPORT — FOR RESEARCH DEMONSTRATION ONLY — NOT FOR CLINICAL USE."
)
SCENARIOS = ("uniform", "banded", "speckled")
LABELS = ("Glioma", "Meningioma", "Pituitary tumor", "unknown")


@dataclass(frozen=True)
class Report:
    disclaimer: str
    report_id: str
    study: str
    demonstration_class: str
    findings: str
    impression: str
    method: str
    generated_at: str

    def __post_init__(self):
        if any(not isinstance(value, str) for value in asdict(self).values()):
            raise ValueError("Report fields must be strings")
        if (
            self.disclaimer != DISCLAIMER
            or self.demonstration_class not in LABELS
            or self.study != "Fictional MRI research demonstration"
            or self.method not in {"offline_template", "gemini"}
            or not re.fullmatch(r"SYN-[a-f0-9]{12}", self.report_id)
            or not all(0 < len(v) <= 10_000 for v in (self.findings, self.impression))
        ):
            raise ValueError("Invalid synthetic report structure")
        if datetime.fromisoformat(self.generated_at).utcoffset() is None:
            raise ValueError("Report timestamp requires a timezone")

    def review_text(self):
        return "\n".join(
            (
                self.disclaimer,
                f"{self.report_id} · {self.method}",
                self.findings,
                self.impression,
            )
        )


@dataclass(frozen=True)
class ApprovedReport:
    report: Report
    reviewed_digest: str


def approve(report, *, confirmed):
    if confirmed is not True:
        raise PermissionError("Explicit report review and approval is required")
    return ApprovedReport(report, hashlib.sha256(canonical_json(asdict(report))).hexdigest())


def report_payload(approved, *, compress=True):
    if not isinstance(approved, ApprovedReport):
        raise PermissionError("Report is not approved")
    content = canonical_json(asdict(approved.report))
    if hashlib.sha256(content).hexdigest() != approved.reviewed_digest:
        raise PermissionError("Report content differs from reviewed content")
    return serialize("report", content, compress=compress)


def _gemini(scenario, length):
    key, model = os.environ.get("GEMINI_API_KEY"), os.environ.get("GRIDEH_GEMINI_MODEL", "")
    if not key or not re.fullmatch(r"gemini-[a-zA-Z0-9.-]{1,80}", model):
        raise RuntimeError("Gemini key and model configuration are required")
    prompt = (
        f"Write a plainly fictional imaging research placeholder about a {scenario} synthetic "
        f"pattern, in {length} short sentences. Do not name patients, diagnose disease, "
        "interpret real images, or offer medical advice."
    )
    body = canonical_json({"contents": [{"parts": [{"text": prompt}]}]})
    connection = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=20)
    try:
        connection.request(
            "POST",
            f"/v1beta/models/{model}:generateContent",
            body,
            {
                "Content-Type": "application/json",
                "x-goog-api-key": key,
            },
        )
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Gemini generation failed with HTTP status {response.status}")
        response_bytes = response.read(128_001)
        if len(response_bytes) > 128_000:
            raise RuntimeError("Gemini response exceeded the configured limit")
        data = json.loads(response_bytes)
        parts = data["candidates"][0]["content"]["parts"]
        return " ".join(part["text"] for part in parts if "text" in part)
    except (OSError, KeyError, IndexError, TypeError, ValueError) as error:
        raise RuntimeError("Gemini generation did not return usable content") from error
    finally:
        connection.close()


def generate_synthetic_report(
    scenario="uniform",
    label="unknown",
    *,
    length=1,
    provider="offline",
    generated_at=None,
    allow_external=False,
):
    if (
        scenario not in SCENARIOS
        or label not in LABELS
        or type(length) is not int
        or not 1 <= length <= 24
    ):
        raise ValueError("Only enumerated synthetic scenarios and bounded lengths are supported")
    stamp = generated_at or datetime.now(timezone.utc).isoformat()
    if provider == "offline":
        details = " ".join(
            f"Fictional observation {i + 1}: "
            f"a {scenario} pattern was simulated for the payload test."
            for i in range(length)
        )
        method = "offline_template"
    elif provider == "gemini":
        if allow_external is not True:
            raise PermissionError("External generation requires explicit authorization")
        details = _gemini(scenario, length)
        method = "gemini"
    else:
        raise ValueError("Unknown synthetic report provider")
    identifier = (
        "SYN-"
        + hashlib.sha256(
            canonical_json([scenario, label, length, method, stamp, details])
        ).hexdigest()[:12]
    )
    return Report(
        DISCLAIMER,
        identifier,
        "Fictional MRI research demonstration",
        label,
        details,
        "Simulated placeholder only. No clinical interpretation.",
        method,
        stamp,
    )
