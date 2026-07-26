"""Контент из API для шапки/подвала на каждой странице (один запрос на request)."""
from django.conf import settings

from integrations import yandex


def site_content(request):
    if getattr(request, "path", "").startswith("/admin"):
        return {"content": {}}
    if not hasattr(request, "_content_map"):
        request._content_map = yandex.fetch_content_map(settings.YANDEX_CONTENT_URL)
    content = request._content_map
    return {
        "content": content,
        "site_phone": content.get("phone") or settings.SITE_PHONE,
        "site_address": content.get("address") or settings.SITE_ADDRESS,
        "site_working_hours": content.get("working_hours") or settings.SITE_WORKING_HOURS,
        "site_email": content.get("email") or settings.SITE_EMAIL,
        "yandex_metrika_id": settings.YANDEX_METRIKA_ID,
        "mail_ru_counter_id": settings.MAIL_RU_COUNTER_ID,
    }
