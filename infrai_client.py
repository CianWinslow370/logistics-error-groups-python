import os
import time
import uuid
from typing import Any

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    """Small REST client shared by the error recorder and queue worker."""

    def __init__(self, base_url: str = "https://api.infrai.cc"):
        self.base_url = base_url.rstrip("/")
        self.key = os.environ["INFRAI_API_KEY"]

    def call(self, method: str, path: str, payload: dict | None = None, *, retryable: bool = False) -> dict:
        headers = {"Authorization": f"Bearer {self.key}"}
        if retryable:
            headers["Idempotency-Key"] = str(uuid.uuid4())
        for attempt in range(4):
            response = requests.request(method, f"{self.base_url}{path}", json=payload, headers=headers, timeout=30)
            envelope = response.json()
            if response.status_code == 429 and attempt < 3:
                delay = response.headers.get("Retry-After")
                time.sleep(float(delay) if delay else 2**attempt)
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error") or {}
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, response.status_code)
            if response.status_code >= 500:
                raise requests.HTTPError(f"Infrai transport error: {response.status_code}")
            return envelope.get("data") or {}
        raise requests.HTTPError("Infrai request retry limit reached")

    def capture(self, payload: dict) -> dict:
        return self.call("POST", "/v1/errors/capture", payload, retryable=True)

    def consume(self, queue: str, max_messages: int, visibility_timeout: int) -> dict:
        return self.call("POST", "/v1/queue/consume", {"queue": queue, "max_messages": max_messages, "visibility_timeout": visibility_timeout})
