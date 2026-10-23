# Rails

Rails 8 under Puma, on PostgreSQL, with Solid Cache, Queue and Cable each in
a database of their own and Solid Queue as a worker. Sinatra, Hanami and any
other Rack application run the same way: `type: ruby`, with `start` where
`bundle exec puma` is not the command.

Handbook: [Rails](https://docs.vallic.com/framework-rails) ·
[Ruby](https://docs.vallic.com/stack-ruby) ·
[vallic.yaml](https://docs.vallic.com/configuration)

## Files

| File | What it does |
|---|---|
| `vallic.yaml` | The manifest: Ruby and PostgreSQL, the bundle and the assets built, `db:prepare` on deploy, Solid Queue as a worker, one cron job, Rails's own health check |
| `config/database.yml` | Production from the environment, with Solid Cache, Queue and Cable named beside the environment's database |
| `lib/tasks/sanitize.rake` | `bin/rails sanitize` — accounts scrubbed, sessions dropped |
| `.vallic/commands/sanitization.yml` | Runs it when production's data is copied into staging or development |

Everything else is what `rails new --database=postgresql` writes. A new
application needs nothing more from the platform: `DATABASE_URL` and
`SECRET_KEY_BASE` are set under the names Rails already reads.

## Changes to config/environments/production.rb

`config.assume_ssl` and `config.force_ssl`, on in a new application, work as
they are: the proxy terminates TLS and sets `X-Forwarded-Proto`. Beside them:

```ruby
  # Only the hostnames the edge routes here. Before anything routes here the
  # list is empty, and every host is accepted.
  config.hosts = ENV.fetch("VALLIC_HOSTNAMES", "").split(",")

  # Mail through the environment's relay, inside the stack: port 25, no login,
  # no TLS. The relay sends it on through your provider.
  config.action_mailer.delivery_method = :smtp
  config.action_mailer.smtp_settings = {
    address: ENV.fetch("SMTP_HOST", "localhost"),
    port: 25,
    enable_starttls_auto: false
  }
  config.action_mailer.default_url_options = {
    host: URI(ENV.fetch("PROJECT_BASE_URL", "https://example.com")).host,
    protocol: "https"
  }
```

## Lock for Linux

A `Gemfile.lock` made on a Mac names the Mac's platform only, and an install
held to the lock refuses to add another. Add Linux once, and commit it:

```sh
bundle lock --add-platform x86_64-linux
```

## Notes

- **The secret key base is the platform's**, derived from the environment's
  entropy and never changed; Rails reads it over `credentials.yml.enc`. Set
  `RAILS_MASTER_KEY` as a secret variable only when your credentials hold
  something else the application reads. Moving a site whose sessions and
  signed links you want to keep? Set its key as a secret variable named
  `SECRET_KEY_BASE` — the one platform variable your own replaces.
- **The version is `runtime.ruby`**, whatever `.ruby-version` asks for.
- **The release is read-only.** `storage/`, `log/` and `tmp/` are linked out
  of it to directories that outlive every release, so Active Storage's
  uploads, a file cache and anything a gem writes there keep working. `tmp/`
  is left out of backups.
- **JavaScript bundled with jsbundling-rails or cssbundling-rails** needs Node,
  which the Ruby image does not have: add `- node: '26'` under `services` and
  a step with `image: node` before the assets. Import maps, Propshaft and
  tailwindcss-rails need neither.
- **MariaDB** works with the `mysql2` gem on Rails 7.2 and later, but its user
  has one database and may not create another, so Solid Cache, Queue and Cable
  move into it. The handbook has the steps.
- **SQLite**, Rails 8's default, runs on an environment of one machine, with
  its files under `storage/`. With more than one, or for anything you could
  not lose, run PostgreSQL or MariaDB.
- **On one machine, Solid Queue can run inside Puma** instead: set
  `SOLID_QUEUE_IN_PUMA` to `1` as a variable and declare no worker.
- **Sidekiq** is a worker too, `bundle exec sidekiq`, on the stack's Valkey —
  in a database of its own, apart from any cache, because the platform clears
  the cache after a restore. Set `VALKEY_PERSISTENCE: store` on the service so
  a restart keeps the queue.
- **The CDN** cannot know your session cookie's name — `_shop_session` for an
  application called Shop. Name it on the CDN tab, and pages are kept from the
  CDN for a visitor carrying it.
- **After a restore**, the platform runs `Rails.cache.clear`.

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
| `PORT` | What to listen on, on every interface — `3000` unless `port` in `vallic.yaml` says otherwise. Setting `port` moves this and the port the platform reaches together. Puma reads it. |
| `RAILS_ENV` | `production`, and `RACK_ENV` with it. |
| `WEB_CONCURRENCY` | Puma's worker processes, when set on the `ruby` service — one otherwise. `RAILS_MAX_THREADS` and `RAILS_LOG_LEVEL` are set the same way. See [Service settings](https://docs.vallic.com/service-settings). |

### Secrets

| Variable | What it is |
|---|---|
| `VALLIC_ENTROPY` | 256 random bits, base64-encoded, generated once per environment and never changed. Derive the site's own secrets from it — Drupal's hash salt, WordPress's salts — rather than committing them. Arrives through the secret channel, so it is never in a task payload. |
| `SECRET_KEY_BASE` | Ruby projects only: the key Rails signs and encrypts cookies and sessions with, derived from `VALLIC_ENTROPY` and never regenerated. A secret variable of your own by the same name replaces it — set one when moving a site whose sessions you want to keep. Arrives through the secret channel. |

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

For a Ruby project `VALLIC_PUBLIC_DIR` is what `storage/` is linked to, and `log/` and `tmp/` are linked out of the release the same way.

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
