"""Vallic Cloud's settings for a Django site.

Copy this file next to your project's settings.py, and at the end of
settings.py:

    from . import vallic_settings
    vallic_settings.apply(globals())

It does nothing anywhere but Vallic Cloud: off the platform VALLIC_ENVIRONMENT
is not set, and your own settings stand. On it, it sets what the platform
knows and your settings cannot — the database, the cache, the hostnames, the
secret key, the proxy in front, where uploads go, and the mail relay — so
nothing secret is committed and nothing differs between environments but the
environment.

It leaves STATIC_ROOT and STORAGES to you: a build has no environment, and the
static files are collected in the build, so their settings have to be the
same there as at runtime.
"""

import hashlib
import importlib.util
import os


def _env(name, default=""):
    return os.environ.get(name, default)


def apply(settings):
    """Sets what the platform knows, in a settings module's globals()."""
    if not _env("VALLIC_ENVIRONMENT"):
        return

    # Never debug on production, whatever the settings file says: a traceback
    # page is the source code and the environment, handed to whoever asks.
    if _env("VALLIC_ENVIRONMENT_TYPE") == "production":
        settings["DEBUG"] = False

    # The secret key, derived from the environment's own entropy: generated
    # once per environment and never changed, so sessions and signed values
    # survive every deploy, and nothing is committed. Hashed, because the
    # entropy is 44 characters and Django's checks want 50.
    if _env("VALLIC_ENTROPY"):
        settings["SECRET_KEY"] = hashlib.sha256(("django:" + _env("VALLIC_ENTROPY")).encode()).hexdigest()

    # The database the stack runs, MariaDB or PostgreSQL.
    engine = {
        "mysql": "django.db.backends.mysql",
        "pgsql": "django.db.backends.postgresql",
    }.get(_env("DB_DRIVER"))
    if _env("DB_HOST") and engine:
        site = settings.get("DATABASES", {}).get("default", {})
        database = {
            "ENGINE": engine,
            "HOST": _env("DB_HOST"),
            "PORT": _env("DB_PORT"),
            "NAME": _env("DB_NAME"),
            "USER": _env("DB_USER"),
            "PASSWORD": _env("DB_PASSWORD"),
            # Kept for a minute and checked before use, so a database that
            # restarted does not hand the next request a dead connection —
            # unless the site's own settings say otherwise.
            "CONN_MAX_AGE": site.get("CONN_MAX_AGE", 60),
            "CONN_HEALTH_CHECKS": site.get("CONN_HEALTH_CHECKS", True),
        }
        if engine == "django.db.backends.mysql":
            database["OPTIONS"] = {"charset": "utf8mb4"}
        settings.setdefault("DATABASES", {})["default"] = database

    # The cache, Valkey or Redis, when the stack runs one. A Redis backend the
    # site chose itself — django-redis, say — is kept and pointed here; any
    # other becomes Django's own, given the redis package it needs.
    if _env("REDIS_HOST"):
        location = "redis://%s:%s/0" % (_env("REDIS_HOST"), _env("REDIS_PORT", "6379"))
        cache = settings.setdefault("CACHES", {}).get("default", {})
        if "redis" in cache.get("BACKEND", "").lower():
            cache["LOCATION"] = location
        elif importlib.util.find_spec("redis") is not None:
            settings["CACHES"]["default"] = {
                "BACKEND": "django.core.cache.backends.redis.RedisCache",
                "LOCATION": location,
                "KEY_PREFIX": _env("VALLIC_SLUG"),
            }

    # Exactly the hostnames the edge routes here, and the loopback: the
    # deploy's health check dials it, and asks as the loopback until a
    # hostname is routed. Nothing else can reach the container.
    hostnames = [hostname.strip() for hostname in _env("VALLIC_HOSTNAMES").split(",") if hostname.strip()]
    settings["ALLOWED_HOSTS"] = hostnames + ["127.0.0.1", "localhost"]
    if hostnames:
        settings["CSRF_TRUSTED_ORIGINS"] = ["https://" + hostname for hostname in hostnames]

    # The edge terminates TLS and passes the request on over plain HTTP, with
    # the scheme the visitor used in X-Forwarded-Proto — which it sets itself,
    # so the header can be believed.
    settings["SECURE_PROXY_SSL_HEADER"] = ("HTTP_X_FORWARDED_PROTO", "https")
    settings["SESSION_COOKIE_SECURE"] = True
    settings["CSRF_COOKIE_SECURE"] = True

    # Uploads, in the directory that outlives every release: `media/` in the
    # release, linked out.
    if _env("VALLIC_PUBLIC_DIR"):
        settings["MEDIA_ROOT"] = _env("VALLIC_PUBLIC_DIR")
        settings.setdefault("MEDIA_URL", "/media/")

    # Mail through the environment's relay, which is what talks to the world.
    if _env("SMTP_HOST"):
        settings["EMAIL_HOST"] = _env("SMTP_HOST")
        settings["EMAIL_PORT"] = 25
        settings["EMAIL_USE_TLS"] = False

    # Errors to stdout, which is collected, unless the site logs its own way.
    settings.setdefault("LOGGING", {
        "version": 1,
        "disable_existing_loggers": False,
        "handlers": {"console": {"class": "logging.StreamHandler"}},
        "root": {"handlers": ["console"], "level": "INFO"},
    })
