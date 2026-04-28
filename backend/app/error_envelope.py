"""统一 API 错误体 { code, message, request_id }；request_id 由中间件写入 ContextVar。"""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any

request_id_cv: ContextVar[str] = ContextVar("request_id_cv", default="")


def message_from_detail(detail: Any) -> str:
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):
        return str(detail)
    if isinstance(detail, dict):
        return str(detail.get("message", detail))
    return str(detail)


def error_envelope(status_code: int, detail: Any, *, request_id_fallback: str = "") -> dict:
    rid = request_id_cv.get() or request_id_fallback
    return {
        "code": status_code,
        "message": message_from_detail(detail),
        "request_id": rid,
    }
