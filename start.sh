#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
cd django_site

GUNICORN_BIN="gunicorn"
if [ -x ".venv/bin/gunicorn" ]; then
  GUNICORN_BIN=".venv/bin/gunicorn"
fi

exec "$GUNICORN_BIN" meretukov.wsgi:application --bind 127.0.0.1:3497
