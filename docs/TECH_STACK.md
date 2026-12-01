# Tech Stack

> Every library, version target, and the reason it is in the stack. Update whenever a dependency is added, removed, or version-pinned for a reason worth remembering.

---

## Frontend — `frontend/`

| Tool | Pinned (as of 2026-10-14) | Why |
| --- | --- | --- |
| **Next.js** | `16.4.6` | App Router, partial prerendering, streaming, Vercel-native. v16 dropped some conventions; check `frontend/AGENTS.md` before assuming v13/v14 patterns. |
| **Cache Components** | enabled v0.8.6 (`cacheComponents: true` in `next.config.ts`); `partialPrefetching: false` since Next 16.4 | Powers `/share/[slug]` PPR via `'use cache'` + `cacheTag('share:<slug>')` + `cacheLife({ revalidate: 3600 })`; in production that cache doesn't hit (checked 2026-10-14, open in PLAN under v1.0.16). Incompatible with `export const dynamic = "force-dynamic"` (had to be dropped from `/me` and `/u/[username]/card`). Helpers from `next/cache`: `cacheTag`, `cacheLife`, `revalidateTag(tag, { expire: 0 })`. Stubbed in vitest setup since they throw outside the Next runtime. |
| **React** | `19.3.1` | Server Components, Actions, the modern data flow |
| **TypeScript** | `^5` | Sane component contracts |
| **TailwindCSS** | `^4` | Utility-first; `@tailwindcss/postcss` is the v4 pipeline. No tailwind.config — config lives in `globals.css` via `@theme`. |
| **tw-animate-css** | `^1.4` | v4-compatible replacement for `tailwindcss-animate` |
| **shadcn/ui** | not installed (CLI via `npx`) | Component baseline; we own the source in `src/components/ui/`. Add a component with a pinned CLI, `npx shadcn@4.21.5 add <name>`, against `components.json`; v1.0.16 removed the devDependency, whose MCP/express subtree carried both open Dependabot alerts (#83, #84). Style: `base-nova` (Base UI primitives, not Radix). |
| **Framer Motion** | `^12.43` | Animation; prefer spring physics over linear easings. Use `LazyMotion` + `m.*` namespace, not `motion.*`, to keep the initial bundle lean. |
| **@base-ui/react** | `^1.9` | Headless primitives (Progress, Tooltip) — accessible and unstyled; we own the visual layer. Used for the v0.3.0 position-bar Progress and badge-row Tooltip. |
| **lucide-react** | `^1.61` | Icon set. **Branded icons (`Github`, `Twitter`, etc.) were removed in 1.x** — substitute generic equivalents (`ExternalLink`) or inline an SVG. |
| **`next/og` (`ImageResponse`)** | bundled with Next 16 | OG card generation (v0.6.0). File-convention routes `opengraph-image.tsx` + `twitter-image.tsx` at the route segment auto-wire meta tags. Satori-based — strict about explicit `display: flex` on every multi-child div. |
| **Inter font** | OFL 1.1, bundled under `public/fonts/` | Medium + Bold TTF bundled because satori reads font bytes per request — fetching remotely would add cold-start latency. |
| **Vitest** | `^4.1` + `happy-dom@^21` + `@testing-library/react@^16` + `@testing-library/jest-dom@^6` | First frontend test framework, added in v0.6.0. Picked over node:test for native TS/JSX, picked happy-dom over jsdom for speed. happy-dom bumped from `^15` to `^20` on 2026-05-22 to clear GHSA-37j7-fg3j-429f (VM Context Escape RCE — dev-only impact, but AGENTS.md rule 1), and to `^21` in v1.0.18 for GHSA-c8p4-j97h-3vg8 and GHSA-834v-8h66-3h79 (21 no longer loads external CSS or iframe pages by default). |

**Bundler:** Turbopack (Next.js default in 16+).

**Linting / formatting:** **ESLint** via `eslint-config-next` 16.4.6. Decision logged 2026-05-15 — chosen because the Next.js codemods and recommended rules ship through this config. Decision kept through v0.8.0; revisit Biome at v0.9.0 or v1.0 if perf/DX warrants.

---

## Backend — `backend/`

| Tool | Pinned (as of 2026-10-14) | Why |
| --- | --- | --- |
| **Python** | `3.12+` | Modern type system, performance, structural pattern matching |
| **FastAPI** | `0.159` | Async-native, Pydantic-integrated, OpenAPI for free. Bumped 0.136→0.139 in the v1.0.x security slice to pull patched Starlette; 0.140 came with the 2026-07-28 dependency refresh, 0.142 with v1.0.13, 0.143 with the October refresh and 0.159 with the late-October one (0.145–0.155 remove or deprecate some `FastAPI()` arguments, stop validating the defaults of omitted parameters and change how bodies, forms and parameter models are handled; none of it affects this API). Since 0.141 an included router's routes sit behind a wrapper instead of being copied into `app.routes`. |
| **Starlette** | `1.3.1+` | ASGI toolkit under FastAPI; imported directly in `main.py`. Pinned at the CVE-patched floor (PYSEC-2026-248/249, CVE-2026-48817/48818). |
| **Pydantic** | `2.14` | Models for every API boundary and every scorer output |
| **pydantic-settings** | `2.16` | `.env` + env-var loading for `Settings` |
| **httpx** | `0.28` (with `h2`) | Async HTTP client with HTTP/2 multiplexing |
| **SQLAlchemy** | `2.0.x` (async) + `asyncpg>=0.31` | Async ORM + Postgres driver for Neon. Statement cache disabled for pgBouncer transaction-mode pooling. |
| **Alembic** | `1.18+` | Hand-authored migrations; reversibility tested in pytest. |
| **upstash-redis** | `>=1.2` | Async REST-API client for Upstash. HTTP-based, Fluid-Compute-friendly. Added in v0.7.0. |
| **cryptography** | `50.0.0+` | AES-GCM for at-rest GitHub-token encryption (v0.5.0). CVE floor raised for GHSA-537c-gmf6-5ccf in the v1.0.x security slice, then to 50.0.0 for CVE-2026-69247 (PKCS#7 Bleichenbacher oracle). |
| **uvicorn[standard]** | `0.54` | ASGI server in dev; Vercel Functions for production |
| **uv** | `0.11.12+` | Package + venv management — significantly faster than pip |
| **pytest** | `9.x` | Test runner with async support |
| **pytest-asyncio** | `1.4` | `asyncio_mode = "auto"` so async tests don't need decorators |
| **respx** | `0.23` | httpx mocking for GitHub client + e2e tests |
| **ruff** | `0.17` | Linter + formatter — one tool for both. Configured in `backend/ruff.toml` (py312, line 100, E/F/I/UP/B/SIM/TCH/RUF). Note: `ruff check` and `ruff format` are independent passes — run both, not just one. v0.8.0 post-ship audit caught 51 format-drifted files because only `ruff check` was being enforced. |
| Static typing | deferred — ruff covers the lint surface | The mypy/pyright pick was punted past v0.1.0; revisit when payoff justifies the maintenance |

**Package manager:** `uv` (not pip, not poetry). Faster, simpler, lockfile-first.

---

## Data layer

| Tool | Role |
| --- | --- |
| **Neon Postgres** | Primary store (users, sessions, analyses + runs, narratives; a share is a slug on its analysis). Branch-per-PR for migrations. Pooled (`-pooler`) host at runtime, with `statement_cache_size=0` for PgBouncer transaction mode; direct host for Alembic. |
| **Upstash Redis** | Backend cache across four fail-open layers (full Report, GitHub API responses, narrative + daily budget, singleflight locks). REST API via `upstash-redis`. User-provisioned account, env vars pasted into Vercel manually. |
| **Alembic** | Migrations — chosen v0.5.0. Hand-authored, reversibility tested. |

---

## Auth

| Tool | Role |
| --- | --- |
| **GitHub OAuth (App)** | Sign-in + higher API rate limits. Scope: `read:user` only (v0.9.5 dropped the write-granting `public_repo`; reading public data needs no repo scope). Never `repo` or `admin:*`. |
| **Server-side opaque sessions** | Cookie value is `secrets.token_urlsafe(32)`; server looks the row up directly. Chosen over JWT in v0.5.0 to keep revocation cheap and access tokens server-side. |
| **AES-GCM at rest** | GitHub access tokens encrypted in the `sessions` table with `SESSION_TOKEN_ENC_KEY`. Fresh 12-byte nonce per row; key rotation invalidates every session by design. |

---

## AI

| Tool | Role |
| --- | --- |
| **`openai` Python SDK** | OpenAI-compatible client. Used against any provider that ships an OpenAI-compatible chat API, not just OpenAI. |
| **Groq + `openai/gpt-oss-120b`** | Production default since 2026-08-19, replacing `llama-3.3-70b-versatile` (Groq decommissioned it 2026-08-16). Free tier: 30 RPM / 1K RPD / 8K TPM / 200K TPD, 131k context, ~500 tok/s. Configured via `NARRATIVE_BASE_URL=https://api.groq.com/openai/v1` + `NARRATIVE_MODEL=openai/gpt-oss-120b`. |
| Provider abstraction | `NarrativeLLM` in [`backend/app/narrative/llm.py`](../backend/app/narrative/llm.py) accepts `base_url`. Pointing at any OpenAI-compatible endpoint (Groq, OpenRouter, Cerebras, vLLM/Ollama, OpenAI itself) requires only env-var changes — no code. |

**Cost guardrails:** a per-request output cap (`max_completion_tokens`, from `NARRATIVE_MAX_OUTPUT_TOKENS`); a daily request budget shared across instances through Upstash (`NARRATIVE_DAILY_LIMIT`, default 55, just under what Groq's free tier allows at ~3.2K tokens a narrative); and per-IP and per-user daily caps so one caller can't drain it. Groq's free tier keeps out-of-pocket cost at $0.

**Model comparison tool:** [`backend/tools/compare_narratives.py`](../backend/tools/compare_narratives.py) runs ingestion + scoring + both narrative modes against a configurable list of Groq models and dumps the outputs side-by-side. Re-run when picking a new default model.

---

## Deployment

| Surface | Host | Notes |
| --- | --- | --- |
| Frontend + Backend | **Vercel multi-service project** | One Vercel project hosts both via `experimentalServices` in the root `vercel.ts` (frontend at `/`, backend mounted at `/_/backend/*`). Typed via `@vercel/config/v1` since v0.8.7. Locked 2026-05-15. |
| Compute | **Vercel Functions (Fluid Compute)** | Function instances reused across concurrent requests, ~300s default timeout. Native marketplace integration with Neon. |
| DB | **Neon** | Vercel Marketplace integration. Auto-injects `DATABASE_URL` + variants. |
| Cache | **Upstash Redis** | User-provisioned account (not Marketplace). `UPSTASH_REDIS_REST_URL` + `UPSTASH_REDIS_REST_TOKEN` pasted into Vercel env manually. |
| DNS / domain | Vercel-managed | `skillissue.tech` since v1.0.1 |

---

## Observability

| Tool | Role | Slice |
| --- | --- | --- |
| **Sentry (`@sentry/nextjs` + `sentry-sdk[fastapi]`)** | Error tracking (frontend + backend). Permanent free tier — 5K errors/mo + 50 replays/mo. PII contract enforced at the source (`dataCollection`, no frame locals, no bodies) and by a scrub on every error and transaction; see `docs/OBSERVABILITY.md` (v1.0.16). | v0.8.0 |
| **PostHog (`posthog-js` + `posthog-python` if needed)** | Product analytics + real-user web vitals (LCP / CLS / INP capture via SDK autocapture). Session recording off in code; client IPs discarded and GeoIP off in the project (v1.0.16). Permanent free tier — 1M events/mo + 5K replays/mo + 12-month retention. Picked over Vercel Speed Insights specifically for the 12-month retention. | v0.8.0 |
| **structlog** | Backend JSON logging with `request_id` contextvar binding. Pairs with Sentry's logging integration to tag every event with the same `request_id` that appears in the structured log. | v0.8.0 |
| **`@axe-core/cli`** | Accessibility audit baseline + regression tool. Run against the deployed preview URL. Free OSS. | v0.8.0 |
| Sentry alert rules | Triggered alerting on critical error rate. Deferred to a v0.8.x patch once a week of real-error baselines exist. | v0.8.x |

---

## Development tooling (MCP + plugins)

See [`ARCHITECTURE.md`](../ARCHITECTURE.md#mcp-and-plugin-ecosystem-development-tooling) for the full table. None of these ship to users.

Key ones:
- **GitHub MCP** — repo / PR / issue inspection during dev
- **Context7** — live framework docs (Next.js, React, FastAPI, shadcn)
- **Playwright MCP** — visual verification
- **Postgres MCP** — schema + query introspection
- **Vercel plugin (`vercel:*` skills)** — deploys, env, marketplace, OG, runtime cache
- **shadcn skill** — component installs

---

## Version pinning policy

- **Frameworks** (Next.js, React, FastAPI, Pydantic) — track the latest stable major. Upgrade promptly; log the bump.
- **Libraries** — caret-range (`^x.y.z`) by default; pin exact only when a regression forces it. Document the pin in this file.
- **Security patches** — applied within 48 hours of disclosure.

---

## Banned / discouraged

- ❌ jQuery, Lodash for things modern JS does natively
- ❌ Moment.js (use `date-fns` or `Temporal` when stable)
- ❌ CSS-in-JS libraries that add runtime cost (Emotion, styled-components) — Tailwind covers our needs
- ❌ Redux for app state — Server Components + URL state + small client stores suffice
- ❌ Material UI / Chakra — design language conflicts with the Apple/Linear-tier aesthetic
- ❌ Vague ML libraries that promise "AI insights" — we own the analysis
