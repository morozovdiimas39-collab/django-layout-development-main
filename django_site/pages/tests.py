from __future__ import annotations

from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from .views import _explicit_seats, _public_reviews, phone_to_digits


@override_settings(DEBUG=True)
class PublicSiteTests(SimpleTestCase):
    host = {"HTTP_HOST": "localhost"}

    def _gallery(self, _url, resource):
        if resource == "reviews":
            return [
                {"name": "Мария Петрова", "text": "Казбек - потрясающий преподаватель!", "rating": 5},
                {"name": "Реальный ученик", "text": "Отзыв из CMS", "rating": 4},
            ]
        return []

    @patch("pages.views.yandex.fetch_blog_paginated", return_value=([], 1))
    @patch("pages.views.yandex.fetch_gallery_list")
    @patch("pages.views.yandex.fetch_content_map", return_value={})
    def test_home_uses_verified_fallbacks_and_filters_demo_reviews(
        self, _content, gallery, _blog
    ):
        gallery.side_effect = self._gallery
        response = self.client.get("/", **self.host)
        body = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "+7 (925) 319-60-44")
        self.assertContains(response, "Реальный ученик")
        self.assertNotContains(response, "Мария Петрова")
        self.assertNotContains(response, "+7 (999) 123-45-67")
        self.assertNotContains(response, "250+ выпускников")
        self.assertIn('rel="canonical" href="https://kazbek-meretukov.ru/"', body)
        self.assertIn('property="og:title"', body)
        self.assertIn('/static/css/tailwind.css', body)
        self.assertNotIn("cdn.tailwindcss.com", body)

    @patch("pages.views.yandex.post_lead", return_value=(True, "ok"))
    def test_lead_preserves_attribution(self, post_lead):
        response = self.client.post(
            "/forms/lead",
            {
                "phone": "+7 (925) 319-60-44",
                "source": "hero_acting",
                "course": "acting",
                "consent": "yes",
                "utm_source": "yandex",
                "utm_campaign": "acting_rf",
                "yclid": "click-1",
                "ym_client_id": "client-1",
                "utm_journey": '[{"path":"/acting","at":"2026-07-26T12:00:00Z"}]',
                "next": "/acting",
            },
            **self.host,
        )

        self.assertRedirects(response, "/acting?lead=ok", fetch_redirect_response=False)
        payload = post_lead.call_args.args[1]
        self.assertEqual(payload["phone"], "79253196044")
        self.assertEqual(payload["ym_client_id"], "client-1")
        self.assertEqual(payload["utm"]["utm_source"], "yandex")
        self.assertEqual(payload["utm"]["utm_journey"][0]["path"], "/acting")

    @patch("pages.views.yandex.post_lead")
    def test_lead_requires_explicit_consent(self, post_lead):
        response = self.client.post(
            "/forms/lead",
            {"phone": "+7 (925) 319-60-44", "source": "test"},
            **self.host,
        )
        self.assertEqual(response.status_code, 400)
        post_lead.assert_not_called()

    @patch("pages.views.yandex.fetch_blog_paginated", return_value=([], 1))
    @patch("pages.views.yandex.fetch_gallery_list", return_value=[])
    @patch("pages.views.yandex.fetch_content_map", return_value={})
    def test_service_page_has_header_noindex(self, _content, _gallery, _blog):
        response = self.client.get("/settings", **self.host)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertContains(response, 'name="robots" content="noindex, nofollow"')

    @patch("pages.views.yandex.fetch_blog_by_slug", return_value=None)
    @patch("pages.views.yandex.fetch_content_map", return_value={})
    def test_missing_blog_post_is_noindex(self, _content, _post):
        response = self.client.get("/blog/net-stati", **self.host)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertContains(response, 'name="robots" content="noindex, nofollow"', status_code=404)


class UtilityTests(SimpleTestCase):
    def test_phone_normalization_is_exact(self):
        self.assertEqual(phone_to_digits("8 (925) 319-60-44"), "79253196044")
        self.assertEqual(phone_to_digits("+7 925 319-60-44 доб. 12"), "7925319604412")

    def test_seats_are_not_invented_from_dates(self):
        self.assertIsNone(_explicit_seats(None))
        self.assertIsNone(_explicit_seats("2026-08-09"))
        self.assertEqual(_explicit_seats("7"), 7)

    def test_only_known_demo_reviews_are_filtered(self):
        rows = [
            {"name": "Мария Петрова", "text": "demo"},
            {"name": "Ученик с подтверждённым отзывом", "text": "real"},
        ]
        self.assertEqual(_public_reviews(rows), [rows[1]])


@override_settings(DEBUG=False, SITE_CANONICAL_ORIGIN="https://kazbek-meretukov.ru")
class CanonicalRedirectTests(SimpleTestCase):
    def test_www_http_slash_redirects_once_to_canonical(self):
        response = self.client.get(
            "/acting/?utm_source=test",
            HTTP_HOST="www.kazbek-meretukov.ru",
        )
        self.assertEqual(response.status_code, 301)
        self.assertEqual(
            response["Location"],
            "https://kazbek-meretukov.ru/acting?utm_source=test",
        )
