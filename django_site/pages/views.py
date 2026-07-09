"""Серверные вьюхи: HTML без REST API для фронта."""
from __future__ import annotations

import json
import re
from typing import Any

import bleach
from django.conf import settings
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest, HttpResponseRedirect
from django.shortcuts import render
from django.utils.html import escape
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_http_methods

from integrations import yandex

from .acting_faq import ACTING_FAQ_INTRO, ACTING_FAQ_TITLE, merge_acting_seo_faq_with_api
from .seats import seats_remaining
from .utils_dates import format_date_ru


def phone_to_digits(masked: str) -> str:
    digits = re.sub(r"\D", "", masked or "")
    if len(digits) == 10 and digits.startswith("9"):
        return "7" + digits
    if len(digits) == 11 and digits.startswith("8"):
        return "7" + digits[1:]
    if len(digits) >= 11:
        return digits if digits.startswith("7") else "7" + digits[-10:]
    return digits


def _ctx(
    request: HttpRequest,
    title: str,
    description: str,
    *,
    canonical_path: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    origin = getattr(settings, "SITE_CANONICAL_ORIGIN", "https://kazbek-meretukov.ru")
    ctx: dict[str, Any] = {
        "page_title": title,
        "page_description": description,
        "canonical_url": f"{origin}{canonical_path}",
        "robots_meta": "index, follow",
    }
    if extra:
        ctx.update(extra)
    return ctx


def _attach_content(request: HttpRequest) -> dict[str, str]:
    if not hasattr(request, "_content_map"):
        request._content_map = yandex.fetch_content_map(settings.YANDEX_CONTENT_URL)  # type: ignore[attr-defined]
    return request._content_map  # type: ignore[attr-defined]


ACTING_SKILLS = [
    "Работать с текстом и создавать убедительные образы",
    "Естественно вести себя перед камерой и на крупных планах",
    "Понимать отличия театра и кино, применять кино-выразительность",
    "Записывать профессиональные самопробы для кастингов",
]
ORATORY_SKILLS = [
    "Строить убедительные выступления и презентации",
    "Владеть голосом, улучшить дикцию и интонацию",
    "Преодолевать страх публичных выступлений",
    "Работать с аудиторией и удерживать внимание",
]
ACTING_CARDS_SKILLS = [
    "Чувствовать себя естественно и органично перед камерой",
    "Показывать диапазон эмоций и актёрских состояний в кадре",
    "Записывать профессиональную визитку в 4К с режиссёрской поддержкой",
    "Получать материал, который работает на кастингах и помогает продвигаться",
]

PAGE_SLUGS: dict[str, tuple[str, str, str]] = {
    "teacher": (
        "Преподаватели | Казбек Меретуков",
        "Казбек Меретуков — режиссёр телесериалов, ТЕФИ-2012. Курсы актёрского и ораторского мастерства в Москве.",
        "/teacher",
    ),
    "contacts": (
        "Контакты | Казбек Меретуков",
        "Адрес, телефон и форма записи на курсы школы Казбека Меретукова в Москве.",
        "/contacts",
    ),
    "team": (
        "Команда школы | Казбек Меретуков",
        "Преподаватели актёрского и ораторского мастерства школы Казбека Меретукова.",
        "/team",
    ),
    "subscribe": (
        "Подписаться — Telegram | Казбек Меретуков",
        "Материалы, новости и анонсы актёрской школы в Telegram.",
        "/subscribe",
    ),
    "realtors": (
        "Ораторское мастерство для риелторов | Казбек Меретуков",
        "Курс для риелторов: презентации объектов, переговоры, холодные звонки. Москва.",
        "/realtors",
    ),
    "reviews": (
        "Отзывы учеников | Казбек Меретуков",
        "Отзывы учеников школы актёрского и ораторского мастерства.",
        "/reviews",
    ),
    "showreel": (
        "Актёрский шоурил | Казбек Меретуков",
        "Монтаж актёрского шоурила с режиссёрской поддержкой: подборка сцен, готовый материал для кастингов и агентств.",
        "/showreel",
    ),
    "settings": ("Настройки", "Служебная страница.", "/settings"),
    "metrika-goal": ("Цель Метрики", "Служебная страница.", "/metrika-goal"),
}

STATIC_SITEMAP_PATHS = [
    ("", "1.0", "weekly"),
    ("acting", "0.9", "weekly"),
    ("acting/probnoe", "0.85", "weekly"),
    ("oratory", "0.9", "weekly"),
    ("acting-cards", "0.9", "weekly"),
    ("teacher", "0.8", "monthly"),
    ("team", "0.7", "monthly"),
    ("reviews", "0.7", "weekly"),
    ("contacts", "0.6", "monthly"),
    ("showreel", "0.7", "monthly"),
    ("realtors", "0.8", "monthly"),
    ("blog", "0.8", "weekly"),
    ("subscribe", "0.5", "monthly"),
]


def home(request: HttpRequest) -> HttpResponse:
    content = _attach_content(request)
    reviews = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "reviews")
    blog_items, _ = yandex.fetch_blog_paginated(settings.YANDEX_GALLERY_URL, page=1, per_page=100)
    team = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "team")
    gallery = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "gallery")
    blog = blog_items[:3]
    for r in reviews:
        try:
            r["rating"] = int(r.get("rating") or 5)
        except (TypeError, ValueError):
            r["rating"] = 5

    phone = content.get("phone") or "+7 (999) 123-45-67"
    address = content.get("address") or "Москва"
    working_hours = content.get("working_hours") or "Ежедневно: 10:00 - 21:00"
    trial_date = format_date_ru(content.get("trial_date")) if content.get("trial_date") else "25 марта 2026"
    course_start = format_date_ru(content.get("course_start_date")) if content.get("course_start_date") else "1 апреля 2026"
    oratory_trial = format_date_ru(content.get("oratory_trial_date")) if content.get("oratory_trial_date") else "27 марта 2026"
    oratory_start = (
        format_date_ru(content.get("oratory_course_start_date"))
        if content.get("oratory_course_start_date")
        else "3 апреля 2026"
    )
    cards_start = (
        format_date_ru(content.get("acting_cards_start_date"))
        if content.get("acting_cards_start_date")
        else "15 марта 2026"
    )

    avg_rating = "5.0"
    if reviews:
        s = sum(int(r.get("rating") or 5) for r in reviews)
        avg_rating = f"{s / len(reviews):.1f}"

    origin = settings.SITE_CANONICAL_ORIGIN
    json_ld_org = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": "Школа актёрского и ораторского мастерства Казбека Меретукова",
        "description": "Профессиональное обучение актёрскому и ораторскому мастерству от режиссёра телесериалов. Победитель ТЕФИ-2012",
        "url": f"{origin}/",
        "telephone": phone,
        "address": {"@type": "PostalAddress", "addressLocality": address, "addressCountry": "RU"},
        "priceRange": "₽₽",
    }
    if reviews:
        json_ld_org["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": avg_rating,
            "reviewCount": len(reviews),
        }
    json_ld_bc = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Главная", "item": f"{origin}/"},
        ],
    }

    title = "Актёрское и ораторское мастерство в Москве | Казбек Меретуков"
    desc = (
        "Курсы актёрского и ораторского мастерства: режиссёр телесериалов, ТЕФИ-2012. "
        "Для взрослых и детей. Пробное занятие бесплатно."
    )
    ctx = _ctx(request, title, desc, canonical_path="/")
    seats_acting = seats_remaining(content.get("trial_date"), max_seats=12)
    seats_oratory = seats_remaining(content.get("oratory_trial_date"), max_seats=12)
    seats_cards = seats_remaining(content.get("acting_cards_start_date"), max_seats=8, min_seats=2)

    gallery_for_json: list[dict[str, str]] = []
    for img in gallery:
        u = img.get("url") or img.get("image_url")
        if u:
            cap = str(img.get("caption") or "")[:800]
            gallery_for_json.append({"url": str(u), "caption": cap})

    ctx.update(
        {
            "content": content,
            "reviews": reviews,
            "blog": blog,
            "team": team,
            "gallery": gallery,
            "phone": phone,
            "address": address,
            "working_hours": working_hours,
            "trial_date": trial_date,
            "course_start_date": course_start,
            "oratory_trial_date": oratory_trial,
            "oratory_start_date": oratory_start,
            "acting_cards_start_date": cards_start,
            "average_rating": avg_rating,
            "acting_skills": ACTING_SKILLS,
            "oratory_skills": ORATORY_SKILLS,
            "acting_cards_skills": ACTING_CARDS_SKILLS,
            "json_ld_org": mark_safe(json.dumps(json_ld_org, ensure_ascii=False)),
            "json_ld_bc": mark_safe(json.dumps(json_ld_bc, ensure_ascii=False)),
            "telegram_default": content.get("telegram_url") or "https://t.me/meretukovbot",
            "acting_tg": content.get("acting_telegram_url") or content.get("telegram_url") or "https://t.me/meretukovbot",
            "oratory_tg": content.get("oratory_telegram_url") or content.get("telegram_url") or "https://t.me/meretukovbot",
            "cards_tg": content.get("acting_cards_telegram_url") or content.get("telegram_url") or "https://t.me/meretukovbot",
            "seats_acting": seats_acting,
            "seats_oratory": seats_oratory,
            "seats_cards": seats_cards,
            "gallery_for_json": gallery_for_json,
        }
    )
    return render(request, "pages/home.html", ctx)


