from __future__ import annotations

import os
import sys
from pathlib import Path

from django.core.wsgi import get_wsgi_application


ROOT = Path(__file__).resolve().parent.parent
DJANGO_DIR = ROOT / "django_site"
sys.path.insert(0, str(DJANGO_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "meretukov.settings")

application = get_wsgi_application()
