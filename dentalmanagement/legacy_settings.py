"""Explicit migration-only SQLite settings. Use a disposable database copy."""
import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

from .settings import *

source = os.getenv("LEGACY_SQLITE_COPY")
if not source:
    raise ImproperlyConfigured("LEGACY_SQLITE_COPY must identify a disposable SQLite copy.")
source_path = Path(source).resolve()
if source_path == (BASE_DIR / "db.sqlite3").resolve():
    raise ImproperlyConfigured("Use a copy of the legacy SQLite file.")
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": source_path}}
