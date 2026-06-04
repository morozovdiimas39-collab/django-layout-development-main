"""
Серверные запросы к существующим облачным функциям (как раньше из Next).
Браузер к ним не ходит — только Django.
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 25


def _request_json(
    url: str,
    *,
    method: str = "GET",
    data: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    body_bytes = None
    hdrs = {"Accept": "application/json", **(headers or {})}
    if data is not None:
        body_bytes = json.dumps(data).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body_bytes, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            if not raw.strip():
                return None
            return json.loads(raw)
    except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, OSError) as e:
        logger.warning("yandex fetch failed %s %s", url, e)
        return None


def fetch_content_map(content_url: str) -> dict[str, str]:
    data = _request_json(content_url)
    if not isinstance(data, list):
        return {}
    out: dict[str, str] = {}
    for row in data:
        if isinstance(row, dict) and row.get("key"):
            out[str(row["key"])] = str(row.get("value") or "")
    return out


def fetch_gallery_list(gallery_url: str, resource: str) -> list[dict[str, Any]]:
    url = f"{gallery_url}?resource={urllib.parse.quote(resource)}"
    data = _request_json(url)
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict) and isinstance(data.get("items"), list):
        return [x for x in data["items"] if isinstance(x, dict)]
    return []


def fetch_blog_paginated(
    gallery_url: str, *, page: int = 1, per_page: int = 100
) -> tuple[list[dict[str, Any]], int]:
    """Публичный список статей (только published на стороне API)."""
    q = urllib.parse.urlencode({"resource": "blog", "page": page, "per_page": per_page})
    data = _request_json(f"{gallery_url}?{q}")
    if not isinstance(data, dict):
        return [], 0
    items = data.get("items") or []
    if not isinstance(items, list):
        return [], 0
    rows = [x for x in items if isinstance(x, dict)]
    total_pages = int(data.get("total_pages") or 1)
    return rows, total_pages


def fetch_modules(modules_url: str, course_type: str) -> list[dict[str, Any]]:
    """Модули курса (`course_type=acting` и т.д.), как в Next `API_URLS.modules`."""
    q = urllib.parse.urlencode({"course_type": course_type})
    data = _request_json(f"{modules_url}?{q}")
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    return []


def fetch_blog_by_slug(gallery_url: str, slug: str) -> dict[str, Any] | None:
    q = urllib.parse.urlencode({"resource": "blog", "slug": slug})
    data = _request_json(f"{gallery_url}?{q}")
    if isinstance(data, list) and data and isinstance(data[0], dict):
        return data[0]
    return None


def post_lead(leads_url: str, payload: dict[str, Any]) -> tuple[bool, str]:
    data = _request_json(leads_url, method="POST", data=payload)
    if data is None:
        return False, "Нет ответа от сервера"
    if isinstance(data, dict) and data.get("error"):
        return False, str(data["error"])
    return True, "ok"
