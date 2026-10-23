# Static site

A single-page application built with Vite and served by nginx, with nothing
running behind it — no PHP, no server of your own, no database. Astro,
Eleventy, a React or Vue application, or a Next.js export are the same with
another build.

Handbook: [Static site](https://docs.vallic.com/stack-static) ·
[Node.js for builds](https://docs.vallic.com/stack-node) ·
[vallic.yaml](https://docs.vallic.com/configuration)

## Files

| File | What it does |
|---|---|
| `vallic.yaml` | The manifest: nginx, Node for the build, every path without a file answered with `index.html`, `dist/` built and served as `public/`, the CDN emptied on deploy, a health check |
| `package.json` | Vite, and the `build` script |
| `index.html`, `src/main.js` | The application: two routes, drawn in the browser |

Commit `package-lock.json` with your own site — `npm ci` installs exactly what
it says.

## What it serves

The release's `public/`, read-only: a path is a file, a directory's
`index.html`, or the page of that name — `/about` serves `about.html` or
`about/index.html`. Anything else is `index.html` here, because of
`NGINX_HTML_FALLBACK`, and a 404 without it, with your own `404.html` where
`public/` has one.

## A site of pages

Take the `static` entry out of `services`, so a path with no file is a 404
again, and move whatever your generator writes to `public/` in the last build
step: `dist/` for Vite and Astro, `_site/` for Eleventy, `out/` for a Next.js
export. A site committed as files needs no build at all: put them in `public/`
and leave `build` and the `node` service out.

## Notes

- **Styles, scripts, images and fonts are cached for a year**, by browsers and
  by the CDN, so build them with hashed names, as Vite does.
  `NGINX_STATIC_EXPIRES`, under the `static` service, shortens it.
- **The build has no environment.** The same release goes to staging and to
  production, so nothing environment-specific can be baked in — not through
  `VITE_` variables, which are inlined when the site is built.
- **npm is 12** in the Node image: a dependency's install scripts run only
  where `package.json` allows them, which `npm install-scripts approve` writes
  where you develop. `npx -y npm@11 ci` installs with npm 11. See
  [npm 12](https://docs.vallic.com/stack-node#npm-12).
- **Deploy steps, cron and `vallic ssh` run in nginx's container**, which has
  `sh`, `curl` and `wget` and nothing to build with. A release goes live without
  nginx restarting, so no request is dropped.
- **Nothing else is offered** — no database, cache, search engine, queue, mail
  relay or Vinyl Cache: nothing behind nginx would reach one. That is also why
  this folder has no `.vallic/commands/sanitization.yml`. A site that needs any
  of them is an application of its own — see [`../nodejs/`](../nodejs/) or
  [`../php/`](../php/).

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

### CDN — when the project has one

| Variable | What it is |
|---|---|
| `VALLIC_CDN_PURGE_SOCKET` | The Unix socket to send a purge through. Present only when the project has bought a CDN. |
| `VALLIC_CDN_PURGE_URL` | The URL to POST a purge to, through that socket. Only its path matters. |
| `VALLIC_CDN_PURGE_TOKEN` | Says which environment is asking. It is not a CDN credential and cannot reach another environment's cache. Arrives through the secret channel. |

The deploy step in `vallic.yaml` sends `{"scope": "all"}` through these. See [Clearing the cache from your code](https://docs.vallic.com/cdn#clearing-the-cache-from-your-code).
