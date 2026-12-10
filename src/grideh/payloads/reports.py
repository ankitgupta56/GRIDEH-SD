"""Fictional report generation with content-bound review."""

import hashlib
import http.client
import json
import logging
import os
import re
import socket
import ssl
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from grideh.payloads.envelope import canonical_json, serialize

DISCLAIMER = (
    "SYNTHETIC AI-GENERATED REPORT — FOR RESEARCH DEMONSTRATION ONLY — NOT FOR CLINICAL USE."
)
SCENARIOS = ("uniform", "banded", "speckled")
LABELS = ("Glioma", "Meningioma", "Pituitary tumor", "unknown")
LOGGER = logging.getLogger(__name__)
PROVIDER_STATUSES = {
    "INVALID_ARGUMENT",
    "UNAUTHENTICATED",
    "PERMISSION_DENIED",
    "NOT_FOUND",
    "FAILED_PRECONDITION",
    "RESOURCE_EXHAUSTED",
    "DEADLINE_EXCEEDED",
    "INTERNAL",
    "UNAVAILABLE",
    "ABORTED",
    "CANCELLED",
    "UNKNOWN",
}


class GeminiFailure(RuntimeError):
    """Internal failure classification. The API keeps its generic error response."""

    def __init__(self, stage, category):
        super().__init__("Gemini did not return a usable report")
        self.stage = stage
        self.category = category


def _provider_category(raw):
    try:
        status = json.loads(raw)["error"]["status"]
        if isinstance(status, str) and status in PROVIDER_STATUSES:
            return status
    except (ValueError, TypeError, KeyError):
        pass
    return "unclassified"


def _retry_after(value):
    if not value or len(value) > 80:
        return 0
    if re.fullmatch(r"\d{1,6}", value):
        return int(value)
    try:
        stamp = parsedate_to_datetime(value)
        if stamp.tzinfo is None:
            return 0
        return max(0, int((stamp - datetime.now(timezone.utc)).total_seconds()) + 1)
    except (ValueError, OverflowError, TypeError):
        return 0


def _provider_text(raw):
    try:
        data = json.loads(raw)
        if data.get("promptFeedback", {}).get("blockReason") or any(
            candidate.get("finishReason")
            in {"SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "RECITATION"}
            for candidate in data.get("candidates", [])
        ):
            raise GeminiFailure("output", "blocked")
        parts = data["candidates"][0]["content"]["parts"]
        text = " ".join(
            part["text"] for part in parts if "text" in part and not part.get("thought")
        ).strip()
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        raise GeminiFailure("response_parse", "invalid_response") from None
    if not text or len(text) > 10_000:
        raise GeminiFailure("output", "invalid_text_length")
    return text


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


def _gemini(scenario, length, *, credentials=None):
    key, model = credentials or (
        os.environ.get("GEMINI_API_KEY"),
        os.environ.get("GRIDEH_GEMINI_MODEL", ""),
    )
    safe_model = model if re.fullmatch(r"gemini-[a-zA-Z0-9.-]{1,80}", model) else None
    if key and safe_model and key in safe_model:
        safe_model = None
    started = time.monotonic()
    status = None
    operation = "configuration"
    prompt = (
        f"Write a plainly fictional imaging research placeholder about a {scenario} synthetic "
        f"pattern, in {length} short sentences. Do not name patients, diagnose disease, "
        "interpret real images, or offer medical advice."
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    if credentials is not None:
        payload["generationConfig"] = {
            "maxOutputTokens": 192,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {"findings": {"type": "STRING"}},
                "required": ["findings"],
            },
        }
    body = canonical_json(payload)
    connection = None
    try:
        if not key or not safe_model:
            raise GeminiFailure("configuration", "invalid_configuration")
        try:
            operation = "request"
            connection = http.client.HTTPSConnection(
                "generativelanguage.googleapis.com", timeout=7 if credentials else 20
            )
            connection.request(
                "POST",
                f"/v1beta/models/{safe_model}:generateContent",
                body,
                {"Content-Type": "application/json", "x-goog-api-key": key},
            )
            operation = "response_headers"
            response = connection.getresponse()
            status = response.status
            operation = "response_body"
            response_bytes = response.read(128_001)
        except socket.gaierror:
            raise GeminiFailure("dns", "resolution_error") from None
        except ssl.SSLError:
            raise GeminiFailure("tls", "tls_error") from None
        except TimeoutError:
            raise GeminiFailure(operation, "timeout") from None
        except (OSError, http.client.HTTPException):
            raise GeminiFailure(operation, "transport_error") from None
        if status != 200:
            failure = GeminiFailure("http_status", _provider_category(response_bytes))
            header = getattr(response, "getheader", lambda _: None)("Retry-After")
            failure.retry_after = _retry_after(header)
            raise failure
        if len(response_bytes) > 128_000:
            raise GeminiFailure("response_body", "response_too_large")
        text = _provider_text(response_bytes)
        if credentials is None:
            return text
        try:
            draft = json.loads(text)
            findings = draft["findings"]
            if set(draft) != {"findings"} or not isinstance(findings, str) or not findings.strip():
                raise ValueError("Invalid draft fields")
        except (ValueError, KeyError, TypeError):
            raise GeminiFailure("response_parse", "invalid_response") from None
        return findings.strip()
    except GeminiFailure as error:
        error.status = status
        LOGGER.warning(
            "Gemini failure stage=%s upstream_http_status=%s category=%s model=%s elapsed_ms=%d",
            error.stage,
            status,
            error.category,
            safe_model,
            round((time.monotonic() - started) * 1000),
        )
        raise
    finally:
        if connection is not None:
            connection.close()


def generate_synthetic_report(
    scenario="uniform",
    label="unknown",
    *,
    length=1,
    provider="offline",
    generated_at=None,
    allow_external=False,
    generator=None,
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
        details = (generator or _gemini)(scenario, length)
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
