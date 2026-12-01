# Deploy

> How to ship **Skill Issue** to Vercel. Updated for the v0.5.0 single-Vercel-project layout + v0.7.0 Upstash caching.

## Current layout

**One Vercel project** hosts both services via `experimentalServices` in the root `vercel.ts` (typed config; migrated from `vercel.json` in v0.8.7). Locked 2026-05-18.

| URL prefix | Service | What it is |
| --- | --- | --- |
| `/` | `frontend` | Next.js 16 App Router |
| `/_/backend/*` | `backend` | FastAPI on Vercel Functions (Python 3.12) |

The previous two-project setup (`skill-issue-frontend` + `skill-issue-backend`) was retired in v0.5.0 — one project, one dashboard, one log stream.

## One-time setup

You only do this once. After it, every git push deploys a preview automatically; every push to `main` ships production.

### 1. Create the Vercel project

1. <https://vercel.com/new> → **Import Git Repository** → pick `Shaan-alpha/Skill-Issue`.
2. **Root Directory:** repo root (the `vercel.ts` at the root declares both services).
3. **Framework Preset:** Other (services declared in `vercel.ts`).
4. **Deploy.** Vercel reads `vercel.ts` → builds `frontend/` as Next.js, builds `backend/` as a Python function.

### 2. Provision the integrations

#### Neon Postgres (Marketplace integration — recommended)

1. Vercel dashboard → **Storage** → **Create** → **Neon**.
2. Connect to this project. Vercel auto-injects: `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `POSTGRES_URL`, `PGHOST`, `NEON_PROJECT_ID`.
3. Manually add `DATABASE_DIRECT_URL` as a copy of `DATABASE_URL_UNPOOLED` (the backend's `Settings.database_direct_url` reads it under that name).

#### Upstash Redis (manual — **not** Marketplace as of v0.7.0)

1. Create an account at https://console.upstash.com (free tier covers our load: 10k commands/day, 256MB).
2. Create a Redis database. Pick the region closest to your Vercel region (Washington, D.C. for `iad1`).
3. Open the database → **REST API** panel → copy `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN`.
4. Vercel dashboard → **Settings** → **Environment Variables**. Add both to **Production** and **Preview**, marked **Sensitive**.

When the cache env vars are unset, the backend short-circuits every cache integration — the app still works, just without warm-cache benefits.

### 3. Register the GitHub OAuth App

1. https://github.com/settings/applications/new
2. Homepage URL: `https://<your-vercel-host>`
3. Authorization callback URL: `https://<your-vercel-host>/_/backend/auth/callback` (note the `/_/backend/` prefix — the multi-service deploy mounts the backend there).
4. Copy the Client ID and Client Secret.

### 4. Set the remaining env vars

In Vercel → **Settings** → **Environment Variables**, add (Production + Preview, marked Sensitive where applicable):