@require_http_methods(["POST"])
def lead_submit(request: HttpRequest) -> HttpResponse:
    phone_raw = request.POST.get("phone", "")
    source = (request.POST.get("source") or "django").strip()[:120]
    course = (request.POST.get("course") or "").strip() or None
    digits = phone_to_digits(phone_raw)
    if len(digits) < 11:
        return HttpResponseBadRequest("Номер указан не полностью")
    payload: dict[str, Any] = {
        "phone": digits,
        "source": source,
        "utm": {},
    }
    if course:
        payload["course"] = course
    ok, msg = yandex.post_lead(settings.YANDEX_LEADS_URL, payload)
    if not ok:
        return HttpResponseBadRequest(msg)
    nxt = request.POST.get("next") or "/"
    if not str(nxt).startswith("/"):
        nxt = "/"
    sep = "&" if ("?" in nxt) else "?"
    return HttpResponseRedirect(nxt + sep + "lead=ok")


def blog_list(request: HttpRequest) -> HttpResponse:
    _attach_content(request)
    items: list[dict[str, Any]] = []
    pg = 1
    while pg <= 20:
        chunk, total_pages = yandex.fetch_blog_paginated(
            settings.YANDEX_GALLERY_URL, page=pg, per_page=50
        )
        items.extend(chunk)
        if pg >= total_pages:
            break
        pg += 1
    ctx = _ctx(
        request,
        "Блог школы | Казбек Меретуков",
        "Материалы и новости школы: ораторика, актёрское мастерство, истории учеников.",
        canonical_path="/blog",
        extra={"posts": items, "content": _attach_content(request)},
    )
    return render(request, "pages/blog_list.html", ctx)


