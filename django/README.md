# Django

Django under Gunicorn, with static files served by WhiteNoise, uploads kept,
and Celery as a worker on the stack's Valkey.

Handbook: [Django](https://docs.vallic.com/framework-django) ·
[Python](https://docs.vallic.com/framework-python) ·
[vallic.yaml](https://docs.vallic.com/configuration)

## Files

| File | What it does |
|---|---|
| `vallic.yaml` | The manifest: Python, PostgreSQL and Valkey, the uv build and `collectstatic`, `migrate` on deploy, Gunicorn as `start`, a Celery worker with beat inside it, a health check |
| `pyproject.toml`, `uv.lock` | Django, Gunicorn, psycopg 3, WhiteNoise, Celery and redis |
| `mysite/vallic_settings.py` | The platform's, as the handbook ships it: database, cache, hostnames, secret key, proxy, uploads, mail |
| `mysite/settings.py` | The project's own, with a development `SECRET_KEY`, WhiteNoise, Celery's broker, and `vallic_settings.apply()` at the end |
| `mysite/urls.py`, `mysite/views.py` | Uploads served from `MEDIA_ROOT`, and a health check that asks the database |
| `mysite/celery.py` | The Celery application the worker runs |
| `mysite/management/commands/sanitize.py` | `python manage.py sanitize` — accounts scrubbed, sessions dropped |
| `.vallic/commands/sanitization.yml` | Runs it when production's data is copied into staging or development |

Commit `uv.lock` with your own project — run `uv lock` after changing
dependencies.

## The settings module

`vallic_settings.py` goes next to your `settings.py`, and at the end of
`settings.py`:

```python
from . import vallic_settings
vallic_settings.apply(globals())
```

Off the platform it does nothing, so the same settings run on your laptop. On
it, it replaces the database, the cache, `ALLOWED_HOSTS`, `SECRET_KEY` and the
rest with what the environment says. `DEBUG` is off on production whatever
`settings.py` says. Anything you set after the call wins.

Two choices of yours are kept: a `CONN_MAX_AGE` in `DATABASES`, and a Redis
cache backend such as django-redis, which it points at the stack's Valkey
rather than replacing.

## Notes

- **Keep a development `SECRET_KEY`** in `settings.py`. The build loads your
  settings to collect static files and has no environment; the module steps
  aside there, and Django will not start without a key.
- **`STATIC_ROOT` and `STORAGES` stay in `settings.py`**, not the module: the
  build and the running site have to agree on them.
- **Uploads:** `MEDIA_ROOT` is set to `VALLIC_PUBLIC_DIR`, which outlives every
  release and is in every backup. Nothing sits in front of Django to serve it,
  so `urls.py` does. For a site whose traffic is its uploads, keep them in
  object storage with `django-storages` instead.
- **Migrations run after the release is live**, and on the first release too,
  where they create the schema.
- **Valkey keeps nothing on disk unless told.** A restart, which every change
  to the stack is, drops tasks still waiting in Celery's queue. If they
  matter, set `VALKEY_PERSISTENCE: store` on the `valkey` service: the queue
  is then kept on disk and in the nightly backup — and Valkey refuses writes
  when it is full rather than evicting, for the cache in database 0 too. See
  [Valkey](https://docs.vallic.com/stack-valkey#keeping-its-data).
- **Beat runs inside the worker** (`-B`), because an environment runs as many
  different workers as it has machines for — one, on a single machine. Keep
  `replicas` at one.
- **Cron:** the platform runs `clearsessions` every night at 03:00. Declaring
  any `cron` replaces that, so include it beside your own.
- **On MariaDB**, install `mysqlclient` in place of `psycopg`; the image has
  the headers to build it, and the module picks the engine from `DB_DRIVER`.
- **The CDN** keeps pages from a visitor carrying `sessionid`. A page with a
  form carries its CSRF token in the HTML, so mark such views
  `@cache_control(private=True)`.
- **After a restore**, the platform clears every cache in `CACHES`.

## Environment variables

Written by the platform into every container of this environment — read them, never commit their values. The full list, with what each one is for: [Variables](https://docs.vallic.com/variables).

### Where the site is

| Variable | What it is |
|---|---|
| `VALLIC_ENVIRONMENT` | The environment's name — `production`, `staging`, `pr-42`. |
| `VALLIC_ENVIRONMENT_TYPE` | What kind it is: `production`, `staging`, `development` or `preview`. The value to switch behaviour on — error verbosity, an environment indicator, whether to send real mail. |
| `VALLIC_SLUG` | The environment's slug, `{project}-{environment}`, unique across the platform. |
| `VALLIC_HOSTNAMES` | Every hostname the edge routes to this environment, comma-separated. Trust these Host headers and no others. Absent until something routes here. |
| `PROJECT_BASE_URL` | `https://` and the primary hostname — the one every other hostname redirects to. What to write into absolute links when no request says. Absent until something routes here. |

### Runtime

| Variable | What it is |
|---|---|
| `PORT` | What to listen on, on every interface — `8000` unless `port` in `vallic.yaml` says otherwise. Setting `port` moves this and the port the platform reaches together. Gunicorn reads it on its own. |
| `WEB_CONCURRENCY` | How many workers Gunicorn starts — `2` unless set on the `python` service. See [Service settings](https://docs.vallic.com/service-settings). |
| `FORWARDED_ALLOW_IPS` | `*`, so Gunicorn believes the proxy's `X-Forwarded-For` and `X-Forwarded-Proto`. |

### Secrets

| Variable | What it is |
|---|---|
| `VALLIC_ENTROPY` | 256 random bits, base64-encoded, generated once per environment and never changed. Derive the site's own secrets from it — Drupal's hash salt, WordPress's salts — rather than committing them. Arrives through the secret channel, so it is never in a task payload. |

### Database — PostgreSQL

| Variable | What it is |
|---|---|
| `DB_HOST` | The database service, reachable by this name from every container. Absent when the stack runs no database. |
| `DB_PORT` | Its port. |
| `DB_DRIVER` | `mysql` for MariaDB, `pgsql` for PostgreSQL. |
| `DB_NAME` | The database, created on the service's first start. |
| `DB_USER` | The application's user — not the superuser. |
| `DB_PASSWORD` | Its password. Generated once with the environment and never regenerated. Arrives through the secret channel. |
| `DB_ROOT_PASSWORD` | The superuser's password, on engines that have one. For a migration or a repair, not for the site. |
| `DATABASE_URL` | The same credentials as one connection string, which is what Doctrine reads and what most Node and Go drivers accept. Arrives through the secret channel, because it carries the password. |

### Valkey

| Variable | What it is |
|---|---|
| `REDIS_HOST` | The cache service, whether it is Redis or Valkey — both speak the same protocol and the name is what the Drupal redis module reads. Absent when the stack runs neither. |
| `REDIS_PORT` | Its port, `6379`. |
| `VALKEY_HOST` | The Valkey service by its own name, when the stack runs Valkey. |

### Mail

| Variable | What it is |
|---|---|
| `SMTP_HOST` | The mail relay. Port 25 from inside the stack, unauthenticated; the relay is what talks to the outside world, through the provider set as its `RELAY_HOST` on port 587 — direct delivery on port 25 is blocked by most cloud providers. |

The relay's provider is the `opensmtpd` entry under `services` in `vallic.yaml`; set its password as a secret variable, `RELAY_PASSWORD`, in the console. See [OpenSMTPD](https://docs.vallic.com/stack-opensmtpd).

### Files

| Variable | What it is |
|---|---|
| `VALLIC_PUBLIC_DIR` | Absolute path, inside the container, of the directory the framework serves uploads from. It outlives every release. |
| `VALLIC_PRIVATE_DIR` | Absolute path of the directory that is never served — Drupal's private files, Laravel's `storage/app`. It outlives every release. |

### Paths

| Variable | What it is |
|---|---|
| `WEB_ROOT` | Where the live release is inside every container: `/var/www/html/current`. The directory above it holds every release kept for rollback. |
| `VALLIC_LOG_DIR` | `/var/log/app`, where an application writes log files it wants collected. Anything written here is shipped with the rest of the environment's logs and kept in the machine's own copy. It outlives every release. |

### CDN — when the project has one

| Variable | What it is |
|---|---|
| `VALLIC_CDN_PURGE_SOCKET` | The Unix socket to send a purge through. Present only when the project has bought a CDN. |
| `VALLIC_CDN_PURGE_URL` | The URL to POST a purge to, through that socket. Only its path matters. |
| `VALLIC_CDN_PURGE_TOKEN` | Says which environment is asking. It is not a CDN credential and cannot reach another environment's cache. Arrives through the secret channel. |
