"""
Настройки Django-версии сайта (серверный рендеринг).
Секреты и БД — из окружения.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-change-in-production")

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

_default_allowed_hosts = "kazbek-meretukov.ru,www.kazbek-meretukov.ru,127.0.0.1,localhost"
ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("DJANGO_ALLOWED_HOSTS", _default_allowed_hosts).split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "pages",
]

MIDDLEWARE = [
    "pages.middleware.CanonicalHostMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "meretukov.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "pages.context_processors.site_content",
            ],
        },
    },
]

WSGI_APPLICATION = "meretukov.wsgi.application"

# По умолчанию SQLite. Для Postgres: DATABASE_URL или PGHOST + PGUSER + PGPASSWORD + PGDATABASE.
_db_url = os.environ.get("DATABASE_URL", "").strip()
if _db_url:
    import dj_database_url

    DATABASES = {"default": dj_database_url.parse(_db_url, conn_max_age=600)}
elif os.environ.get("PGHOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("PGDATABASE", ""),
            "USER": os.environ.get("PGUSER", ""),
            "PASSWORD": os.environ.get("PGPASSWORD", ""),
            "HOST": os.environ["PGHOST"],
            "PORT": os.environ.get("PGPORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
_public = BASE_DIR.parent / "public"
_static = BASE_DIR / "static"
STATICFILES_DIRS = [p for p in (_static, _public) if p.is_dir()]
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SITE_CANONICAL_ORIGIN = os.environ.get("SITE_CANONICAL_ORIGIN", "https://kazbek-meretukov.ru").rstrip("/")
APPEND_SLASH = False
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Проверенные публичные контакты. Они используются только если контент-сервис
# временно недоступен; тестовые телефоны и email посетителю не показываем.
SITE_PHONE = os.environ.get("SITE_PHONE", "+7 (925) 319-60-44").strip()
SITE_ADDRESS = os.environ.get(
    "SITE_ADDRESS", "г. Москва, ул. Каланчёвская, д. 17, стр. 1"
).strip()
SITE_WORKING_HOURS = os.environ.get("SITE_WORKING_HOURS", "Ежедневно, 10:00–22:00").strip()
SITE_EMAIL = os.environ.get("SITE_EMAIL", "").strip()

# Счётчики уже используются историческим фронтендом проекта. Значения можно
# отключить или заменить переменными окружения без правки шаблонов.
YANDEX_METRIKA_ID = os.environ.get("YANDEX_METRIKA_ID", "104854671").strip()
MAIL_RU_COUNTER_ID = os.environ.get("MAIL_RU_COUNTER_ID", "3753615").strip()

# Серверные URL облака (как в src/lib/api.ts); переопределите в .env при смене функций.
YANDEX_CONTENT_URL = os.environ.get(
    "YANDEX_CONTENT_URL", "https://functions.yandexcloud.net/d4eqrbaalbc7nhcuj3qq"
)
YANDEX_GALLERY_URL = os.environ.get(
    "YANDEX_GALLERY_URL", "https://functions.yandexcloud.net/d4efvkeujnc7nmk8at71"
)
YANDEX_LEADS_URL = os.environ.get(
    "YANDEX_LEADS_URL", "https://functions.yandexcloud.net/d4edr6jj85mv48hoo4e1"
)
YANDEX_MODULES_URL = os.environ.get(
    "YANDEX_MODULES_URL", "https://functions.yandexcloud.net/d4ekdduu52tfmtsjmq4f"
)