def blog_detail(request: HttpRequest, slug: str) -> HttpResponse:
    _attach_content(request)
    post = yandex.fetch_blog_by_slug(settings.YANDEX_GALLERY_URL, slug)
    if not post:
        return render(
            request,
            "pages/blog_missing.html",
            _ctx(
                request,
                "Статья не найдена",
                "Такой записи в блоге нет.",
                canonical_path=f"/blog/{slug}",
                extra={"slug": slug, "content": _attach_content(request)},
            ),
            status=404,
        )
    raw_html = str(post.get("content") or "")
    safe_html = bleach.clean(
        raw_html,
        tags=[
            "p",
            "br",
            "strong",
            "em",
            "b",
            "i",
            "u",
            "ul",
            "ol",
            "li",
            "h1",
            "h2",
            "h3",
            "h4",
            "blockquote",
            "a",
            "img",
            "span",
            "div",
            "pre",
            "code",
            "hr",
        ],
        attributes={
            "a": ["href", "title", "rel", "target"],
            "img": ["src", "alt", "title", "width", "height", "loading"],
        },
        strip=True,
    )
    meta_title = (post.get("seo_title") or "").strip() or str(post.get("title") or "")
    desc_raw = (
        (post.get("seo_description") or "").strip()
        or (post.get("excerpt") or "").strip()
        or bleach.clean(raw_html, tags=[], strip=True)[:200]
    )
    desc = (desc_raw[:155] + "…") if len(desc_raw) > 155 else desc_raw
    slug_final = str(post.get("slug") or slug)
    ctx = _ctx(
        request,
        f"{meta_title} | Блог",
        desc or "Статья блога школы Казбека Меретукова.",
        canonical_path=f"/blog/{slug_final}",
        extra={
            "post": post,
            "body_html": safe_html,
            "article_heading": str(post.get("title") or slug),
            "content": _attach_content(request),
        },
    )
    return render(request, "pages/blog_detail.html", ctx)


