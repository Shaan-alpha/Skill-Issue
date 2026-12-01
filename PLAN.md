# Skill Issue — Implementation Plan

> **Audience:** Any agent (Claude, Gemini, Cursor, human) picking up the project cold. Read [`AGENTS.md`](./AGENTS.md) first, then this file, then [`docs/PROGRESS_LOG.md`](./docs/PROGRESS_LOG.md) for what was last touched.

**Goal:** Ship a public, viral GitHub intelligence platform that produces honest, deterministic, explainable engineering reports from a GitHub username.

**Architecture (one paragraph):** A Next.js 16 App Router frontend (Tailwind v4 + shadcn/ui + Framer Motion + Base UI primitives) talks to a FastAPI backend running on **Vercel Functions (Fluid Compute)** — locked 2026-05-15. The backend ingests a GitHub profile via the GitHub REST + GraphQL APIs, runs a deterministic two-pass scoring engine (base scoring → tier-gated depth enrichment → re-score), and then asks an LLM (OpenAI) to format the result as narrative — never to do the technical analysis itself. State persists in Neon Postgres; hot caches sit in Upstash Redis. Auth is GitHub OAuth. Long re-ingestion runs are chunked via Vercel Cron in v0.8.0 to stay within function duration caps.

**Tech stack:** See [`docs/TECH_STACK.md`](./docs/TECH_STACK.md). System diagram in [`ARCHITECTURE.md`](./ARCHITECTURE.md). Product personality in [`docs/PRODUCT_VISION.md`](./docs/PRODUCT_VISION.md).

**Versioning rule:** Work proceeds in semver-style slices. Each `v0.X.0` is a shippable milestone with explicit **exit criteria**. Do not start `v0.(X+1).0` until `v0.X.0` exit criteria are met *and* recorded in [`CHANGELOG.md`](./CHANGELOG.md).

---

## Version map (at a glance)

