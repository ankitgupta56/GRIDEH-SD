"""Process-local public provider limits and administrator controls."""

import hashlib
import hmac
import http.client
import json
import logging
import os
import random
import re
import secrets
import threading
import time
from datetime import datetime, timezone

from grideh.payloads.reports import GeminiFailure, _gemini

from .security import Problem

LOGGER = logging.getLogger("grideh.public_gemini")
ADMIN_COOKIE = "grideh_admin"
ADMIN_TTL = 900
MODEL = re.compile(r"gemini-[a-zA-Z0-9.-]{1,80}")
KEY = re.compile(r"(?=.{20,128}\Z)(?:AQ\.)?[a-zA-Z0-9_-]+")
GOOGLE_KEY_PATTERN = re.compile(r"(?:AIza|AQ\.)[A-Za-z0-9_-]{30,}")


def validate_key(key, model):
    """Check model metadata without a generation operation."""
    connection = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=5)
    try:
        connection.request("GET", f"/v1beta/models/{model}", headers={"x-goog-api-key": key})
        response = connection.getresponse()
        if response.status != 200:
            return False
        raw = response.read(32_769)
        return len(raw) <= 32_768 and "generateContent" in json.loads(raw).get(
            "supportedGenerationMethods", []
        )
    except (OSError, http.client.HTTPException, ValueError, TypeError, AttributeError):
        return False
    finally:
        connection.close()


class PublicGemini:
    def __init__(self, *, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.network = threading.BoundedSemaphore(1)
        digest = os.getenv("GRIDEH_ADMIN_PASSWORD_HASH", "")
        match = re.fullmatch(r"pbkdf2-sha256\$([a-f0-9]{32})\$([a-f0-9]{64})", digest)
        self.password = tuple(bytes.fromhex(part) for part in match.groups()) if match else None
        model = os.getenv("GRIDEH_GEMINI_MODEL", "gemini-3.5-flash-lite")
        key = os.getenv("GEMINI_API_KEY", "")
        self.model = model if MODEL.fullmatch(model) and (not key or key not in model) else None
        self.key = key if KEY.fullmatch(key) else None
        self.enabled = os.getenv("GRIDEH_PUBLIC_GEMINI") == "1"
        self.identifier = self.new_identifier() if self.key else None
        self.sessions = {}
        self.login_attempts = 0
        self.login_until = 0
        self.cooldown = 0
        self.quota = False
        self.day = None
        self.requests = 0
        self.usage = {}
        limit = os.getenv("GRIDEH_GEMINI_DAILY_BUDGET", "15")
        self.limit = min(100, max(1, int(limit))) if re.fullmatch(r"\d{1,3}", limit) else 15
        self.last_success = None
        self.last_error = None
        self.successes = self.failures = 0

    @staticmethod
    def new_identifier():
        return "••••-" + secrets.token_hex(4)

    def state(self):
        with self.lock:
            self._refresh_day()
            if not (self.password and self.enabled):
                return "disabled"
            if not (self.key and self.model):
                return "offline"
            if self.clock() < self.cooldown:
                return "quota_exhausted" if self.quota else "temporarily_unavailable"
            return "offline" if self.requests >= self.limit else "available"

    def login(self, password):
        with self.lock:
            now = self.clock()
            if now >= self.login_until:
                self.login_until = now + 60
                self.login_attempts = 0
            if self.login_attempts >= 5:
                raise Problem(
                    "ADMIN_RATE_LIMIT", "Too many login attempts.", "Wait one minute.", 429
                )
            self.login_attempts += 1
            if self.password is None:
                raise self.denied()
            salt, expected = self.password
            actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
            if not hmac.compare_digest(actual, expected):
                LOGGER.warning("Gemini administrator login rejected")
                raise self.denied()
            token = secrets.token_urlsafe(32)
            self.sessions = {token: now + ADMIN_TTL}
            LOGGER.warning("Gemini administrator authenticated")
            return token

    @staticmethod
    def denied():
        return Problem("ADMIN_REQUIRED", "Administrator authentication required.", "Sign in.", 401)

    def authorize(self, token):
        with self.lock:
            if self.sessions.get(token, 0) <= self.clock():
                self.sessions.pop(token, None)
                raise self.denied()

    def logout(self, token):
        with self.lock:
            self.sessions.pop(token, None)

    def details(self):
        state = self.state()
        with self.lock:
            return {
                "state": state,
                "enabled": self.enabled,
                "model": self.model,
                "key_identifier": self.identifier,
                "last_success": self.last_success,
                "last_error": self.last_error,
                "successful_requests": self.successes,
                "failed_requests": self.failures,
                "offline_fallback": True,
                "daily_application_budget": self.limit,
                "attempts_today": self.requests,
                "runtime_only": True,
            }

    def toggle(self, enabled):
        with self.lock:
            self.enabled = enabled
        LOGGER.warning("Gemini administrator changed runtime availability")

    def replacement(self, token, key, activate):
        if not KEY.fullmatch(key) or not self.model or key in self.model:
            return False
        if not self.network.acquire(blocking=False):
            raise Problem("PROVIDER_BUSY", "Provider is busy.", "Try again shortly.", 429)
        try:
            valid = validate_key(key, self.model)
            self.authorize(token)
            if valid and activate:
                with self.lock:
                    self.key, self.identifier = key, self.new_identifier()
                LOGGER.warning("Gemini replacement credential activated for this process")
            elif not valid:
                LOGGER.warning("Gemini replacement credential rejected")
            return valid
        finally:
            self.network.release()

    def _refresh_day(self):
        today = datetime.now(timezone.utc).date()
        if self.day != today:
            self.day, self.requests, self.usage = today, 0, {}

    def _reserve(self, owner):
        with self.lock:
            self._refresh_day()
            if (
                not (self.password and self.key and self.model and self.enabled)
                or self.clock() < self.cooldown
                or self.requests >= self.limit
                or self.usage.get(owner, 0) >= 3
            ):
                raise GeminiFailure("public_budget", "provider_unavailable")
            self.requests += 1
            self.usage[owner] = self.usage.get(owner, 0) + 1
            return self.key, self.model

    def generate(self, owner, scenario, length):
        if not self.network.acquire(blocking=False):
            raise GeminiFailure("concurrency", "provider_busy")
        try:
            for attempt in range(2):
                credentials = self._reserve(owner)
                try:
                    text = _gemini(scenario, min(length, 4), credentials=credentials)
                    if credentials[0] in text or GOOGLE_KEY_PATTERN.search(text):
                        raise GeminiFailure("output", "invalid_response")
                except GeminiFailure as error:
                    status = getattr(error, "status", None)
                    retry_after = getattr(error, "retry_after", 0)
                    transient = status in {500, 502, 503} or error.category == "transport_error"
                    with self.lock:
                        self.failures += 1
                        self.last_error = error.category
                        if status == 429:
                            self.quota = True
                            self.cooldown = self.clock() + max(120, retry_after)
                        elif not transient or attempt or retry_after > 1:
                            self.quota = False
                            self.cooldown = self.clock() + max(45, retry_after)
                    if not transient or attempt or retry_after > 1:
                        raise
                    time.sleep(max(0.2 + random.uniform(0, 0.2), retry_after))
                else:
                    with self.lock:
                        self.successes += 1
                        self.last_success = datetime.now(timezone.utc).isoformat()
                        self.last_error = None
                    return text
        finally:
            self.network.release()