def _norm_rating_reviews(reviews: list[dict[str, Any]]) -> None:
    for r in reviews:
        try:
            r["rating"] = int(r.get("rating") or 5)
        except (TypeError, ValueError):
            r["rating"] = 5


def _gallery_script(page_lid: str, gallery: list[dict[str, Any]]) -> tuple[str, bool]:
    items: list[dict[str, str]] = []
    for img in gallery:
        u = img.get("url") or img.get("image_url")
        if u:
            items.append({"url": str(u), "caption": str(img.get("caption") or "")[:800]})
    if not items:
        return "", False
    safe_lid = re.sub(r"[^a-z0-9_-]", "", page_lid) or "gallery"
    payload = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    return mark_safe(f'<script type="application/json" id="{safe_lid}-gallery-data">{payload}</script>'), True


def _enrich_modules(modules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for m in modules:
        desc = str(m.get("description") or "")
        m["description_lines"] = [
            ln.strip().lstrip("- ").strip() for ln in desc.split("\n") if ln.strip()
        ]
    modules.sort(key=lambda x: int(x.get("order_num") or 0))
    return modules


def _acting_json_ld(
    origin: str, reviews: list[dict[str, Any]], acting_faq: list[dict[str, Any]]
) -> dict[str, Any]:
    course_schema = {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": "Курс актёрского мастерства в Москве",
        "description": (
            "Профессиональное обучение актёрскому мастерству от режиссёра телесериалов. "
            "Работа на камеру, съёмка короткометражного фильма, практические упражнения. Продолжительность около 3 месяцев."
        ),
        "url": f"{origin}/acting",
        "timeRequired": "P3M",
        "offers": {
            "@type": "Offer",
            "price": "3000",
            "priceCurrency": "RUB",
            "availability": "https://schema.org/InStock",
            "url": f"{origin}/acting",
        },
        "provider": {
            "@type": "Organization",
            "name": "Школа актёрского мастерства Казбека Меретукова",
            "sameAs": origin,
            "url": origin + "/",
        },
        "instructor": {
            "@type": "Person",
            "name": "Казбек Меретуков",
            "url": f"{origin}/teacher",
            "jobTitle": "Режиссёр, преподаватель",
        },
    }
    person_schema = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": "Казбек Меретуков",
        "jobTitle": "Режиссёр, преподаватель актёрского мастерства",
        "url": f"{origin}/teacher",
        "award": "ТЭФИ",
        "worksFor": {
            "@type": "Organization",
            "name": "Школа актёрского мастерства Казбека Меретукова",
            "url": origin + "/",
        },
    }
    reviews_schema: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Школа актёрского мастерства Казбека Меретукова",
        "review": [
            {
                "@type": "Review",
                "author": {"@type": "Person", "name": str(r.get("name") or "Ученик")},
                "reviewRating": {
                    "@type": "Rating",
                    "ratingValue": int(r.get("rating") or 5),
                    "bestRating": "5",
                },
                "reviewBody": str(r.get("text") or ""),
            }
            for r in reviews[:10]
        ],
    }
    if reviews:
        s = sum(int(r.get("rating") or 5) for r in reviews)
        reviews_schema["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": f"{s / len(reviews):.1f}",
            "reviewCount": len(reviews),
            "bestRating": "5",
            "worstRating": "1",
        }
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item.get("question"),
                "acceptedAnswer": {"@type": "Answer", "text": item.get("answer")},
            }
            for item in acting_faq
            if item.get("question") and item.get("answer")
        ],
    }
    breadcrumbs_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Главная", "item": origin + "/"},
            {
                "@type": "ListItem",
                "position": 2,
                "name": "Актёрское мастерство",
                "item": f"{origin}/acting",
            },
        ],
    }
    return {
        "json_ld_course": mark_safe(json.dumps(course_schema, ensure_ascii=False)),
        "json_ld_person": mark_safe(json.dumps(person_schema, ensure_ascii=False)),
        "json_ld_reviews": mark_safe(json.dumps(reviews_schema, ensure_ascii=False)),
        "json_ld_faq": mark_safe(json.dumps(faq_schema, ensure_ascii=False)),
        "json_ld_bc": mark_safe(json.dumps(breadcrumbs_schema, ensure_ascii=False)),
    }


