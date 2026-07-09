# Деплой на VPS и порт nginx

**Зафиксировано для `kazbek-meretukov.ru`:** в nginx стоит `proxy_pass http://127.0.0.1:3497;` → Django/gunicorn должен слушать `127.0.0.1:3497`. Менять порт нельзя, пока в nginx не изменён тот же `proxy_pass`.

## Почему был 502

Nginx для `kazbek-meretukov.ru` (часто генерируется панелью деплоя) проксирует на **фиксированный порт**, например `127.0.0.1:3497`. Если Django/gunicorn запущен на другом порту, nginx получает **502 Bad Gateway**.

Это **не настраивается из React/Next-кода** — только совпадением порта приложения и `proxy_pass` в nginx.

## Что сделано в репозитории

- Файл **`ecosystem.config.cjs`** запускает Django через gunicorn на **`127.0.0.1:3497`**, чтобы совпасть с типичным шаблоном nginx панели.

## Что сделать на сервере один раз

1. **Все** `server` для этого сайта (латинский домен и punycode, если оба ведут на один инстанс) должны иметь **одинаковый** `proxy_pass`, например:

   ```nginx
   proxy_pass http://127.0.0.1:3497;
   ```

2. После **каждого** `git pull` / деплоя:

   ```bash
   cd /var/www/kazbek-meretukov_ru/django_site
   .venv/bin/python manage.py collectstatic --noinput
   cd ..
   pm2 delete kazbek-meretukov
   pm2 start ecosystem.config.cjs
   pm2 save
   ```

   Перед первым запуском: `cd django_site && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

   Важно: `DATABASE_URL` в конфиге деплоера должен смотреть на актуальную DB-VM. Если БД недоступна, `migrate` упадёт и gunicorn не запустится, nginx получит 502.

   Скрипт/проверка в конце должны подтвердить, что **3497** реально слушается.

3. Если панель **каждый деплой перезаписывает** nginx и снова ставит «не тот» порт — в настройках сайта в панели задайте тот же порт **3497**, либо отключите автогенерацию nginx и держите конфиг вручную.

## Проверка

```bash
ss -tlnp | grep 3497
curl -sI http://127.0.0.1:3497 | head -3
```
