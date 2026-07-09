#!/usr/bin/env bash
cd "$(dirname "$0")"
cd django_site
PYTHON_BIN="python3"
if [ -x ".venv/bin/python" ]; then
  PYTHON_BIN=".venv/bin/python"
fi
"$PYTHON_BIN" manage.py runserver 127.0.0.1:8000