def course_acting(request: HttpRequest) -> HttpResponse:
    content = _attach_content(request)
    modules_url = getattr(settings, "YANDEX_MODULES_URL", "") or ""
    modules = _enrich_modules(yandex.fetch_modules(modules_url, "acting"))
    reviews = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "reviews")
    faq_raw = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "faq")
    gallery = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "gallery")
    blog_chunk, _ = yandex.fetch_blog_paginated(settings.YANDEX_GALLERY_URL, page=1, per_page=20)
    team = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "team")
    _norm_rating_reviews(reviews)
    acting_faq = merge_acting_seo_faq_with_api(faq_raw)
    blog = blog_chunk[:12]

    phone = content.get("phone") or "+7 (999) 123-45-67"
    address = content.get("address") or "Москва"
    working_hours = content.get("working_hours") or "Ежедневно: 10:00 - 21:00"
    trial_date = format_date_ru(content.get("trial_date")) if content.get("trial_date") else "25 марта 2026"
    course_start = (
        format_date_ru(content.get("course_start_date")) if content.get("course_start_date") else "1 апреля 2026"
    )
    seats_acting = seats_remaining(content.get("trial_date"), max_seats=12)
    gallery_script_html, gallery_has = _gallery_script("acting", gallery)
    origin = settings.SITE_CANONICAL_ORIGIN.rstrip("/")

    title = "Курс актёрского мастерства в Москве от 3000 руб | Режиссёр Казбек Меретуков | 3 месяца"
    desc = (
        "Курс актёрского мастерства в Москве от 3000 ₽, 3 месяца. Режиссёр Казбек Меретуков, ТЭФИ. "
        "Актёрское искусство, работа на камеру, театральная база и кино. Пробное бесплатно."
    )
    ctx = _ctx(request, title, desc, canonical_path="/acting")
    ctx.update(
        {
            "content": content,
            "modules": modules,
            "reviews": reviews,
            "team": team,
            "blog": blog,
            "gallery": gallery,
            "acting_faq": acting_faq,
            "acting_faq_title": ACTING_FAQ_TITLE,
            "acting_faq_intro": ACTING_FAQ_INTRO,
            "phone": phone,
            "address": address,
            "working_hours": working_hours,
            "trial_date": trial_date,
            "course_start_date": course_start,
            "seats_acting": seats_acting,
            "acting_tg": content.get("acting_telegram_url") or content.get("telegram_url") or "https://t.me/meretukovbot",
            "page_lid": "acting",
            "gallery_script_html": gallery_script_html,
            "gallery_has": gallery_has,
            "show_team": True,
            "show_acting_cta": True,
            "show_blog": True,
            "breadcrumbs": [
                {"label": "Главная", "path": "/"},
                {"label": "Актёрское мастерство", "path": "/acting"},
            ],
            **_acting_json_ld(origin, reviews, acting_faq),
        }
    )
    return render(request, "pages/course_acting.html", ctx)


