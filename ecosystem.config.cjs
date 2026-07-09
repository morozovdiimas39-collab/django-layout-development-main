/**
 * PM2 на VPS: Django/gunicorn слушает тот же порт, что и прежний Next.
 * Запуск: cd django_site && .venv/bin/python manage.py collectstatic --noinput && cd .. && pm2 start ecosystem.config.cjs
 */
module.exports = {
  apps: [
    {
      name: 'kazbek-meretukov',
      cwd: `${__dirname}/django_site`,
      script: '.venv/bin/gunicorn',
      args: 'meretukov.wsgi:application --bind 127.0.0.1:3497',
      instances: 1,
      autorestart: true,
      max_memory_restart: '900M',
      env: {
        DJANGO_DEBUG: '0',
        DJANGO_ALLOWED_HOSTS: 'kazbek-meretukov.ru,www.kazbek-meretukov.ru,127.0.0.1,localhost',
        SITE_CANONICAL_ORIGIN: 'https://kazbek-meretukov.ru',
      },
    },
  ],
};