| Variable | Value | Sensitive? |
| --- | --- | --- |
| `GITHUB_TOKEN` | A GitHub PAT for anonymous-ingest fallback | ✅ |
| `GITHUB_OAUTH_CLIENT_ID` | from step 3 | ✅ |
| `GITHUB_OAUTH_CLIENT_SECRET` | from step 3 | ✅ |
| `OAUTH_REDIRECT_URL` | `https://<your-vercel-host>/_/backend/auth/callback` | ✅ |
| `SESSION_TOKEN_ENC_KEY` | 32 random bytes, base64. Generate: `python -c "import secrets,base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"` | ✅ |
| `COOKIE_SECURE` | `true` (HTTPS-only cookies in production) | — |
| `CORS_ALLOW_ORIGINS` | `https://<your-vercel-host>` | — |
| `NEXT_PUBLIC_BACKEND_URL` | `https://<your-vercel-host>/_/backend` | — |
| `NARRATIVE_MODEL` | `openai/gpt-oss-120b` (Groq default) | — |
| `NARRATIVE_BASE_URL` | `https://api.groq.com/openai/v1` (or empty for OpenAI) | — |
| `OPENAI_API_KEY` | Your Groq API key (it's an OpenAI-compatible endpoint) | ✅ |
| `UPSTASH_REDIS_REST_URL` | from step 2 (Upstash) | ✅ |
| `UPSTASH_REDIS_REST_TOKEN` | from step 2 (Upstash) | ✅ |
| `CRON_SECRET` | 32+ byte random hex string. Vercel Cron injects `Authorization: Bearer ${CRON_SECRET}` on every fire; the backend's `require_cron_auth` constant-time-compares it. Unset = the cron route (`GET /cron/refresh-saved-analyses`) returns 503. Generate: `python -c "import secrets; print(secrets.token_hex(32))"`. (v0.8.1+) | ✅ |
| `FRONTEND_BASE_URL` | The canonical production origin, `https://skillissue.tech` (no trailing slash). **Backend env only.** Where the share-revalidate webhook POSTs to. Never a host that redirects: in Vercel → Domains, `skill-issue-tau.vercel.app` redirects to the apex with a 308 and `www.skillissue.tech` with a 307 (team-scoped `*.vercel.app` URLs answer 302 to Vercel's login). The webhook doesn't follow redirects, so with a redirecting host nothing reaches the frontend (found and fixed in config 2026-10-14). Since v1.0.19 only a 2xx counts as success, so a redirect now logs `share.revalidate_failed` with its status instead of `share.revalidate_succeeded`. Check after any domain change: share and revoke a throwaway report (revoking retires that slug for good) and look for `POST /api/revalidate` 204 in the request log (401 = `REVALIDATE_SECRET` mismatch). Unset = webhook is a logged no-op; the 3600s `cacheLife` fallback absorbs revocations. (v0.8.6+) | — |
| `REVALIDATE_SECRET` | 32+ byte random hex string. **Both `frontend` and `backend` services**, same value byte-for-byte. Authenticates the backend → frontend webhook that busts `/share/[slug]` cache tags on every share toggle. Unset = webhook disabled; revocations only revalidate at the 3600s fallback. Generate: `python -c "import secrets; print(secrets.token_hex(32))"`. (v0.8.6+) | ✅ |
| `GH_INGEST_CONCURRENCY` | Max live GitHub requests one analysis may have in flight, enforced by `GitHubClient` for ingestion and depth enrichment alike (v1.0.14; ingestion only before). Default `8`. Backend env only. Raise if Layer A cache hit-rate is high and you want lower analysis latency; lower if you're hitting GitHub secondary rate-limit 403s. (v0.9.0+) | — |
| `INTERNAL_PROXY_SECRET` | 32+ byte random hex string. **Both `frontend` and `backend` services**, same value byte-for-byte. Lets the backend trust the real client IP the Next.js RSC forwards (`X-Client-IP`) for proxied anonymous `/analyze`. Unset = anonymous `/analyze` is **not** IP-limited (real visitors are never throttled by mistake); narrative + signed-in limits stay active. Generate: `python -c "import secrets; print(secrets.token_hex(32))"`. (v0.9.2+) | — |
| `ANALYZE_ANON_PER_IP_PER_HOUR` | Anonymous per-IP `/analyze` cap. Default `20`. Backend env only. (v0.9.2+) | — |
| `ANALYZE_USER_PER_HOUR` | Signed-in per-user `/analyze` cap. Default `60`. Backend env only. (v0.9.2+) | — |
| `NARRATIVE_ANON_PER_IP_PER_HOUR` | Anonymous per-IP `/narrative` cap. Default `30`. Backend env only. (v0.9.2+) | — |
| `NARRATIVE_USER_PER_HOUR` | Signed-in per-user `/narrative` cap. Default `90`. Backend env only. (v0.9.2+) | — |
| `DB_POOL_SIZE` | SQLAlchemy pool size per Fluid Compute instance. Default `5`. Backend env only. Raise only on confirmed pool exhaustion. (v0.9.4+) | — |
| `DB_MAX_OVERFLOW` | Extra connections beyond `DB_POOL_SIZE` under burst. Default `5`. Backend env only. (v0.9.4+) | — |
| `SENTRY_TRACES_SAMPLE_RATE` | Backend trace sampling. Default `0.1`; set `0.2` in prod with the Sentry education plan. Backend env only. (v1.0.1+) | — |
| `NEXT_PUBLIC_SENTRY_TRACES_SAMPLE_RATE` | Client trace sampling. Default `0.2`. Frontend build env — needs a redeploy to take effect. (v1.0.1+) | — |
| `NEXT_PUBLIC_SENTRY_REPLAYS_SESSION_SAMPLE_RATE` | Ambient Session Replay sampling. Default `0.1`. Frontend build env. (v1.0.1+) | — |
| `NEXT_PUBLIC_SENTRY_REPLAYS_ON_ERROR_SAMPLE_RATE` | Replay-on-error sampling. Default `1.0`. Frontend build env. (v1.0.1+) | — |

> **DB pool ceiling.** The Neon compute exposes ~105 usable connections (`max_connections` 112 - 7 `superuser_reserved_connections` on the current ~0.25 CU compute). The app connects through the PgBouncer pooler (`statement_cache_size=0`), which multiplexes many client connections onto few server ones — so the ceiling is heavily buffered. If ever switched to a direct connection, keep `(DB_POOL_SIZE + DB_MAX_OVERFLOW) × peak_instances < 105`.

> **Security pre-launch checklist (v0.9.5).** The v0.9.5 audit found no high/critical issues, but confirm these *config* items before public launch: (1) `COOKIE_SECURE=true` is set in prod; (2) `CORS_ALLOW_ORIGIN_REGEX` is scoped to our own origins only (never a blanket `*.vercel.app`); (3) promote the report-only Content-Security-Policy in `frontend/next.config.ts` to enforcing once it's been tuned against real violation reports.

> **Security hardening (v1.0.2).** The 2026-07-13 audit remediation shipped in code: fixed the dead refresh cron (Vercel fires **GET**, the handler was POST-only), patched 7 backend CVEs (Starlette/FastAPI/cryptography/joserfc/pydantic-settings), added Dependabot + a CI SCA gate (`pip-audit` + `npm audit`); `cookie_secure` now fails closed by default; expired sessions are purged on the cron; CSRF writes on GET `/analyze` + `/narrative` are blocked via `Sec-Fetch-Site`; HSTS gained `includeSubDomains; preload`; `unsafe-eval` was dropped from the CSP. **Operator follow-ups (platform, not code):** add a Vercel WAF rate-limit rule on `/_/backend/analyze*` + `/narrative*`; enable BotID; confirm `INTERNAL_PROXY_SECRET` is set in prod (else anonymous `/analyze` isn't IP-limited); re-verify `CORS_ALLOW_ORIGIN_REGEX` is scoped; add a `main` branch-protection ruleset; enable Vercel Spend alerts; submit the apex to hstspreload.org; promote the CSP to enforcing after reviewing report-only data.

> **Security & availability hardening (v1.0.4–v1.0.7).** The 2026-07-24 full audit remediation shipped across four releases: per-subject LLM budget (global ceiling + per-IP + per-user daily caps), **fail-closed** rate-limiting and LLM budget when Redis is down, spoof-proof client-IP derivation (`x-forwarded-for`, not `x-real-ip`), Sentry scrubbing of internal/revalidate/IP headers, a per-analysis GitHub-call cap + a wall-clock ingest deadline, an LLM-budget refund on mid-stream client abort, OG/card ingest attribution, a holder-checked singleflight lock, a shared-token quota breaker, a boot-time guard refusing a credentialed CORS `*`, and secret `repr` scrubbing. **New env knobs — all optional with safe defaults, tune only if needed:** `NARRATIVE_DAILY_LIMIT` (500; 55 since v1.0.13, matching Groq's free tier), `NARRATIVE_ANON_IP_DAILY_LIMIT` (10), `NARRATIVE_USER_DAILY_LIMIT` (40), `TRUSTED_CLIENT_IP_HEADER` (`x-forwarded-for`), `ANALYZE_UNATTRIBUTED_PER_HOUR` (300), `GH_MAX_CALLS_PER_ANALYSIS` (150), `GITHUB_RETRY_AFTER_CEILING_SECONDS` (10), `ANALYZE_INGEST_DEADLINE_SECONDS` (45), `GH_SHARED_TOKEN_MIN_REMAINING` (500). **Two prior operator follow-ups are now handled in code:** anonymous `/analyze` with `INTERNAL_PROXY_SECRET` unset now falls back to a conservative shared backstop (no longer skips limiting), and a credentialed CORS wildcard is refused at boot. **Still operator-side:** the Vercel WAF / BotID / Spend-alert / branch-protection items remain platform config.

### 5. Run the initial Alembic migration

The DB schema lives in `backend/migrations/`. Pulling the prod `DATABASE_DIRECT_URL` locally (or pasting it once into a shell session — don't persist it) is the safe way to run migrations:

```powershell
# PowerShell — one-shot, the env var dies with the shell:
$env:DATABASE_DIRECT_URL = "<paste DATABASE_URL_UNPOOLED from Vercel>"
cd backend
uv run alembic upgrade head
```

Or via `vercel env pull` if you don't have Sensitive vars locked down (they return empty strings by default for security).

After the first migration: every subsequent push that includes a new migration runs it automatically against Vercel's connected Neon branch — **wait, no.** We don't auto-run migrations. The agent or user runs `alembic upgrade head` manually as the immediately-next action after deploying schema-changing commits.

**For v1.2.0, migrate before you deploy.** Its migration (`20261202_0003`: `analyses.badge_enabled` and the badge lookup's partial index) must be applied **before** the deploy: the new code reads the column in `/me`, the nightly refresh and the badge. It is additive, so the running release ignores it until then, and instant: the column has a constant default and the index is built empty. Avoid 03:00 UTC, when the nightly refresh writes to `analyses`.

## Verifying a deploy

```bash
# Health — should report db=up and cache=up after Upstash is provisioned
curl https://<your-vercel-host>/_/backend/health
# -> {"status":"ok","version":"1.2.0","db":"up","cache":"up"}

# Anonymous analyze
curl https://<your-vercel-host>/_/backend/analyze/octocat

# OG image (auto-wired by Next 16 file convention)
curl -o /tmp/og.png https://<your-vercel-host>/u/octocat/opengraph-image
file /tmp/og.png  # PNG image data, 1200 x 630

# Narrative stream (SSE)
curl -N "https://<your-vercel-host>/_/backend/narrative/octocat?mode=roast"

# README badge (v1.2.0): always an SVG; the neutral one unless its owner turned it on
curl -sI https://<your-vercel-host>/badge/octocat.svg
# -> content-type: image/svg+xml, cache-control: max-age=60
# Ask twice: the second answer comes from Vercel's CDN
curl -sI https://<your-vercel-host>/badge/octocat.svg | grep -i x-vercel-cache
# -> x-vercel-cache: HIT
```

If the analyze route 500s, hit `Vercel dashboard → Runtime Logs` for the backend service — the FastAPI traceback shows up there.

If the frontend results page shows the **Analysis failed** boundary:

1. Confirm `NEXT_PUBLIC_BACKEND_URL` is set correctly.
2. Confirm `GITHUB_TOKEN` is set on the backend.
3. Check `/health` reports `db=up` and `cache=up` (or `unconfigured` for cache — that's fine).

If a CORS error appears in the browser console:

1. Check `CORS_ALLOW_ORIGINS` matches the frontend origin exactly.
2. Vercel sometimes assigns preview deploys to subdomains; `CORS_ALLOW_ORIGIN_REGEX` covers that pattern.

## Cache verification (v0.7.0)

After Upstash is provisioned:

```bash
# Two consecutive analyze calls — second should be substantially faster
time curl -s -o /dev/null https://<your-vercel-host>/_/backend/analyze/octocat
time curl -s -o /dev/null https://<your-vercel-host>/_/backend/analyze/octocat
```

Cold call: ~5-8s. Warm call (cached): ≤200ms p95 target. If the warm call isn't fast, check `/health` for `cache: "up"` and verify the env vars survived the deploy.

## Known limits as of v1.2.0

- **A README badge turned off can show its tier for about 15 minutes** (10 on Vercel's CDN, 5 at GitHub's image proxy). The badge dialog says so. A badge turned on shows within about 2 minutes (the neutral badge is kept 1 minute at each).
- **Reports stored before v1.1.0 have no level-up plan.** Share pages and saved analyses read the latest stored run, so until the daily refresh (or a re-analysis) writes a v1.1.0 report, their plan card says "Re-analyze to see the level-up plan" and their cards show no "Not yet" rows.
- **Sentry source-map upload not wired.** Frontend stack traces in Sentry show minified function names — runtime capture still works, only symbolication is degraded. Re-add the `withSentryConfig` wrapper once `SENTRY_AUTH_TOKEN` / `SENTRY_ORG` / `SENTRY_PROJECT` are provisioned.
- **Sentry alert rules not wired.** The integration ships without thresholds; needs ~1 week of baseline data first.
- **CSP is Report-Only.** `frontend/next.config.ts` ships the Content-Security-Policy in report-only mode with `unsafe-inline`. v1.0.8 (SI-31) added the backend origin to `connect-src`, so the policy is now **promotable**; flipping it to enforcing (nonce-based) remains a deferred slice.
- **SBOM not published.** The remaining piece of audit SI-37; `security.txt` and the PR dependency-review gate shipped in v1.0.8.
- **Majors held back on purpose.** ESLint 10 and TypeScript 7 are blocked upstream (`eslint-plugin-react` still calls the `context.getFilename()` that ESLint 10 removed; `typescript-eslint` supports TypeScript < 6.1), so Dependabot ignores them. The other majors wait for two slices in PLAN that have no version number yet: the test toolchain (TypeScript 6, Vitest 5, jest-dom 7) and the runtime majors (Sentry SDK 11, framer-motion 14, openai 3, SQLAlchemy 2.1). happy-dom 21 came forward into v1.0.18 for its security fixes. The CI `npm audit` gate has been back at `high` since v1.0.13.
- **Two moderate build-time advisories wait for their parent packages:** glob 13.0.7 still carries GHSA-qxr8-q827-836c (fixed only in glob 14.0.6) and reaches the build through `@sentry/nextjs` 10's bundler plugin, which pins `glob ^13.0.6` in every 10.x release; the fixed glob arrives with Sentry 11 in the runtime-majors slice. minimatch 10.2.5 (GHSA-g3hv-75wg-m249) comes through that glob and through typescript-eslint. Neither ships to the browser, and the production audit gate stays green.

_(Resolved since earlier: global rate limiting shipped in v0.9.2 and was hardened in v1.0.4–v1.0.6; session ids are hashed at rest and mutations carry an Origin check as of v1.0.8; `/share/[slug]` gained on-demand ISR in v0.8.6; the custom domain — skillissue.tech — went live in v1.0.1.)_

## What's intentionally not here

- A `requirements.txt` step. Vercel installs the backend from `uv.lock` (the build log says "Installing required dependencies from uv.lock"). Since v1.0.13 `backend/requirements.txt` is not committed at all: CI exports the closure from `uv.lock` on every run to feed `pip-audit`, so it cannot drift.
- The retired two-project layout — see git history for `feat/v0.5.0-auth-persistence` if you need to reconstruct it.
