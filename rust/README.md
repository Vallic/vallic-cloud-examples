# Rust

A Rust binary that serves its own HTTP — Axum here, on PostgreSQL through
sqlx. Actix Web, Rocket or a server of your own are the same.

Handbook: [Rust](https://docs.vallic.com/stack-rust) ·
[Node, Go and Rust](https://docs.vallic.com/framework-node) ·
[vallic.yaml](https://docs.vallic.com/configuration)

## Files

| File | What it does |
|---|---|
| `vallic.yaml` | The manifest: Rust and PostgreSQL, `cargo install` into `bin/`, `start` and `port`, migrations on deploy, a health check |
| `Cargo.toml`, `Cargo.lock` | The package, named `server`, with Axum, sqlx and Tokio |
| `src/main.rs` | One binary, three commands: serve on `PORT` with a health check that asks the database and a clean shutdown, `migrate`, and `sanitize` |
| `migrations/` | Compiled into the binary by `sqlx::migrate!`, applied by `bin/server migrate` |
| `.vallic/commands/sanitization.yml` | Runs `bin/server sanitize` when production's data is copied into staging or development |

Commit `Cargo.lock` with your own package. The build is `--locked`, and
builds what it says.

## Notes

- **The machine that runs it has no cargo.** The build runs in the official
  Rust image; the binary runs in a slim Debian image about a tenth of the size.
  Deploy steps, cron, workers and `vallic ssh` run what you built —
  `bin/server migrate` — rather than `cargo run`. That is why the migrations
  are compiled in, rather than applied by `sqlx-cli`.
- **Nothing under `cache`.** Cargo's registry and its build directory are kept
  between builds, outside the checkout, so a build whose dependencies did not
  change compiles your own crate and nothing else. A build directory past 4 GB
  is emptied, and that one build compiles everything again.
- **The version is `runtime.rust`.** A `rust-toolchain.toml` is not obeyed: a
  build does not download another toolchain.
- **System libraries:** the image builds crates that link OpenSSL, PostgreSQL's
  and MySQL's client libraries, with pkg-config and cmake, and the runtime
  image carries those libraries. Another one needs adding to the image — ask
  support, naming it.
- **Bind `PORT` on `0.0.0.0`.** A server on `127.0.0.1` inside its container is
  reachable by nothing.
- **The release is read-only.** Write what you keep under
  `VALLIC_PRIVATE_DIR` or a declared mount.
- **`RUST_LOG` and `RUST_BACKTRACE`** are settings of the `rust` service in
  `vallic.yaml`, or of one environment under Service settings. See
  [Service settings](https://docs.vallic.com/service-settings).
- **Mail** goes to `SMTP_HOST` on port 25, with no login and no TLS — `lettre`'s
  `builder_dangerous` is the plain-SMTP transport, and inside the stack it is
  the right one.
- **Nothing is scheduled for you**, and a restore clears no cache.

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
| `PORT` | What to listen on, on every interface — `8080` unless `port` in `vallic.yaml` says otherwise. Setting `port` moves this and the port the platform reaches together. |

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

### Mail

| Variable | What it is |
|---|---|
| `SMTP_HOST` | The mail relay. Port 25 from inside the stack, unauthenticated; the relay is what talks to the outside world, through the provider set as its `RELAY_HOST` on port 587 — direct delivery on port 25 is blocked by most cloud providers. |

The relay's provider is the `opensmtpd` entry under `services` in `vallic.yaml`; set its password as a secret variable, `RELAY_PASSWORD`, in the console. See [OpenSMTPD](https://docs.vallic.com/stack-opensmtpd).

### Files

| Variable | What it is |
|---|---|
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
