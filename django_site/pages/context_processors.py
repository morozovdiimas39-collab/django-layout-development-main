"""Контент из API для шапки/подвала на каждой странице (один запрос на request)."""
from django.conf import settings

from integrations import yandex


def site_content(request):
    if getattr(request, "path", "").startswith("/admin"):
        return {"content": {}}
    if not hasattr(request, "_content_map"):
        request._content_map = yandex.fetch_content_map(settings.YANDEX_CONTENT_URL)
    return {"content": request._content_map}
