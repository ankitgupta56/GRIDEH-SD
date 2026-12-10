"""GRIDEH-SD versioned HTTP interface."""

import io
import json
import logging
import math
import os
import re
from contextlib import asynccontextmanager
from dataclasses import asdict, replace
from functools import partial
from urllib.parse import urlsplit

import numpy as np
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import ValidationError
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartParser

from grideh.payloads.envelope import MAGIC, deserialize, image_payload, text_payload
from grideh.payloads.reports import (
    ApprovedReport,
    GeminiFailure,
    Report,
    approve,
    generate_synthetic_report,
    report_payload,
)
from grideh.payloads.service import embed_typed, fit_payload, png_bytes
from grideh.rdh.codec import KEY, decode_header, prepare, recover_png

from .assets import ROOT, SAMPLES, Registry, sample, sample_png, secret_sample
from .gallery import Gallery
from .imaging import analyze, change_metrics, details, file_png
from .public_gemini import ADMIN_COOKIE, ADMIN_TTL, PublicGemini
from .schemas import (
    AdminLogin,
    Approval,
    EditReport,
    Generate,
    Options,
    ProviderToggle,
    ReplacementKey,
    Result,
)
from .security import MAX_FILE, Boundary, File, Problem, Store, WorkPool, bad_png, decode_png

MultiPartParser.spool_max_size = MAX_FILE
PREFIX = "/api/v1"
LOGGER = logging.getLogger("grideh.app")
FORM = {
    "requestBody": {
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "properties": {
                        "cover": {"type": "string", "format": "binary"},
                        "secret": {"type": "string", "format": "binary"},
                        "stego": {"type": "string", "format": "binary"},
                        "sample": {"type": "string"},
                        "options": {"type": "string", "description": "JSON Options object"},
                        "text": {"type": "string"},
                        "approval_id": {"type": "string"},
                        "artifact": {"type": "string"},
                        "role": {"type": "string"},
                    },
                }
            }
        }
    }
}


def file_url(store, owner, value):
    return f"{PREFIX}/artifacts/{store.put(owner, value)}"


def finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: finite(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [finite(item) for item in value]
    return value


async def fields(request):
    async with request.form(max_files=3, max_fields=10, max_part_size=MAX_FILE) as form:
        values = {}
        for name, value in form.multi_items():
            if name in values:
                raise Problem(
                    "INVALID_INPUT", "A form field was repeated.", "Send each field once."
                )
            if isinstance(value, UploadFile):
                value = await value.read(MAX_FILE + 1)
                if len(value) > MAX_FILE:
                    raise Problem(
                        "UPLOAD_LIMIT", "The PNG exceeds 4 MiB.", "Use a smaller PNG.", 413
                    )
            values[name] = value
    return values


def options(values):
    try:
        return Options.model_validate_json(values.get("options", "{}"))
    except (ValueError, TypeError) as error:
        raise Problem(
            "INVALID_OPTIONS",
            "The model, policy or thresholds are invalid.",
            "Use a listed predictor and thresholds from 0 to 8.",
        ) from error


def load_cover(values):
    if isinstance(values.get("cover"), bytes):
        data = values["cover"]
        pixels, _, _ = decode_png(data, ("L",))
        return pixels, data
    pixels = sample(values.get("sample", "smooth"))
    return pixels, png_bytes(pixels)


def create_app(mode=None, registry=None, store=None):
    production = os.getenv("GRIDEH_PRODUCTION") == "1"
    mode = mode or os.getenv("GRIDEH_APP_MODE", "local")
    if mode not in ("local", "demo"):
        raise ValueError("GRIDEH_APP_MODE must be local or demo")
    device = os.getenv("GRIDEH_DEVICE", "cuda")
    if device not in ("cpu", "cuda"):
        raise ValueError("GRIDEH_DEVICE must be cpu or cuda")
    if production and (mode != "demo" or device != "cpu" or registry is not None):
        raise ValueError("Production requires the built-in CPU synthetic demo")
    registry = registry or Registry(mode, device=device)
    public_gemini = PublicGemini() if production else None
    store = store or (Store(maximum=96, max_bytes=24 * 1024**2) if production else Store())
    pool = WorkPool()
    defaults = (
        "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173,http://localhost:4173"
    )
    origins = [
        origin.strip()
        for origin in os.getenv("GRIDEH_ORIGINS", defaults).split(",")
        if origin.strip()
    ]
    if "*" in origins:
        raise ValueError("Wildcard origins are not supported")
    if production:
        if len(origins) != 1:
            raise ValueError("Production requires exactly one HTTPS origin")
        origin = urlsplit(origins[0])
        if (
            origin.scheme != "https"
            or not origin.hostname
            or origin.username
            or origins[0] != f"https://{origin.netloc}"
        ):
            raise ValueError("Production origin must be an exact HTTPS origin")

    @asynccontextmanager
    async def lifespan(_app):
        yield
        pool.pool.shutdown(wait=False, cancel_futures=True)

    app = FastAPI(
        title="GRIDEH-SD research service",
        version="0.5.0",
        lifespan=lifespan,
        openapi_url=None if production else "/openapi.json",
    )
    app.add_middleware(Boundary, origins=origins, production=production)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    routes = APIRouter(prefix=PREFIX)

    @app.exception_handler(Problem)
    async def handle_problem(_request, error):
        return error.response()

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_request, _error):
        return Problem(
            "INVALID_INPUT",
            "One or more fields are invalid.",
            "Check the form and submit supported values.",
            422,
        ).response()

    @app.exception_handler(Exception)
    async def handle_internal(_request, _error):
        LOGGER.error("Operation failed with an internal error")
        return Problem(
            "INTERNAL",
            "The operation could not be completed.",
            "Check the local service configuration and try again.",
            500,
        ).response()

    def restrict(values):
        if mode == "demo" and any(isinstance(value, bytes) for value in values.values()):
            raise Problem(
                "DEMO_UPLOAD_DISABLED",
                "Uploads are disabled in synthetic demo mode.",
                "Use a synthetic cover and secret, or start local research mode.",
                403,
            )

    @routes.get("/health")
    async def health():
        return {"status": "ok", "mode": mode, "region_ready": registry.regions is not None}

    @routes.get("/capabilities")
    async def capabilities():
        gemini_state = public_gemini.state() if public_gemini else None
        return {
            "mode": mode,
            "uploads": mode == "local",
            "arbitrary_extraction": mode == "local",
            "gemini": gemini_state == "available"
            if production
            else mode == "local"
            and bool(os.getenv("GEMINI_API_KEY") and os.getenv("GRIDEH_GEMINI_MODEL")),
            "gemini_state": gemini_state,
            "admin_configured": bool(public_gemini and public_gemini.password),
            "max_upload_bytes": MAX_FILE,
            "max_side": 1024,
            "protocol": "GRDH PNG v1",
            "envelope": "GRPL v1",
            "expires_seconds": store.ttl,
            "default": Options().model_dump(),
        }

    @routes.get("/models")
    async def models():
        return registry.list_models()

    @routes.get("/demo/samples")
    async def samples():
        return [
            {"id": key, "title": title, "image": f"{PREFIX}/demo/samples/{key}"}
            for key, title in SAMPLES.items()
        ]

    @routes.get("/demo/samples/{name}")
    async def demo_image(name: str):
        return Response(await pool.run(lambda: sample_png(name)), media_type="image/png")

    @routes.get("/demo/secrets/{name}")
    async def demo_secret(name: str):
        return Response(
            await pool.run(lambda: png_bytes(secret_sample(name))), media_type="image/png"
        )

    @routes.post("/images/inspect", openapi_extra=FORM)
    async def inspect_image(request: Request):
        values = await fields(request)
        restrict(values)
        role = values.get("role", "cover")
        if role == "secret":
            if isinstance(values.get("secret"), bytes):
                array, _, native = await pool.run(
                    lambda: decode_png(values["secret"], ("L", "RGB", "RGBA"))
                )
                return details(array, native, len(values["secret"]))
            array = secret_sample(values.get("secret_sample", "glyph"))
            return details(array, "L" if array.ndim == 2 else "RGB", len(png_bytes(array)))
        array, data = await pool.run(lambda: load_cover(values))
        return details(array, "L", len(data))

    @routes.post("/regions/analyze", response_model=Result, openapi_extra=FORM)
    async def regions(request: Request):
        values = await fields(request)
        restrict(values)
        owner = request.state.session

        def operation():
            cover, _ = load_cover(values)
            result, images = analyze(cover, registry.config(options(values)))
            result["artifacts"] = {
                name: file_url(store, owner, file_png(data, name)) for name, data in images.items()
            }
            return result

        return await pool.run(operation)

    def get_envelope(kind, values, selected, owner):
        if kind == "text":
            text = values.get("text", "")
            if not isinstance(text, str) or len(text) > 200_000:
                raise Problem(
                    "INVALID_PAYLOAD",
                    "Text exceeds the input limit.",
                    "Use a shorter UTF-8 message.",
                )
            return text_payload(text, compress=selected.compress)
        if kind == "image":
            if isinstance(values.get("secret"), bytes):
                secret, _, _ = decode_png(values["secret"], ("L", "RGB", "RGBA"))
            else:
                secret = secret_sample(values.get("secret_sample", "glyph"))
            return image_payload(secret, compress=selected.compress)
        if kind == "report":
            try:
                approved = store.get(owner, str(values.get("approval_id", "")), ApprovedReport)
            except Problem as error:
                raise Problem(
                    "REPORT_APPROVAL",
                    "A valid approval is required.",
                    "Review and approve the report in this session.",
                    409,
                ) from error
            return report_payload(approved, compress=selected.compress)
        raise Problem(
            "PAYLOAD_TYPE", "Unknown payload type.", "Choose text, image, or report.", 404
        )

    async def payload_action(request, kind, execute):
        values = await fields(request)
        restrict(values)
        owner = request.state.session

        def operation():
            selected = options(values)
            config = registry.config(selected)
            cover, data = load_cover(values)
            try:
                envelope = get_envelope(kind, values, selected, owner)
            except (ValueError, UnicodeError) as error:
                raise Problem(
                    "INVALID_PAYLOAD",
                    "The payload is unsupported.",
                    "Check dimensions, encoding, and payload size.",
                ) from error
            if not execute:
                result = fit_payload(cover, envelope, config)[0]
                return finite(result)
            prepared = prepare(cover, config.assets.predictor, config.assets.regions)
            result, marked = embed_typed(
                cover, envelope, config, original_size=len(data), prepared=prepared
            )
            if marked is None:
                return finite(result)
            result["recovered_psnr_infinite"] = math.isinf(result["recovered_psnr"])
            metrics, previews = change_metrics(cover, marked, prepared.regions, prepared.prediction)
            token = store.put(owner, file_png(marked, "grideh-stego", "stego"))
            result["stego_id"] = token
            result["artifacts"] = {
                "stego": f"{PREFIX}/artifacts/{token}",
                "original": file_url(store, owner, file_png(data, "original")),
            }
            result["artifacts"].update(
                {
                    key: file_url(store, owner, file_png(value, key))
                    for key, value in previews.items()
                }
            )
            return finite(result | metrics)

        try:
            return await pool.run(operation)
        except ValidationError as error:
            raise Problem(
                "INVALID_INPUT",
                "The operation settings are invalid.",
                "Check the selected model and thresholds.",
            ) from error

    @routes.post("/capacity/{kind}", response_model=Result, openapi_extra=FORM)
    async def capacity(kind: str, request: Request):
        return await payload_action(request, kind, False)

    @routes.post("/embed/{kind}", response_model=Result, openapi_extra=FORM)
    async def embedding(kind: str, request: Request):
        return await payload_action(request, kind, True)

    @routes.post("/reports/generate")
    async def generate_report(request: Request, fields: Generate):
        local_config = (
            mode == "local" and os.getenv("GEMINI_API_KEY") and os.getenv("GRIDEH_GEMINI_MODEL")
        )
        public_config = public_gemini and public_gemini.password
        if fields.provider == "gemini" and not (fields.consent and (local_config or public_config)):
            raise Problem(
                "EXTERNAL_UNAVAILABLE",
                "External generation is unavailable or not approved.",
                "Use offline mode or configure Gemini and explicitly consent.",
                403,
            )

        def operation():
            provider = fields.provider
            fallback = False
            generator = None
            if public_gemini and provider == "gemini":
                generator = partial(public_gemini.generate, request.state.session)
            try:
                report = generate_synthetic_report(
                    fields.scenario,
                    "unknown" if production else fields.label,
                    length=min(fields.length, 4) if production else fields.length,
                    provider=provider,
                    allow_external=fields.consent,
                    generator=generator,
                )
            except GeminiFailure:
                if not public_gemini:
                    raise
                fallback = True
                report = generate_synthetic_report(fields.scenario, length=1)
            if production:
                report, info = report_size(report, fields, shorten=True)
            else:
                info = None
            return report, info, fallback

        try:
            report, info, fallback = await pool.run(operation)
        except (ValueError, RuntimeError) as error:
            raise Problem(
                "REPORT_PROVIDER",
                "The report provider did not return a usable report.",
                "Retry offline or check the external provider settings.",
                502,
            ) from error
        return {
            "report_id": store.put(request.state.session, report),
            "report": asdict(report),
            "fit": info,
            "fallback": fallback,
        }

    def report_size(report, fields, *, shorten=False):
        selected = fields.options or Options()
        cover = sample(fields.sample or "smooth")
        config = registry.config(selected)
        prepared = prepare(cover, config.assets.predictor, config.assets.regions)
        maximum = 5 if shorten else 1
        for attempt in range(maximum):
            envelope = report_payload(approve(report, confirmed=True), compress=selected.compress)
            fit = fit_payload(cover, envelope, config, prepared=prepared)[0]
            if fit["success"] or attempt + 1 == maximum or len(report.findings) <= 24:
                return report, {
                    "fits": fit["success"],
                    "required_bytes": fit["required_bytes"],
                    "available_bytes": fit["available_pixel_bytes"],
                    "findings_utf8_bytes": len(report.findings.encode("utf-8")),
                    "shortened": attempt > 0,
                }
            trimmed = report.findings[: len(report.findings) // 2].rstrip()
            report = replace(report, findings=trimmed + "…")
        raise AssertionError("Report fit loop did not terminate")

    @routes.post("/reports/edit")
    async def edit_report(request: Request, fields: EditReport):
        current = store.get(request.state.session, fields.report_id, Report)
        findings = fields.findings.strip()
        if not findings or re.search(r"AIza[A-Za-z0-9_-]{30,}", findings):
            raise Problem("REPORT_EDIT", "Review the report text.", "Use fictional text only.", 422)
        report = replace(current, findings=findings)
        if production:
            report, info = await pool.run(lambda: report_size(report, fields))
        else:
            info = None
        return {
            "report_id": store.put(request.state.session, report),
            "report": asdict(report),
            "fit": info,
        }

    if public_gemini:

        def auth(request: Request):
            token = request.cookies.get(ADMIN_COOKIE, "")
            public_gemini.authorize(token)
            return token

        @routes.post("/admin/login")
        async def admin_login(fields: AdminLogin):
            token = await pool.run(lambda: public_gemini.login(fields.password))
            response = JSONResponse({"authenticated": True})
            response.set_cookie(
                ADMIN_COOKIE,
                token,
                max_age=ADMIN_TTL,
                secure=True,
                httponly=True,
                samesite="strict",
                path="/api/v1/admin",
            )
            return response

        @routes.post("/admin/logout")
        async def admin_logout(request: Request):
            public_gemini.logout(auth(request))
            response = JSONResponse({"authenticated": False})
            response.delete_cookie(
                ADMIN_COOKIE, secure=True, httponly=True, samesite="strict", path="/api/v1/admin"
            )
            return response

        @routes.get("/admin/status")
        async def admin_status(request: Request):
            auth(request)
            return public_gemini.details()

        @routes.post("/admin/provider")
        async def admin_provider(request: Request, fields: ProviderToggle):
            auth(request)
            public_gemini.toggle(fields.enabled)
            return public_gemini.details()

        @routes.post("/admin/key")
        async def admin_key(request: Request, fields: ReplacementKey):
            token = auth(request)
            valid = await pool.run(
                lambda: public_gemini.replacement(token, fields.key, fields.activate)
            )
            if not valid:
                raise Problem(
                    "KEY_REJECTED",
                    "Replacement validation failed.",
                    "Check model access and credentials.",
                    422,
                )
            return {
                "validated": True,
                "activated": fields.activate,
                "key_identifier": public_gemini.details()["key_identifier"],
            }

    @routes.post("/reports/approve")
    async def approve_report(request: Request, fields: Approval):
        if not fields.confirmed:
            raise Problem(
                "REPORT_APPROVAL",
                "Explicit report review is required.",
                "Review the report and confirm approval.",
                409,
            )
        current = store.get(request.state.session, fields.report_id, Report)
        return {"approval_id": store.put(request.state.session, approve(current, confirmed=True))}

    @routes.post("/extract", response_model=Result, openapi_extra=FORM)
    async def extraction(request: Request):
        values = await fields(request)
        restrict(values)
        owner = request.state.session

        def operation():
            if isinstance(values.get("stego"), bytes):
                data = values["stego"]
            else:
                item = store.get(owner, str(values.get("artifact", "")), File)
                if item.purpose != "stego":
                    raise Problem(
                        "ARTIFACT_TYPE", "Select a marked PNG.", "Embed or upload a stego PNG."
                    )
                data = item.data
            _, info, _ = decode_png(data, ("L",))
            if KEY not in info:
                raise Problem(
                    "MISSING_METADATA",
                    "The GRDH recovery chunk is missing.",
                    "Use the untouched stego download.",
                )
            try:
                header, _ = decode_header(info[KEY])
            except (ValueError, TypeError) as error:
                raise bad_png(True) from error
            assets = registry.from_header(header)
            try:
                pixels, envelope = recover_png(io.BytesIO(data), assets.predictor, assets.regions)
                content = deserialize(envelope) if envelope.startswith(MAGIC) else None
                value = content.value() if content else envelope
            except (OSError, ValueError, TypeError) as error:
                raise bad_png(True) from error
            kind = content.kind if content else "binary"
            raw = content.raw if content else envelope
            payload = File(raw, "application/octet-stream", "payload.bin")
            response = {
                "success": True,
                "kind": kind,
                "payload_bytes": len(raw),
                "checksum_consistent": True,
                "independent_cover_match": None,
                "independent_payload_match": None,
            }
            if kind == "image":
                payload = file_png(png_bytes(value), "recovered-secret")
                response["image"] = details(value, content.metadata["mode"], len(payload.data))
            elif kind == "text":
                payload = File(raw, "text/plain; charset=utf-8", "recovered-text.txt")
                response["text"] = value
            elif kind == "report":
                payload = File(raw, "application/json", "recovered-report.json")
                response["report"] = asdict(value)
            if isinstance(values.get("cover"), bytes):
                original, _, _ = decode_png(values["cover"], ("L",))
                response["independent_cover_match"] = bool(np.array_equal(original, pixels))
            if kind == "image" and isinstance(values.get("secret"), bytes):
                original, _, _ = decode_png(values["secret"], ("L", "RGB", "RGBA"))
                response["independent_payload_match"] = bool(np.array_equal(original, value))
            if kind == "text" and isinstance(values.get("text"), str):
                response["independent_payload_match"] = values["text"] == value
            response["artifacts"] = {
                "recovered_cover": file_url(
                    store, owner, file_png(png_bytes(pixels), "recovered-cover")
                ),
                "payload": file_url(store, owner, payload),
            }
            response["metadata"] = {
                key: header.get(key)
                for key in (
                    "shape",
                    "mode",
                    "label",
                    "thresholds",
                    "payload_bytes",
                    "map_bytes",
                )
            }
            return response

        return await pool.run(operation)

    @routes.get("/artifacts/{token}")
    async def download(request: Request, token: str):
        value = store.get(request.state.session, token, File)
        return Response(
            value.data,
            media_type=value.media,
            headers={"Content-Disposition": f'inline; filename="{value.name}"'},
        )

    gallery = Gallery(mode, production=True) if production else Gallery(mode)

    @routes.get("/research/figures")
    def historical_figures():
        return gallery.listing()

    @routes.get("/research/{section}")
    async def research(section: str):
        if section not in {
            "overview",
            "dataset",
            "training",
            "evaluation",
            "comparison",
            "gallery",
            "day3",
        }:
            raise Problem(
                "RESEARCH_SECTION", "Unknown research section.", "Choose a listed dashboard.", 404
            )
        path = ROOT / "backend/research_data" / f"{section}.json"
        if not path.is_file():
            return {
                "charts": [],
                "message": "Verified aggregates are unavailable in this installation.",
            }
        return json.loads(path.read_text(encoding="utf-8"))

    @routes.get("/research/figure/{figure_id}")
    def research_figure(figure_id: str, thumbnail: bool = False, download: bool = False):
        data = gallery.image(figure_id, thumbnail)
        if data is not None:
            disposition = "attachment" if download else "inline"
            return Response(
                data,
                media_type="image/png",
                headers={"Content-Disposition": f'{disposition}; filename="{figure_id}.png"'},
            )
        raise Problem(
            "FIGURE_UNAVAILABLE",
            "The approved figure is unavailable.",
            "Open a listed aggregate figure.",
            404,
        )

    app.include_router(routes)
    return app


app = create_app()
