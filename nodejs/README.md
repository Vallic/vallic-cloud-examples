# Node.js

Any Node.js application that serves its own HTTP. For the two most common
frameworks see [`../nextjs/`](../nextjs/) and [`../express/`](../express/).

Handbook: [Node, Go and Rust](https://docs.vallic.com/framework-node) ·
[Node.js](https://docs.vallic.com/stack-nodejs) ·
[vallic.yaml](https://docs.vallic.com/configuration)

## Files

| File | What it does |
|---|---|
| `vallic.yaml` | The manifest: Node, PostgreSQL and Valkey, the npm build, `start` and `port`, a migration on deploy, one cron job, a health check |
| `package.json` | `start`, `migrate` and `sanitize` scripts |
| `src/server.js` | A server on `PORT`, every interface, with a health check that asks the database |
| `src/sanitize.js` | Scrubs the tables that hold people |
| `.vallic/commands/sanitization.yml` | Runs it when production's data is copied into staging or development |

`src/migrate.js` and `src/jobs/digest.js`, named in `package.json` and
`vallic.yaml`, stand for your own migration tool and scheduled job.

## Notes

- **No config file to copy.** Read the environment directly — `PORT`,
  `DATABASE_URL`, `REDIS_HOST` and `REDIS_PORT`, `VALLIC_PRIVATE_DIR`,
  `VALLIC_LOG_DIR`. The full list is in
  [Variables](https://docs.vallic.com/variables).
- **Bind `PORT` on `0.0.0.0`.** A server listening on `127.0.0.1` inside its
  container is reachable by nothing.
- **The release is read-only.** Write what you keep under `VALLIC_PRIVATE_DIR`,
  or declare a directory under `mounts`. There is no public files directory —
  nginx is not in front of you, so what is served from where is your call.
- **nginx in front, if you ask for it.** `- nginx: '1.31'` under `services`
  puts it there: a file in the release's `public/` is served from disk without
  reaching your process, and every other path goes on to it, WebSockets
  included. See [Nginx](https://docs.vallic.com/stack-nginx#in-front-of-an-application).
- **npm is 12** in the image, whichever Node line runs. A dependency's install
  scripts run only where `package.json` allows them — `npm install-scripts
  approve`, run where you develop, writes the approvals; commit them — and a
  git or URL dependency only where `.npmrc` does. `npx -y npm@11 ci` installs
  with npm 11. See [npm 12](https://docs.vallic.com/stack-node#npm-12).
- **On Bun instead of Node** it is one line, `bun:` under `runtime`; see
  [`../bun/`](../bun/).
- **stdout and stderr are collected** without anything set up. See
  [Logs](https://docs.vallic.com/logs).
- **More than one web server:** anything kept in a process's memory —
  `express-session`'s default store, an in-memory cache — is not there on the
  next request. Keep it in Valkey.
- **Nothing is scheduled for you**, and a restore clears no cache: the platform
  knows no command that would.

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
| `PORT` | What to listen on, on every interface — `3000` unless `port` in `vallic.yaml` says otherwise. Setting `port` moves this and the port the platform reaches together. |
| `HOSTNAME` | `0.0.0.0`, which Next.js and others bind. |
| `NODE_ENV` | `production`. |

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
