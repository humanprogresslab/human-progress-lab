"""Fire-and-forget review webhook for newly pending community items.

The payload is only ``{"id", "type", "created_at"}``. Failures never block
or undo a submission. Secrets are never written to logs.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import threading
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import current_app, has_app_context

from .config import is_serverless

log = logging.getLogger("hpl.review_webhook")

TIMEOUT_SECONDS = 2.0
ALLOWED_TYPES = ("note", "answer", "comment", "reply")


def webhook_settings(config=None) -> tuple[str, str]:
    cfg = config
    if cfg is None and has_app_context():
        cfg = current_app.config
    if cfg is None:
        return "", ""
    url = str(cfg.get("REVIEW_WEBHOOK_URL") or "").strip()
    secret = str(cfg.get("REVIEW_WEBHOOK_SECRET") or "").strip()
    return url, secret


def payload_bytes(review_id: int, item_type: str, created_at: str) -> bytes:
    body = {
        "id": int(review_id),
        "type": item_type,
        "created_at": created_at,
    }
    return json.dumps(body, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def sign_body(secret: str, raw: bytes) -> str:
    digest = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def item_type_for_thread(open_call_id) -> str:
    return "answer" if open_call_id else "note"


def item_type_for_comment(parent_id) -> str:
    return "reply" if parent_id else "comment"


def _send(url: str, secret: str, raw: bytes) -> None:
    headers = {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": sign_body(secret, raw),
    }
    request = Request(url, data=raw, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            response.read(64)
    except HTTPError as exc:
        log.warning("review webhook HTTP %s", exc.code)
    except URLError:
        log.warning("review webhook request failed")
    except Exception:
        log.warning("review webhook request failed")


def notify_pending_review(review_id: int, item_type: str, created_at: str) -> None:
    """POST the pending-item ping after the submission commit. Never raises."""
    try:
        if item_type not in ALLOWED_TYPES:
            return
        url, secret = webhook_settings()
        if not url or not secret:
            return
        raw = payload_bytes(review_id, item_type, created_at)
        testing = bool(has_app_context() and current_app.config.get("TESTING"))
        serverless = bool(
            (has_app_context() and current_app.config.get("SERVERLESS")) or is_serverless()
        )
        if testing or serverless:
            _send(url, secret, raw)
            return
        thread = threading.Thread(
            target=_send, args=(url, secret, raw), name="review-webhook", daemon=True
        )
        thread.start()
    except Exception:
        log.warning("review webhook skipped after error")
