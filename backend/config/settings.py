import logging
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

import environ
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_email

BASE_DIR = Path(__file__).resolve().parent.parent
env = environ.Env(DJANGO_DEBUG=(bool, False))


def _redact_env_warning(record):
    # django-environ pode incluir a linha inteira de configuração no aviso.
    record.msg, record.args = "Aviso ao carregar a configuração local. Confira o formato.", ()
    return True


if not env.bool("NETNEURO_SKIP_DOTENV", default=False):
    _env_logger = logging.getLogger(environ.Env.__module__)
    _env_logger.addFilter(_redact_env_warning)
    try:
        environ.Env.read_env(BASE_DIR / ".env")
    finally:
        _env_logger.removeFilter(_redact_env_warning)

DEBUG = env("DJANGO_DEBUG")
# Incremento de rascunhos com dados sintéticos. Sem opção de ativação por env em produção.
# Remover este bloqueio exige conclusão dos requisitos clínicos e operacionais aprovados.
CLINICAL_DRAFTS_ENABLED = DEBUG
# Homologação opt-in, exclusivamente sandbox, para todas as contas elegíveis.
NETNEURO_HOMOLOGATION = env.bool("NETNEURO_HOMOLOGATION", default=False)
BOOKINGS_ENABLED = DEBUG or NETNEURO_HOMOLOGATION
# Credenciais REST de teste do adaptador PayPal. Nunca selecionar Live.
# Ausência não impede iniciar a API; presença não habilita reservas ou produção.
PAYPAL_SANDBOX_CLIENT_ID = env("PAYPAL_SANDBOX_CLIENT_ID", default="").strip()
PAYPAL_SANDBOX_CLIENT_SECRET = env("PAYPAL_SANDBOX_CLIENT_SECRET", default="").strip()
PAYPAL_SANDBOX_MERCHANT_ID = env("PAYPAL_SANDBOX_MERCHANT_ID", default="").strip()
PAYPAL_SANDBOX_RETURN_ORIGIN = env("PAYPAL_SANDBOX_RETURN_ORIGIN", default="").strip()
PAYPAL_SANDBOX_WEBHOOK_ID = env("PAYPAL_SANDBOX_WEBHOOK_ID", default="").strip()
# Asaas opt-in: desenvolvimento ou homologação hospedada explícita, sempre Sandbox.
# Não substitui PayPal nem habilita transferências, dinheiro real ou prontuários.
ASAAS_SANDBOX_ENABLED = env.bool("ASAAS_SANDBOX_ENABLED", default=False)
# Leitura literal: a chave começa com $, que não pode ser tratada como referência de env.
ASAAS_SANDBOX_API_KEY = os.environ.get("ASAAS_SANDBOX_API_KEY", "").strip()
# Cliente fictício criado pelo operador no sandbox. Não enviar cadastro real do paciente.
ASAAS_SANDBOX_CUSTOMER_ID = env("ASAAS_SANDBOX_CUSTOMER_ID", default="").strip()
ASAAS_SANDBOX_WEBHOOK_TOKEN = os.environ.get("ASAAS_SANDBOX_WEBHOOK_TOKEN", "").strip()
SECRET_KEY = env("DJANGO_SECRET_KEY")
if not DEBUG and (SECRET_KEY.startswith("dev-only") or len(SECRET_KEY) < 50):
    raise ImproperlyConfigured("Configure uma DJANGO_SECRET_KEY forte para produção.")
ALLOWED_HOSTS = env.list(
    "DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"] if DEBUG else [],
)
render_hostname = env("RENDER_EXTERNAL_HOSTNAME", default="").strip()
if render_hostname and render_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(render_hostname)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "apps.accounts",
    "apps.professionals",
    "apps.patients",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
DATABASES = {"default": env.db("DATABASE_URL")}
if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured("Use PostgreSQL em DATABASE_URL. SQLite é reservado aos testes.")
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "apps.accounts.backends.EmailBackend",
    # Preserva o admin por username e sessões já emitidas por este backend.
    "django.contrib.auth.backends.ModelBackend",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
