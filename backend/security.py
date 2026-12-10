"""Application-local resource and session controls."""

import asyncio
import hashlib
import hmac
import io
import json
import re
import secrets
import threading
import time
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass

import numpy as np
from PIL import Image, PngImagePlugin
from starlette.responses import JSONResponse

MAX_FILE = 4 * 1024 * 1024
MAX_BODY = 2 * MAX_FILE + 128 * 1024
MAX_SIDE = 1024
COOKIE = "grideh_session"
PngImagePlugin.MAX_TEXT_MEMORY = 4 * 1024 * 1024


class Problem(Exception):
    def __init__(self, code, message, resolution, status=400):
        super().__init__(message)
        self.code, self.message, self.resolution, self.status = code, message, resolution, status

    def response(self):
        return JSONResponse(
            {"error": {"code": self.code, "message": self.message, "resolution": self.resolution}},
            status_code=self.status,
        )


def bad_png(metadata=False):
    return Problem(
        "CORRUPT_STEGO" if metadata else "INVALID_PNG",
        "The marked PNG could not be verified." if metadata else "The file is not a supported PNG.",
        "Use the original downloaded GRDH PNG." if metadata else "Upload an intact 8-bit PNG.",
    )


def decode_png(contents, modes):
    if len(contents) > MAX_FILE:
        raise Problem("UPLOAD_LIMIT", "The PNG exceeds 4 MiB.", "Choose a smaller file.", 413)
    if len(contents) < 33 or contents[:8] != b"\x89PNG\r\n\x1a\n" or contents[12:16] != b"IHDR":
        raise bad_png()
    width, height = int.from_bytes(contents[16:20]), int.from_bytes(contents[20:24])
    if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
        raise Problem(
            "DIMENSION_LIMIT",
            "PNG sides must be between 1 and 1,024 pixels.",
            "Supply a supported native-size PNG.",
            413,
        )
    try:
        with Image.open(io.BytesIO(contents), formats=["PNG"]) as image:
            if (
                image.mode not in modes
                or contents[24] != 8
                or getattr(image, "n_frames", 1) != 1
                or "transparency" in image.info
            ):
                raise Problem(
                    "IMAGE_MODE",
                    "The native PNG mode or bit depth is unsupported.",
                    f"Use single-frame 8-bit {', '.join(modes)} PNG data.",
                )
            image.verify()
        with Image.open(io.BytesIO(contents), formats=["PNG"]) as image:
            pixels = np.asarray(image)
            return pixels, dict(image.info), image.mode
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise bad_png() from error


@dataclass(frozen=True)
class File:
    data: bytes
    media: str
    name: str
    purpose: str = "download"


class Store:
    def __init__(self, ttl=600, maximum=192, clock=time.monotonic, max_bytes=128 * 1024**2):
        self.ttl, self.maximum, self.clock = ttl, maximum, clock
        self.max_bytes, self.bytes = max_bytes, 0
        self.items = OrderedDict()
        self.lock = threading.Lock()

    def _remove(self, key):
        self.bytes -= self.items.pop(key)[3]

    def _expire(self):
        now = self.clock()
        for key in [key for key, value in self.items.items() if value[0] <= now]:
            self._remove(key)

    def put(self, owner, value):
        size = (
            len(value.data) if isinstance(value, File) else len(json.dumps(asdict(value)).encode())
        )
        if size > self.max_bytes:
            raise Problem(
                "ARTIFACT_LIMIT", "The artifact exceeds storage limits.", "Use less data.", 413
            )
        with self.lock:
            self._expire()
            while len(self.items) >= self.maximum or self.bytes + size > self.max_bytes:
                self._remove(next(iter(self.items)))
            token = secrets.token_urlsafe(24)
            self.items[token] = (self.clock() + self.ttl, owner, value, size)
            self.bytes += size
        return token

    def get(self, owner, token, type_):
        with self.lock:
            self._expire()
            item = self.items.get(token)
            if item and item[1] == owner and isinstance(item[2], type_):
                return item[2]
        raise Problem(
            "ITEM_UNAVAILABLE",
            "This session item is unavailable.",
            "Create it again in the current browser session.",
            404,
        )


