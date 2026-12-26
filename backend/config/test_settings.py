"""Testes rápidos isolados; produção e desenvolvimento utilizam PostgreSQL."""

import os

os.environ["DJANGO_DEBUG"] = "true"
os.environ["NETNEURO_SKIP_DOTENV"] = "true"
os.environ["NETNEURO_HOMOLOGATION"] = "false"
os.environ["NETNEURO_MAIL_ENABLED"] = "false"
os.environ["DJANGO_SECRET_KEY"] = "dev-only-isolated-test-secret"
os.environ["DATABASE_URL"] = "postgres://unused:unused@localhost/unused"

from .settings import *  # noqa: E402,F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
CELERY_TASK_ALWAYS_EAGER = True
# Nunca usar credenciais do .env em testes. Cada teste de PSP injeta valores sintéticos.
PAYPAL_SANDBOX_CLIENT_ID = ""
PAYPAL_SANDBOX_CLIENT_SECRET = ""
PAYPAL_SANDBOX_MERCHANT_ID = ""
PAYPAL_SANDBOX_RETURN_ORIGIN = ""
PAYPAL_SANDBOX_WEBHOOK_ID = ""
ASAAS_SANDBOX_ENABLED = False
ASAAS_SANDBOX_API_KEY = ""
ASAAS_SANDBOX_CUSTOMER_ID = ""
ASAAS_SANDBOX_WEBHOOK_TOKEN = ""