def course_acting_probnoe(request: HttpRequest) -> HttpResponse:
    content = _attach_content(request)
    gallery = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "gallery")
    reviews = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "reviews")
    _norm_rating_reviews(reviews)
    phone = content.get("phone") or "+7 (999) 123-45-67"
    address = content.get("address") or "Москва"
    working_hours = content.get("working_hours") or "Ежедневно: 10:00 - 21:00"
    trial_date = format_date_ru(content.get("trial_date")) if content.get("trial_date") else "25 марта 2026"
    course_start = (
        format_date_ru(content.get("course_start_date")) if content.get("course_start_date") else "1 апреля 2026"
    )
    seats_acting = seats_remaining(content.get("trial_date"), max_seats=12)
    gallery_script_html, gallery_has = _gallery_script("probnoe", gallery)
    origin = settings.SITE_CANONICAL_ORIGIN.rstrip("/")

    web_page = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Пробное занятие по актерскому мастерству в Москве",
        "description": (
            "Запись на пробное занятие в школе актёрского мастерства. Связана с курсом, отдельный URL и контент от полной программы."
        ),
        "url": f"{origin}/acting/probnoe",
        "isPartOf": {"@type": "WebSite", "name": "Казбек Меретуков", "url": origin + "/"},
    }
    bc = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Главная", "item": origin + "/"},
            {"@type": "ListItem", "position": 2, "name": "Актёрское мастерство", "item": f"{origin}/acting"},
            {"@type": "ListItem", "position": 3, "name": "Пробное занятие", "item": f"{origin}/acting/probnoe"},
        ],
    }

    title = "Пробное занятие по актерскому мастерству в Москве | Школа Казбека Меретукова"
    desc = (
        "Пробное занятие по актерскому мастерству в Москве: тот же зал и преподаватель, что на курсе. "
        "Фото с занятий, отзывы, запись на удобную дату. Режиссёр Казбек Меретуков."
    )
    ctx = _ctx(request, title, desc, canonical_path="/acting/probnoe")
    ctx.update(
        {
            "content": content,
            "reviews": reviews,
            "phone": phone,
            "address": address,
            "working_hours": working_hours,
            "trial_date": trial_date,
            "course_start_date": course_start,
            "seats_acting": seats_acting,
            "acting_tg": content.get("acting_telegram_url") or content.get("telegram_url") or "https://t.me/meretukovbot",
            "page_lid": "probnoe",
            "gallery_script_html": gallery_script_html,
            "gallery_has": gallery_has,
            "show_team": False,
            "show_blog": True,
            "show_acting_cta": False,
            "show_trial_cta": True,
            "show_blog": False,
            "breadcrumbs": [
                {"label": "Главная", "path": "/"},
                {"label": "Актёрское мастерство", "path": "/acting"},
                {"label": "Пробное занятие", "path": "/acting/probnoe"},
            ],
            "json_ld_webpage": mark_safe(json.dumps(web_page, ensure_ascii=False)),
            "json_ld_bc": mark_safe(json.dumps(bc, ensure_ascii=False)),
        }
    )
    return render(request, "pages/course_acting_probnoe.html", ctx)


