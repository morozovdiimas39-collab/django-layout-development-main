#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DJANGO_DIR = ROOT / "django_site"
sys.path.insert(0, str(DJANGO_DIR))
os.chdir(DJANGO_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "meretukov.settings")

from django.core.management import execute_from_command_line


if __name__ == "__main__":
    execute_from_command_line(sys.argv)
