"""Testes rápidos isolados; produção e desenvolvimento utilizam PostgreSQL."""

import os

os.environ["DJANGO_DEBUG"] = "true"
os.environ["DJANGO_SECRET_KEY"] = "dev-only-isolated-test-secret"
os.environ["DATABASE_URL"] = "postgres://unused:unused@localhost/unused"

from .settings import *  # noqa: E402,F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
CELERY_TASK_ALWAYS_EAGER = True