def course_oratory(request: HttpRequest) -> HttpResponse:
    content = _attach_content(request)
    modules_url = getattr(settings, "YANDEX_MODULES_URL", "") or ""
    modules = _enrich_modules(yandex.fetch_modules(modules_url, "oratory"))
    reviews = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "reviews")
    gallery = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "gallery")
    blog_chunk, _ = yandex.fetch_blog_paginated(settings.YANDEX_GALLERY_URL, page=1, per_page=20)
    _norm_rating_reviews(reviews)
    blog = blog_chunk[:12]
    phone = content.get("phone") or "+7 (999) 123-45-67"
    address = content.get("address") or "Москва"
    working_hours = content.get("working_hours") or "Ежедневно: 10:00 - 21:00"
    oratory_trial = (
        format_date_ru(content.get("oratory_trial_date")) if content.get("oratory_trial_date") else "27 марта 2026"
    )
    oratory_start = (
        format_date_ru(content.get("oratory_course_start_date"))
        if content.get("oratory_course_start_date")
        else "3 апреля 2026"
    )
    gallery_script_html, gallery_has = _gallery_script("oratory", gallery)
    origin = settings.SITE_CANONICAL_ORIGIN.rstrip("/")
    bc = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Главная", "item": origin + "/"},
            {"@type": "ListItem", "position": 2, "name": "Ораторское искусство", "item": f"{origin}/oratory"},
        ],
    }
    title = "Курсы ораторского мастерства | Казбек Меретуков"
    desc = (
        "Уверенные публичные выступления, голос и дикция, работа со страхом сцены. Курсы в Москве."
    )
    ctx = _ctx(request, title, desc, canonical_path="/oratory")
    ctx.update(
        {
            "content": content,
            "modules": modules,
            "reviews": reviews,
            "blog": blog,
            "oratory_skills": ORATORY_SKILLS,
            "phone": phone,
            "address": address,
            "working_hours": working_hours,
            "oratory_trial_date": oratory_trial,
            "oratory_start_date": oratory_start,
            "oratory_tg": content.get("oratory_telegram_url") or content.get("telegram_url") or "https://t.me/meretukovbot",
            "page_lid": "oratory",
            "gallery_script_html": gallery_script_html,
            "gallery_has": gallery_has,
            "show_team": False,
            "breadcrumbs": [
                {"label": "Главная", "path": "/"},
                {"label": "Ораторское мастерство", "path": "/oratory"},
            ],
            "json_ld_bc": mark_safe(json.dumps(bc, ensure_ascii=False)),
        }
    )
    return render(request, "pages/course_oratory.html", ctx)


def course_acting_cards(request: HttpRequest) -> HttpResponse:
    content = _attach_content(request)
    gallery = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "gallery")
    reviews = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "reviews")
    blog_chunk, _ = yandex.fetch_blog_paginated(settings.YANDEX_GALLERY_URL, page=1, per_page=20)
    _norm_rating_reviews(reviews)
    blog = blog_chunk[:12]
    phone = content.get("phone") or "+7 (999) 123-45-67"
    address = content.get("address") or "Москва"
    working_hours = content.get("working_hours") or "Ежедневно: 10:00 - 21:00"
    cards_start = (
        format_date_ru(content.get("acting_cards_start_date"))
        if content.get("acting_cards_start_date")
        else "15 марта 2026"
    )
    seats_cards = seats_remaining(content.get("acting_cards_start_date"), max_seats=8, min_seats=2)
    gallery_script_html, gallery_has = _gallery_script("cards", gallery)
    origin = settings.SITE_CANONICAL_ORIGIN.rstrip("/")
    bc = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Главная", "item": origin + "/"},
            {"@type": "ListItem", "position": 2, "name": "Актёрские визитки", "item": f"{origin}/acting-cards"},
        ],
    }
    title = "Актёрская видеовизитка | Казбек Меретуков"
    desc = "Съёмка актёрской визитки с режиссёром: подготовка, 4K, монтаж."
    ctx = _ctx(request, title, desc, canonical_path="/acting-cards")
    ctx.update(
        {
            "content": content,
            "reviews": reviews,
            "blog": blog,
            "acting_cards_skills": ACTING_CARDS_SKILLS,
            "phone": phone,
            "address": address,
            "working_hours": working_hours,
            "acting_cards_start_date": cards_start,
            "seats_cards": seats_cards,
            "cards_tg": content.get("acting_cards_telegram_url") or content.get("telegram_url") or "https://t.me/meretukovbot",
            "page_lid": "cards",
            "gallery_script_html": gallery_script_html,
            "gallery_has": gallery_has,
            "show_team": False,
            "show_blog": True,
            "show_acting_cta": False,
            "breadcrumbs": [
                {"label": "Главная", "path": "/"},
                {"label": "Актёрские визитки", "path": "/acting-cards"},
            ],
            "json_ld_bc": mark_safe(json.dumps(bc, ensure_ascii=False)),
        }
    )
    return render(request, "pages/course_acting_cards.html", ctx)


