from __future__ import annotations

from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpResponsePermanentRedirect


class CanonicalHostMiddleware:
    """Keep one canonical URL shape for search engines."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = getattr(settings, "SITE_CANONICAL_ORIGIN", "https://kazbek-meretukov.ru").rstrip("/")
        parsed = urlsplit(origin)
        canonical_scheme = parsed.scheme or "https"
        canonical_host = parsed.netloc
        host = request.get_host()
        path = request.path
        local_debug_host = host.startswith("127.0.0.1") or host.startswith("localhost")
        skip_host_scheme = getattr(settings, "DEBUG", False) and local_debug_host

        should_redirect = False
        if not skip_host_scheme and canonical_host and host != canonical_host:
            should_redirect = True
        if not skip_host_scheme and request.scheme != canonical_scheme:
            should_redirect = True
        if path != "/" and path.endswith("/") and not path.startswith("/admin/"):
            path = path.rstrip("/")
            should_redirect = True

        if should_redirect:
            query = request.META.get("QUERY_STRING", "")
            scheme = request.scheme if skip_host_scheme else canonical_scheme
            target_host = host if skip_host_scheme else canonical_host
            target = f"{scheme}://{target_host}{path}"
            if query:
                target = f"{target}?{query}"
            return HttpResponsePermanentRedirect(target)

        return self.get_response(request)
