"""Слияние SEO-FAQ и API, как `src/lib/acting-faq-merge.ts` (читает `src/data/acting-seo-faq.ts`)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from django.conf import settings

ACTING_FAQ_TITLE = "Вопросы о курсе актёрского мастерства в Москве"
ACTING_FAQ_INTRO = (
    "Актёрское искусство, театральные курсы и путь к кино — ответы для тех, кто выбирает школу и формат занятий."
)


def _normalize_question(q: str) -> str:
    return (
        q.lower()
        .replace("\u00a0", " ")
        .strip()
        .rstrip("?!.")
        .replace("  ", " ")
    )


def _load_seo_pairs_from_repo() -> list[dict[str, str]]:
    root = Path(settings.BASE_DIR).resolve().parent
    ts = root / "src" / "data" / "acting-seo-faq.ts"
    if not ts.is_file():
        return []
    raw = ts.read_text(encoding="utf-8")
    out: list[dict[str, str]] = []
    for m in re.finditer(
        r"question:\s*\n\s*'([^']*)',\s*\n\s*answer:\s*\n\s*'([^']*)',",
        raw,
    ):
        out.append({"question": m.group(1), "answer": m.group(2)})
    return out


def merge_acting_seo_faq_with_api(api_faq: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seo_pairs = _load_seo_pairs_from_repo()
    seo: list[dict[str, Any]] = [
        {"id": -(i + 1), "question": p["question"], "answer": p["answer"], "order_num": i}
        for i, p in enumerate(seo_pairs)
    ]
    keys = {_normalize_question(p["question"]) for p in seo_pairs}
    rest: list[dict[str, Any]] = []
    for item in sorted(api_faq, key=lambda x: int(x.get("order_num") or 0)):
        q = str(item.get("question") or "")
        if _normalize_question(q) in keys:
            continue
        rest.append(item)
    return seo + rest
