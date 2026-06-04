# Миграция Next.js → Django (без REST для браузера)

## Статус

| Готово | В работе / дальше |
|--------|-------------------|
| Каркас `django_site/`, маршруты как на сайте | Полный перенос `/acting`, `/oratory`, … (сейчас заглушка «переносится») |
| **Главная** — разметка и классы как в `app/page.tsx` (Tailwind + те же токены), блоки и формы | Админка (была SPA на `/admin`) → отдельный этап |
| **Блог** — список и статья с HTML из API | WhatsApp, аналитика, модули курсов |
| **Форма заявки** — POST на сервер → Yandex leads API | Удаление `app/`, `src/`, `package.json` — **только после** переноса всех страниц |
| Серверные запросы к тем же URL облака (`integrations/yandex.py`) | Смена домена + 301 со старого |

**Next/React в корне не удалялись** — по вашему плану: сначала перенос, потом вычищение TSX.

## Стили (Tailwind)

- В шаблонах используются **те же utility-классы**, что в Next. Токены `hsl(var(--…))` заданы в `base.html` (как в `app/globals.css`).
- По умолчанию подключён **Tailwind CDN** с конфигом из `templates/includes/tailwind_cdn.html` (удобно без `npm install`).
- Для продакшена без внешнего CDN: из **корня репозитория** выполните `npm install` и `npm run build:django-css` — появится `django_site/static/css/tailwind.css`; затем в `base.html` замените блок `tailwind_cdn.html` на `<link rel="stylesheet" href="{% static 'css/tailwind.css' %}">` (и подключите `@tailwindcss/typography` для `prose`, если понадобится).

Шаблоны добавлены в `content` в `tailwind.config.ts`, чтобы сборка подхватывала классы из `django_site/templates/**/*.html`.

## Версия Python

- **Django 4.2** (в `requirements.txt`) ставится на **Python 3.8–3.12**.
- Если у вас **Python 3.10+** и хотите Django 5 — смените в `requirements.txt` на `Django>=5.0,<6` и обновите pip: `python3 -m pip install --upgrade pip`.

## Запуск

```bash
cd django_site
python3 -m venv .venv && source .venv/bin/activate
python3 -m pip install --upgrade pip
pip install -r requirements.txt
export DJANGO_SECRET_KEY="локальный-секрет"
python manage.py migrate
python manage.py runserver
```

http://127.0.0.1:8000/

## Переменные

- `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`
- `SITE_CANONICAL_ORIGIN` — для canonical (при смене домена)
- `YANDEX_CONTENT_URL`, `YANDEX_GALLERY_URL`, `YANDEX_LEADS_URL` — как в `src/lib/api.ts`

## Деплой вместо Next

1. Gunicorn/uwsgi на `meretukov.wsgi`
2. Nginx → Django; `collectstatic` (подхватит `../public/` — favicon, robots)
3. На старом домене — **301** на новый URL постранично
4. В Вебмастере / Search Console — новый домен + sitemap

## Следующий шаг по коду

Переносить по одной странице из `app/*/page.tsx` в `django_site/templates/pages/` + данные в `pages/views.py` (как на главной).