def robots_txt(request: HttpRequest) -> HttpResponse:
    origin = settings.SITE_CANONICAL_ORIGIN.rstrip("/")
    body = "\n".join(
        [
            "User-agent: *",
            "Allow: /",
            "Disallow: /admin",
            "Disallow: /settings",
            "Disallow: /metrika-goal",
            "Disallow: /null",
            "Disallow: /*?",
            "",
            f"Sitemap: {origin}/sitemap.xml",
            "",
            "User-agent: Yandex",
            "Allow: /",
            "Disallow: /admin",
            "Disallow: /settings",
            "Disallow: /metrika-goal",
            "Disallow: /null",
            "Disallow: /*?",
            "Clean-param: utm_source&utm_medium&utm_campaign&utm_content&utm_term&yclid&_ym_uid&_ym_d&_ym_is_ad&etext&ybaip&source_type",
            "",
        ]
    )
    return HttpResponse(body, content_type="text/plain; charset=utf-8")


def sitemap_xml(request: HttpRequest) -> HttpResponse:
    origin = settings.SITE_CANONICAL_ORIGIN.rstrip("/")
    urls: list[tuple[str, str, str, str]] = []
    for path, priority, changefreq in STATIC_SITEMAP_PATHS:
        loc = f"{origin}/{path}" if path else f"{origin}/"
        urls.append((loc, priority, changefreq, ""))

    page = 1
    while page <= 20:
        posts, total_pages = yandex.fetch_blog_paginated(settings.YANDEX_GALLERY_URL, page=page, per_page=100)
        for post in posts:
            slug = str(post.get("slug") or "").strip("/")
            if not slug:
                continue
            lastmod = str(post.get("updated_at") or post.get("created_at") or "")[:10]
            urls.append((f"{origin}/blog/{slug}", "0.7", "monthly", lastmod))
        if page >= total_pages:
            break
        page += 1

    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, priority, changefreq, lastmod in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{escape(loc)}</loc>")
        if lastmod:
            lines.append(f"    <lastmod>{escape(lastmod)}</lastmod>")
        lines.append(f"    <changefreq>{changefreq}</changefreq>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return HttpResponse("\n".join(lines), content_type="application/xml; charset=utf-8")


def _breadcrumb_json(origin: str, name: str, path: str) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Главная", "item": origin + "/"},
            {"@type": "ListItem", "position": 2, "name": name, "item": origin + path},
        ],
    }
    return mark_safe(json.dumps(data, ensure_ascii=False))


def site_page(request: HttpRequest, slug: str) -> HttpResponse:
    if slug not in PAGE_SLUGS:
        slug = "contacts"
    title, desc, path = PAGE_SLUGS[slug]
    content = _attach_content(request)
    origin = settings.SITE_CANONICAL_ORIGIN.rstrip("/")
    reviews = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "reviews")
    team = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "team")
    gallery = yandex.fetch_gallery_list(settings.YANDEX_GALLERY_URL, "gallery")
    blog_chunk, _ = yandex.fetch_blog_paginated(settings.YANDEX_GALLERY_URL, page=1, per_page=6)
    _norm_rating_reviews(reviews)
    ctx = _ctx(
        request,
        title,
        desc,
        canonical_path=path,
        extra={
            "content": content,
            "slug": slug,
            "reviews": reviews,
            "team": team,
            "gallery": gallery,
            "blog": blog_chunk[:6],
            "phone": content.get("phone") or "+7 (999) 123-45-67",
            "email": content.get("email") or "info@school.ru",
            "address": content.get("address") or "Москва",
            "working_hours": content.get("working_hours") or "Ежедневно: 10:00 - 21:00",
            "telegram_url": content.get("telegram_url") or "https://t.me/meretukovbot",
            "json_ld_bc": _breadcrumb_json(origin, title.split("|")[0].strip(), path),
        },
    )
    if slug in {"settings", "metrika-goal"}:
        ctx["robots_meta"] = "noindex, nofollow"
    return render(
        request,
        "pages/site_page.html",
        ctx,
    )