if not DEBUG:
    # Apenas assets empacotados (admin/CSS/JS), nunca documentos ou uploads clínicos.
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": [
        "config.parsers.BoundedJSONParser",
        "rest_framework.parsers.FormParser",
        "rest_framework.parsers.MultiPartParser",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_RATES": {
        "login": "10/minute", "registration": "10/hour", "profile_edit": "10/minute",
        "email_code": "12/minute",
        "login_identity": "10/minute",
    },
    # Não confie em X-Forwarded-For enviado pelo cliente. Revisar com o proxy de produção.
    "NUM_PROXIES": 0,
}

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
# O proxy Next.js usa outra porta/Host no Django. Padrões estritos apenas no modo local;
# uma configuração explícita (inclusive vazia) prevalece. Produção não herda essas origens.
CSRF_TRUSTED_ORIGINS = env.list(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    default=["http://localhost:3000", "http://127.0.0.1:3000"] if DEBUG else [],
)
SECURE_SSL_REDIRECT = not DEBUG
# Somente o proxy de borda confiável deve poder definir esse header.
SECURE_PROXY_SSL_HEADER = (
    ("HTTP_X_FORWARDED_PROTO", "https")
    if env.bool("DJANGO_TRUST_PROXY_SSL_HEADER", default=False) else None
)
# A sonda interna precisa receber 200/503 reais, não um redirecionamento saudável falso.
SECURE_REDIRECT_EXEMPT = [r"^api/v1/ready/$"]
SECURE_HSTS_SECONDS = 0 if DEBUG else 31536000
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://127.0.0.1:6379/0")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default="redis://127.0.0.1:6379/1")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
MAIL_ENABLED = env.bool('NETNEURO_MAIL_ENABLED', default=False)
MAIL_IN_WEB = MAIL_ENABLED and NETNEURO_HOMOLOGATION and env.bool(
    'NETNEURO_MAIL_IN_WEB', default=True,
)
EMAIL_HOST = env('EMAIL_HOST', default='')
EMAIL_PORT = env.int('EMAIL_PORT', default=587)
EMAIL_HOST_USER = env('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='').strip()
BREVO_API_KEY = env('BREVO_API_KEY', default='').strip()
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
if MAIL_ENABLED:
    try:
        validate_email(DEFAULT_FROM_EMAIL)
    except ValidationError:
        raise ImproperlyConfigured('Confira DEFAULT_FROM_EMAIL.') from None
    if BREVO_API_KEY:
        EMAIL_BACKEND = 'apps.accounts.brevo.BrevoBackend'
    elif not all((EMAIL_HOST, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)):
        raise ImproperlyConfigured('Configure BREVO_API_KEY ou as credenciais SMTP.')
CELERY_BEAT_SCHEDULE = {
    'mail': {'task': 'apps.accounts.tasks.deliver_mail', 'schedule': 15.0},
} if MAIL_ENABLED and not MAIL_IN_WEB else {}

if NETNEURO_HOMOLOGATION:
    # Fail closed: não relaxar DEBUG, sessão, HTTPS, CSRF ou o bloqueio clínico.
    if DEBUG:
        raise ImproperlyConfigured("Homologação hospedada exige DJANGO_DEBUG=false.")
    if ASAAS_SANDBOX_ENABLED:
        if not re.fullmatch(r"\$aact_hmlg_[!-~]+", ASAAS_SANDBOX_API_KEY):
            raise ImproperlyConfigured("Confira ASAAS_SANDBOX_API_KEY: use somente Sandbox.")
        if not re.fullmatch(r"cus_[A-Za-z0-9_-]{1,124}", ASAAS_SANDBOX_CUSTOMER_ID):
            raise ImproperlyConfigured("Confira ASAAS_SANDBOX_CUSTOMER_ID: use cliente fictício.")
    required = {
        "PAYPAL_SANDBOX_CLIENT_ID": PAYPAL_SANDBOX_CLIENT_ID,
        "PAYPAL_SANDBOX_CLIENT_SECRET": PAYPAL_SANDBOX_CLIENT_SECRET,
        "PAYPAL_SANDBOX_MERCHANT_ID": PAYPAL_SANDBOX_MERCHANT_ID,
        "PAYPAL_SANDBOX_WEBHOOK_ID": PAYPAL_SANDBOX_WEBHOOK_ID,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise ImproperlyConfigured("Homologação incompleta: " + ", ".join(missing))
    try:
        origin = urlsplit(PAYPAL_SANDBOX_RETURN_ORIGIN)
        valid_origin = (
            origin.scheme == "https" and origin.hostname
            and origin.hostname not in ("localhost", "127.0.0.1", "::1")
            and not origin.username and not origin.password and origin.path == ""
            and not origin.query and not origin.fragment and "*" not in origin.netloc
            and PAYPAL_SANDBOX_RETURN_ORIGIN in CSRF_TRUSTED_ORIGINS
        )
        _ = origin.port
    except ValueError:
        valid_origin = False
    if not valid_origin or SECURE_PROXY_SSL_HEADER is None:
        raise ImproperlyConfigured(
            "Homologação exige PAYPAL_SANDBOX_RETURN_ORIGIN HTTPS exata no CSRF "
            "e confiança explícita no proxy HTTPS."
        )