class WorkPool:
    def __init__(self, timeout=30):
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="grideh")
        self.slots = threading.BoundedSemaphore(2)
        self.timeout = timeout

    async def run(self, function):
        if not self.slots.acquire(blocking=False):
            raise Problem("OVERLOADED", "Both processing slots are busy.", "Retry shortly.", 503)
        try:
            future = self.pool.submit(function)
        except RuntimeError:
            self.slots.release()
            raise
        future.add_done_callback(lambda _: self.slots.release())
        try:
            return await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(future)), self.timeout)
        except TimeoutError as error:
            raise Problem(
                "TIMEOUT",
                "Processing exceeded its response budget.",
                "Try a smaller cover or wait for the occupied slot to finish.",
                504,
            ) from error


class Boundary:
    """Bound multipart bodies before parsing and issue signed browser sessions."""

    def __init__(self, app, origins, production=False):
        self.app, self.origins = app, set(origins)
        self.production = production
        self.key = secrets.token_bytes(32)
        self.requests = OrderedDict()
        self.inflight = asyncio.Semaphore(8)

    def sign(self, token):
        return hmac.new(self.key, token.encode(), hashlib.sha256).hexdigest()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        from starlette.requests import Request

        request = Request(scope, receive)
        cookie = request.cookies.get(COOKIE, "").split(".")
        valid_cookie = (
            len(cookie) == 2
            and re.fullmatch(r"[a-f0-9]{32}", cookie[0]) is not None
            and re.fullmatch(r"[a-f0-9]{64}", cookie[1]) is not None
            and hmac.compare_digest(cookie[1], self.sign(cookie[0]))
        )
        token = cookie[0] if valid_cookie else secrets.token_hex(16)
        scope.setdefault("state", {})["session"] = token

        async def secured(message):
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                headers.extend(
                    [
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"cache-control", b"no-store"),
                    ]
                )
                if not valid_cookie:
                    value = (
                        f"{COOKIE}={token}.{self.sign(token)}; HttpOnly; SameSite=Strict; Path=/api"
                    )
                    if self.production:
                        value += "; Secure"
                    headers.append((b"set-cookie", value.encode()))
            await send(message)

        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            origin = request.headers.get("origin")
            if (self.production or origin is not None) and origin not in self.origins:
                await Problem(
                    "ORIGIN",
                    "This browser origin is not allowed.",
                    "Open the configured local application URL.",
                    403,
                ).response()(scope, receive, secured)
                return
            now = time.monotonic()
            client = request.client.host if request.client else "local"
            events = self.requests.setdefault(client, deque())
            self.requests.move_to_end(client)
            if len(self.requests) > 512:
                self.requests.popitem(last=False)
            while events and now - events[0] > 60:
                events.popleft()
            if len(events) >= 90 or self.inflight.locked():
                await Problem(
                    "RATE_LIMIT",
                    "The request budget is temporarily full.",
                    "Wait a moment before retrying.",
                    429,
                ).response()(scope, receive, secured)
                return
            events.append(now)
            async with self.inflight:
                body = bytearray()
                try:
                    async with asyncio.timeout(15):
                        async for chunk in request.stream():
                            limit = 128 * 1024 if self.production else MAX_BODY
                            if len(body) + len(chunk) > limit:
                                raise Problem(
                                    "UPLOAD_LIMIT",
                                    "The request exceeds the upload limit.",
                                    "Use smaller PNG files.",
                                    413,
                                )
                            body.extend(chunk)
                except TimeoutError:
                    await Problem(
                        "UPLOAD_TIMEOUT",
                        "The upload did not arrive in time.",
                        "Retry the upload.",
                        408,
                    ).response()(scope, receive, secured)
                    return
                except Problem as error:
                    await error.response()(scope, receive, secured)
                    return
                sent = False

                async def replay():
                    nonlocal sent
                    if sent:
                        return await receive()
                    sent = True
                    return {"type": "http.request", "body": bytes(body), "more_body": False}

                await self.app(scope, replay, secured)
        else:
            await self.app(scope, receive, secured)
