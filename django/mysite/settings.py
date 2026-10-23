"""Settings for the site.

What runs on a laptop. On Vallic Cloud, vallic_settings — applied at the end —
replaces what the platform knows: the database, the cache, the hostnames, the
secret key, the proxy, where uploads go and the mail relay.

https://docs.vallic.com/framework-django
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# A development key. The build loads these settings to collect static files,
# with no environment, and Django will not start without one. Replaced on the
# platform by one derived from VALLIC_ENTROPY.
SECRET_KEY = "django-insecure-replaced-on-the-platform"
# Off on production whatever this says.
DEBUG = True
ALLOWED_HOSTS = []

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # For its management commands: `manage.py sanitize`.
    "mysite",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "mysite.urls"
WSGI_APPLICATION = "mysite.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True

# Collected in the build and served by WhiteNoise from the release, with
# hashed, compressed names the CDN can keep indefinitely. Here rather than in
# vallic_settings, because the build and the running site have to agree on
# them and the build has no environment.
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Celery's broker: the stack's Valkey, on a database of its own. The cache is
# database 0, and clearing a Redis cache — which the platform does after a
# restore — empties its whole database, queue and all.
CELERY_BROKER_URL = "redis://%s:%s/1" % (
    os.environ.get("REDIS_HOST", "localhost"),
    os.environ.get("REDIS_PORT", "6379"),
)

# Last, so the platform's values win; anything set after this wins over them.
from . import vallic_settings  # noqa: E402

vallic_settings.apply(globals())
