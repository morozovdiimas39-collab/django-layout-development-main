# Миграция Next.js → Django (без REST для браузера)

## Статус

| Готово | В работе / дальше |
|--------|-------------------|
| Каркас `django_site/`, маршруты как на текущем сайте без trailing slash | Админка CRM/контента (была SPA на `/admin`) → отдельный этап |
| Главная, курсы, пробное, блог, статьи, преподаватель, команда, отзывы, контакты, шоурил, подписка, риелторы | Тонкая визуальная доводка отдельных блоков после просмотра на проде |
| `robots.txt` и `sitemap.xml` теперь отдаются Django и строятся из актуальных URL | Удаление `app/` и `src/` — только после успешного прод-деплоя Django |
| Форма заявки — POST на сервер → Yandex leads API | |
| Серверные запросы к тем же URL облака (`integrations/yandex.py`) | |

**Next/React в корне не удалялись** — по вашему плану: сначала перенос, потом вычищение TSX.

## Стили (Tailwind)

- В шаблонах используются **те же utility-классы**, что в Next. Токены `hsl(var(--…))` заданы в `base.html` (как в `app/globals.css`).
- В продакшене подключён заранее собранный `static/css/tailwind.css`, без runtime CDN и компиляции стилей в браузере.
- После изменения utility-классов пересоберите CSS: `npx tailwindcss@3.4.17 -c tailwind.django.config.cjs -i django_site/static/css/tailwind.input.css -o django_site/static/css/tailwind.css --minify`.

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

Для серверного запуска под nginx используется порт `3497`:

```bash
./start.sh
```

## Переменные

- `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`
- `SITE_CANONICAL_ORIGIN` — для canonical (при смене домена)
- `DATABASE_URL` — строка Postgres из деплоера; хост должен совпадать с актуальной DB-VM
- `YANDEX_CONTENT_URL`, `YANDEX_GALLERY_URL`, `YANDEX_LEADS_URL` — как в `src/lib/api.ts`

## Деплой вместо Next

1. Gunicorn/uwsgi на `meretukov.wsgi`
2. Nginx → Django; `collectstatic` (подхватит `../public/` — favicon, robots)
3. Nginx должен передавать `X-Forwarded-Proto https`, чтобы Django корректно держал canonical HTTPS.
4. В Вебмастере / Search Console — переобход ключевых URL и `https://kazbek-meretukov.ru/sitemap.xml`.

## Следующий шаг по коду

После деплоя проверить живые ответы:

```bash
curl -I http://kazbek-meretukov.ru
curl -I https://kazbek-meretukov.ru/acting/
curl https://kazbek-meretukov.ru/sitemap.xml
```

Ожидание: `http -> https` 301, slash-варианты 301 на URL без slash, sitemap содержит все основные страницы.
