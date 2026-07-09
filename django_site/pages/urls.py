from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
    path("sitemap.xml", views.sitemap_xml, name="sitemap_xml"),
    path("forms/lead", views.lead_submit, name="lead_submit"),
    path("teacher", views.site_page, {"slug": "teacher"}, name="teacher"),
    path("blog", views.blog_list, name="blog"),
    path("blog/<slug:slug>", views.blog_detail, name="blog_post"),
    path("contacts", views.site_page, {"slug": "contacts"}, name="contacts"),
    path("oratory", views.course_oratory, name="oratory"),
    path("acting", views.course_acting, name="acting"),
    path("acting/probnoe", views.course_acting_probnoe, name="acting_probnoe"),
    path("acting-cards", views.course_acting_cards, name="acting_cards"),
    path("team", views.site_page, {"slug": "team"}, name="team"),
    path("subscribe", views.site_page, {"slug": "subscribe"}, name="subscribe"),
    path("realtors", views.site_page, {"slug": "realtors"}, name="realtors"),
    path("reviews", views.site_page, {"slug": "reviews"}, name="reviews"),
    path("showreel", views.site_page, {"slug": "showreel"}, name="showreel"),
    path("settings", views.site_page, {"slug": "settings"}, name="settings"),
    path("metrika-goal", views.site_page, {"slug": "metrika-goal"}, name="metrika_goal"),
]
