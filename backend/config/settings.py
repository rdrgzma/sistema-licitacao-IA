"""
Django settings — Sistema de Licitação com IA.
"""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env(key: str, default=None):
    return os.environ.get(key, default)


SECRET_KEY = env("DJANGO_SECRET_KEY", "django-insecure-dev-only-change-me")
DEBUG = env("DJANGO_DEBUG", "True") == "True"
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# Em produção (DEBUG=False) exige uma SECRET_KEY própria e forte.
if not DEBUG and (SECRET_KEY.startswith("django-insecure") or SECRET_KEY.startswith("troque")
                  or len(SECRET_KEY) < 40):
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "Defina DJANGO_SECRET_KEY com um valor aleatório de 50+ caracteres no .env.docker."
    )

# Atrás de proxy reverso com HTTPS (nginx do frontend / balanceador).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = [o for o in env("CSRF_TRUSTED_ORIGINS", "").split(",") if o]
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# Application definition — no django.contrib.admin (decisão: sem admin nativo)
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    # 3rd party
    "rest_framework",
    "corsheaders",
    "django_celery_beat",
    # local apps
    "apps.accounts",
    "apps.editais",
    "apps.agente",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Banco: Postgres se POSTGRES_DB definido (produção/docker); senão SQLite (dev).
if env("POSTGRES_DB"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("POSTGRES_DB"),
            "USER": env("POSTGRES_USER", "licitacao"),
            "PASSWORD": env("POSTGRES_PASSWORD", ""),
            "HOST": env("POSTGRES_HOST", "db"),
            "PORT": env("POSTGRES_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
            # Reduz "database is locked" com worker + beat + web simultâneos (dev).
            "OPTIONS": {"timeout": 30},
        }
    }

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Django REST Framework ---
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_RATES": {"login": env("LOGIN_RATE_LIMIT", "10/min")},
}

# --- SimpleJWT ---
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": False,
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# --- CORS (frontend Vite dev) ---
CORS_ALLOWED_ORIGINS = env(
    "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")

# --- Celery / Redis ---
CELERY_BROKER_URL = env("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
# Modo "eager": executa tasks no próprio processo (sem Redis) — útil p/ dev/demo.
CELERY_TASK_ALWAYS_EAGER = env("CELERY_TASK_ALWAYS_EAGER", "False") == "True"
CELERY_TASK_EAGER_PROPAGATES = True

# Ingestão diária ~09h (America/Sao_Paulo)
from celery.schedules import crontab  # noqa: E402

# Quantos editais o cron de análise processa por ciclo, e a cada quantos segundos.
ANALISE_BATCH = int(env("ANALISE_BATCH", "5"))
ANALISE_INTERVALO_SEG = float(env("ANALISE_INTERVALO_SEG", "60"))

CELERY_BEAT_SCHEDULE = {
    # Ingestão diária dos editais novos (~09h).
    "ingestao-diaria-editais": {
        "task": "editais.ingestao_diaria",
        "schedule": crontab(hour=9, minute=0),
    },
    # Cron de análise: processa a fila de editais pendentes continuamente.
    "analise-continua-fila": {
        "task": "agente.analisar_pendentes",
        "schedule": ANALISE_INTERVALO_SEG,
        "args": (ANALISE_BATCH,),
    },
}

# Modalidades de contratação do PNCP a ingerir (códigos do PNCP, separados por vírgula).
PNCP_MODALIDADES = [int(x) for x in env("PNCP_MODALIDADES", "6,4,7,5").split(",")]

# --- OpenAI / IA ---
OPENAI_API_KEY = env("OPENAI_API_KEY", "")
LLM_MODEL_TRIAGE = env("LLM_MODEL_TRIAGE", "gpt-5-nano")
LLM_MODEL_DECISION = env("LLM_MODEL_DECISION", "gpt-5")

# --- ChromaDB ---
CHROMA_PERSIST_DIR = env("CHROMA_PERSIST_DIR", str(BASE_DIR / "chroma_data"))