| Version | Slice | Status |
| --- | --- | --- |
| **v0.0.0** | Repo + docs scaffolding | ✅ shipped |
| **v0.0.1** | Automated GitHub Release pipeline | ✅ shipped |
| **v0.1.0** | Backend MVP — GitHub ingestion + deterministic scoring | ✅ shipped |
| **v0.2.0** | Frontend shell — landing page + analyze flow + results page (static) | ✅ shipped |
| **v0.3.0** | Identity Signals — 7-tier ladder, position bar, badges, tier-gated depth | ✅ shipped |
| **v0.4.0** | AI narrative layer — Roast Mode + Mentor Mode | ✅ shipped |
| **v0.5.0** | Auth + persistence — GitHub OAuth + Neon Postgres | ✅ shipped |
| **v0.6.0** | GitHub Receipts™ — shareable OG cards (dark canonical) | ✅ shipped |
| **v0.7.0** | Caching (backend) — Upstash Redis, singleflight, GitHub-API + Report + narrative caches | ✅ shipped |
| **v0.7.1** | Performance (frontend) — Lighthouse ≥ 95, TTI ≤ 2.5s, LCP ≤ 2.5s, CLS ≤ 0.1 | ⚠️ shipped, partial budget pass (prod perf 90/95, LCP 2,804/2,500) |
| **v0.7.2** | Perf gap-closer — CLS structural fix + dynamic NarrativeCard | ⚠️ shipped, CLS perfect, perf 94/95 (1 short at noise floor) |
| **v0.7.3** | Hotfix — detect GitHub organizations + helpful 422 (was: silent 500 on `apache`, `microsoft`, etc.) | ✅ shipped |
| **v0.7.4** | Hotfix — badge evidence reachable on mobile (Tooltip → Popover with hover + tap) | ✅ shipped |
| **v0.7.5** | Hotfix — Roast/Mentor toggle symmetric on mobile (flex-1 split 50/50) | ✅ shipped |
| **v0.8.0** | Polish + observability — Sentry (FE+BE), PostHog (events + web-vitals), structured logging, axe a11y pass, on-voice 404/500, error-budget doc | ✅ shipped |
| **v0.8.1** | Cron daily re-ingestion of saved analyses (paired with Sentry so failures aren't silent) | ✅ shipped |
| **v0.8.2** | Manual "Force refresh" on `/me` + `POST /me/refresh/{username}` (synchronous re-ingest, 10/hr per-user cap) | ✅ shipped |
| **v0.8.3** | Hotfix — empty-repo 409 from GitHub `/commits` and `/contents` no longer crashes analysis | ✅ shipped |
| **v0.8.4** | Hotfix — narrative persistence honesty (`is_fallback` + `provider` derived correctly, narrative-mode CHECK trimmed, GH `User-Agent` tracks VERSION) | ✅ shipped |
| **v0.8.5** | CI pipeline (`pytest` + `ruff` + `npm lint/test/build` on every PR) + `requirements.txt` regenerated (was missing 9 of 15 direct deps) | ✅ shipped |
| **v0.8.6** | On-demand `revalidateTag` for `/share/[slug]` ISR (closes v0.7.1's deferred share-page caching) | ✅ shipped |
| **v0.8.7** | `vercel.json` → `vercel.ts` migration (Vercel 2026-02-27 knowledge update) | ✅ shipped |
| **v0.9.0** | Bounded GH fan-out (asyncio.Semaphore around ingest_profile gathers) | ✅ shipped |
| **v0.9.1** | `/me/analyses` N+1 fix + Layer A cache schema version | ✅ shipped |
| **v0.9.2** | Rate limiting (IP + user) on `/analyze` + `/narrative` | ✅ shipped |
| **v0.9.3** | Deletable `/me` history + back-nav loading fix + creator flair | ✅ shipped |
| **v0.9.4** | DB pool size env-tunable + real back-nav spinner fix | ✅ shipped |
| **v0.9.5** | Security review + hardening (OAuth scope ↓ `read:user`, HTTP security headers) | ✅ shipped |
| **v0.9.6** | Load-test harness (warm /analyze; full 100 RPS run = operator step) | ✅ shipped |
| **v0.9.7** | Privacy policy + terms + global footer | ✅ shipped |
| **v0.9.8** | Launch landing sections (examples + how-it-works + star CTA) | ✅ shipped |
| **v1.0.0** | First stable release (launch polish) — public-launch ops in docs/LAUNCH.md | ✅ shipped |
| **v1.0.1** | Launch Ops — GitHub Education perks + domain cutover (docs/LAUNCH.md) | ✅ shipped |
| **v1.0.2** | Security & hardening — 2026-07-13 audit remediation (headers, dep CVEs) | ✅ shipped |
| **v1.0.3** | Hotfix — `/analyze` survives GitHub GraphQL resource limits | ✅ shipped |
| **v1.0.4** | Cost-control fairness & hardening — 2026-07-24 audit (per-subject LLM budget, fail-closed limits, spoof-proof IP, Sentry scrub, CI perms) | ✅ shipped |
| **v1.0.5** | Ingest amplification containment (cores) — call cap, Retry-After/deadline, budget refund on abort, OG attribution, holder-checked lock | ✅ shipped |
| **v1.0.6** | Shared-token quota breaker (SI-03 ext) — sheds new anon analyses before the shared GitHub token is exhausted. SSE coalescing dropped; OG store-gating deferred | ✅ shipped |
| **v1.0.7** | Low-severity hardening + version-display fix — `APP_VERSION` drift guard, secret repr-scrub, CORS wildcard guard, cron log trim, README/commit bounds, URL encode, SSE done-sentinel | ✅ shipped |
| **v1.0.8** | Auth & endpoint hardening — hashed session ids at rest (SI-21), Origin check on mutations (SI-16), CSP connect-src made promotable (SI-31), security.txt + PR dependency-review (SI-37) | ✅ shipped |
| **v1.0.9** | Audit-gate resilience — advisory-registry outages warn instead of hard-blocking CI (shape-based classification, ERROR verdict for unexplained failure) | ✅ shipped |
| **v1.0.10** | Dependency-manifest drift guard — CI fails if `pyproject.toml` / `uv.lock` / `requirements.txt` disagree | ✅ shipped |
| **v1.0.11** | Cache Components navigation-state sweep — roast duplication, `/me` staleness, analytics double-count, badge a11y, session snapshot; + fixture time-bomb and backend version-drift guards | ✅ shipped |
| **v1.0.12** | Narrative output sweep — truncated/empty/markdown narratives, alertable fallback signal; + alembic logging bug, 72 DB tests enabled in CI (12 repaired), Next 16.3.2 | ✅ shipped |
| **v1.0.13** | Audit remediation + dependency refresh — two critical Next.js advisories, commit-before-response, singleflight coalescing, fresh force refresh, cron classification, honest share/delete UI, structured logs; `requirements.txt` generated in CI | ✅ shipped |
| **v1.0.14** | Deep audit — external-PR and consistency scoring corrected, CI/test/deploy/language detection brought up to date, Recruiter Signal rebalanced, licence and README checks fixed for large portfolios, evidence on every score card, parallel ingestion (cold analyses ~2x faster), rate limits fail loudly | ✅ shipped |
| **v1.0.15** | Commit activity from contribution data — public commit days across every repository; repos inspected by push recency | ✅ shipped |
| **v1.0.16** | Privacy patch — Sentry receives no cookies, tokens, secrets, IPs, OAuth values or bodies from errors or transactions; PostHog stores no IP; shadcn CLI removed | ✅ shipped |
| **v1.0.17** | Dependency advisories — Next.js 16.4.3 (two critical remote-code-execution advisories), DOMPurify 3.4.17, certifi 2026.10.23; no score changes | ✅ shipped |
| **v1.0.18** | Security patch — Next.js 16.4.6 (seven November advisories), opentelemetry-api 1.45.2, happy-dom 21, cross-spawn 7.1.2 | ✅ shipped |
| **v1.0.19** | Correctness + accessibility sweep — Consistency month-boundary fix, tier position in points, sign-in returns to its page, report titles, Safari copy, history pagination, accessibility (2026-12-01 audit) | ✅ shipped |
| **v1.1.0** | Level-up plan + report header — the points you missed, the quickest route to the next tier, and whose report it is | ✅ shipped |
| **v1.2.0** | Share everywhere + README badge — a Share menu for every visitor, snapshot links that survive a revoke, an opt-in README badge | 🚧 in progress |
| **v1.3.0** | Progress — in-app score history, then the Progress Pulse email | 📋 proposed |
| — | Test toolchain — TypeScript 6, Vitest 5 (+ @vitest/ui), jest-dom 7 | 📋 proposed, unscheduled |
| — | Runtime majors — Sentry SDK 11, framer-motion 14, openai 3, SQLAlchemy 2.1, each verified on its own path | 📋 proposed, unscheduled |

---

## v0.0.0 — Scaffolding ✅

**Goal:** A cold agent can read the repo and understand the project, the rules, and what to build next.

**Exit criteria:**
- [x] `README.md`, `AGENTS.md`, `CLAUDE.md`, `PLAN.md`, `CHANGELOG.md`, `ARCHITECTURE.md` exist at repo root
- [x] `docs/PRODUCT_VISION.md`, `docs/TECH_STACK.md`, `docs/PROGRESS_LOG.md` exist
- [x] `.gitignore` covers Node, Python, env files, OS noise
- [x] Memory (`~/.claude/.../memory/`) populated with project + feedback entries

---

## v0.1.0 — Backend MVP: ingestion + deterministic scoring

**Goal:** Given a GitHub username, the backend returns a JSON report with the developer category and the six-bucket 100-point score. No AI involved yet. No frontend yet.

**Why this first:** The product's defensible value is the scoring engine. The AI layer is decoration. Build the spine first.

**Slice scope:**
- FastAPI project skeleton under `backend/`
- GitHub client (`httpx`, async) with REST + GraphQL coverage, token via env, polite rate-limit handling
- Ingestion layer that pulls: profile, pinned repos, top N repos, recent commits, PRs opened/reviewed, issues, language breakdown, contribution graph
- Six deterministic scorers (one module each):
  - `repo_quality.py` (30 pts) — README presence/length, tests directory, CI config, deployment hints (Dockerfile, vercel.json, etc.), license, recent commits
  - `engineering_maturity.py` (20 pts) — folder structure heuristics, module count vs. file count, dependency hygiene, branching activity
  - `oss_collab.py` (15 pts) — external PRs, reviews, cross-org activity
  - `consistency.py` (10 pts) — commit cadence variance, longest dry spell, recency
  - `recruiter_signal.py` (15 pts) — profile README, bio, stack relevance, pinned curation
  - `learning_trajectory.py` (10 pts) — repo-creation-date complexity trend, stack diversification over time
- `category.py` — rule-based developer category classifier driven by score profile + activity shape
- `/analyze/{username}` endpoint returning the full structured report
- Unit tests for every scorer with fixture profiles (`tests/fixtures/`)
- One end-to-end integration test against a real public profile (rate-limit-aware)

**Exit criteria:**
- [x] `cd backend && uv run uvicorn app.main:app --reload` boots the API
- [x] `GET /analyze/octocat` returns a complete, well-typed JSON report in under 10s (warm)
- [x] All scorers have ≥ 3 fixture-driven unit tests with explicit expected numbers
- [x] Total score is the literal sum of the six buckets — no fudge factors
- [x] `CHANGELOG.md` and `docs/PROGRESS_LOG.md` updated; version bumped to `0.1.0`

**Sub-plan:** When this slice starts, generate a detailed TDD plan via the `superpowers:writing-plans` skill and save to `docs/superpowers/plans/YYYY-MM-DD-v0.1.0-backend-mvp.md`.

---

## v0.2.0 — Frontend shell

**Goal:** Public-facing Next.js app with a landing page, an analyze flow, and a results page that consumes the v0.1.0 backend. Static report rendering only — no AI narrative yet, no auth.

**Slice scope:**
- `frontend/` Next.js 16 App Router project, TypeScript, Tailwind v4, shadcn/ui, Base UI, Framer Motion
- Landing page matching `docs/PRODUCT_VISION.md` voice: hero, subtext, one CTA (`Analyze My GitHub`)
- `/u/[username]` route that calls the backend and renders the report
- Six score cards, animated entry, with deterministic narrative placeholders (e.g. "AI take coming in v0.3")
- Developer category badge
- Loading and error states
- Lighthouse mobile score ≥ 90 on the results page

**Exit criteria:**
- [x] Deployed preview URL on Vercel renders `/u/octocat` end-to-end against the backend
- [x] Visual review: zero crypto-dashboard / neon-gradient violations of `docs/PRODUCT_VISION.md`
- [x] Lighthouse performance ≥ 90 and Accessibility ≥ 95 on results page
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.2.0`

---

## v0.3.0 — Identity Signals

**Goal:** Replace the bare score number with a tier ladder, intra-tier sub-rank, position bar, and stackable badges. Aggressive tier-gated depth signals unlock richer evidence at higher tiers and finally fire the deferred 4-pt license signal at Professional+.

**Design spec:** [`docs/superpowers/specs/2026-05-16-v0.3.0-identity-signals-design.md`](./docs/superpowers/specs/2026-05-16-v0.3.0-identity-signals-design.md).

**Slice scope:**
- Backend: new `scoring/category.py` (7-tier ladder + sub-rank math), `scoring/badges.py` (8 deterministic v1 badges), `scoring/depth.py` (tier-gated enrichment dispatcher).
- Ingestion: license / CI workflow / README-quality calls at Professional+; PR review depth + dependency hygiene at Senior+; commit message quality + cross-repo refactor signal at Staff+.
- Model: drop `Report.category: DeveloperCategory`; add `Report.tier: TierInfo` and `Report.badges: list[Badge]`. New `TierName` literal.
- Frontend: new `position-bar.tsx` (`role="progressbar"`, minimal-marker style) and `badge-row.tsx` on the results page; loader skeleton updated to match.
- Tests: per-tier boundary cases, per-badge under/at/over fixtures, depth-signal mocks, e2e shape update.

**Exit criteria:**
- [x] `/analyze/{username}` returns `tier` and `badges` in the new shape for every fixture and real-user request.
- [x] All 7 tier names assignable from crafted fixtures; band semantics `[lower, upper)` with Principal `[90, 100]`.
- [x] Every v1 badge has ≥ 3 unit-test cases (under / at / over).
- [x] The licence signal earns its 4 pts on at least one Professional+ fixture — torvalds reaches 65/100 (Senior Engineer) with the +4 from `license_majority`; Shaan-alpha reaches 30/30 on `repo_quality`. 100/100 ceiling now provably reachable.
- [x] Position bar renders correctly in the browser for octocat (Student Builder · 80% into tier) and torvalds (Senior Engineer · just promoted).
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.3.0`.

**Sub-plan:** [`docs/superpowers/plans/2026-05-16-v0.3.0-identity-signals.md`](./docs/superpowers/plans/2026-05-16-v0.3.0-identity-signals.md) — 22 tasks, all completed. Lighthouse re-measurement deferred to v0.9.0 (Polish + observability) where it becomes an explicit exit criterion across the whole results route.

---

## v0.4.0 — AI narrative layer

**Goal:** Roast Mode and Mentor Mode produce streaming, on-voice narrative wrapping every Report. The LLM never alters scores; it only formats them.

**Design spec:** [`docs/superpowers/specs/2026-05-16-v0.4.0-narrative-design.md`](./docs/superpowers/specs/2026-05-16-v0.4.0-narrative-design.md).

**Sub-plan:** [`docs/superpowers/plans/2026-05-16-v0.4.0-narrative.md`](./docs/superpowers/plans/2026-05-16-v0.4.0-narrative.md) — 18 TDD tasks, ready for execution.

**Slice scope:**
- Backend `app/narrative/` with six small focused modules (`cache`, `budget`, `prompts`, `fallback`, `llm`, `service`). Single OpenAI boundary in `llm.py`; tests use `FakeNarrativeLLM` and never hit the network.
- New `GET /narrative/{username}?mode={roast|mentor}` SSE endpoint streaming token-by-token via `text/event-stream`.
- In-process LRU cache (256 entries) keyed by `(username, scores_hash, mode)`. UTC-rolling daily budget (`NARRATIVE_DAILY_LIMIT`, default 50) with a deterministic on-voice fallback narrative when exhausted — page never goes blank.
- Strict prompt contract: full Report passed as JSON in the `user` message (not interpolated); system prompt instructs the model to treat the JSON as data. Two layers against prompt injection (regex on username + JSON envelope).
- Few-shot calibration set drawn from `docs/PRODUCT_VISION.md` voice anchors.
- Frontend: replace v0.3.0's right-hand "Engineering Report" hero card with `NarrativeCard` — pill toggle (Roast / Mentor) + streaming text with typing cursor + fallback toast. Mode preference persists in `localStorage`.
- Prompt regression suite: 5 fixture profiles × 2 modes = 10 committed snapshots of the assembled `messages` array.

**Exit criteria:**
- [x] `/narrative/{username}?mode=roast` streams a valid SSE response for all 5 fixture profiles (Hobbyist → Staff).
- [x] `mode=mentor` produces tonally distinct output from `mode=roast` for the same profile (snapshot diff asserts the prompt diverges; live smoke confirms the output diverges).
- [x] Toggling modes on `/u/{username}` never changes the displayed score, tier, badges, or position bar.
- [x] `NARRATIVE_DAILY_LIMIT=0` makes every request hit the fallback path; UI shows the offline badge; rest of the page unaffected.
- [x] No prompt-injection succeeds for adversarial usernames or report fields (regex + JSON envelope verified by tests).
- [x] Second call with same `(username, scores_hash, mode)` returns in < 200ms, no LLM call (LRU cache hit).
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.4.0`.

---

## v0.5.0 — Auth + persistence

**Goal:** Users sign in with GitHub. Analyses are stored. Repeat visits are fast. Signed-in users get a dedicated 5000/hr GitHub rate-limit budget by using their own access token during ingestion.

**Design spec:** [`docs/superpowers/specs/2026-05-16-v0.5.0-auth-persistence-design.md`](./docs/superpowers/specs/2026-05-16-v0.5.0-auth-persistence-design.md).

**Slice scope:**
- GitHub **OAuth App** (not GitHub App), server-side flow, scope `read:user` (v0.9.5 dropped `public_repo`). State token in a short-lived httpOnly cookie. Server-side opaque sessions in Postgres (no JWT).
- **Neon Postgres** schema (5 tables): `users`, `sessions`, `analyses`, `analysis_runs`, `narratives`. Cascade deletes from `users` clean everything up.
- **SQLAlchemy 2.0 async + asyncpg** against Neon's pooled host (port 6543, `statement_cache_size=0`). Direct host (port 5432) only for Alembic migrations.
- **Alembic** migrations, hand-edited, reversibility tested.
- GitHub access tokens **encrypted at rest** with AES-GCM (key from `SESSION_TOKEN_ENC_KEY`); never plaintext in the DB.
- New routes: `/auth/{login,callback,logout}`, `/me`, `/me/analyses`, `POST|DELETE /analyses/{id}/share`, `GET /share/{slug}`. Existing `/analyze` and `/narrative` gain optional persistence when a session is present — anonymous flow unchanged.
- Frontend: site header with GitHub sign-in / avatar menu, `/me` history grid, `/share/[slug]` read-only public view, Save + Share affordances on `/u/[username]` for signed-in viewers. Mobile responsive at 320 / 375 / 414 / 768.
- Analyses are private by default; sharing is opt-in and generates a 12-char base64url (~72-bit) slug. Revoking nulls both `is_public` and `share_slug`.

**Exit criteria:**
- [x] `uv run alembic upgrade head` creates all 5 tables on a fresh Neon branch; `alembic downgrade base` drops them.
- [x] Sign-in flow works in preview and prod (verified manually in both). Live at https://skill-issue-tau.vercel.app.
- [x] Signed-in `/analyze/{user}` persists `analyses` + `analysis_runs`; anonymous calls write nothing.
- [x] Signed-in `/narrative/{user}` persists a `narratives` row on success; anonymous calls write nothing.
- [x] `GET /me/analyses` returns 20-per-page history sorted by latest run; `sort=score_desc|score_asc|recent` works.
- [x] Share toggle round-trip: `POST /analyses/{id}/share` returns slug, `GET /share/{slug}` returns the analysis, `DELETE /analyses/{id}/share` → 404 on the slug.
- [x] `SELECT access_token_ct FROM sessions LIMIT 1` returns binary BYTEA — no raw GitHub tokens in the DB.
- [x] `uv run pytest -q` passes with 62 new tests across auth, db, persistence, routers, and integration paths (186 total, up from 124).
- [x] `npm run lint && npm run build` clean.
- [x] Mobile browser smoke (320 / 375 / 414 / 768): sign in → save → share → open share URL in incognito → sign out.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.5.0`.

**Sub-plan:** When this slice starts, generate a detailed TDD plan via the `superpowers:writing-plans` skill and save to `docs/superpowers/plans/2026-05-16-v0.5.0-auth-persistence.md`.

---

## v0.6.0 — GitHub Receipts™

**Goal:** Every analysis produces a single canonical, shareable scorecard image suitable for LinkedIn, X, and OG previews. Roast + Mentor remain the only narrative modes — no Recruiter / CTO / Career (deferred to "Beyond v1.0" ideas).

**Design spec:** [`docs/superpowers/specs/2026-05-19-v0.6.0-receipts-design.md`](./docs/superpowers/specs/2026-05-19-v0.6.0-receipts-design.md).

**Slice scope:**
- Next.js `@vercel/og` route at `/u/[username]/og.png` (private analyses → 404 unless owner) and `/share/[slug]/og.png` (public, no auth) generating a 1200×630 PNG via `next/og`'s `ImageResponse` (satori, no headless browser).
- One canonical dark card variant: avatar + GitHub handle, tier name + sub-rank, large 100-pt total, top 3 badges, brand mark, subtle background. No gradient soup, no neon, no narrative text on the card itself (deterministic content only → render is run-stable).
- Dedicated preview route `/u/[username]/card` with: card preview at correct aspect ratio, "Copy PNG", "Download PNG", "Copy share URL" actions, and the OG meta tags (Twitter/X `summary_large_image`, OpenGraph) wired so the route itself has rich previews.
- Inline "Share card" affordance added to `save-share-controls.tsx` on `/u/[username]` (signed-in) and `share-attribution.tsx` on `/share/[slug]` (public) — opens the new `/u/[username]/card` page in-context.
- OG meta tags injected into `/u/[username]` and `/share/[slug]` page heads so the PNG renders inline when the analysis URL is pasted into X, LinkedIn, Discord, etc.

**Out of scope:** light variant, "full breakdown" variant, multi-platform analytics, headless-browser fallback. All deferred to a future v0.6.x patch if real demand surfaces.

**Exit criteria:**
- [x] `GET /u/{username}/opengraph-image` returns a valid 1200×630 PNG (and the matching `/twitter-image` route). Live verification of the p95 ≤ 800ms target deferred to post-deploy; Vercel edge cache + Fluid Compute will dominate the typical path.
- [x] `GET /share/{slug}/opengraph-image` returns the same card for the shared analysis with no auth, including a clean fallback PNG on unknown slugs.
- [x] `/u/{username}/card` renders the preview + 3 actions (Copy PNG, Download PNG, Copy URL) and looks correct at 320 / 375 / 414 / 768 / desktop widths.
- [ ] Pasting `https://skill-issue-tau.vercel.app/share/<slug>` into X and LinkedIn shows the card inline — verified post-deploy.
- [x] Card render is deterministic for a given report — three local renders returned byte-identical 63171-byte PNGs.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.6.0`.

---

## v0.7.0 — Caching + performance (backend)

**Goal:** Repeat analyses are free and fast. A warm `/analyze/{user}` drops from ~8s to ≤200ms p95.

**Design spec:** [`docs/superpowers/specs/2026-05-19-v0.7.0-caching-design.md`](./docs/superpowers/specs/2026-05-19-v0.7.0-caching-design.md).

**Slice scope:**
- **Upstash Redis** (user-provisioned account, env vars pasted into Vercel manually — no Marketplace integration). REST API via the `upstash-redis` Python package.
- **Layer A — Full Report cache** keyed by lowercased username, TTL 6h. The biggest user-facing latency win.
- **Layer B — Singleflight lock** keyed by `lock:report:<user>` (TTL 30s, poll wait 25s) so concurrent cold-cache requests for the same username don't fan out into duplicate ingest jobs.
- **Layer C — GitHub API response cache** keyed by URL+params hash, per-endpoint TTLs (`/users/{u}` 1h, repos 15min, languages 1h, contents 30min, commits 5min, GraphQL 15min). Stretches the 5000/hr per-user GH rate-limit budget.
- **Layer D — Narrative cache + daily budget shared via Upstash** so cache hits work across Fluid Compute instances and the daily quota is enforced globally rather than per-instance.
- **Fail-open** on every cache layer — any Upstash error logs and falls through to the live path. The cache is a perf optimisation, never a correctness boundary.
- `GET /health` reports `cache: "up" | "down"` so a flapping Redis surfaces at the front door.

**Out of scope (deferred):**
- Frontend perf budget (TTI / LCP / CLS) — moved to **v0.7.1** as a focused frontend slice.
- Cron-driven background re-ingestion + manual "Force refresh" button — moved to **v0.8.0** where Sentry lands; silent cron failures need observability first.
- Rate limiting per-IP / per-user — stays in v0.9.0 Beta hardening.

**Exit criteria:**
- [x] Upstash Redis DB provisioned; `UPSTASH_REDIS_REST_URL` + `UPSTASH_REDIS_REST_TOKEN` set on Vercel Preview + Production. Live `/health` reports `cache: "up"` (verified 2026-05-21).
- [x] `GET /health` reports `cache: "up" | "down" | "unconfigured"`.
- [ ] Two consecutive `/analyze/{user}` requests on a warm deploy: second runs in ≤ 200ms p95. *(verified post-deploy with Upstash provisioned — p95 measurement still pending)*
- [x] `RedisCache` unit tests = 13; `singleflight()` unit tests = 6; total new tests = 55.
- [x] Cold + warm `get_report_for_user` integration test: second call skips `_live_ingest` entirely (Layer A hit).
- [x] `NarrativeCache` and `DailyBudget` work against both Redis (when configured) and in-process (when not).
- [x] Fault-injection test: all Upstash failures fall through; no 5xx caused by cache trouble.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.7.0`.

---

## v0.7.1 — Performance (frontend)

**Goal:** The `/u/[username]` page hits Lighthouse mobile ≥ 95 and meets a Core Web Vitals budget on 4G.

**Slice scope:**
- Lighthouse mobile audit on `/u/[username]` (signed-out + signed-in) and `/share/[slug]`.
- Frontend perf wins: image sizing on avatars, font-display strategy, lazy `framer-motion` LazyMotion already in place — audit + tune, don't rewrite.
- Bundle-size pass: check what's in the initial JS for `/u/[username]` and trim if a route is pulling unneeded vendor code.
- `cache: "force-cache"` and Next 16 `unstable_cache` (or the new cache-components API) where appropriate for static data.
- TTI / LCP / CLS measurement automated via Lighthouse CI on Vercel preview deploys (optional — fine to manual-measure if CI integration is heavy).

**Exit criteria (initial — see below for correction):**
- [x] Frontend optimizations landed (LazyMotion shrink, optimizePackageImports, next/image avatars).
- [~] Lighthouse mobile performance ≥ 95 on `/u/{user}`: **partial pass — prod median 90.** Localhost showed 94 but localhost has no real-network latency.
- [~] TTI ≤ 2.5s: **partial — prod 2,866 ms (+366 ms).**
- [~] LCP ≤ 2.5s: **partial — prod 2,804 ms (+304 ms).** CLS **0.080** passes (≤ 0.1).
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.7.1`.

**Sub-plan:** [`docs/superpowers/plans/2026-05-21-v0.7.1-frontend-perf.md`](./docs/superpowers/plans/2026-05-21-v0.7.1-frontend-perf.md) — 8 tasks, 7 landed, 1 deferred (ISR on `/share/[slug]` → v0.8.0 with on-demand revalidation). Measurements: [baseline](./docs/superpowers/measurements/2026-05-21-v0.7.1-baseline.md), [final](./docs/superpowers/measurements/2026-05-21-v0.7.1-final.md) (see "CORRECTION" section for prod-certified numbers).

**Methodology lesson:** Localhost `next start` + simulated 4G isn't enough to certify a prod perf budget — the network-latency gap is ~800 ms on LCP. v0.7.2 (below) closes the gap; v0.8.0+ perf work certifies against the live deploy URL.

---

## v0.7.2 — Perf gap-closer (post-v0.7.1 correction)

**Goal:** Close the v0.7.1 budget gap on the live deploy. Prod median (verified 2026-05-21): perf 90/95, LCP 2,804/2,500ms, TTI 2,866/2,500ms. Need to find ~310ms of LCP and ~370ms of TTI, push perf score to ≥95, and fix the deterministic 0.080 anonymous CLS.

**Why this is its own slice:** Honest accounting. v0.7.1 already shipped + tagged based on optimistic localhost measurements. Re-tagging would muddy the release timeline; a focused v0.7.2 with better methodology is cleaner. Also makes the localhost-vs-prod measurement lesson explicit.

**Slice scope:**
- **Identify the prod LCP element.** Lighthouse CLI returned `n/a` for selector — use PageSpeed Insights or Chrome DevTools Performance panel against `https://skill-issue-tau.vercel.app/u/octocat` to extract the actual LCP node. Likely candidates: the aggregate-score number (text), the SVG circle's final stroke state, or the engineering-report panel's headline.
- **Identify the 0.080 anonymous-viewer CLS source.** Reproducible to four decimals (0.080114 across 3 runs), so it's a specific element shifting. NOT the avatars (anonymous viewers don't render them). Candidates: `PositionBar` rendering after a measurement, `BadgeRow`'s flex wrap on narrow viewports, the `NarrativeCard` loading skeleton → streaming text swap, the `SaveShareControls` "sign in CTA" appearing after the session check.
- **Targeted fix per finding** — likely one or two of: dynamic-import below-fold components (`NarrativeCard`, scoring matrix), reserve space for components that mount after auth check, defer the SVG circle animation if it's the LCP, prefetch the LCP font.
- **Certify against live deploy.** 3-run median on `https://skill-issue-tau.vercel.app/u/octocat` after the fix; record in a new measurement report `docs/superpowers/measurements/<date>-v0.7.2-prod-certified.md`.

**Exit criteria:**
- [~] Prod 5-run median: **performance 94** on `/u/octocat` (target 95, 2/5 runs hit 95+). 1 point short at the Lighthouse noise floor.
- [~] Prod LCP **2,773 ms** (target ≤ 2,500, +273) and TTI **2,816 ms** (target ≤ 2,500, +316). Improved over v0.7.1 but still over the strict budget.
- [x] Prod CLS root cause documented + **CLS = 0** (target ≤ 0.05). Two shifts identified (loading-skeleton misalignment + SiteHeader Suspense fallback), both eliminated.
- [x] Measurement report committed: [`docs/superpowers/measurements/2026-05-21-v0.7.2-prod-certified.md`](./docs/superpowers/measurements/2026-05-21-v0.7.2-prod-certified.md).
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.7.2`.

**Decision:** Ship with the CLS structural fix as the headline win and document the remaining LCP gap. The strict-Lighthouse-budget chase has diminishing returns vs the noise floor of lighthouse-on-localhost-against-prod-URL. Real-user metrics from v0.8.0's Sentry/PostHog will give a much tighter signal for the remaining ~10% gap on LCP/TTI.

**Out of scope:** the deferred `/share/[slug]` ISR + on-demand revalidation hook — still belongs to v0.8.0 because it needs the backend↔frontend invalidation channel.

---

## v0.8.0 — Polish + observability

**Goal:** By the end of this slice we can answer three questions in production: what broke (Sentry), what did users actually do (PostHog + web vitals), and is the page accessible (axe = 0 critical). Nothing else.

**Design spec:** [`docs/superpowers/specs/2026-05-22-v0.8.0-polish-observability-design.md`](./docs/superpowers/specs/2026-05-22-v0.8.0-polish-observability-design.md).

**Slice scope (locked 2026-05-22):**
- **Backend observability** — `structlog` JSON logging + request-ID middleware + Sentry FE/BE init with PII scrub hook.
- **Frontend observability** — Sentry browser SDK via `instrumentation.ts`; PostHog browser SDK with auto-pageviews + web-vitals capture (RUM, replaces the deferred Speed Insights idea — free-free 12-month retention vs Speed Insights' 30-day Hobby cap).
- **Named PostHog events** — `analyze_submitted`, `share_toggled`, `share_card_copied`, `mode_toggled`, `sign_in_clicked`.
- **On-voice failure pages** — new `app/not-found.tsx`; refresh `app/error.tsx` copy + add `Sentry.captureException` hook.
- **Empty-state + skeleton audit** — verify `/me`, `/u/[username]/card`, `/share/[slug]` already have appropriate states (most do post-v0.7.2).
- **Accessibility pass** — `@axe-core/cli` against `/`, `/u/octocat`, `/u/octocat/card`, `/me`, `/share/<slug>`; fix all criticals.
- **Error budget doc** — `docs/OBSERVABILITY.md` defining critical-vs-acceptable classes + alert intent (rules wired later in a v0.8.x patch).

**Deferred to v0.8.x patches:**
- Cron daily re-ingestion → v0.8.1
- Manual "Force refresh" + `DELETE /me/cache/{username}` → v0.8.2
- On-demand `revalidateTag` for `/share/[slug]` ISR → v0.8.4 (was v0.8.3, shifted by the v0.8.3 empty-repo hotfix)
- `vercel.json` → `vercel.ts` migration → v0.8.5 (was v0.8.4, shifted by the v0.8.3 empty-repo hotfix)
- Sentry alert-rule wiring → v0.8.x once real error rates are known
- CI integration of `@axe-core/cli` → v0.8.x

Each deferred item is independent and earns its own patch release, matching the v0.7.x cadence.

**Exit criteria:**
- [x] Backend Sentry catches a deliberate test exception with `request_id` tag attached; no PII in the event body.
- [x] Frontend Sentry catches a deliberate client throw with source-mapped stack.
- [x] PostHog dashboard shows all 5 named events flowing from prod within 24h of deploy.
- [x] PostHog web-vitals capture identifies the prod LCP element on `/u/[username]` (closes v0.7.2's open gap).
- [x] `npx @axe-core/cli` returns zero critical issues on all 5 audited routes.
- [x] `docs/OBSERVABILITY.md` exists; defines critical vs acceptable error classes + alert intent.
- [x] PII contract (spec §6) verified by test for every listed field.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.8.0` tagged + released.

---

## v0.8.1 — Cron daily re-ingestion (deferred from v0.8.0)

**Goal:** Saved analyses refresh themselves overnight so a user who comes back tomorrow doesn't see stale data. Failures are visible because v0.8.0's Sentry is already in place.

**Design spec:** [`docs/superpowers/specs/2026-05-22-v0.8.1-cron-reingest-design.md`](./docs/superpowers/specs/2026-05-22-v0.8.1-cron-reingest-design.md).

**Slice scope (locked 2026-05-22):**
- Vercel Cron entry in `vercel.json` (folds into v0.8.5's `vercel.ts` migration later) hitting a new bearer-authed backend route `POST /cron/refresh-saved-analyses` at 03:00 UTC.
- Refresh target: **all** saved analyses (every row in `analyses`), oldest-not-refreshed-in-24h first.
- Chunk cap: N=25 per fire, 240s wall-clock budget (60s safety margin under Vercel's 300s timeout). Overflow spills to tomorrow — no self-invocation, no resume tokens (YAGNI applied).
- Token strategy: owner's latest unexpired session token (v0.5.0 encryption boundary), falling back to `GITHUB_TOKEN`. Decrypted per request, never logged.
- Cache strategy: write-through via existing `get_report_for_user` — Layer A Redis dedupe means multi-user saves of the same target only cost one GH fetch.
- No narrative pre-warming (would burn LLM budget against an uncertain "user returns tomorrow AND reads narrative" prior).
- Sentry breadcrumb per attempt; capture on rate-limit cliff (403) or DB error.

**Exit criteria:**
- [x] `POST /cron/refresh-saved-analyses` without auth header → 401.
- [x] With correct bearer + `TEST_DATABASE_URL` set → 200, summary JSON shape per spec §5.
- [x] One bad analysis (404 / RuntimeError) doesn't block subsequent rows.
- [x] A new `analysis_runs` row appears for each successfully-refreshed analysis; Layer A Redis populated. (Layer A write delegated to `_fetch_report`; contract covered by `tests/cron/test_cache_writethrough.py` + the existing `tests/test_report_cache.py`. `record_run` end-to-end covered by `tests/persistence/test_analyses.py::test_record_run_attaches_run_and_updates_latest` + the new wiring through `_record_run`.)
- [x] Wall-clock cap honored; 403 rate-limit cliff stops the chunk + triggers a Sentry capture. (Sentry capture is the `logger.error("cron rate_limit_cliff ...")` line + the structlog → Sentry integration.)
- [x] `vercel.json` declares the cron entry; `CRON_SECRET` documented in `docs/DEPLOY.md`.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version `0.8.1`.

**Sub-plan:** When implementation starts, generate the TDD plan via `superpowers:writing-plans` against the spec; save to `docs/superpowers/plans/2026-05-22-v0.8.1-cron-reingest.md`. Expect ~10-12 tasks per spec §11 ordering.

---

## v0.8.2 — Manual "Force refresh" (shipped 2026-05-23)

**Goal:** Signed-in users can synchronously re-ingest any of their saved analyses from `/me` — no waiting for tonight's cron.

**Design spec:** [`docs/superpowers/specs/2026-05-22-v0.8.2-force-refresh-design.md`](./docs/superpowers/specs/2026-05-22-v0.8.2-force-refresh-design.md).

**Slice scope (locked + shipped 2026-05-23):**
- Backend `POST /me/refresh/{username}` — auth-required, ownership-strict (must be in caller's `analyses`), 10/hour per-user rate limit via Upstash `INCR` + `EXPIRE`. Invalidates Layer A `report:<lowercase>` key, runs the existing `get_report_for_user` pipeline cold, writes a new `analysis_runs` row, returns the fresh Report inline.
- Frontend `<RefreshButton>` client component embedded in `<HistoryCard>` — `idle → pending → success | error | rate_limited` state machine; `e.preventDefault()` stops nested-Link navigation. PostHog `force_refresh_clicked` event tracks every settled state.
- Generic `app/cache/rate_limit.py::try_increment_counter` reusable for v0.9.0's other limits.

**Exit criteria:**
- [x] `POST /me/refresh/{username}` without cookie → 401.
- [x] Signed-in user requests target they never saved → 404 `no_saved_analysis`.
- [x] 11th call in the same UTC hour returns 429 with populated `Retry-After` header.
- [x] Happy path returns the Report JSON and writes a new `analysis_runs` row.
- [x] Cache delete failure doesn't break the route (fail-open verified by FakeRedis `fail_next` injection).
- [x] `/me` grid renders a Refresh button per row; click cycles through pending → success.
- [x] PostHog `force_refresh_clicked` event fires with `{target_login, duration_ms, success}`.
- [x] `docs/OBSERVABILITY.md` documents the new event.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version bumped to `0.8.2`.

**Sub-plan:** [`docs/superpowers/plans/2026-05-22-v0.8.2-force-refresh.md`](./docs/superpowers/plans/2026-05-22-v0.8.2-force-refresh.md) — 10 tasks, all shipped.

---

## v0.8.3 — Hotfix: empty-repo 409 (shipped 2026-05-24)

**Goal:** Analysing GitHub users with empty repositories must not crash. Real-user `mohit-sharma2` failure surfaced via Sentry against `release=0.8.2`.

**Root cause:** GitHub returns `409 Conflict — "Git Repository is empty."` (not 404) on `/contents` and `/commits` endpoints when a repo has zero commits. The ingestion fan-out blew up on the first 409.

**Slice scope (shipped):**
- Five `GitHubClient` methods patched to treat 409 as graceful empty-result, same as 404: `list_commits`, `list_recent_commits_sample`, `get_repo_root_contents`, `list_workflow_files`, `get_repo_readme_text`. Plus `get_license` defensively.
- `_CACHEABLE_STATUSES` adds `409` so subsequent ingest skips the round-trip for known-empty repos.
- 3 new respx tests cover the 409 path; existing 404 test kept for defence-in-depth.

**Exit criteria:**
- [x] Real-user `mohit-sharma2` analysis no longer 5xx's (verified post-deploy by re-analysis).
- [x] All 5 client methods that hit /repos/{owner}/{repo}/contents-or-commits-or-readme treat 409 as empty.
- [x] 409 cached alongside 404/200/422.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version bumped to `0.8.3`.

---

## v0.8.4 — Hotfix: narrative persistence honesty (shipped 2026-05-25)

**Goal:** Persisted narratives must record the right provider and the right `is_fallback`. Real-user analytics need to be able to ask "what % of narratives served last week came from the deterministic fallback?" and "how much of our traffic actually went to Groq vs OpenAI?" — both queries returned wrong answers before this slice.

**Root cause:** Two stale values in `app/routers/narrative.py`'s SSE persistence path:
1. `provider="openai"` was hardcoded despite Groq being the production default since v0.5.0 (2026-05-18).
2. `is_fallback = False` was declared locally and never re-assigned, even when `NarrativeService.stream_narrative` switched to the deterministic fallback. The flag was always written `False`.

The narrative-mode CHECK constraint was a third drift in the same family — the v0.5.0 schema allowed `'recruiter','cto','career'` modes that were product-dropped in v0.6.0 (2026-05-19). No follow-up migration trimmed them.

**Slice scope (shipped):**
- `app/narrative/service.py`: new `NarrativeStreamMeta` dataclass. `stream_narrative` accepts an optional `meta: NarrativeStreamMeta` kwarg and writes `is_fallback` / `fallback_reason` / `cache_hit` through it. Per-request state, no race against the `@lru_cache`-singleton `NarrativeService`.
- `app/routers/narrative.py`: instantiates `NarrativeStreamMeta` per request, passes it through, reads it after the stream finishes. `provider` derived via new `_resolve_provider(base_url)` helper (groq / openai / openrouter / cerebras / openai-compatible). `model_name` set to `NULL` on fallback rows.
- New Alembic migration `20260525_0002_trim_narrative_mode_check.py` — drop + recreate `ck_narratives_mode` with `('roast','mentor')` only. Reversible.
- Model `app/db/models.py::Narrative` mirrors the new constraint.
- `app/github/client.py` `User-Agent` derives from `app.settings.VERSION` (was frozen at `0.1.0`).

**Exit criteria:**
- [x] `NarrativeService.stream_narrative(..., meta=meta)` writes `meta.is_fallback=True` on both budget-exhaust and LLM-error paths; `False` on cache-hit and successful live stream.
- [x] `_resolve_provider(None)` → `"openai"`; `_resolve_provider("https://api.groq.com/openai/v1")` → `"groq"`; unknown host → `"openai-compatible"`.
- [x] Alembic `upgrade head` then `downgrade base` round-trips cleanly on a fresh Neon branch.
- [x] `GET /health` reports `version: 0.8.4` after deploy; outbound GH calls send `User-Agent: skill-issue/0.8.4`.
- [x] 13 new tests pass (4 service meta + 9 provider parametrized). Suite 243 → 256 non-DB-fixture.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version bumped to `0.8.4`.

---

## v0.8.5 — CI pipeline + dep cleanup (shipped 2026-05-25)

**Goal:** Close the v0.8.3-style "ship a regression, learn about it from Sentry post-deploy" loop by exercising the whole test + lint + build stack pre-merge.

**Slice scope (shipped):**
- New `.github/workflows/ci.yml`: backend job (`uv sync --frozen --dev` → `ruff check` → `ruff format --check` → `pytest -q`) + frontend job (`npm ci` → `npm run lint` → `npx tsc --noEmit` → `npm run test:run` → `npm run build`). Runs on every PR and every push to `main`. Concurrency group cancels stale runs on the same ref.
- `backend/requirements.txt` regenerated via `uv export --no-hashes --no-dev` so it carries all 15 direct deps + transitive closure (138 lines, was 82). Prior `requirements.txt` was missing 9 of 15 direct deps — production survived only because `@vercel/python` resolves through `pyproject.toml` + `uv.lock`.

**Exit criteria:**
- [x] CI workflow runs on PR + push-to-main; concurrency group cancels stale runs.
- [x] Both backend and frontend jobs pass on the v0.8.5 commit.
- [x] `requirements.txt` contains `alembic`, `asyncpg`, `authlib`, `cryptography`, `openai`, `sentry-sdk`, `sqlalchemy`, `structlog`, `upstash-redis`.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version bumped to `0.8.5`.

**Deferred to a v0.8.x patch:**
- DB-fixture tests in CI need a `services: postgres:` block + `TEST_DATABASE_URL`; pairs with Neon branch-per-PR provisioning (out of scope here).

---

## v0.8.6 — On-demand `revalidateTag` for `/share/[slug]` ISR (deferred from v0.7.1)

**Goal:** Public share pages render from a per-slug Next 16 Cache Components cache; backend share-toggle endpoints synchronously bust the tag via a shared-secret webhook. A revoked slug 404s on the next request — no stale window. Closes v0.7.1's deferral.

**Design spec:** [`docs/superpowers/specs/2026-05-25-v0.8.6-share-isr-design.md`](./docs/superpowers/specs/2026-05-25-v0.8.6-share-isr-design.md).

**Sub-plan:** [`docs/superpowers/plans/2026-05-25-v0.8.6-share-isr.md`](./docs/superpowers/plans/2026-05-25-v0.8.6-share-isr.md) — 9 tasks, TDD-ordered.

**Slice scope (locked 2026-05-25):**
- `/share/[slug]/page.tsx` and `/share/[slug]/opengraph-image.tsx` migrate from `force-dynamic` to `'use cache'` + `cacheTag(\`share:${slug}\`)` + `cacheLife({ revalidate: 3600 })`. 3600s is a fallback only — the webhook is the primary invalidation path.
- New `frontend/src/app/api/revalidate/route.ts` — POST with `X-Revalidate-Secret` + `{tag: "share:<slug>"}`. Constant-time secret compare, regex-validated tag (`^share:[A-Za-z0-9_-]{1,64}$`), calls `revalidateTag`, returns 204.
- New `backend/app/share/webhook.py::revalidate_share_slug(slug)` — fire-and-forget POST scheduled via FastAPI `BackgroundTasks` after every `set_share_slug` / `revoke_share_slug`. 5 s timeout. All failures logged + swallowed (Sentry breadcrumb); the toggle's HTTP response never blocks on it.
- `revoke_share_slug` return signature changes from `None` → `str` so the caller can pass the just-removed slug to the webhook.
- Two new env vars: `FRONTEND_BASE_URL` (backend) and `REVALIDATE_SECRET` (both sides). Either unset = graceful degradation: cacheLife absorbs the gap. Provisioning gate before tag.

**Exit criteria:**
- [x] `revalidate_share_slug` is a no-op + warning-log when either env var is unset.
- [x] `revalidate_share_slug` POSTs the expected URL / headers / body when both are set; 4xx + timeout swallowed.
- [x] `share_analysis` + `revoke_share` enqueue the webhook via `BackgroundTasks`; DB-fixture tests assert the task fires with the right slug.
- [x] `revoke_share_slug` returns the removed slug string.
- [x] Frontend `/api/revalidate` returns 401 on missing/wrong secret, 400 on bad tag, 204 + `revalidateTag` called on valid request.
- [x] `/share/[slug]/page.tsx` no longer carries `force-dynamic`; build output confirms `◐ Partial Prerender` treatment. Live revoke → 404 verification post-deploy.
- [x] `/share/[slug]/opengraph-image.tsx` uses the same cache tag (transitively via `fetchReportForSlug` → `fetchSharedPayload`) so social previews invalidate alongside the page.
- [x] 14 new tests pass (5 webhook + 1 persistence + 3 share-router + 5 frontend). Suite 256 → 261 backend non-DB; 37 → 42 frontend vitest.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` updated; version bumped to `0.8.6`.

---

## v0.8.7 — `vercel.json` → `vercel.ts` migration (shipped 2026-05-26)

**Goal:** Track the 2026-02-27 Vercel knowledge update by moving the project config to typed TypeScript.

**Design spec:** [`docs/superpowers/specs/2026-05-26-v0.8.7-vercel-ts-design.md`](./docs/superpowers/specs/2026-05-26-v0.8.7-vercel-ts-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-26-v0.8.7-vercel-ts.md`](./docs/superpowers/plans/2026-05-26-v0.8.7-vercel-ts.md) — 6 tasks, config-only (no runtime tests).

**Slice scope (shipped):**
- Root `vercel.json` ported to `vercel.ts` using `@vercel/config/v1`. All three keys (`experimentalServices`, `crons`, `git.deploymentEnabled`) preserved literally. `@vercel/config@0.5.0` already types `experimentalServices` — no intersection-type fallback was needed.
- New root `package.json` declares `@vercel/config` + `typescript` as devDeps. New root `tsconfig.json` scoped to `vercel.ts`.
- New CI job `Config (vercel.ts typecheck)` runs `tsc --noEmit -p .` at repo root on every PR.
- `backend/vercel.json` untouched.

**Exit criteria:**
- [x] Root `vercel.ts` exists; TSC clean (`npx tsc --noEmit -p .`).
- [x] Root `package.json` declares `@vercel/config` as a devDep; `npm ci` resolves cleanly.
- [x] Root `package-lock.json` committed.
- [x] Root `tsconfig.json` minimal, scoped to `vercel.ts`.
- [x] Root `vercel.json` deleted; `backend/vercel.json` untouched.
- [x] CI's new `config` job green on the PR.
- [x] `feat/v0.8.7-vercel-ts` did NOT auto-deploy a Preview — confirms `git.deploymentEnabled` filter survived.
- [ ] Post-merge prod deploy: `/health` reports `version: 0.8.7`; sign-in, `/u/octocat`, `/share/<slug>` all verified.
- [x] `CHANGELOG.md` `[0.8.7]` written user-facing; `docs/PROGRESS_LOG.md` entry committed; `PLAN.md` row flipped ✅.
- [ ] Tag `v0.8.7` pushed; release workflow published the GitHub Release.

---

## v0.9.0 — Bounded GH fan-out (shipped 2026-05-26)

**Goal:** Cap concurrent GitHub API calls inside `ingest_profile` to `settings.gh_ingest_concurrency` (default 8) so a single analysis can't burst past GitHub's secondary rate-limit threshold. Opens the v0.9.x Beta hardening family.

**Design spec:** [`docs/superpowers/specs/2026-05-26-v0.9.0-bounded-fanout-design.md`](./docs/superpowers/specs/2026-05-26-v0.9.0-bounded-fanout-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-26-v0.9.0-bounded-fanout.md`](./docs/superpowers/plans/2026-05-26-v0.9.0-bounded-fanout.md) — 4 tasks, TDD-ordered.

**Slice scope (shipped):**
- New `Settings.gh_ingest_concurrency: int = 8` field (env override `GH_INGEST_CONCURRENCY`).
- New file-local `_gated(sem, coro)` helper in `app/ingestion/profile.py` (Python 3.12 PEP 695 generic syntax).
- Both `asyncio.gather` blocks in `ingest_profile` wrapped via `_gated`. One semaphore per call, reused across both blocks (block 1 fully drains before block 2 starts).
- Sequential `list_languages` loop intentionally untouched (already bounded by construction).
- 2 new tests against a `FakeGitHubClient` instrument the in-flight count across a 50-repo synthetic profile.

**Exit criteria:**
- [x] `Settings.gh_ingest_concurrency` field exists with default 8.
- [x] `_gated` helper added; both gather blocks use it.
- [x] `test_bounded_fanout_default_cap` passes (max in-flight ≤ 8).
- [x] `test_bounded_fanout_overridable_via_settings` passes (max in-flight ≤ 2 with override).
- [x] Backend `pytest -q` non-DB suite: 263 passed.
- [x] `ruff check .` + `ruff format --check .` clean.
- [x] CI green on PR.
- [ ] Post-merge prod `/health` reports `version: 0.9.0`; one live `/analyze/octocat` returns a valid Report.
- [x] `CHANGELOG.md` `[0.9.0]` + `docs/PROGRESS_LOG.md` entry + PLAN row flipped ✅.
- [ ] Tag `v0.9.0` pushed; release workflow published the GitHub Release.

---

## v0.9.1 — `/me/analyses` N+1 fix + Layer A cache schema version (shipped 2026-05-27)

**Goal:** Two tiny perf patches batched per the 2026-05-26 v0.9.x decomposition. (1) Eliminate the per-row `SELECT AnalysisRun` in `/me/analyses`. (2) Namespace the Layer A Report cache key with `REPORT_SCHEMA_VERSION`.

**Design spec:** [`docs/superpowers/specs/2026-05-27-v0.9.1-perf-batch-design.md`](./docs/superpowers/specs/2026-05-27-v0.9.1-perf-batch-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-27-v0.9.1-perf-batch.md`](./docs/superpowers/plans/2026-05-27-v0.9.1-perf-batch.md) — 4 tasks, TDD-ordered.

**Slice scope (shipped):**
- `list_user_analyses` return type: `tuple[list[Analysis], int]` → `tuple[list[tuple[Analysis, AnalysisRun | None]], int]`. The query already JOINed `aliased(AnalysisRun)`; it now surfaces the join instead of discarding it.
- `/me/analyses` route: `for a, run in rows:` (one query per page total, no inner `db.scalar`). JSON contract unchanged.
- `REPORT_SCHEMA_VERSION = 1` in `app/cache/keys.py`. `report_key(username)` returns `f"v{REPORT_SCHEMA_VERSION}:{username.lower()}"`. Final key: `si:v1:report:v1:octocat`.
- 2 new unit tests + 1 existing test updated. 2 DB-fixture tests updated to unpack the new tuple shape.

**Exit criteria:**
- [x] `list_user_analyses` returns `tuple[list[tuple[Analysis, AnalysisRun | None]], int]`.
- [x] `/me/analyses` serializer no longer issues a per-row `SELECT AnalysisRun`.
- [x] `REPORT_SCHEMA_VERSION = 1` exists; `report_key("octocat") == "v1:octocat"`.
- [x] Bump-rewrites-key behavior covered by `test_report_key_bump_rewrites_namespace`.
- [x] Backend `pytest -q` non-DB suite: 265 passed (was 263; +2 net new cache tests, 1 existing-updated).
- [x] `ruff check .` + `ruff format --check .` clean.
- [x] CI green on PR.
- [ ] Post-merge prod `/health` reports `version: 0.9.1`; `/u/octocat` analyses cleanly.
- [x] `CHANGELOG.md` `[0.9.1]` + `docs/PROGRESS_LOG.md` entry + PLAN row flipped ✅.
- [ ] Tag `v0.9.1` pushed; release workflow published.

---

## v0.9.2 — Rate limiting (IP + user) (shipped 2026-05-27)

**Goal:** Cap `/analyze` and `/narrative` request volume so no single client can burn the shared GitHub-token quota, the DB, or the shared LLM budget. Anonymous callers are limited per-IP; signed-in callers per-user (they bring their own GitHub token).

**Design spec:** [`docs/superpowers/specs/2026-05-27-v0.9.2-rate-limiting-design.md`](./docs/superpowers/specs/2026-05-27-v0.9.2-rate-limiting-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-27-v0.9.2-rate-limiting.md`](./docs/superpowers/plans/2026-05-27-v0.9.2-rate-limiting.md) — 8 tasks, TDD-ordered.

**Slice scope (shipped):**
- `try_increment_counter` / `rate_limit_key` generalized from `user_id: int` to `subject: str` (`user:<id>` | `ip:<addr>`); the v0.8.2 force-refresh caller adapts.
- New `app/ratelimit.py`: `client_ip`, `is_trusted_proxy`, shared `hour_bucket` / `seconds_until_next_hour` time helpers (moved out of `refresh.py`), and a `make_rate_limiter` dependency factory. Auth-tier model: signed-in → per-user cap, anonymous → per-IP cap. Fail-open on Redis error or unconfigured cache.
- Defaults (env-overridable): anon 20 analyze/hr + 30 narrative/hr; signed-in 60 analyze/hr + 90 narrative/hr.
- Trusted-proxy header: the Next.js RSC forwards the real client IP (`X-Client-IP`) + a shared secret (`INTERNAL_PROXY_SECRET`); the backend trusts the forwarded IP only on a constant-time secret match. When the secret is unset, anonymous `/analyze` enforcement is skipped (so website visitors aren't collapsed into one Vercel-infra-IP bucket); narrative + signed-in limits stay active.
- 429 returns `{"error":"rate_limited","retry_after_seconds":N}` + `Retry-After` (the shared exception handler now forwards `exc.headers`). Frontend renders an on-voice "slow down" view instead of `error.tsx`.
- **Deferred to a later v0.9.x patch:** abuse heuristics / suspicious-username throttle, `/auth` throttling, per-day caps.

**Exit criteria:**
- [x] `rate_limit_key` / `try_increment_counter` take `subject: str`; `refresh.py` adapted; cache tests green.
- [x] Anonymous `/analyze` over the IP cap (secret configured) → 429 + `Retry-After`; under cap → 200.
- [x] Signed-in `/analyze` and `/narrative` limited per-user, independent of IP.
- [x] Anonymous `/narrative` over the IP cap → 429 (browser-direct, real IP).
- [x] `internal_proxy_secret` unset → anonymous `/analyze` enforcement skipped; narrative + user limits still active.
- [x] Spoofed `X-Client-IP` without a valid secret is ignored (falls back to connection IP).
- [x] Cache unconfigured / Redis error → fail-open.
- [x] Frontend renders an on-voice 429 view, not `error.tsx`.
- [x] `event=rate_limit.throttled` logged with no raw IP/user_id; documented in `OBSERVABILITY.md`.
- [x] Backend non-DB suite 281 pass; frontend 44 vitest pass; both lint/tsc/build clean.
- [ ] Post-merge prod `/health` reports `version: 0.9.2`; `INTERNAL_PROXY_SECRET` provisioned on both services.
- [x] `CHANGELOG.md` + `docs/PROGRESS_LOG.md` + `PLAN.md` updated; version bumped to `0.9.2`.

---

## v0.9.3 — Deletable history + back-nav fix + creator flair (shipped 2026-05-28)

**Goal:** Three UX changes — delete a saved analysis from `/me` (with undo), fix the landing search spinner stuck after browser back-navigation, and give the project's **creator account** a golden treatment on the results page + shareable card (a generic "creator" distinction so whoever built the project is recognizable on their own report — not tied to any one person).

**Design spec:** [`docs/superpowers/specs/2026-05-27-v0.9.3-history-delete-and-creator-flair-design.md`](./docs/superpowers/specs/2026-05-27-v0.9.3-history-delete-and-creator-flair-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-27-v0.9.3-history-delete-and-creator-flair.md`](./docs/superpowers/plans/2026-05-27-v0.9.3-history-delete-and-creator-flair.md) — 8 tasks, TDD-ordered.

**Slice scope (shipped):**
- Backend `DELETE /analyses/{id}` (ownership-checked; DB cascade removes runs+narratives; busts the share cache when the analysis was public).
- `/me` grid → client `HistoryGrid` with optimistic remove + a single undo toast that defers the real delete ~5s.
- `search-bar.tsx` resets its loading flag on the `pageshow` (bfcache) event — fixes the stuck spinner after browser Back.
- A `creator-theme` class overrides `--accent` to gold for the creator account (gilds the score ring, chips, badges) + a "CREATOR · SKILL ISSUE" badge; the satori OG card gains a `creator` prop (static gold). The creator account is a single configurable login (`CREATOR_LOGIN`), not hard-wired to a person in the product copy. *(The glow/shimmer that originally shipped was removed same-day — it revealed the square panel bounds behind the ring and conflicts with the "no neon glow" design rule; see PROGRESS_LOG.)*

**Exit criteria:**
- [x] `DELETE /analyses/{id}` → 204 (owner), 403 (not owner); deleting a public analysis busts its share-page cache; runs + narratives cascade.
- [x] `/me` shows a ✕ per card; click removes + shows undo toast; Undo restores + issues no DELETE; timeout issues the DELETE.
- [x] Landing search button no longer stuck spinning after browser Back (bfcache `pageshow` reset); vitest covers it.
- [x] The creator account's report renders the gold accent + "CREATOR · SKILL ISSUE" badge; a normal user's page unchanged.
- [x] The creator account's shareable card + OG PNG render the gold palette + creator label.
- [x] Backend `ruff` + `pytest` clean; frontend `lint` + `tsc` + `test:run` + `build` clean.
- [x] `CHANGELOG.md` + `PLAN.md` + `docs/PROGRESS_LOG.md` updated; version bumped to `0.9.3`; pushed to `main`.

**Note:** the planned full-`ResultsView` render test was dropped — `next/dynamic` + `framer-motion` suspend the component under happy-dom, making it brittle. Per AGENTS ("UI does not need 100% coverage — visual verification is fine"), creator detection is covered by the `isCreator` unit test + `tsc`/`build` + visual check.

---

## v0.9.4 — DB pool size env-tunable + back-nav spinner fix (shipped 2026-05-28)

**Goal:** Make the SQLAlchemy engine's `pool_size` / `max_overflow` configurable via `DB_POOL_SIZE` / `DB_MAX_OVERFLOW`, keeping the 5/5 defaults. Plus a genuine fix for the landing-page search spinner sticking on browser-back (the v0.9.3 attempt fixed the wrong mechanism).

**Why not the planned 10/20 bump:** Direct telemetry on 2026-05-28 (Neon `max_connections=112`, ~1 live app connection; Vercel 0% error rate; Sentry clean) showed no pool-exhaustion symptom. A blind bump to 30 connections/instance would also risk the 105-usable ceiling under multi-instance Fluid Compute. So the slice ships tunability instead of a default change; flip the env var if RUM ever shows the symptom.

**Back-nav spinner root cause:** Cache Components (`cacheComponents: true`, shipped v0.8.6) keeps the landing page mounted in a hidden React `<Activity>` on navigation instead of unmounting it, so the manual `isLoading` `useState` was preserved and reappeared as a stuck spinner on browser-back. Fixed by switching `search-bar.tsx` to `useTransition` (pending state derived from the live navigation, idle on return by construction). The v0.9.3 `pageshow` listener was inert (same-document soft-nav never fires it) and its test was a false positive.

**Design spec:** [`docs/superpowers/specs/2026-05-28-v0.9.4-db-pool-tunable-design.md`](./docs/superpowers/specs/2026-05-28-v0.9.4-db-pool-tunable-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-28-v0.9.4-db-pool-tunable.md`](./docs/superpowers/plans/2026-05-28-v0.9.4-db-pool-tunable.md).

**Exit criteria:**
- [x] `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` settings (default 5); `_build_engine` reads them via the module reference.
- [x] 2 new non-DB tests (defaults + override) pass; backend suite 281 → 283.
- [x] `search-bar.tsx` uses `useTransition`; inert `pageshow` effect removed; bfcache test replaced with normalize/validation/nav coverage (frontend vitest 51 → 54).
- [x] Docs ritual + version bump to 0.9.4; tag + release.

---

## v0.9.5 — Security review + hardening (shipped 2026-05-28)

**Goal:** Full pre-launch security audit of the whole app; resolve any high/critical findings. (The load test was split out to v0.9.6 — it needs a deliberate target/cost/rate-limit-bypass design and is independently shippable.)

**Audit result:** No high or critical findings. Verified sound: authorization (every mutation ownership-checked via `_owned_analysis`, no IDOR), AES-GCM session-token encryption, OAuth `state` CSRF with constant-time compare, no SQL injection (SQLAlchemy constructs only), no XSS (no `dangerouslySetInnerHTML`; LLM narrative renders as escaped text), no SSRF (username regex-validated server-side; GitHub URLs built only from validated input + trusted API responses), server-only secrets.

**Fixes shipped (two Mediums):**
- **OAuth scope `read:user public_repo` → `read:user`.** `public_repo` is a *write* scope; reading public data needs none. Reduces a leaked stored token's blast radius. New logins only; existing sessions unaffected.
- **HTTP security headers** in `frontend/next.config.ts`: enforced `X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`; plus a **report-only** Content-Security-Policy (logs violations without blocking — to be tuned against real reports before enforcing).

**Operator follow-ups (config, no code):** verify `COOKIE_SECURE=true` in prod; confirm `CORS_ALLOW_ORIGIN_REGEX` is scoped to our own origins (not `*.vercel.app`).

**Exit criteria:**
- [x] Whole-app security audit completed; findings severity-ranked.
- [x] All high/critical findings resolved (none found).
- [x] OAuth scope tightened + test; security headers added; `next build` clean.
- [x] Docs ritual + version bump to 0.9.5; tag + release.

---

## v0.9.6 — Load-test harness (shipped 2026-05-28)

**Goal:** Reusable Python/httpx open-loop load harness for the backend warm `/analyze` path; the full 100 RPS validation run is an operator step (hardware-gated).

**Delivered:** `backend/loadtest/run.py` (open-loop dispatcher, p50/p95/p99, error rate, achieved RPS, pass/fail thresholds, ramp), unit-tested stats helpers, and `backend/loadtest/README.md` runbook (local SRH warm-cache setup + deploy target). Local warm-cache uses SRH (Upstash-compatible Redis over Docker) — real Upstash's ~10k/day free tier can't absorb a 100 RPS run. Anonymous load + unset `INTERNAL_PROXY_SECRET` means the analyze limiter skips enforcement, so no bypass is needed.

**Design spec:** [`docs/superpowers/specs/2026-05-28-v0.9.6-load-test-harness-design.md`](./docs/superpowers/specs/2026-05-28-v0.9.6-load-test-harness-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-28-v0.9.6-load-test-harness.md`](./docs/superpowers/plans/2026-05-28-v0.9.6-load-test-harness.md).

**Exit criteria:**
- [x] `loadtest/run.py` + unit-tested stats helpers; ruff clean; backend suite green.
- [x] Runbook complete (local SRH + deploy target).
- [x] Light `/health`-class sanity run passes (ran against `/openapi.json`: 10 RPS × 5 s, 0 errors, p95 6.2 ms, PASS).
- [x] Docs ritual + version bump to 0.9.6; tag + release.
- [ ] Full 100 RPS warm-`/analyze` result recorded — operator step, filled in when run.

---

## v0.9.7 — Privacy + Terms (shipped 2026-05-28)

**Goal:** Plain-language Privacy Policy + Terms of Service pages, linked from a new global footer.

**Delivered:** Static TSX pages `/privacy` + `/terms` (shared `LegalProse` wrapper), a global `SiteFooter`, content grounded in the app's real data practices (GitHub `read:user`, Neon, Upstash, Groq, Sentry, PostHog), India governing law, 13+, contact shaansatsangi.cse@gmail.com. Not legal advice — flagged for professional review before launch.

**Design spec:** [`docs/superpowers/specs/2026-05-28-v0.9.7-legal-docs-design.md`](./docs/superpowers/specs/2026-05-28-v0.9.7-legal-docs-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-28-v0.9.7-legal-docs.md`](./docs/superpowers/plans/2026-05-28-v0.9.7-legal-docs.md).

**Exit criteria:**
- [x] `/privacy` + `/terms` render via `LegalProse`; metadata + "Last updated 2026-05-28".
- [x] Global `SiteFooter` links both (+ GitHub); landing hero intact; mobile verified.
- [x] Smoke tests pass (3); frontend lint/tsc/test/build clean.
- [x] Docs ritual + version bump to 0.9.7; tag + release.

---

## v0.9.8 — Launch landing sections (shipped 2026-05-29)

**Goal:** Below-the-fold launch landing sections beneath the existing hero.

**Delivered:** `ExampleProfiles` (clickable example-profile cards → live `/u/<username>` reports — the honest proof), `HowItWorks` (deterministic-methodology feature grid), `StarCta` ("Star on GitHub" → repo). Hero/search/stats untouched; `/` still static-prerendered; responsive. No testimonials/usage-stats (none real). Shipped as v0.9.8, keeping 1.0.0 for the actual launch.

**Design spec:** [`docs/superpowers/specs/2026-05-28-v0.9.8-launch-landing-design.md`](./docs/superpowers/specs/2026-05-28-v0.9.8-launch-landing-design.md).
**Sub-plan:** [`docs/superpowers/plans/2026-05-28-v0.9.8-launch-landing.md`](./docs/superpowers/plans/2026-05-28-v0.9.8-launch-landing.md).

**Exit criteria:**
- [x] Three sections render beneath the hero; hero unchanged; `/` still static.
- [x] Example cards link to live reports; star CTA → repo (new tab).
- [x] Smoke test passes; frontend lint/tsc/test/build clean; mobile verified.
- [x] Docs ritual + version bump to 0.9.8; tag + release.

---

## v1.0.0 — First stable release (shipped 2026-05-29)

**Goal:** Cap the v0.9.x beta-hardening line as the first stable (1.0) release, with launch-readiness polish. The *public launch itself* (domain, posts, traffic) is operator-run, not a code milestone — tracked in [`docs/LAUNCH.md`](./docs/LAUNCH.md).

**Delivered (launch polish):** homepage Open Graph / Twitter link-preview cards (`app/opengraph-image.tsx` + `metadataBase`/`openGraph`/`twitter` in `layout.tsx`); desktop autofocus on the landing search (prop-gated so the results-page instance doesn't steal focus); an inline "analyze another" search on the report page (reuses `SearchBar`); removed unused Next starter svgs. The marketing landing sections shipped earlier in v0.9.8.

**Design spec / plan:** none — scope was locked directly with the user (the four polish items), implemented inline at the user's "make it v1.0.0 then ship it" direction.

**Exit criteria (code release):**
- [x] Launch-polish items implemented; frontend lint/tsc/test/build clean (58 vitest); backend 290.
- [x] Version bumped to `1.0.0` across literals; CHANGELOG `[1.0.0]`; tag + release.

**Public-launch ops (operator-run, see `docs/LAUNCH.md`):** production domain + SSL, launch posts (HN/X/Reddit/LinkedIn), 72h traffic watch, on-call notes, post-launch retro. Pre-launch reminders still open: professional legal review of `/privacy` + `/terms`; run the full 100 RPS load test.

---

## v1.0.1 — Launch Ops (GitHub Education perks)

**Goal:** Use the GitHub Student Developer Pack (received 2026-07) to clear the open launch blockers in [`docs/LAUNCH.md`](./docs/LAUNCH.md): production domain **skillissue.tech** (free year via the pack's .TECH offer), the 100 RPS load test on a DigitalOcean credit droplet, and the Sentry education plan with Session Replay enabled for launch-day watching.

**Design spec:** [`docs/superpowers/specs/2026-07-10-github-education-upgrades-design.md`](./docs/superpowers/specs/2026-07-10-github-education-upgrades-design.md) (§3).

**Shape:** operator checklist (redeem perks, register + cut over the domain, run the load test) + one small PR (Sentry replay/sampling config, host references in copy).

**Exit criteria:**
- [ ] skillissue.tech live with SSL; old vercel.app host redirects; OAuth verified end-to-end on the new domain.
- [ ] Test error produces a Sentry event with session replay attached.
- [ ] Load-test max RPS + p95 recorded in `docs/PROGRESS_LOG.md`.
- [ ] `CHANGELOG.md` `[1.0.1]`; tag `v1.0.1`; release.

---

## v1.0.2 — Security & hardening (audit remediation)

**Goal:** Remediate the findings of the 2026-07-13 full audit (repo + Vercel). Reliability + security patches only — no product features. Distinct from the v1.0.1 Launch-Ops slice.

**Shape:** one `fix/audit-hardening` branch, one commit per fix; no new user-facing surface.

**Delivered:**
- **Reliability:** the daily refresh cron was dead (Vercel GET vs POST-only handler → 405 every fire); now accepts GET, `maxDuration` 60→300 to clear the 240s chunk deadline.
- **Dependency CVEs:** 7 backend CVEs patched (starlette ×4, fastapi, cryptography, joserfc, pydantic-settings); frontend npm advisories 25→2 (remaining are moderate/build-time) incl. Vitest 3→4 + frontend minors.
- **App security:** `cookie_secure` fail-closed default; expired-session purge on the cron; username validation moved to the `_live_ingest` funnel; CSRF writes on GET `/analyze` + `/narrative` blocked via `Sec-Fetch-Site`.
- **Supply chain / CI:** Dependabot (npm/uv/actions); actions SHA-pinned; `release.yml` tag command-injection fixed; SCA gate (`npm audit` + `pip-audit`) added to CI.
- **Headers / hygiene:** HSTS `includeSubDomains; preload`; `unsafe-eval` dropped from (report-only) CSP; `.vercelignore`; `engines.node`; `CRON_SECRET` documented; `.gitignore` deduped.

**Exit criteria:**
- [ ] PR from `fix/audit-hardening` reviewed; CI green (incl. the new SCA gate); prod deploy verified (cron GET returns 200 with the bearer).
- [ ] `CHANGELOG.md` `[1.0.2]` (or merged into the v1.0.1 cut — operator's call); tag; release.

**Operator follow-ups (platform, not code — tracked in the 2026-07-13 PROGRESS_LOG entry):** Vercel WAF rate-limit on `/analyze*`+`/narrative*`, BotID, confirm `INTERNAL_PROXY_SECRET` set in prod, verify `CORS_ALLOW_ORIGIN_REGEX` scoped, `main` branch-protection ruleset, Vercel Spend alerts, hstspreload.org submission, and promoting CSP to enforcing.

---

## v1.0.3 — Hotfix: `/analyze` survives GitHub GraphQL resource limits (shipped 2026-07-18)

**Goal:** Stop `/analyze/{username}` 500-ing for hyper-active accounts (e.g. `antfu`) whose contribution data trips GitHub's GraphQL query-cost guard (`RESOURCE_LIMITS_EXCEEDED`). Surfaced by Sentry `SKILL-ISSUE-BACKEND-4` in production on `1.0.2`.

**Shape:** one `fix/analyze-graphql-resource-limits` branch; reliability only, no user-facing surface.

**Delivered:**
- **Client tolerates partial GraphQL responses** — `GitHubClient.graphql` now only raises when GitHub returns no `data` at all; a partial payload accompanied by a per-field `errors` entry is returned (with a warning logged) instead of being discarded.
- **Isolated the expensive field** — the `pullRequestReviewContributions.totalCount` read is split out of `EXTERNAL_PRS` into its own `EXTERNAL_REVIEW_COUNT` query, so a rejection there no longer takes the merged-PR count / account badges down with it.
- **Graceful degradation** — `_ingest_external_signals` fetches the two halves independently; any failure degrades that half to a conservative default (0 / False / empty) rather than failing the whole analysis.

**Exit criteria:**
- [x] Regression tests: partial-vs-fatal GraphQL branches, plus both degradation directions in ingestion. Full suite green (`295 passed`), ruff clean.
- [ ] PR reviewed; CI green; prod deploy verified against a whale account (`/analyze/antfu` returns 200).
- [ ] `CHANGELOG.md` `[1.0.3]`; tag `v1.0.3`; release. *(paused for operator go-ahead, per the slice workflow.)*

---

## v1.0.4 — Cost-control fairness & security hardening (audit Batch 1 + lower-risk Batch 2)

**Goal:** Remediate the cheap, low-risk cost & availability findings from the 2026-07-24 full security audit, plus the config/CI/observability quick wins. No user-facing feature changes.

**Design spec:** [`docs/superpowers/specs/2026-07-24-v1.0.4-cost-control-hardening-design.md`](./docs/superpowers/specs/2026-07-24-v1.0.4-cost-control-hardening-design.md). **Plan:** [`docs/superpowers/plans/2026-07-24-v1.0.4-cost-control-hardening.md`](./docs/superpowers/plans/2026-07-24-v1.0.4-cost-control-hardening.md).

**Shape:** one `fix/v1.0.4-cost-control-hardening` branch. 8 findings across the rate limiter, LLM budget, session decrypt, Sentry scrub, CI, and `.env.example`.

**Delivered:**
- **SI-02 — per-subject LLM budget.** Global daily ceiling (500) plus per-IP (10) and per-user (40) daily caps; a real LLM call runs only if both dimensions have room. Reserve-then-release keeps counters accurate.
- **SI-04 — spoof-proof client IP.** `client_ip()` trusts Vercel's overwritten `x-forwarded-for` (configurable via `TRUSTED_CLIENT_IP_HEADER`) and no longer trusts `x-real-ip`.
- **SI-05 — fail-closed anon `/analyze`.** When `INTERNAL_PROXY_SECRET` is unset, a conservative shared `ip:unattributed` backstop (300/hr) replaces the previous "skip".
- **SI-01 — fail-closed cost controls.** A cache outage degrades the rate limiter and LLM budget to conservative in-process fallbacks (`rate_limit.degraded_local` / `narrative.budget.degraded_local`) instead of unlimited.
- **SI-11 — Sentry scrub** of `x-internal-secret`, `x-revalidate-secret`, and IP headers (backend + frontend).
- **SI-12 — CI least privilege** (`permissions: contents: read`).
- **SI-13 — `.env.example`** no longer ships an active `COOKIE_SECURE=false`.
- **SI-22 — session decrypt** failure returns `None` (clean re-login) instead of a 500.

**Exit criteria:**
- [x] Backend `ruff` clean, `pytest -q` non-DB suite green (310 passed). Frontend `lint` + `tsc` + `test:run` + `build` clean.
- [ ] PR reviewed; CI green; prod deploy verified. *(paused for operator go-ahead before tag/release, per the slice workflow.)*
- [ ] `CHANGELOG.md` `[1.0.4]`; tag `v1.0.4`; release.

---

## v1.0.5 — Ingest amplification containment (cores)

**Goal:** Bound how much work one cold `/analyze` can trigger (audit Workstream C). Split from v1.0.4 so the hottest code got its own review/verify cycle. Scope decision (user): ship the **core** of each finding; defer the 3 complex **extensions** to v1.0.6.

**Design spec:** [`docs/superpowers/specs/2026-07-24-v1.0.5-ingest-amplification-containment-design.md`](./docs/superpowers/specs/2026-07-24-v1.0.5-ingest-amplification-containment-design.md). **Plan:** [`docs/superpowers/plans/2026-07-24-v1.0.5-ingest-amplification-containment.md`](./docs/superpowers/plans/2026-07-24-v1.0.5-ingest-amplification-containment.md).

**Delivered:**
- **SI-03** — per-analysis hard live-call cap (`GH_MAX_CALLS_PER_ANALYSIS=150`, ~1.5× the ~98 legit worst case) at the `GitHubClient._request` choke point; cache hits don't count → 503 `analysis_too_large`.
- **SI-06** — cap `Retry-After` (`10s`), parse HTTP-date safely, handle `429` (not just 403), + a `45s` ingest wall-clock deadline → 503 `analysis_timeout`.
- **SI-07** — `DailyBudget.arefund` + `try/except GeneratorExit` in the SSE router; refunds one slot on a mid-stream abort, only when truly consumed (captures the consumed UTC-day).
- **SI-08** — OG/card `fetchReportForUser` forwards `x-client-ip` + `x-internal-secret` so those ingests are attributed to the visitor IP and subject to the anon limiter.
- **SI-09** — holder-checked singleflight release (`delete_if_equals`) + `TTL_LOCK_SECONDS` 30→60.

**Exit criteria:**
- [x] Backend `ruff` clean, `pytest -q` non-DB suite green (321 passed). Frontend `lint` + `tsc` + `test:run` (70) + `build` clean.
- [x] PR reviewed; CI green; prod deploy verified.
- [x] `CHANGELOG.md` `[1.0.5]`; tag `v1.0.5`; release published 2026-07-24.

---

## v1.0.6 — Shared-token quota breaker

**Goal:** Close the platform-wide DoS the v1.0.5 per-analysis cap doesn't: ~30–50 concurrent distinct anon analyses can still drain the shared GitHub token's ~5000/hr, failing all anonymous analyses. Scope decision (user): ship **only** the quota breaker; drop/defer the other two deferred extensions.

**Design spec:** [`docs/superpowers/specs/2026-07-25-v1.0.6-shared-token-quota-breaker-design.md`](./docs/superpowers/specs/2026-07-25-v1.0.6-shared-token-quota-breaker-design.md). **Plan:** [`docs/superpowers/plans/2026-07-25-v1.0.6-shared-token-quota-breaker.md`](./docs/superpowers/plans/2026-07-25-v1.0.6-shared-token-quota-breaker.md).

**Delivered:**
- **SI-03 ext** — `GitHubClient` observes `X-RateLimit-Remaining` on live shared-token responses and writes a low-water mark to Redis (only below a 1000 watch threshold, so high-quota traffic is free). `_live_ingest` reads it and sheds new **anonymous** analyses with 503 `service_busy` when remaining is below `gh_shared_token_min_remaining` (default 500), before any GitHub call. Signed-in users (own token) bypass; cache-unavailable → breaker off (per-analysis cap still applies).

**Deferred / dropped (disposition of the other Workstream-C extensions):**
- **SI-07 ext (SSE stream coalescing) — DROPPED.** Marginal value (only helps concurrent same-profile+mode viewers in a seconds-wide window; the v1.0.5 abort-refund already closed the real abuse) versus high SSE-streaming complexity/risk.
- **SI-08 ext (OG store-gating) — DEFERRED (product decision).** Already contained by v1.0.5's OG attribution (OG ingests now hit the anon limiter). Store/cache-gating would change link-preview behavior for never-analyzed users (a growth-loop tradeoff); revisit only if desired.

**Exit criteria:**
- [x] Backend `ruff` clean, `pytest -q` non-DB suite green (327 passed). Frontend unchanged; gate green.
- [x] PR reviewed; CI green; prod deploy verified.
- [x] `CHANGELOG.md` `[1.0.6]`; tag `v1.0.6`; release published 2026-07-24. *(The `[1.0.6]` heading was missing from `CHANGELOG.md` until 2026-07-26 — the notes were there but orphaned under `[1.0.7]`.)*

---

## v1.0.7 — Low-severity hardening + version-display fix

**Goal:** Fix the stale UI version (shown as v1.0.3 through v1.0.4–v1.0.6) and clear the cheap, low-risk tail of the 2026-07-24 audit.

**Design spec:** [`docs/superpowers/specs/2026-07-25-v1.0.7-low-severity-hardening-design.md`](./docs/superpowers/specs/2026-07-25-v1.0.7-low-severity-hardening-design.md). **Plan:** [`docs/superpowers/plans/2026-07-25-v1.0.7-low-severity-hardening.md`](./docs/superpowers/plans/2026-07-25-v1.0.7-low-severity-hardening.md).

**Delivered (8 items):** **VER** — `APP_VERSION` bumped + a vitest asserting it equals `package.json.version` (root cause: three drifting version constants). **ENV** — `repr=False` on secret Settings fields (they were leaking into pytest failure output). **SI-14** — boot-time guard refusing a credentialed CORS `*`. **SI-35** — README blob size cap before decode. **SI-36** — commit-message truncation + bounded conventional-prefix regex. **SI-18** — cron response returns only aggregate counts (dropped the `owner_user_id`↔`target_login` map). **SI-34** — `encodeURIComponent` on the last raw `/analyze` proxy URL. **SI-33** — backend emits an SSE done-sentinel; the client now reports a dropped stream as an error instead of a completion.

**Remaining audit backlog (future slices / decisions):** SI-21 (hash session ids at rest — DB migration), SI-16 (Origin check on mutations), SI-31 (CSP → enforcing), SI-15 (`/health` split), SI-30 (GH cache-key scope namespacing), SI-37 (SBOM + `security.txt`). Plus the standing op item: restore the `npm audit` gate to `high` once Next.js ships a patched release.

**Exit criteria:**
- [x] All three version constants agree (`1.0.7`), enforced by a test. Backend `ruff` clean, `pytest -q` green (332 passed). Frontend `lint`+`tsc`+`test:run`+`build` clean.
- [x] PR reviewed; CI green; prod deploy verified (the UI shows v1.0.7).
- [x] `CHANGELOG.md` `[1.0.7]`; tag `v1.0.7`; release published 2026-07-25.

---

## v1.0.8 — Auth & endpoint hardening

**Goal:** Close the deferred audit items that are high-value and cleanly doable (no DB migration, no change needing live prod verification).

**Design spec:** [`docs/superpowers/specs/2026-07-26-v1.0.8-auth-endpoint-hardening-design.md`](./docs/superpowers/specs/2026-07-26-v1.0.8-auth-endpoint-hardening-design.md). **Plan:** [`docs/superpowers/plans/2026-07-26-v1.0.8-auth-endpoint-hardening.md`](./docs/superpowers/plans/2026-07-26-v1.0.8-auth-endpoint-hardening.md).

**Delivered:**
- **SI-21** — session ids stored **hashed** (`sha256`) at rest; the raw id lives only in the cookie, every lookup hashes first. No migration (old raw-id rows miss the lookup → clean re-login, reaped by the expiry cron).
- **SI-16** — `require_trusted_origin` rejects state-changing mutations (`/analyses/{id}` share/unshare/delete, `/me/refresh/{username}`) from an untrusted `Origin` (403 `bad_origin`), closing the same-site sibling-subdomain CSRF gap. Absent-Origin (server/curl) passes; defense-in-depth on top of ownership + SameSite.
- **SI-31 (partial)** — CSP `connect-src` now includes the backend origin (from `NEXT_PUBLIC_BACKEND_URL`), making the report-only policy promotable.
- **SI-37 (partial)** — `/.well-known/security.txt` disclosure channel + a PR-time `actions/dependency-review-action` gate (`fail-on-severity: high`).

**Still deferred (with rationale):**
- **SI-15** (`/health` split) — the version is already public (Releases/UI/OG) and db/cache health is the endpoint's purpose; changing it risks uptime monitors for negligible gain.
- **SI-30** (GH cache-key scope namespacing) — latent only (all cached endpoints are public-data); the fix reduces the shared-cache hit rate that stretches the 5000/hr GitHub budget.
- **CSP enforcing flip** (SI-31 full) — needs nonce-based inline scripts + prod verification; its own slice now that connect-src is ready.
- **SBOM** (SI-37 rest) — separate CI concern.
- **Restore `npm audit` gate to `high`** — still blocked: latest Next.js is 16.2.12, inside the vulnerable range (fix `>16.3.0-preview.7`, unreleased).

**Exit criteria:**
- [x] Backend `ruff` clean, `pytest -q` green (333 passed, 72 DB-skipped). Frontend `lint`+`tsc`+`test:run`+`build` clean. All three version constants at `1.0.8`.
- [x] PR reviewed (#40, + #41 docs); CI green on `main`; prod deploy verified 2026-07-26 (`security.txt` 200, UI badge `1.0.8`, `/_/backend/health` reports `1.0.8` with db+cache up). SI-16/SI-21 are test-verified only — not externally probeable; see `docs/PROGRESS_LOG.md`.
- [x] `CHANGELOG.md` `[1.0.8]`; tag `v1.0.8`; release published 2026-07-26.

---

## v1.0.9 — Audit-gate resilience

**Goal:** Stop an advisory-registry outage from turning a CI security gate into a repo-wide hard blocker, without weakening it.

**Design spec:** [`docs/superpowers/specs/2026-07-26-v1.0.9-audit-gate-resilience-design.md`](./docs/superpowers/specs/2026-07-26-v1.0.9-audit-gate-resilience-design.md). **Plan:** [`docs/superpowers/plans/2026-07-26-v1.0.9-audit-gate-resilience.md`](./docs/superpowers/plans/2026-07-26-v1.0.9-audit-gate-resilience.md).

**Delivered:**
- `backend/tools/audit_gate.py` (stdlib-only) classifies audit output by parsed shape rather than exit code — both `npm audit` and `pip-audit` exit `1` for an outage and a real advisory alike.
- Four verdicts: `CLEAN`, `FINDINGS`, `SERVICE_UNAVAILABLE` (retry ×3, then warn + pass), `ERROR` (unexplained failure — fails loudly).
- Both CI audit steps routed through it. `--threshold` makes the deferred `high` restore a one-word change.

**Still deferred:** restoring `--threshold high`, blocked on a patched Next.js. Re-confirmed 2026-07-28: `npm audit --audit-level=high` still exits 1 on 5 high advisories, and the precise unblock condition is **`next >= 16.3.0` stable** — the vulnerable range runs through `16.3.0-preview.7` while latest stable is `16.2.12`.

*(The Dependabot backlog this slice deferred was cleared the same day — 13 open PRs → 2, 25 alerts → 16. The two that remain, `typescript` 7 and `eslint` 10, are blocked upstream on `eslint-config-next`'s bundled tooling. See the 2026-07-28 dependency-triage entry in `docs/PROGRESS_LOG.md`.)*

**Exit criteria:**
- [x] `classify` unit tests green for all 14 cases, including both `ERROR` guards (26 tests total after parametrisation).
- [x] Backend `ruff` clean, `pytest -q` green (359 passed, 72 DB-skipped). Frontend `lint`+`tsc`+`test:run`+`build` clean.
- [x] Frontend CI job passes. *(The npm outage ended before implementation; verified against the recovered endpoint — `npm audit clean` — with the outage path covered by the captured-payload unit test rather than live. The `::warning::` path is unit-tested, not observed in CI.)*
- [x] All three version constants at `1.0.9`.
- [x] PR reviewed (#46); CI green; prod deploy verified 2026-07-28 (`/_/backend/health` reports `1.0.9` with db+cache up, site 200 with the `1.0.9` badge, `security.txt` 200).
- [x] `CHANGELOG.md` `[1.0.9]`; tag `v1.0.9`; release published 2026-07-28.

---

## v1.0.10 — Dependency-manifest drift guard

**Goal:** Make a mismatch between `backend/pyproject.toml`, `backend/uv.lock` and `backend/requirements.txt` fail CI deterministically instead of surfacing by accident.

**Design spec:** [`docs/superpowers/specs/2026-07-28-v1.0.10-manifest-drift-guard-design.md`](./docs/superpowers/specs/2026-07-28-v1.0.10-manifest-drift-guard-design.md). **Plan:** [`docs/superpowers/plans/2026-07-28-v1.0.10-manifest-drift-guard.md`](./docs/superpowers/plans/2026-07-28-v1.0.10-manifest-drift-guard.md).

**Delivered:**
- One CI step, no new source files: `uv lock --check` for `pyproject.toml → uv.lock`, and regenerate-in-place + `git diff --exit-code` for `uv.lock → requirements.txt`.
- Placed before `pip-audit`, so the audit runs against a manifest proven to match the lock.
- Corrected two comments that called `requirements.txt` the deploy manifest; Vercel installs from `pyproject.toml` + `uv.lock`.

**Deliberately not done:** generating `requirements.txt` at audit time instead of committing it, which would make drift impossible rather than merely detected. It depends on the file genuinely never being read at install time — strongly evidenced by v0.8.5 but not proven — and the conservative option costs little. Reopenable.

**Exit criteria:**
- [ ] Guard demonstrated to fail on a committed drifted `requirements.txt` and pass on a clean tree.
- [ ] Job/step tree verified after editing `ci.yml` (backend 9, frontend 8, config 4, dependency-review 2).
- [ ] Both misleading comments corrected.
- [ ] All three version constants at `1.0.10`.
- [ ] Backend `ruff` clean, `pytest -q` green. Frontend `lint`+`tsc`+`test:run`+`build` clean.
- [x] PR reviewed (#55); CI green — the guard step confirmed *running* in the real job log (`Resolved 56 packages`), not skipped; prod deploy verified 2026-07-28 (`/_/backend/health` reports `1.0.10` with db+cache up, site 200 with the `1.0.10` badge, `/analyze/octocat` 200).
- [x] `CHANGELOG.md` `[1.0.10]`; tag `v1.0.10`; release published 2026-07-28.

---

## v1.0.11 — Cache Components navigation-state sweep

**Goal:** Close out a user-reported bug — the AI roast duplicating on back/forward — and the class of bug behind it. `cacheComponents: true` (enabled in v0.8.6 for `/share/[slug]` ISR) changed navigation semantics repo-wide: Next 16 hides a route behind React's `<Activity>` instead of unmounting it, keeping up to 3 routes alive. State survives; effects re-run on every hide→show. Nothing in the codebase accounted for that.

**No design spec or plan doc:** this started as a bug report mid-session, not a planned slice. The investigation and every decision are recorded in [`docs/PROGRESS_LOG.md`](./docs/PROGRESS_LOG.md) (2026-07-31 entry) and in the six PR descriptions.

**Delivered:**
- **#59** — `narrative-stream`: accumulate into a per-connection buffer and guard completion in a ref, so a re-show neither appends nor reopens the SSE stream. Also `results-view`: `trackAnalyzeSubmitted` fired once per re-show (4 events measured for 1 real analysis).
- **#61** — `history-grid`: `useState(analyses)` never resynced, so an analysis saved elsewhere never appeared in `/me`. Resyncs on list *content*, preserving an in-flight undo.
- **#62** — `badge-row`: the trigger reached Chrome's accessibility tree as `generic`, making badge evidence unreachable to screen readers.
- **#63** — `backend/pyproject.toml` was seven releases behind `settings.py::VERSION`; adds the backend-pair drift guard v1.0.7 only ever applied to the frontend pair.
- **#64** — `lib/auth.ts::getServerSnapshot` minted a fresh promise per call, producing both console errors the project had learned to ignore. Prod console events 4 → 1.
- **#60** — unrelated but blocking: `main` went red on its own on 2026-07-31 when a fixture's newest commit date aged past `repo_quality`'s 90-day window.

**Deliberately not done:** tag + release (operator step). No cross-stack version guard — the backend and frontend pairs are separately deployable and there is a fair argument they need not move in lockstep; each pair is now internally consistent, which is what actually broke both times.

**Withdrawn:** a third audit finding (badge popover surviving an Activity hide) was investigated, fixed, then **reverted** — Chrome showed `painted: false` on unmodified `main`, so the jsdom evidence was an artifact of happy-dom's portal handling. The `verify` skill now requires portal/layout/paint claims to be checked in the browser.

**Exit criteria:**
- [x] Every fix written test-first and confirmed failing first with the reported signature.
- [x] All four version constants at `1.0.11`.
- [x] Backend `ruff` clean, `pytest -q` green (361). Frontend `lint`+`tsc`+`test:run`+`build` clean (84).
- [x] Six PRs reviewed and merged (#59–#64); CI green on `main`.
- [x] Prod-verified 2026-07-31 — `/_/backend/health` `1.0.10` with db+cache up, site 200, `/analyze/octocat` 200 in 0.63s; **and the reported bug driven in real Chrome: narrative stayed 931 chars / 1 copy across three leave-and-return cycles.**
- [x] `CHANGELOG.md` `[1.0.11]`; tag `v1.0.11`; release published 2026-07-31, marked Latest. Two further fixes (#66 preview prefixes, #67 CI concurrency) merged *after* the release-prep PR, so the changelog section was completed in #68 before tagging — `release.yml` publishes that section verbatim, so an incomplete section would have shipped as the release notes.

---

## v1.0.12 — Narrative output sweep

**Goal:** Close out three user-reported narrative defects — roasts arriving half-written, roasts arriving blank, and literal `**` around words in both modes — and the class of problem behind them. The v1.0.11 hotfix raised the completion cap for the new reasoning model, which treated the symptom; the model was still spending two-thirds of its budget thinking before writing a word. Chasing the causes surfaced a wider set of problems worth fixing in the same pass.

**No design spec or plan doc:** like v1.0.11 this started as a bug report mid-session, not a planned slice. The investigation and every decision are recorded in [`docs/PROGRESS_LOG.md`](./docs/PROGRESS_LOG.md) (2026-08-25 entry) and in PR **#94**.

**Delivered:**
- **Truncation, measured rather than inferred.** The 2026-08-19 entry recorded the reasoning-consumes-the-budget theory as unmeasurable — no Groq key was available to the agent then. Measured this time against the live model with the real roast prompt: **386 reasoning tokens to 186 visible** at the provider default, **12 to 209** at `reasoning_effort="low"`. The parameter is gated on the model name, because `gpt-4o` (the default on the OpenAI path) 400s on it.
- **Truncation is now detectable.** `finish_reason` comes back through a per-call `StreamOutcome` and rides out on the SSE done sentinel; the client trims the dangling fragment to the last complete sentence. Per-call rather than on the client because `get_narrative_service` is `lru_cache`d, so one `NarrativeLLM` is shared by every concurrent request.
- **Empty narratives no longer stick.** An empty completion was cached, and `aget`'s `is not None` check served it back as a hit, so one blip left a profile blank for the full 24h TTL. Fixed on both sides; the read guard heals keys already poisoned in Redis.
- **Markdown banned at the prompt and unwrapped at the render.** Prompt compliance is probabilistic, so both layers are needed. Underscores are deliberately left alone — they are load-bearing in the identifiers these narratives quote.
- **A fourth defect, unreported:** the card recognised only the *budget* fallback header, so on the error path the raw `[AI narrator offline — upstream hiccup]` marker rendered inside the roast with no badge.
- **The alerting gap from the August incident is closed.** A degraded narrator is now its own fingerprinted Sentry issue. Budget exhaustion is excluded on purpose: it is a designed limit, and alerting on it would make the real alert noise.
- **A real latent bug in migrations:** `fileConfig` defaulted to `disable_existing_loggers=True`, so running a migration switched off every `app.*` logger in the process. Found via three unrelated test failures; the tests were the symptom.

**Audit, same slice:**
- **72 DB-fixture tests ran nowhere** — skipped locally *and* excluded from CI as too expensive. CI now starts a throwaway Postgres (trust auth, health-gated). Enabling them found **12 broken tests**, several broken for releases: four queried session rows by the raw cookie value after v1.0.8 hashed them (two had been *passing for the wrong reason*), three compared against a real `GITHUB_TOKEN` from a developer `.env`, one never learned a kwarg added in v0.8.4, one read a stale identity map, three were collateral from the alembic bug.
- **Seven npm advisories** cleared by `next` 16.2.12 → 16.3.2. `npm audit` reports zero, prod and dev. `pip-audit` was already clean.
- **All three unresolved Sentry issues were stale** and are resolved with commit references.

**Deliberately not done:** roast temperature stays at 0.95 and the prompts keep their `role: "system"` message, though both sit outside Groq's guidance for reasoning models. They are plausible quality factors but they are voice decisions, not defects — changing them silently would alter the product's tone. Flagged for a deliberate experiment instead.

**Exit criteria:**
- [x] Every fix written test-first and confirmed failing first with the reported signature.
- [x] All four version constants at `1.0.12`.
- [x] Backend `ruff` clean; `pytest -q` green — **456 passed / 0 skipped** with a database, 384 / 72 skipped without one, so local dev still degrades cleanly.
- [x] Frontend `lint` + `tsc` + `test:run` + `build` clean (103 tests); `npm audit` zero.
- [x] PR **#94** merged; all five checks green on `main`, including GitGuardian.
- [ ] Prod-verified after deploy — operator step.
- [x] `CHANGELOG.md` `[1.0.12]`; tag `v1.0.12`.

---

## v1.0.13 — Audit remediation + dependency refresh

**Goal:** Act on a whole-project audit (2026-09-30). Production was healthy, but two critical Next.js advisories were open, CI could no longer merge anything (every Dependabot PR was red), and a set of latent defects was hiding behind green dashboards.

**Design spec:** [`docs/superpowers/specs/2026-09-30-v1.0.13-audit-remediation-design.md`](./docs/superpowers/specs/2026-09-30-v1.0.13-audit-remediation-design.md) · **Plan:** [`docs/superpowers/plans/2026-09-30-v1.0.13-audit-remediation.md`](./docs/superpowers/plans/2026-09-30-v1.0.13-audit-remediation.md)

**Delivered:**
- **Security:** `next` 16.3.2 → 16.3.7 (two critical RCEs), `vitest` 4.1.11, `npm audit fix`, and the unused `@axe-core/cli` removed (it pulled `chromedriver` and an unpatchable `adm-zip`). `npm audit` reports 0. The CI gate is back at `high`.
- **CI:** `backend/requirements.txt` is no longer committed. CI exports it from `uv.lock` for `pip-audit`, which ends the Dependabot drift failures. Ignore rules cover the majors that are blocked upstream. `setup-node` v7, `setup-uv` v10.2, Node pinned to `24.x`.
- **Commit before responding:** FastAPI runs a yield dependency's teardown after the response unless it is function-scoped, and `get_db` commits there. The new `DbSession` alias fixes every route except the streaming narrative, and a structural test guards it.
- **Singleflight:** double-checked cache read (N concurrent cold requests made N ingests); `set_nx` returns `None` on a Redis error, so an outage no longer stalls each cold analysis for 25s.
- **Force refresh:** reads GitHub fresh (`GitHubClient(read_cache=False)`) through `get_fresh_report_for_user`, which is deliberately not a dependency. Its hourly cap now fails closed, via the shared `hourly_limit_allows`.
- **Cron:** outcomes are classified from the real `HTTPException` chain, so the rate-limit halt fires. The old tests had stubbed a raw httpx error that production never raises.
- **Narrative:** the budget refund now covers `CancelledError` too, is shielded, and happens only when a slot was consumed.
- **Observability:** stdlib logs render as JSON with `level`, `logger`, `timestamp` and `request_id`; `httpx` logs at WARNING; `HEAD /health` works. The frontend Sentry carries `release` and filters the Outlook-scanner and injected-script noise. `NARRATIVE_DAILY_LIMIT` defaults to 55.
- **UI:** a failed share, revoke or delete reports its real outcome.

**Deliberately not done:** majors (→ v1.0.14); Python 3.13/3.14 (its own slice, because previews are disabled); a CSP report endpoint (it needs a quota decision first); a migrations-vs-models drift check in CI; `/health` returning 503 when degraded; friendlier OAuth callback errors; a history pagination tiebreaker.

**Exit criteria:**
- [x] Every correctness fix test-first, watched failing with the described signature.
- [x] Backend: ruff clean; full suite green with a database attached.
- [x] Frontend: lint, tsc, vitest and a production build pass; `npm audit` reports 0.
- [x] All four version constants at `1.0.13`.
- [x] PR **#111** checks green and merged; prod smoke passed: `/health` reports 1.0.13 on GET and HEAD, the narrator streams, and log lines arrive in Vercel as JSON carrying a `request_id` that matches the response's `X-Request-Id`.
- [x] Housekeeping: Dependabot PRs 12 → 1 (blocked majors and superseded updates closed with notes; #75 kept for v1.0.14); Sentry FRONTEND-3/4/5 archived until escalating; 0 open Dependabot alerts (21 marked fixed).
- [x] `CHANGELOG.md` `[1.0.13]`; tag `v1.0.13` on `d1b1e58`; GitHub Release published.

---

## v1.0.14 — Deep audit: scoring currency, parallel ingestion, evidence on every card

**Goal:** A whole-project audit (2026-10-13) with the deterministic scoring functions checked against current ecosystem research, every finding proven by a failing test before it was fixed, and the cold-analysis bottlenecks removed.

**Delivered:**
- **Scoring corrections (live-verified):** external merged PRs exclude the user's own repositories and private ones (`search … -user:X is:public`; Shaan-alpha 141 → 8, sindresorhus 2,242 → 1,072); Consistency judged on the last year with the gap from the window start counted; a pin no longer counts as a deployment artifact.
- **Detection currency (2026-10-13 research, official docs per tool):** CI requires real workflow files (one batched GraphQL probe of `.github`/`.forgejo`/`.gitea` `workflows/`, 1 point) plus 13 more CI systems; modern test and deployment markers; 36 more statically typed languages; dependency manifests across ecosystems.
- **Recruiter Signal rebalanced (approved by Shaan, option A):** profile README with ≥200 visible chars 3 · ≥3 pins 3 · bio 2 · website/hireable 2 · repo >50 stars 3 · GitHub recognition 2.
- **Dead depth signals wired in at zero cost:** README depth, dependency hygiene and commit-subject quality are evidence rows built from ingestion's own reads; depth enrichment keeps only licences, review depth and cross-repo breadth (89 → 69 calls for a Staff-tier analysis).
- **Evidence on every score card:** "Why N of M" disclosure (Base UI Collapsible), verified in Chrome at 1440/1024/768/390/360.
- **Bottlenecks:** login-level, per-repo and depth reads run concurrently; the in-flight bound moved into `GitHubClient` so depth enrichment is capped too; `gather_all` cancels siblings on failure. Measured live: 20.0 s → 8.8 s (Senior), Staff 16.9 s → 10.9 s for the depth step alone.
- **Robustness:** a repo GitHub won't serve reads as absent; rate limits fail the analysis (503 `service_busy`) instead of caching a low score; one immediate retry for 5xx/dropped connections; depth enrichment inside the error mapping; empty profile-README repo tolerated; failed OAuth callbacks land on `/?auth=failed`.
- **Ops:** narrator timeout 30 s / 1 retry and `max_completion_tokens`; one Sentry event per narrative outage; server/edge Sentry `release`; session lookup releases its DB connection before the ingest; `last_used_at` written at most every 10 min; `/analyze` dedups runs and records real latency; report cache schema → v2.
- **Review round (fresh-context reviewer, no Critical findings):** GraphQL rate limits (HTTP 200 or 403) raise `GitHubRateLimited` and fail the analysis, and errored GraphQL bodies are never cached; Sentry's auto-enabled OpenAI integration is disabled, because through dedupe it swallowed the fingerprinted narrative-outage event; a 100-commit page cut-off no longer reads as a dry spell, and a cut-off that hides the year before triggers a `per_page=1` look for a commit in it (Learning Trajectory); manifest evidence uses fixed labels, so no repo-owner file name reaches the narrator; plus transaction hygiene, `.env.test`, case-insensitive tool subjects and a count-only `PinnedRepos` query.
- **Session 2 (2026-10-14):** licence and README majorities are judged on what was actually checked. Licences come from the repo list for every repo, replacing ten `/license` calls that saw only the top ten; README coverage is judged on the 20 root-listed repos. Both had made a majority unreachable for large portfolios (live: gaearon 63 → 73, sindresorhus 77 → 87, antfu 90 → 100). The call cap now stops an analysis inside fail-soft reads instead of letting it finish degraded; GitHub windows are whole UTC days, so a retry reuses cached pages; the history card's buttons left its link (verified in Chrome, pixel-identical); docs drift corrected; review-2 tail closed. A final review (two reviewers and a skeptic) confirmed 7 minor findings, all fixed: GraphQL answers without data are no longer cached, the older-commit check covers the whole day a year ago, and the evidence names its sample when the repo list is capped.

**Rulings (recorded in the PR):** this audit is v1.0.14 and the toolchain majors move to v1.0.15; scoring weights change only where Shaan approved them (Recruiter Signal); the new evidence rows carry no points; licence points stay Professional+-gated.

**Deliberately not done:** licence points for all tiers (the data is now free from the repo list, but awarding licence points below Professional is a product decision); a process-wide per-token GitHub concurrency limit (GitHub's best-practice note; per-analysis cap kept); the REST `2026-03-10` API version (2022-11-28 is supported until 2028-03-10); `recent_activity`'s use of `pushed_at` (a Dependabot push could refresh it, but no instance was found); a shared `httpx` client across analyses (two round trips inside US-East against a multi-second analysis, and a per-analysis client scopes the token, call cap and in-flight bound); batching `/share/{slug}`'s three queries (the frontend caches each slug for an hour); the second session request a signed-out `/me` makes (pre-existing in production, a benign 401).

**Exit criteria:**
- [x] Every correctness fix test-first, watched failing with the described signature; live checks against GitHub/Groq where the fix depends on them.
- [x] Backend: ruff clean; full suite green against a real Postgres (854 after session 2 and its review).
- [x] Frontend: lint, tsc, vitest (125) and a production build pass; UI verified in Chrome at five widths.
- [x] All version constants at `1.0.14`; report cache schema bumped so pre-fix reports are not served.
- [x] PR checks green and merged (#126 as `a6d5674`); prod smoke: `/health` 1.0.14, a live analysis shows the new evidence, the narrator streams.
- [x] `CHANGELOG.md` `[1.0.14]`; tag `v1.0.14`; GitHub Release published.

---

## v1.0.15 — Commit activity from contribution data

**Goal:** Consistency and Learning Trajectory read a user's public commit days across every repository they commit to (their own, their organisations' and other people's) from one GitHub contributions query, instead of sampling commit lists from ten of their own repos. Spec: [`2026-10-14-v1.0.15-commit-activity-design.md`](docs/superpowers/specs/2026-10-14-v1.0.15-commit-activity-design.md); plan: [`2026-10-14-v1.0.15-commit-activity.md`](docs/superpowers/plans/2026-10-14-v1.0.15-commit-activity.md).

**Delivered:**
- **The `CommitActivity` GraphQL query.** It covers two windows of whole UTC days at a cost of 1 point, counting public repositories only: what a token can see of private ones varies, and the report cache is keyed by username. A cut-off page maps onto `commit_history_complete_since`. Staff+ cross-repo breadth comes from the same data, so its own query is gone.
- **Fallback:** when GitHub can't answer the query, commit days come from a commit sample of up to 5 repos (keeping the older-commit probe Learning Trajectory needs), and Consistency names the repos it counted.
- **Push-recency sampling:** root listings, languages and the commit sample follow push recency within the update-ordered repo list.
- **Evidence:** Consistency's volume row names public repositories and says "at least" after a cut-off page; the README row names the most recently pushed repos, of the most recently updated on a capped list.
- **Cost and cache:** worst-case GitHub calls per analysis drop from ~69 to ~54. The report cache schema moves to v3.

**Rulings:** public commits only, unchanged Consistency thresholds and hybrid sampling (all Shaan, 2026-10-14). This slice is v1.0.15, and the toolchain majors move to v1.0.16.

**Exit criteria:**
- [x] Every change test-first; the backend suite is green against a real Postgres (888, no skips).
- [x] Live before/after table in the spec, approved by Shaan before merge (2026-10-14).
- [x] Evidence wording checked in Chrome at 1440/1024/768/390.
- [x] Fresh-context review: "With fixes"; three findings fixed, then the six minors, each test-first, at Shaan's request (spec §9).
- [x] PR checks green and merged (#129 as `598adf7`); prod smoke: `/health` 1.0.15, live analyses show commit days across public repositories (gaearon 76, torvalds 73, matching §6), the narrator streams.
- [x] `CHANGELOG.md` `[1.0.15]`; tag `v1.0.15`; GitHub Release published.

---

## v1.0.16 — Privacy patch (Sentry and PostHog)

**Goal:** Make the PII contract and the privacy page true on the SDKs already running. Spec: [`2026-10-14-v1.0.16-sentry-privacy-design.md`](docs/superpowers/specs/2026-10-14-v1.0.16-sentry-privacy-design.md); plan: [`2026-10-14-v1.0.16-sentry-privacy.md`](docs/superpowers/plans/2026-10-14-v1.0.16-sentry-privacy.md).

**Why:** research for the toolchain majors found frontend server errors and transactions carrying the raw session cookie, Vercel's location and OIDC headers and raw query strings. Backend frame locals carried request headers, tokens and the session key, and PostHog stored visitor IPs. The Sentry 11 upgrade would have made it worse.

**Exit criteria:**
- [x] Every change test-first; the backend suite is green against a real Postgres (929 passed, 0 skipped), the frontend suite (153), tsc, lint and build green.
- [x] The backend canary test and the frontend SDK-pipeline test pass; the local envelope smoke finds no canary from either server.
- [x] Privacy page checked in Chrome at 1440/1024/768/390, locally and in production.
- [x] Operator settings in Sentry and PostHog on (spec §4.4); whether Use Default Scrubbers was already on is unknown.
- [x] PR checks green and merged (#133 as `4aba1e7`). Prod smoke: `/health` 1.0.16, analyses and the narrator live, alerts #83/#84 closed as fixed. Fresh events checked by counts only: a force-sampled backend transaction kept `code=[Filtered]` and carried no canary and no IP. The frontend server sends Sentry nothing at all (see below), so there was no frontend transaction to inspect.
- [x] Exposure response done (spec §6): 1 session deleted (the only one), OAuth user tokens revoked (0 users), four secrets rotated with a redeploy and verified live, and the old GitHub token revoked by Shaan, after which a cold analysis passed on the new one alone. Of the three Sentry issues only SKILL-ISSUE-BACKEND-4 was deleted. Shaan kept -5 and -6 until retention removes their events; the credentials the spec expected in them (request headers with the session cookie, an OAuth token, the app's secrets) are revoked or rotated.
- [x] `CHANGELOG.md` `[1.0.16]`; tag `v1.0.16`; GitHub Release published by `release.yml`.

**Found in production verification (2026-10-14), each older than v1.0.16, not yet slotted:**
- **The frontend server sends Sentry nothing.** No server-side span or event in 14 days, only browser pageloads; force-sampled requests produced nothing. Server-side frontend errors go unmonitored. Find out why (`SENTRY_DSN` at runtime, `instrumentation.ts`) before v1.0.19's Sentry 11 work, which relies on it.
- **The share-revalidate webhook counted redirects as success.** `FRONTEND_BASE_URL` pointed at a host that redirects to the apex, httpx doesn't follow redirects, and `webhook.py` treats any status below 400 as success. So after the 2026-07-11 domain cutover the webhook could not reach the frontend (inferred from the config: request logs are kept an hour, and none arrived in the window observed). Fixed in config on 2026-10-14 (`https://skillissue.tech`; both toggles then returned 204). Still to do in code, test-first: require a 2xx.
- **The share page's cache never hits.** In the request logs for 21:09–21:41Z, 79 of 79 `/share/<slug>` requests fetched from the backend, including 69 repeat 404s for one revoked slug, so the `share:<slug>` cache and its slug-enumeration defence aren't working.
- **A cron run leaves no log line when nothing fails.** Only failures are logged. The `cron.refresh_started`, `_succeeded` and `_chunk_complete` rows in `docs/OBSERVABILITY.md` and the comment in `routers/cron.py` describe logging that doesn't exist, so a run's counts are visible only in its HTTP response.
- **Smaller:** Engineering Maturity's "1 workflows" wording; the report-only CSP would block Sentry Replay's `blob:` worker and the landing page's `github.com` avatars if enforced; the comment in `share/[slug]/page.tsx` says a revoked slug 404s, when it renders the not-found page under a 200. (A revoked share link answering 200 is ARCHITECTURE's documented PPR trade-off, not a finding, but it means only the page body shows a revocation.)

**Deferred from the final review (minor):** an encoded `&` inside a sensitive value splits it on the backend; wrong-typed values in allowed slots pass both scrubbers; the canary test's breadth (no referer canary, little asserted about what survives); the envelope listener passes an empty directory and drops undecodable bodies; ARCHITECTURE's `request_id` sentence; the sentry-python 3 comment against PLAN v1.0.19; the frontend doesn't filter breadcrumb `http.query` after collection; OBSERVABILITY doesn't say the SDK also filters `auth`; test guards (`httpIntegration` replacing the default, `mode=roast` in the pipeline fixture, the `ph_` cookie name, the undeclared `@sentry/core`).

**Follow-ups to decide:** historical PostHog events keep `$ip`/`$geoip` until retention; the privacy page doesn't mention Sentry Replay or identified PostHog profiles.

---

## v1.0.17 — Dependency advisories

**Goal:** Patch the advisories published against the shipped dependencies since v1.0.16, with no change to features or scores.

**Why:** on 2026-10-25 both audit gates failed on every pull request. `npm audit --omit=dev` found Next.js 16.4.0 under two critical remote-code-execution advisories, GHSA-2464-fhr4-w9xw (image optimisation with SVGs) and GHSA-673q-mjm6-r5xr (`use cache` functions returning typed arrays; the app uses `use cache` for `/share/[slug]`), plus GHSA-p3m5-59mp-jv5r (a Server Actions denial of service). DOMPurify 3.4.16, loaded by `posthog-js`, had GHSA-cg2g-xh64-v4q7 (critical), GHSA-mrv2-3pqr-j5jr (high) and GHSA-c6gr-qvv4-5v3f (low). `pip-audit` found certifi 2026.7.22 still trusting the emSign ECC Root CA - G3, under which eight eMudhra intermediates have compromised keys (PYSEC-2026-4320, GHSA-6q48-6c7w-9gw2). The full npm tree also had dev-only advisories in zod, Vite and Vitest, all fixable within their current versions, and one in happy-dom 20 that needs a major.

**Exit criteria:**
- [x] Next.js and eslint-config-next 16.4.3, DOMPurify 3.4.17, fast-uri 3.1.9 and certifi 2026.10.23; in the dev tree, zod 4.6.7, Vite 8.3.5 and Vitest with `@vitest/ui` 4.1.12, all within their current versions.
- [x] Both audit gates clean. Locally green: the backend suite (845 passed; the DB fixtures run in CI against Postgres), frontend tests, tsc, lint, build and the `vercel.ts` typecheck.
- [x] PR checks green and merged (#141 as `aa96444`). Prod smoke: `/health` 1.0.17 with the database and cache up; `/`, `/privacy` and `/u/octocat` answer 200; the OG images render; Vercel shows no runtime errors since the merge.
- [x] `CHANGELOG.md` `[1.0.17]`; tag `v1.0.17`; GitHub Release published by `release.yml`.

---

## v1.0.18 — Security patch

**Goal:** Patch the advisories published against the shipped dependencies since v1.0.17, with no change to features or scores. A security patch ships by itself, as v1.0.17 did.

**Why:** a whole-project audit on 2026-12-01 (UX, product and engineering; working notes in the gitignored `.audit/2026-12-01-ux-product-audit.md`) found 12 open Dependabot alerts, and since mid-November both audit gates had been failing every pull request.
- **Next.js 16.4.3 → 16.4.6.** Seven moderate advisories were published on 2026-11-16..19 and fixed in 16.4.5. Two concern features this app uses: GHSA-vvgp-ww4w-46vf (cache poisoning of Cache Components fallback shells, which the report and share pages have) and GHSA-7qx7-33qx-rqx2 (an SVG bypass in the image optimizer, which serves GitHub avatars). GHSA-rhh4-g77r-r9qj concerns `use cache` with binary arguments; the share page's cached function takes only a string. The other four need root params (GHSA-vc7v-qv4w-wrv8), `unstable_cache` (GHSA-mfr8-8qww-v76h), self-hosting (GHSA-pc58-hwjq-p385) or the Edge runtime (GHSA-f3mh-rxg3-f5g2), none of which the app uses. 16.4.6 also compresses route handler responses and carries dev-only Turbopack fixes.
- **opentelemetry-api 1.45.1 → 1.45.2.** GHSA-mf5v-w3w3-f6cg: quadratic-time `traceparent` parsing. FastAPI depends on it, so it ships. Held at 1.45.2: 1.45.3 came out on 2026-12-01 with no release notes.
- **happy-dom 20.14.6 → 21.0.4** (tests only): GHSA-c8p4-j97h-3vg8 (high, server-side requests from untrusted HTML) and GHSA-834v-8h66-3h79 (high). This was the test-toolchain slice's; it comes forward for its security fixes.
- **Added after #162 merged, before the tag** (alerts that appeared once main changed): **cross-spawn 7.0.6 → 7.1.2** through ESLint (dev only), Windows command injection: GHSA-ghv9-86vm-4v8m (critical; published 2026-12-01), the follow-up bypass GHSA-w3gc-668g-rf8f (high, fixed in 7.1.1) and GHSA-m6qr-m48x-3xhh (medium); 7.1.2 also fixes a batch-file regression from 7.1.0. **glob 13.0.6 → 13.0.7** (build-time): GHSA-3g3m-2fjr-6pw4 (moderate). Both are lockfile-only, within existing ranges.

**Deliberately not done:** glob GHSA-qxr8-q827-836c (fixed only in glob 14.0.6) and minimatch 10.2.5 (GHSA-g3hv-75wg-m249), both moderate and build-time only. Every `@sentry/nextjs` 10.x pins `glob ^13.0.6`, so the fix arrives with Sentry 11 in the runtime-majors slice (Dependabot's #155 is that major, and it fails typechecking). The routine minor/patch updates (#157, #158, #160, #161) also wait, so this release carries only the security fixes.

**Renumbering stops here.** The test-toolchain and runtime-major slices had moved four times (v1.0.14 → v1.0.15 → v1.0.16 → v1.0.17/18 → v1.0.18/19). They keep their names and get a version number when they are scheduled.

**Exit criteria:**
- [x] Next.js and eslint-config-next 16.4.6, opentelemetry-api 1.45.2, happy-dom 21.0.4; each upgrade its own commit.
- [x] Both audit gates clean locally; backend suite, frontend tests, tsc, lint and the production build green.
- [x] PR checks green and merged (#162 as `cc68cb1`; the follow-up #168 as `ffeb540`). Prod smoke after each: `/health` 1.0.18 on GET and HEAD with the database and cache up; `/`, `/privacy`, `/terms`, `/u/octocat` and its card answer 200; both OG images render; security headers intact; the narrator streams; no Vercel runtime errors. Open alerts: two moderate, build-time (glob GHSA-qxr8-q827-836c, minimatch GHSA-g3hv-75wg-m249).
- [x] `CHANGELOG.md` `[1.0.18]`; tag `v1.0.18` on `ffeb540`; GitHub Release published by `release.yml`.

---

## v1.0.19 — Correctness + accessibility sweep

**Goal:** Fix what the 2026-12-01 audit found broken or confusing on the report, history and share pages, each fix test-first. No new features.

**Design spec:** [`docs/superpowers/specs/2026-12-01-v1.0.19-correctness-accessibility-design.md`](./docs/superpowers/specs/2026-12-01-v1.0.19-correctness-accessibility-design.md) · **Plan:** [`docs/superpowers/plans/2026-12-01-v1.0.19-correctness-accessibility.md`](./docs/superpowers/plans/2026-12-01-v1.0.19-correctness-accessibility.md)

**Scope (audit IDs from `.audit/2026-12-01-ux-product-audit.md`):**
- **F-19, scoring:** Consistency's 4-point "committed in each of the last 3 months" counts the current calendar month, so on the 1st every daily committer drops to 6/10 until their next commit, and the daily refresh writes those dips into saved history. **Ruling (Shaan, 2026-12-01): rolling 30-day windows**, a commit in each of the last three 30-day periods counted back from now. Report cache schema bump.
- **F-01..F-03, tier bar:** the within-tier position reads as a second score ("Senior Engineer · 87/100" beside a score of 78; the share card's "27/100 within tier"; the narrator writes "sub-rank 27"); tier labels don't sit over their bands; the bar's caption runs together at 390 px. **Ruling (Shaan, 2026-12-01): points to the next tier**, e.g. "Senior Engineer · 2 pts to Staff Engineer" on the tier bar, "2 pts to Staff" on the score-ring chip and "2 pts to Staff Engineer" on the share card, "Top tier" at Principal; each ladder label sits under its own band; the narrator receives the points to the next tier instead of the sub-rank.
- **F-06:** every report has the same `<title>`; the card page says "Your Skill Issue card" for anyone's card.
- **F-08:** "Copy PNG" awaits a fetch before writing to the clipboard, which Safari rejects.
- **F-09:** Shaan's public share link stopped resolving between 2026-10-14 and 2026-12-01; investigate with a read-only query (only a revoke, a re-share or a delete can do it).
- **F-10, F-11:** `/me` shows only the first 20 saved analyses; a signed-out `/me` redirects home without a word.
- **F-12, F-13, accessibility:** contrast (2.68:1), landmarks, headings, tap targets under 44 px, the tier bar's contradictory ARIA, and no reduced-motion support.
- **F-20 (found by the design review):** every sign-in lands on the home page, because the OAuth callback always redirects to `/`; "Sign in to save this analysis" then makes people search the profile again. **Ruling (Shaan, 2026-12-01): return to the page sign-in started from**, same-site relative paths only.
- **F-16, F-18 and E-2:** copy against PRODUCT_VISION's anti-patterns ("AI Synthesized", "GitHub Reputation Protocol"); "1 workflows"; the share-revalidate webhook counting redirects as success (from the v1.0.16 production findings).

**Delivered (13 tasks, inline, each test-first; ledger in the gitignored `.superpowers/sdd/2026-12-01-v1.0.19-correctness-accessibility/`):**
- **Scoring:** cadence over three 30-day periods, unread history assumed met only for periods the account existed for; report cache schema v4. Live effect seen locally: Shaan-alpha's Consistency 3 → 7 on 2026-12-01, which lifts him from Senior (78) back to Staff (82).
- **Tier position in points:** one module (`frontend/src/lib/tier.ts`) words the tier bar, chip and share card; the bar is a seven-rung ladder with a named progressbar; the narrator's payload carries `pts_to_next_tier`/`next_tier`, and a prompt version keys the narrative cache.
- **Sign-in returns to its page (F-20):** a `next` path, same-site relative only, in a 10-minute HttpOnly cookie, validated at login and again at the callback.
- **History:** a pager past 20 analyses; a signed-out `/me` explains itself.
- **Accessibility:** axe reports nothing on `/`, `/u/octocat`, its card, `/me`, `/privacy` and `/terms` at 1440/390 on the local stack; a hit-area probe (`.audit/hit_areas.py`) went from 73 controls under 44 px to none outside the dev overlay; reduced motion stops decorative animation (checked with the setting emulated).
- **Smaller:** report titles, the card heading, Safari-safe Copy PNG (and no more copying an error body as a PNG), "1 workflow", the webhook's 2xx rule, two lines of copy.
- **Found by the production-build sweep:** the narrator's pulsing status text dipped below AA contrast (the pulse is gone; spinners stay), and the share-card page shifted by 0.11 on phones because it borrowed the report's skeleton (pre-existing in production; it now has its own, and measures 0).

**Exit criteria:**
- [x] Every change test-first; backend 956 passed against a real Postgres (0 skipped); frontend 184 tests, tsc, ESLint.
- [x] Production build and a Chrome sweep of the built app at 1440/1024/768/390/360: axe clean, no overflow, no unexpected console output, no hit area under 44 px, CLS 0 on the card page (was 0.11).
- [x] Fresh-context whole-branch review (Opus): "With fixes", no Critical. Fixed test-first: a sign-in retry returning to the `?auth=failed` notice, the score ring ignoring reduced motion, and two Minors re-graded Important by effect: an 18-digit `?page=` crashing `/me` (Postgres int64 overflow; page now capped at 10,000), and report link previews inheriting the site's `og:url` "/". The other Minors are in the progress log.
- [x] PR checks green and merged (#170 as `b2bdb84`). Prod smoke: `/health` 1.0.19 with the database and cache up; `/`, `/privacy`, `/u/octocat`, its card and `/me` answer 200; the report's `<title>`, `og:title` and `og:url` name the report; its tier line reads "11 pts to Entry-Level Engineer" with no "/100" sub-rank; `/_/backend/auth/login` keeps `next=/u/octocat` and refuses `//evil.example` and `/\evil.example`; a fresh narrator stream completes without "sub-rank"; Shaan-alpha is 82, Staff Engineer (Consistency 7), and his share card reads "8 pts to Principal Engineer"; no Vercel runtime errors.
- [ ] F-09 (the dead share link): Shaan's PostHog lookup recorded. Still open at release; Shaan chose to tag without it, since it can't change this release's code.
- [x] `CHANGELOG.md` `[1.0.19]`; tag `v1.0.19` on `b2bdb84`; GitHub Release published by `release.yml`. Shaan confirmed the phone ladder (only the current tier labelled below 640 px) at the tag checkpoint.

---

## v1.1.0 — Level-up plan + report header

**Goal:** Tell people what to do next. The report explains the points earned but never the points missed. Every scorer knows its own thresholds, so it can list each unearned signal with its points, the person's current value against the threshold, and the action that earns it ("Pin 3 repositories: +3, you pin 1"), tagged quick win / project / time-gated, plus the quickest route to the next tier. Deterministic, unlike the LLM-written tips competing analyzers give.

**Also:** a report header that shows who the report is about (avatar, name, login, when it was analyzed) in place of the static "Engineering Report" card, which carries the same marketing copy on every report (audit F-04, F-05, F-14).

**Design spec:** [`docs/superpowers/specs/2026-12-01-v1.1.0-level-up-plan-design.md`](./docs/superpowers/specs/2026-12-01-v1.1.0-level-up-plan-design.md) · **Plan:** [`docs/superpowers/plans/2026-12-01-v1.1.0-level-up-plan.md`](./docs/superpowers/plans/2026-12-01-v1.1.0-level-up-plan.md)

**Rulings (Shaan, 2026-12-01):** the plan sits beside the score and in each score card; setting up CI is an hour's move, worded toward a workflow that runs real checks; the search box moves to the bottom of the report at every width.

**Delivered (12 tasks, inline, each test-first; ledger in the gitignored `.superpowers/sdd/2026-12-01-v1.1.0-level-up-plan/`):**
- **What each scorer missed:** every unearned signal becomes an `Opportunity` (points, action, where the profile stands, effort, the tier that unlocks it). The scorers' point logic is unchanged apart from four thresholds pulled into constants that the copy reads too. Licence moves below Professional carry `unlocks_at`, read from a flag depth enrichment sets. Ingestion now keeps the display name and avatar and records when GitHub withheld the merged-PR or review query; those moves are then withheld and the card says why.
- **The quickest route** (`app/scoring/route.py`): the cheapest set of moves that reaches the next tier, by effort weight (minutes 1, hour 3, project 10), then fewer moves, more points and the spec's preference order. It is an exact branch and bound, matched to brute force on 150 seeded random cases, and runs under 8 ms in the 20-candidate worst case. Time-only and gated moves never enter a route. Report cache schema v5; the narrator's payload and prompt version are unchanged, and a test pins that the plan and identity stay out of it.
- **The report:** a header (avatar, name, `@login`, "analyzed 2 hours ago", GitHub link); the plan card beside the score (route, "= 90, Principal Engineer", a collapsed "Comes with time" list, "Top tier" with what's left, a re-analyze note for stored reports, and the one sign-in line for signed-out visitors); "Not yet" rows in each score card; the search at the end; a rebuilt skeleton.
- **Live routes match the design's worked examples:** octocat pins three repositories and sets up CI (11 pts to Entry-Level); Shaan-alpha reviews a pull request and gets two more merged (8 pts to Principal).
- **Found by the production-build sweep:** badge rows that wrap on phones lost part of their 44 px tap areas to the row below (pre-existing, fixed: 14 misses → 0), and the plan heading's separator dangled when the points wrapped.

**Exit criteria:**
- [x] Every change test-first; backend 1039 passed against a real Postgres (0 skipped); frontend 224 tests, tsc, ESLint (no output), production build.
- [x] Chrome sweep of the production build at 1440/1024/768/390/360 on `/u/Shaan-alpha`, `/u/octocat`, `/u/kentcdodds` (Principal, 96), `/u/antfu` (100) and the card page: axe clean with the disclosures closed and open, no overflow, CLS 0, no hit area under 44 px; a 39-character login with a long name wraps at 360 px.
- [x] Fresh-context whole-branch review (Opus): "With fixes", no Critical. Fixed test-first: the report's session read sending every report, shared ones included, back to its skeleton right after hydration (seen in Chrome with `/me` held: 1.27 s → none); partial GitHub answers (HTTP 200, a field null) read as real zeros, so the plan could suggest a review or a merged PR that may already exist; and a Minor re-graded by effect, the plan card crediting time with a shortfall its time list couldn't cover. The other Minors are in the progress log.
- [x] PR checks green and merged (#172 as `9dde050`). Prod smoke: `/health` 1.1.0 with the database and cache up; Shaan-alpha's plan reads "Path to Principal Engineer · 8 pts" (review a pull request, get two more merged, "= 90, Principal Engineer") and octocat's pins three repositories and sets up CI ("= 35, Entry-Level Engineer"); the ANALYSIS chip and ID line are gone; axe clean, no overflow, CLS 0 at 1440/390; with `/me` held for 4 s a report is never hidden; no Vercel runtime errors. Not checkable here: a share page from before the release (no live share link known) and a signed-in view (no account).
- [x] `CHANGELOG.md` `[1.1.0]`; tag `v1.1.0` on `9dde050`; GitHub Release published by `release.yml`.

---

## v1.2.0 — Share everywhere + README badge

**Goal:** Sharing for everyone who views a report, not only signed-in owners: copy link, native share on mobile, the share card. Share links that survive a revoke and re-share, with a confirmation before revoking (audit F-07, F-09). A README badge: an SVG with tier and score for profile READMEs, linking to the report, served from cached reports only (GitHub's image proxy shares IP addresses).

**Design spec:** [`docs/superpowers/specs/2026-12-02-v1.2.0-share-everywhere-design.md`](./docs/superpowers/specs/2026-12-02-v1.2.0-share-everywhere-design.md) · **Plan:** [`docs/superpowers/plans/2026-12-02-v1.2.0-share-everywhere.md`](./docs/superpowers/plans/2026-12-02-v1.2.0-share-everywhere.md)

**Rulings (Shaan, 2026-12-02):** the backend draws the badge (approach A); you sign in to get your badge, and it shows data only once you turn it on, since a live badge would reveal that someone uses Skill Issue; the public link (called "snapshot link" until the release's final review) moves into the Share menu. The spec's §9 lists what changed at release.

**Delivered (11 tasks, inline, each test-first; ledger in the gitignored `.superpowers/sdd/2026-12-02-v1.2.0-share-everywhere/`):**
- **Share menu for every visitor:** copy link, the phone's share sheet where the browser has one, X, LinkedIn, the share card; the page's own address (the report, or the public link's `/share` page). Messages show one at a time at the foot of the screen; a failed copy keeps its link there, selectable, until dismissed. Shares are recorded once they happen.
- **Public links survive (F-09):** revoking keeps the slug and only makes the link private; creating it again restores the same address; revoking asks first; a live link can be copied again; creating one copies it within the tap (Safari); deleting an analysis with a live link (or a badge) says so, and deletes are recorded in PostHog.
- **README badge:** `GET /badge/<login>.svg`, a Next.js route passing the backend's image and `Cache-Control` through and setting its own `Vercel-CDN-Cache-Control` from the backend's `X-Badge-CDN-Max-Age` (Vercel's edge keeps the CDN header for itself), with the neutral badge when the backend fails. The backend reads only the owner's own saved analysis with `badge_enabled` on, through a partial index, gives up after 3 s, never analyses or calls GitHub, never writes, has no rate limiter, and always answers with an image. Text is measured with shields.io's 11 px Verdana widths; the right half takes the tier's share-card colour with dark text, held to the frontend's palette by a test. Cache: a data badge 10 minutes on the CDN and 5 for GitHub's proxy, a neutral one 1 minute at each.
- **Data:** `analyses.badge_enabled` and `idx_analyses_badge_target` (migration `20261202_0003`); `POST`/`DELETE /analyses/{id}/badge`; `GET /me/analyses/by-target/{login}`, which the report page now asks directly instead of scanning the first 20 saved analyses.
- **Nightly refresh:** badge owners first, then own profiles, then the rest; a run is bound by its 240 s deadline (cap 500) instead of 25, commits each row as it lands, and gives each row a live analysis's time limit.
- **Shared page:** its attribution says only who shared it, in its own landmark, and its skeleton holds a screen so the footer doesn't jump.

**Exit criteria:**
- [x] Every change test-first; backend against a real Postgres (0 skipped); frontend vitest, tsc, ESLint (no output), production build.
- [x] Chrome sweep of the production build with the Share menu open; a data badge and the neutral one rendered; the signed-in owner flow and a public link's page driven on a local session.
- [x] Fresh-context whole-branch review and a quality/AI-slop audit; their Critical (none) and Important findings fixed test-first.
- [ ] Migration `20261202_0003` applied to production by Shaan before the merge; PR checks green and merged; prod smoke: `/health` 1.2.0, the neutral badge and its headers, the menu, Shaan's badge turned on, revoke and re-create on a throwaway report.
- [ ] `CHANGELOG.md` `[1.2.0]`; tag `v1.2.0`; GitHub Release published by `release.yml`.

---

## v1.3.0 — Progress: score history + Progress Pulse (proposed)

**Goal:** Show how a score moves. In-app first: a trend line and the change since the last run for each saved analysis, from the `analysis_runs` history the daily refresh already writes (v1.0.19's Consistency fix comes first, or every month would show a dip). Then the opt-in email digest below.

**Progress Pulse (formerly v1.1.0):** the retention loop. Signed-in users opt in (typed email, double opt-in — OAuth scope stays `read:user`) to a monthly email showing how their score moved: total/tier/bucket deltas + badges gained/lost, deterministic content only, no LLM. Email provider: originally the pack's Mailgun offer, but Sinch terminated new student claims (found 2026-07-11) — the slice's sender abstraction stands; pick a free-tier provider (likely Resend, 3K/mo) at implementation time, sending from `mg.skillissue.tech`. Implements the "Engineering Evolution Tracking" idea below in email form.

**Design spec (Progress Pulse):** [`docs/superpowers/specs/2026-07-10-github-education-upgrades-design.md`](./docs/superpowers/specs/2026-07-10-github-education-upgrades-design.md) (§4).

**Shape (Progress Pulse):** `email_subscriptions` table + `app/email/` (Mailgun via `httpx`, delta computation, template) + tokenized confirm/unsubscribe routes + daily due-based cron (`CRON_SECRET` pattern, per-sub fail-open, send only when something changed) + `/me` opt-in card + privacy-page clause.

**Exit criteria (Progress Pulse):**
- [ ] Opt-in → confirm → digest → unsubscribe loop verified in prod with a real inbox.
- [ ] Delta computation fully unit-tested (up/down/flat, tier change, badges, first digest).
- [ ] Mid-batch failure skips the sub, logs to Sentry, completes the rest.
- [ ] Privacy page updated; `CHANGELOG.md`; tag; release.

---

## Test toolchain (proposed, unscheduled)

**Goal:** TypeScript 6.0, Vitest 5 with `@vitest/ui` 5 (one install, since they pin each other) and jest-dom 7, one package per commit, with no runtime effect.

**Known from v1.0.17 (2026-10-25):** Vitest 4.1.12 already fixed the `@vitest/mocker` advisories, so the move to Vitest 5 is not needed for security. (happy-dom 21 shipped in v1.0.18.)

**Watch for (found during the late-October refresh, 2026-10-25):**
- **PostHog campaign parameters.** Since posthog-js 1.438.10 the SDK also captures the `bfcid` ad click ID from URLs, on events and as `$initial_bfcid`, next to the 18 ad click IDs it already captured (gclid, fbclid, msclkid and others). The PII contract still holds (no IPs, no recordings), so this is Shaan's call: `mask_personal_data_properties: true` in `posthog.init` would mask all of them.
- **authlib is still listed, unused.** The v0.5.0 design kept it as optional and planned to trim it by v0.7.0 if no slice used it (PROGRESS_LOG, 2026-05-16). None did, and no backend file has ever imported it: OAuth is hand-rolled over httpx in `app/auth/oauth.py`. The v1.0.16 spec also pointed at a PLAN entry for its removal that didn't exist until now. Dropping it, and joserfc with it (listed only as a security floor for authlib), would retire two packages and their advisories; authlib 1.9.1 fixed two high-severity ones.
- **Held back.** Starlette 1.10, jiter 0.18 and posthog-js 1.438.20+ came out after the refresh's cutoff (the end of 2026-10-22 UTC), and FastAPI stays at 0.159.1, the last release the refresh's review covered (0.160.0–0.161.1 came out on 2026-10-22, 0.162.0 on 2026-10-23). Dependabot already waits three days before offering a release, so it will propose them on its own.
- **The root dev tree** reports path-to-regexp 6.1.0 (GHSA-9wv6-86v2-598j) and zod 3.25.76 (GHSA-mrhx-c7xc-m3w5), both under @vercel/config, on main as well. No @vercel/config release fixes them, they never ship, and CI's npm audit gate covers only the frontend.

**Known from the v1.0.16 research (2026-10-14):**
- **TypeScript 6.0.3:** type-checks the frontend with 0 errors and no config change.
- **Vitest 5.0.4:** passes all 125 tests. Dependabot's #116/#117 failed only because they bumped the two packages separately. Watch jest-dom#738, the matcher typings on Vitest 5's `Assertion<R, T>`, because a typing break now fails `next build` too.
- **Cleanup:** add a `vitest` Dependabot group, and decide on `clearMocks` (now `true` by default) and whether to keep `@vitest/ui`.
- **Still blocked:** TypeScript 7 (typescript-eslint needs TS's JS API, < 6.1) and ESLint 10 (eslint-plugin-react).

---

## Runtime majors (proposed, unscheduled)

**Goal:** `@sentry/nextjs` 11.7+, framer-motion 14, openai-python 3 and SQLAlchemy 2.1.4+, each verified on its own path before production.

**Known from v1.0.18 (2026-12-01):** Sentry 11 also clears the build-time glob and minimatch advisories v1.0.18 left (every `@sentry/nextjs` 10.x pins `glob ^13.0.6`). Dependabot's #155 is that upgrade; it fails typechecking on `maxIncomingRequestBodySize` in `sentry.server.ts`, renamed `maxRequestBodySize` in 11.

**Known from the v1.0.16 research (2026-10-14):**
- **Sentry 11:** `sendDefaultPii` is gone, and an unset `dataCollection` collects everything. v1.0.16's `SENTRY_DATA_COLLECTION` carries over, plus `queues: false`. Span streaming becomes the default, so re-run the envelope smoke.
- **framer-motion 14.2:** moves x/y/scale onto a WAAPI compositor path, so it needs a Chrome visual check.
- **openai 3:** the transport becomes httpx2. That means an `httpx2.Timeout`, a rewritten outage test (respx can't see httpx2), the `httpx2`/`httpcore2` log filters, and a TLS check on Linux.
- **SQLAlchemy 2.1:** no code change, but CI never goes through Neon's pooler, so prove it against a Neon branch.
- **Previews:** they are off for every branch, so plan a one-off preview or a Neon-branch run first.
- **Partial Prefetching** (not a dependency, carried from the old v1.0.16 note): Next 16.4 asks Cache Components apps to choose, and the app sets `partialPrefetching: false`. Next 17 will force it on, so adopt it in its own slice before then: opt routes in one at a time with `export const prefetch = 'partial'`, clear the dev-overlay instant-navigation insights, and check back/forward in Chrome on `next build && next start`, since prefetching doesn't run in `next dev`.

---

## Beyond v1.0 — future ideas

Not committed. Tracked here so they don't get lost.

### Cross-platform identity expansion

The long-term play: Skill Issue is the *reputation layer for developers*, not a GitHub-only tool. Once GitHub analysis is stable in v1.0, the same deterministic-scoring + narrative architecture extends to other identity surfaces. These are major slices, each likely a `v1.X.0` family of its own.

- **GitLab Checker** — same six-bucket model, GitLab-native ingestion. Lowest-risk addition because the activity shape is closest to GitHub.
- **LinkedIn Profile Checker** — parse a LinkedIn export or public profile; score work history, role progression, endorsement signal. Different rubric, same explainability contract.
- **Resume Checker** — upload a PDF/markdown resume; score structure, signal density, stack relevance, evidence per claim. This is where the deterministic-vs-AI line gets interesting — resumes need extraction (LLM) before scoring (deterministic).

**Architecture implication for current work:** any abstractions added before v1.0 should make these extensions plausible without rewrites. In practice, that means keeping the *contract* clean (`Profile -> ScoreResult -> Report` is a generic shape), not building premature plugin systems.

### Other ideas

- **Recruiter / CTO / Career narrative modes** — originally slated for v0.6.0, dropped 2026-05-19. Roast + Mentor cover the comedic and constructive lanes; three more modes added prompt-template surface area without unlocking a distinct user need. Revisit if hiring partners or career-coach feedback explicitly asks for it post-v1.0.
- **Team Intelligence** — analyze an org's engineering identity
- **OSS Reputation Score** — public leaderboard for OSS contributors
- **Career Timeline** — animated history of a developer's growth
- **Hiring Mode** — recruiter dashboard with shortlists
- **Skill Graphs** — visualize stack expertise as a graph
- **Engineering Evolution Tracking** — month-over-month deltas → scheduled as **v1.3.0 Progress** above (in-app history, then the Progress Pulse email)
- **From the 2026-12-01 audit's brainstorm (tools for users, Shaan's choice):**
  - **Repo-by-repo checklist** — which repos have a README, tests, CI, deployment files and a licence, from data ingestion already reads; per-repo fixes.
  - **Pinned-repo advisor** — which repositories to pin, from the same per-repo signals (recruiters look at pins first).
  - **Compare two developers** — side-by-side buckets, tiers and badges.
  - **Public scoring rules page** — every signal, threshold and weight, so "explainable" can be checked.

---

## Process notes for agents

1. **Pick a slice from the current version.** Do not jump ahead.
2. **Generate a TDD sub-plan** for the slice using the `superpowers:writing-plans` skill. Save to `docs/superpowers/plans/`.
3. **Implement task by task,** keeping commits small. No co-authoring.
4. **Update logs** as you go (`CHANGELOG.md` + `docs/PROGRESS_LOG.md`).
5. **Verify exit criteria** before bumping the version.
6. **Ask before** any new MCP/plugin permission or external account.
