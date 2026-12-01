# Changelog

All notable changes to **Skill Issue** are recorded here.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Every version listed here must correspond to a slice in [`PLAN.md`](./PLAN.md) whose exit criteria have been met.

---

## [Unreleased]

## [1.2.0] — 2026-12-02

Anyone can share a report now, and you can show your tier on your GitHub profile. **No scores change.**

### Added
- **A Share button on every report, for everyone.** Copy the link, use your phone's share sheet, post it to X or LinkedIn, or open the share card. Until now you had to be signed in.
- **A README badge for your GitHub profile.** Sign in, open your own report and choose "README badge…" in the Share menu. Turn it on and paste the snippet into your profile README: it shows your tier and score, links to your report and refreshes each night. Until you turn it on, it reads only "analyze →".

### Changed
- **A revoked public link can come back.** Revoking asks first, a live link can be copied again, and creating a revoked link again restores the same address, so copies already shared work again.
- **Your public link lives in the Share menu** with everything else, instead of a row of its own. On Safari, creating it copies it too.
- **If copying fails, the link stays on screen**, ready to select and copy, until you dismiss it.
- **Deleting a shared analysis says what stops working:** its public link and, for your own profile, your README badge.

### Fixed
- **The Share menu finds your saved analysis however many you have.** Past your 20 most recent, a report's public link and badge controls went missing.
- **A shared report no longer jumps as it loads**, and offers "Share card" once, in its Share menu.

### Internal
- One database change: a flag for the opt-in badge, and an index for the badge's lookup. Each night analyses with a badge on refresh first, a run refreshes as many saved analyses as it has time for instead of 25, and it saves each one as it goes.
- The Permissions-Policy header no longer names `interest-cohort`, a retired Chrome feature that logged a warning on every page.

## [1.1.0] — 2026-12-01

Every report now says what to do next. **No scores change.**

### Added
- **A plan to the next tier, beside your score.** "Path to Principal Engineer · 8 pts" lists the quickest moves that get you there, each with its points, where you stand ("8 of 10", "1 pinned") and roughly how long it takes (a few minutes, an hour, a project), and the score they land you on. Profile settings come before changes to a repository, and those before whole projects. What only time can bring, like an older account or another year of commits, is listed separately. At the top tier the card shows what's left to earn.
- **"Not yet" in every score card.** Under the points a card earned, "Why N of M" now lists the ones it didn't, with what would earn each. A move that only counts from a higher tier says so ("unlocks at Professional Developer").
- **A header that says whose report it is:** the person's GitHub avatar, name and login, how long ago the report was made, and a link to their profile.

### Changed
- **The report opens on the person and the plan.** The search box moved to the end of the report ("Analyze another profile"), the sign-in prompt is one line in the plan card, and the box of fixed copy beside the score is gone.
- **When GitHub won't return someone's merged pull requests or reviews,** which happens for some very active accounts, the score card says so and the plan suggests nothing based on the missing numbers, rather than advising work that may already be done.

### Fixed
- **Badges keep their full tap area on phones** when they wrap onto a second row.

### Internal
- Cached reports from before this release are not reused. Shared and saved reports show the plan after their next daily refresh; until then their plan card asks for a re-analysis.

## [1.0.19] — 2026-12-01

A correctness and accessibility release. **Some scores change**: Consistency no longer drops at the start of every month.

### Changed: how scores are calculated
- **Consistency's rhythm points no longer vanish on the 1st of the month.** The rule asked for a commit in each of the last three calendar months, counting the month that had just begun, so early in every month anyone without a commit yet lost 4 points, sometimes a whole tier, until they committed again. It now asks for a commit in each of the last three 30-day periods. Because that spans about three months, an account younger than two months can no longer earn these points by committing across a month boundary. Where only part of your recent commit history could be read, a period before that point counts as met, as long as your account existed for all of it.

### Fixed
- **The report no longer shows a second score.** The tier bar, the label under the score and the share card showed your position inside your tier as a number out of 100, right beside your real score. They now say how far you are from the next tier: "2 pts to Staff Engineer".
- **The tier ladder lines up.** Each tier has its own segment with its name beneath it (on phones, your current tier's), and the line above no longer runs into the tier name on narrow screens.
- **Signing in brings you back to the page you were on** instead of the home page, so "Sign in to save this analysis" saves the analysis you were reading. Retrying after a failed sign-in no longer shows the failure message again.
- **Your history shows every saved analysis**, a page at a time, instead of only the first 20; a page number past the end takes you to the last page. Opening it while signed out now explains what it is instead of sending you home.
- **Every report has its own title** in browser tabs, history and bookmarks, and a shared report link previews with that person's name and opens their report.
- **"Copy PNG" on the share card works in Safari.** A failed image download now says the copy failed instead of copying an error.
- **The AI narrator no longer talks about a "sub-rank".** It is told the points to the next tier instead.
- **The share-card page no longer jumps while it loads** on phones.
- "1 workflow", not "1 workflows".

### Accessibility
- **Text meets WCAG AA contrast** where it fell short: the search tip, the report's ID line and the error pages.
- **Every page has one main landmark, and the score cards have real headings**, so screen-reader navigation reaches them.
- **Every button and control has a touch target of at least 44 × 44 px** (links inside paragraphs keep their text size).
- **With your system's reduced-motion setting on, decorative animation stops**, and the score ring starts at your score instead of sweeping to it.
- **The AI narrator's status text no longer pulses**, which dimmed it below readable contrast half the time.

### Internal
- The share-page revalidation webhook counts only a 2xx response as success, so a misconfigured address now shows up as a failure in the logs.
- Cached reports and AI narratives from before this release are not reused.

## [1.0.18] — 2026-12-01

A security release. New advisories against the web framework and a backend library are patched. **No scores change.**

### Security
- **Next.js 16.4.6.** Seven moderate advisories were published against Next.js in November. Two concern features this site uses: a crafted request could poison the cached outline of a report or share page, and the image optimizer, which serves GitHub avatars here, could be made to pass SVG files it should reject. The other five concern features the site doesn't use. None was rated high or critical.
- **A crafted request header can no longer tie up the backend.** A very long tracing header took quadratic time to read (opentelemetry-api 1.45.2).
- **The test environment's HTML engine is patched** (happy-dom 21), closing two high-severity advisories. It runs only in tests and never reached the site.
- **The code checker used during development is patched** (cross-spawn 7.1.2, through ESLint). Three advisories published this week, one rated critical, let crafted arguments run commands on Windows machines. It runs only on developers' machines and in the build pipeline, never on the site.

### Changed
- **Dependencies refreshed within their current major versions:** FastAPI 0.159, Starlette 1.9, SQLAlchemy 2.0.55, the backend's Sentry SDK, PostHog's browser SDK, React 19.3.1 and others.

### Internal
- **Two moderate advisories in build tools remain** (glob and minimatch); a third, in glob, is fixed by glob 13.0.7. They reach the build only through the error-tracking SDK's and the linter's current versions, and never reach the site.
- **The planned toolchain upgrades keep their names but lose their version numbers** (test toolchain; runtime majors) until they are scheduled. Next come a bug-fix and accessibility release, then features.

## [1.0.17] — 2026-10-25

A security release. New advisories against three of the libraries the site runs on, two of them rated critical, are patched. **No scores change.**

### Security
- **Next.js 16.4.3.** Next.js 16.4.0 had two critical advisories for remote code execution without authentication, one in image optimisation and one in cached functions, and a high-severity denial of service in server actions.
- **DOMPurify 3.4.17.** It arrives with the analytics library, and its HTML sanitiser had a critical bypass, a high-severity flaw and a minor one.
- **The backend's certificate bundle no longer trusts compromised certificates** (certifi 2026.10.23). The previous bundle trusted an emSign root under which eight intermediate certificates had compromised private keys, so someone holding one of those keys and sitting in the network path could have intercepted the backend's outgoing connections.
- **fast-uri 3.1.9**, used only while the site is built, fixes four lower-severity flaws.

### Internal
- **Dev-only advisories patched within current versions:** zod 4.6.7, Vite 8.3.5 and Vitest 4.1.12, used only for linting and tests. happy-dom 20 still carries one dev-only advisory; it never ships, and the v1.0.18 upgrade to happy-dom 21 replaces it.
- **The planned toolchain upgrades move to v1.0.18** (test toolchain) and **v1.0.19** (runtime majors).

## [1.0.16] — 2026-10-14

A privacy release. Error and performance reports sent to Sentry could carry more than the privacy policy allows: the session cookie, Vercel's location headers, an internal secret, OAuth values, request bodies and, on the server, the values of variables at the point of an error. This release stops all of that, and makes PostHog stop storing visitor IPs. **No scores change.**

### Security
- **Sentry receives no cookies, tokens, secrets, IP addresses, location headers, OAuth values or request bodies,** from errors or from performance traces. Both apps share one contract: a short allow-list of request headers, sensitive query values replaced with `[Filtered]`, no variable values from stack frames, and no request bodies. Tests send fake secrets through the real app and check that none arrives.
- **This release resets every signed-in session** and rotates the app's internal secrets and GitHub token, so anything captured before the fix stops working. You will need to sign in again.
- **Database errors no longer include the parameters bound to the failing statement.**

### Changed
- **PostHog stores no IP address** and records no sessions; the privacy page now lists its analytics cookie.
- **The shadcn CLI is no longer a dependency.** It carried both open security alerts (dev-only); components are added with a pinned `npx shadcn` when needed.

### Internal
- **The toolchain majors are re-planned** as v1.0.17 (TypeScript 6, Vitest 5, jest-dom 7, happy-dom 21) and v1.0.18 (Sentry SDK 11, framer-motion 14, openai 3, SQLAlchemy 2.1).
- **sentry-sdk is capped below 3,** whose defaults collect personal data.
- **A local Sentry stand-in** (`backend/tools/sentry_envelope_listener.py`) checks real servers for leaks without a real DSN.

## [1.0.15] — 2026-10-14

A release that reads your commit activity from GitHub's contribution data, across your organisations' and other people's repositories as well as your own. **Some scores change**: Consistency most of all, and a few badges move.

### Changed: how scores are calculated
- **Consistency counts the public commits GitHub credits to you, wherever they land.** Commits in your organisations' and other people's repositories now count, not only those in ten of your own; private repositories never do. Learning Trajectory's two-year check and the Long-haul badge read the same activity. If GitHub can't report it, or reports none while your own repositories show commits, scoring falls back to your most recently pushed repositories (up to five), says which ones it counted, and still checks the year before for Learning Trajectory.
- **The repositories you work on get inspected first.** README, tests, CI, deployment files, dependency manifests and your languages come from your 20 most recently pushed repositories, rather than the ones most recently starred or otherwise updated. This is why the Polyglot badge can change.
- **Evidence says when a count is partial.** A commit-day count that couldn't read a busy repository's whole year says "at least", and for accounts with more than 100 repositories the README row says which repositories it covered.

### Changed: reliability and operations
- **Fewer GitHub requests for larger accounts:** analyses of accounts with more than six repositories make a few fewer.
- **A fallback in commit activity now raises an alert** instead of going unnoticed.
- **Dependencies refreshed within their current major versions:** Next.js 16.4, FastAPI 0.143, Pydantic 2.14, Starlette 1.8, both Sentry SDKs and others. Link prefetching keeps its current behaviour.

### Internal
- The planned major upgrades (TypeScript 6, Vitest 5, jest-dom 7, Sentry SDK 11, framer-motion 13, openai 3, SQLAlchemy 2.1) move to v1.0.16.
- Backend tests now fail on any GitHub query they don't mock, even when the code under test recovers from the failure.

## [1.0.14] — 2026-10-13

A release from a full review of how scores are calculated, checked against how developers actually work in 2026. **Many scores change**, most of them by a few points. Saved analyses pick up the new rules at their next refresh.

### Changed: how scores are calculated
- **Open-source credit counts only pull requests merged into other people's repositories.** Every merged pull request used to count, including ones into your own repositories, so merging your own work looked like open-source contribution and could earn the OSS Contributor and PR Master badges. Pull requests into private repositories never count.
- **Recruiter Signal now measures what a hiring manager sees first on your profile:** a written profile README (3 points), three or more pinned repositories (3), a bio (2), a website or "available for hire" (2), a project with more than 50 stars (3), and GitHub recognition such as GitHub Star, Sponsors or the Developer Program (2). GitHub's untouched starter README doesn't count.
- **Consistency is judged on the last year only.** The quiet stretch before your first commit in that year now counts as a gap, so one recent commit no longer reads as a steady rhythm. A gap older than a year no longer costs you points, and accounts younger than a year are judged from the day they were created. If you commit so often that the latest 100 commits we read from a repository don't reach back a full year, the stretch before them isn't counted as a gap.
- **CI detection is stricter and broader.** A `.github` folder counts only when it holds GitHub Actions workflows, since it often holds nothing but funding links or issue templates. Forgejo and Gitea workflows, Woodpecker, Drone, Buildkite, AppVeyor, Semaphore, Codemagic, Bitrise, Google Cloud Build, AWS CodeBuild, Tekton and TeamCity now count.
- **Test detection recognises modern setups:** Vitest, Jest, Playwright, Cypress, Mocha, pytest, PHPUnit, RSpec, Dart, Go test files and .NET test projects. A `.env.test` file no longer counts as a test suite.
- **Deployment detection is up to date:** `compose.yaml`, `vercel.ts`, Cloudflare's `wrangler.jsonc`, Railway, Firebase, Amplify, SST, AWS SAM, CDK and CodeDeploy, Pulumi, Terraform, Helm, Kustomize, Kamal and more.
- **36 more statically typed languages earn the typed-language signal**, including Dart, Scala, Haskell, Zig, OCaml, F#, Elm and Gleam.
- **A pinned repository is no longer mistaken for a deployed one.**
- **Licence and README checks no longer penalise large portfolios.** The licence check read only your ten most recently updated repositories but compared them with all of them, so past twenty repositories it could never pass; the README check had the same flaw past forty. Licences are now read for every repository we list (your 100 most recently updated), and README coverage is judged on the twenty we look inside. The evidence says which repositories each check covered.
- **Learning Trajectory looks for older commits before deciding you weren't active the year before.** Very active developers whose latest 100 commits per repository all fell inside the last year used to lose the two-year-activity points.

### Added
- **Every score card shows its evidence.** "Why N of M" opens the list of signals behind a score and the points each one earned.
- **Three new pieces of evidence** (they add no points): how detailed your READMEs are, which dependency manifests your projects declare, and how specific your commit messages are. Commit messages are judged by git's own guidance: a short, specific subject line, not a long one.
- **A failed sign-in brings you back to the site with a message** instead of leaving you on an error page.

### Fixed
- **Fresh analyses take roughly half as long.** GitHub data is now fetched in parallel, and about 30 redundant GitHub requests per high-tier analysis are gone.
- **A moment of GitHub rate-limiting no longer leaves a wrongly low score for six hours.** The analysis now says GitHub is busy instead of scoring repositories as if they had no README, tests or CI, or you as if you had no open-source contributions.
- **A moment of GitHub trouble no longer blocks a profile for 15 minutes.** When GitHub sent an error in place of an answer, it was kept and replayed to every analysis of that profile until it expired.
- **One unavailable repository no longer breaks the whole analysis**, whether it was taken down or blocked, and neither does an empty profile-README repository.
- **Refreshing an analysis from your history now shows the new score.**
- **Deeper checks for higher tiers return a clear "busy" response** when they hit GitHub's limits, instead of a server error. An analysis that reaches its own request limit now stops too, instead of finishing with some checks quietly skipped.
- **Your history records how long an analysis really took**, and viewing the same report again no longer stores another copy of it or moves it to the top of your Recent list. A fresh analysis or a refresh still does.

### Security
- **Text you write on your profile can no longer steer the AI narrator.** The website and bio fields reach it only as a hostname, or as the fact that a bio exists, and dependency manifests only as known file names, never as a name a repository owner chose.
- **Closed new Next.js advisories** by moving to Next.js 16.3.8, along with patched versions of two dependencies it pulls in.

### Changed: reliability and operations
- **The AI narrator gives up on an unresponsive provider within about a minute** (a 30-second wait, retried once), instead of holding the page for up to half an hour.
- **An AI narrator outage raises one alert carrying the provider's error**, instead of up to three separate ones.
- **Server-side error reports name the release they came from.**
- **Analyses no longer hold a database connection while they wait on GitHub**, including with an expired sign-in cookie and during a forced refresh.
- **Retrying an analysis reuses the commit history GitHub already sent** for a few minutes, instead of requesting all of it again.

### Internal
- The planned major upgrades (TypeScript 6, Vitest 5, jest-dom 7, Sentry SDK 11, framer-motion 13, openai 3, SQLAlchemy 2.1) move to v1.0.15.

## [1.0.13] — 2026-09-30

A maintenance release from a full review of the project. It closes two critical security advisories, gets the build pipeline merging again, and fixes a set of quiet reliability bugs. How scores are calculated has not changed.

### Security
- **Closed two critical Next.js vulnerabilities** by moving to Next.js 16.3.7. Both allowed remote code execution on affected hosts: one through the image optimizer when handling AVIF files, one on Windows servers. Dependency audits now report zero known vulnerabilities, in production and development dependencies alike.
- **The build pipeline blocks high-severity advisories again.** It had been lowered to block only critical ones in July, while Next.js had no patched release, and was never raised back.

### Fixed
- **Fixed a timing issue that could make a fresh sign-in look signed out.** The server confirmed the sign-in before it had finished saving it, so the page could ask "who am I?" a moment too early. The same issue could make a newly saved analysis look unsaved, or bring a deleted one back on refresh. Every change is now saved before the server answers.
- **Refresh on your history page now fetches fresh data from GitHub.** It was rebuilding the analysis from GitHub responses cached up to an hour earlier, so recent work often did not show up.
- **Revoking a share link now tells you if it failed.** A failed revoke used to say "Share revoked" while the link stayed public. A failed share or a failed delete now says so too, instead of silently doing nothing.
- **Several people analyzing the same profile at once no longer repeat the same work.** Each request after the first re-ran the whole analysis instead of reusing the result it had just waited for.
- **Analyses no longer stall for 25 seconds when the cache service is down.** They carry on without it straight away.
- **Leaving a page while the AI narrator is still writing gives you that narrative back** from your daily allowance in the common case, not only sometimes.
- **The daily refresh of saved analyses now stops when GitHub's rate limit is reached**, instead of retrying every remaining profile with a spent token. It also records deleted accounts and organizations correctly.
- **The refresh limit on your history page stays in force during a cache outage.** It had been lifted entirely in that case.

### Changed
- **Server logs are structured again.** Every line carries its severity, its source, and a request ID that links it to the matching error reports, and routine lines for every outgoing request no longer drown out the rest.
- **The health endpoint answers HEAD requests**, which uptime monitors commonly send.
- **Error reports from the site now name the release they came from.** Two known sources of noise, an email link scanner and an injected browser script, are filtered out, which also stops them using up the session-replay allowance.
- **The AI narrator's daily limit now defaults to 55**, matching production and the provider's free tier, so losing one setting can no longer raise it silently.

### Internal
- Dependencies refreshed within their current major versions: Next.js 16.3.7, React 19.3, FastAPI 0.142, Starlette 1.7, sentry-sdk 2.71, uvicorn 0.54 and more. Major upgrades (TypeScript 6, Vitest 5, jest-dom 7, Sentry SDK 11, framer-motion 13, openai 3, SQLAlchemy 2.1) are planned separately as v1.0.14.
- The backend's generated `requirements.txt` is no longer committed. CI exports it from the lockfile for its security audit; Dependabot's backend updates had been failing on it every time.
- Dependabot ignores the major versions that cannot merge yet (ESLint 10 and TypeScript 7 are blocked upstream). Node is pinned to 24.x, and an unused accessibility CLI that downloaded a browser driver on every deploy is gone.

## [1.0.12] — 2026-08-25

### Added
- **A degraded narrator now raises an alert instead of waiting to be noticed.** When the AI narrator falls back to stand-in text because the provider failed, that is now reported as its own distinct, single grouped issue in Sentry — the signal that was missing when the model retirement in August went unnoticed for three days behind green health checks. Hitting the daily cap is deliberately *not* alerted: it is expected behaviour, and paging on it would make the alert that matters easy to ignore.

### Changed
- **The daily ceiling on AI narratives is 55, down from 500.** The replacement model's free tier allows 200,000 tokens a day and one narrative costs roughly 3,200, so the real ceiling is about 61 — 500 was a number the app could never reach. Setting our own limit just under the provider's means you get an honest "daily cap reached" message instead of an unexplained upstream failure.

### Fixed
- **AI roasts and mentor notes work again.** Groq retired `llama-3.3-70b-versatile`, the model the narrator ran on, on 16 August 2026. Every narrative request had been failing since. Because the narrator is built to degrade quietly rather than error, nothing looked broken — the site simply served its pre-written stand-in text behind an "AI narrator offline" badge for three days. The narrator now runs on Groq's `openai/gpt-oss-120b`.
- **Roasts and mentor notes are no longer cut off mid-sentence.** The replacement model thinks before it answers, and that thinking is paid for out of the same word allowance as the reply. The allowance had been set for the old model, which did no thinking, so almost all of it was spent before the visible text began — mentor notes were stopping after two sentences, mid-number. The allowance is more than doubled, and is now adjustable without a code change.
- **The narrator now spends its allowance on writing instead of thinking.** Raising the allowance treated the symptom; the model was still spending two-thirds of it thinking before writing a word. Measured against the live model: 386 tokens of thinking to 186 of visible text. Turning the thinking effort down to its lowest setting cuts that to 12 tokens and leaves the rest for prose — so a roast can no longer be squeezed out by its own preamble. Adjustable via `NARRATIVE_REASONING_EFFORT`, and ignored by models that don't think, so the OpenAI path is unaffected.
- **A roast that comes back blank now says so and offers a retry.** If the narrator returned nothing at all, the card rendered as an empty box with no message, no error, and no way forward. Worse, that empty result was written to the cache and served back for the next 24 hours, so a single blip left one profile permanently blank. Empty results are no longer cached, are no longer treated as a cache hit when an older one is found, and now fall back to the stand-in text.
- **Asterisks no longer show up around words in roasts and mentor notes.** The narrator had begun emphasising words in Markdown, but the card renders text exactly as written and has no Markdown reader, so `**like this**` reached the page as literal asterisks. Both voices are now told to write plain text, and any markup that slips through anyway is unwrapped before it is displayed.
- **A narrative cut short now ends on a finished sentence.** When the model does run out of allowance mid-sentence, the backend now says so on the way out, and the card trims the dangling fragment instead of showing it. A cut-short narrative is also no longer cached, so the next visit gets a fresh, complete one.
- **The "upstream hiccup" notice no longer leaks into the text of a roast.** The stand-in text carries a bracketed header that the card is supposed to strip and replace with an "AI narrator offline" badge. Only the daily-cap wording was ever recognised, so on the other path — a provider error — readers saw the raw `[AI narrator offline — upstream hiccup]` marker sitting inside their roast with no badge to explain it.
- **Running a database migration no longer silences the application's logs.** Alembic loads its logging config with a setting that switches off every logger already running in the process. Any process that migrated and then kept working went quiet, and in the test suite it made log assertions stop seeing anything for the rest of the run — which is how three tests came to fail only when run after the migration test.

### Internal
- **72 tests that ran nowhere now run on every push.** Every test needing a database was skipped locally *and* deliberately excluded from CI as too expensive, so the auth, session, share, refresh and delete paths — the most security-sensitive code in the backend — had no automated verification at all. CI now starts a throwaway Postgres, which is free on GitHub's runners and adds about two minutes. Turning them on found **eleven** already-broken tests, some broken for several releases: four queried session rows by the raw cookie value after v1.0.8 changed storage to a hash (two of those had been passing for the wrong reason and verifying nothing), two compared against a real GitHub token read from the developer's own `.env` instead of the fixture value, one had not been updated when the narrative streamer changed shape back in v0.8.4, one asserted on a stale in-memory object rather than the database, and three were collateral from the Alembic logging bug above. Every one is now fixed, and the whole suite is green with a database attached.
- Every document that named the retired model is corrected, and each now records the free-tier limits it was checked against, so the next retirement is easier to spot. `NARRATIVE_MODEL` and `NARRATIVE_DAILY_LIMIT` were also un-marked as secrets in deployment config — a model id is not a credential, and hiding it made this outage slower to diagnose.
- `backend/README.md` had claimed the code's default model was the Groq one. It is `gpt-4o`, which only resolves on the OpenAI path; production always set the model explicitly. The claim is corrected rather than the code, since changing the default would have broken the OpenAI path instead.

### Security
- **Seven frontend advisories cleared by moving to Next 16.3.2** (four in `postcss`, one in `sharp`, one in `nanoid`, all reached through Next itself, plus one in a transitive `dompurify`). `npm audit` now reports zero, for production and development dependencies alike. The backend audit was already clean.
- **`cryptography` 49.0.0 → 50.0.0** ([CVE-2026-69247](https://github.com/advisories/GHSA-g6cj-pr64-35w5)) and **`h2` 4.4.0 → 4.4.1** ([CVE-2026-71554](https://github.com/advisories/GHSA-6hr6-w5qg-qmwg)). Neither appears reachable from this application — nothing here decrypts attacker-supplied PKCS#7 `EnvelopedData`, and the h2 issue needs an HTTP/2-to-1.1 downgrade path — but both are rated critical and the dependency audit blocks on that rating regardless.

## [1.0.11] — 2026-07-31

Navigation-state bug sweep. Enabling Cache Components back in v0.8.6 changed how the app behaves when you leave a page and come back — several things quietly stopped resetting that used to. Reported as "the roast doubled"; the same root cause turned out to be behind four separate problems.

### Fixed
- **The AI roast no longer repeats itself after using the browser back button.** Leaving a report and returning to it appended a second complete copy of the narrative under the first — a third trip added a third copy, and so on. The report now shows the narrative exactly once no matter how you navigate to it, and returning to a report you already generated no longer re-requests it.
- **A newly saved analysis now shows up in your history immediately.** If you had already opened your history page in that browsing session, saving an analysis and going back to the history left it missing from the list until a hard reload. The same applied in reverse to an analysis deleted elsewhere.
- **Badge evidence popups are now announced as buttons by screen readers.** They were reaching assistive technology as unlabelled text, so the evidence behind each badge was effectively unreachable without a mouse or touchscreen.
- **Removed a browser-side error that React warns can cause an infinite render loop.** It came from how the signed-in state was read on first paint, and had been treated as harmless log noise.
- **Returning to a report no longer counts as a brand-new analysis** in product analytics. Each analysis is now reported once, so the usage numbers reflect real analyses rather than back-and-forward navigation.

### Internal
- A scoring test measured a 90-day activity window against dates hardcoded in its test data, so the build broke on a calendar date rather than on a code change. The dates are now anchored relative to the moment the test runs.
- The backend's package version had been left seven releases behind the version the service actually reports. It is corrected, and a check now fails the build if the two disagree — the same guard the frontend has had since v1.0.7.
- The internal list of "expected" browser console messages was audited: three of its four entries were real bugs rather than noise. The list is rewritten, and the two fixes are above.
- Preview deployments are disabled by listing branch prefixes, and `release/` had been left off the list, so release branches were building previews nobody wanted. Added, along with the other prefixes in use.
- Merging several pull requests in quick succession cancelled each previous merge's build check, leaving those commits without a recorded pass. Builds on the main branch are no longer cancelled this way.

## [1.0.10] — 2026-07-28

Internal CI hardening and a dependency refresh. No user-facing change.

### Changed
- **The build now fails immediately if the backend's dependency files disagree with each other.** These three files must stay in step, and one is generated from another; previously a mismatch was only noticed if it happened to break something else downstream. It is now checked directly on every pull request.
- **Dependencies brought up to date** — 25 backend packages and 10 frontend packages, plus the CI action versions. Nothing changes in how the app behaves; this clears a backlog of pending security advisories in libraries the project depends on.

### Security
- Cleared 9 outstanding dependency advisories. The ones that remain are either not shipped to users at all (development-only tooling) or are waiting on an upstream release that does not exist yet — both categories are documented in `docs/DEPLOY.md` rather than left unexplained.

## [1.0.9] — 2026-07-28

CI reliability — a dependency-advisory outage no longer blocks all work.

### Fixed
- **A dependency-advisory service outage no longer blocks every pull request.** The security audit step previously couldn't tell "the advisory service is down" from "your dependencies are vulnerable" — both look identical from the outside — so an npm registry incident on 2026-07-26 turned every pull request red, including documentation-only ones. The check now recognises the difference: it retries, and if the service is genuinely unreachable it records a clearly-marked warning instead of failing. Real vulnerabilities still block the build exactly as before, and any failure it can't positively identify as a service outage still fails loudly rather than passing quietly.

## [1.0.8] — 2026-07-26

Auth & endpoint hardening (the deferred tail of the security audit).

### Security
- **Login sessions are now stored hashed**, so a database-only compromise can't be used to hijack a signed-in session. (Existing sessions simply prompt a fresh sign-in.)
- **Account actions (saving, sharing, unsharing, refreshing) now reject requests from an untrusted origin**, an extra layer against cross-site request forgery on top of the existing same-site cookie protection.
- **Published a security disclosure channel** at `/.well-known/security.txt` and added a pull-request check that flags newly introduced vulnerable dependencies before merge.
- Tightened the Content-Security-Policy so it can be promoted to enforcing in a future release.

## [1.0.7] — 2026-07-25

Housekeeping + low-severity hardening.

### Fixed
- **The version shown on the site now matches the actual release.** The footer/report version had been stuck at v1.0.3 through several releases because it was a separate hardcoded value; it's now bumped and guarded by a test so it can't silently drift again.
- **A dropped AI-narrative stream now shows an error** instead of silently appearing "finished" — the stream ends with an explicit completion signal, so a real connection drop is reported honestly.

### Security
- **Secrets can no longer leak into test/CI logs** — sensitive configuration values are hidden from diagnostic output.
- **A misconfigured wildcard CORS origin is now refused at startup** (it would otherwise expose authenticated endpoints cross-origin).
- **The scheduled-refresh job no longer echoes a who-analyzed-whom map in its response**, keeping that out of request logs.
- Minor input-handling hardening: README size cap, bounded commit-message parsing, and consistent URL-encoding of usernames.

## [1.0.6] — 2026-07-24

Ingest hardening follow-up — a circuit breaker for the shared GitHub API budget.

### Security
- **When the shared GitHub API budget runs low, new anonymous analyses are briefly turned away with a "service busy" message** instead of letting the budget hit zero and failing every anonymous analysis. Signed-in users (who use their own GitHub connection) are unaffected.

## [1.0.5] — 2026-07-24

Ingest hardening slice (audit Workstream C) — bounds how much work one analysis can trigger, so a trickle of traffic can't exhaust shared resources. No visible feature changes.

### Security
- **Each profile analysis now has a hard ceiling on how many GitHub API calls it can make**, so a single request can't run away with the shared API budget.
- **Analyses that stall now time out cleanly** instead of holding a server worker open, and rate-limit backoff is capped rather than unbounded.
- **The AI daily budget is refunded when a visitor closes the page mid-generation**, so abandoned requests no longer eat into everyone's allowance.
- **Link-preview (Open Graph) image requests are now rate-limited like a normal analysis**, closing an unauthenticated amplification path.
- **Hardened the internal request-coalescing lock** so concurrent requests for the same profile can't trigger duplicate work.

## [1.0.4] — 2026-07-24

Security & cost-control hardening slice, from a full security audit of the platform. No visible feature changes — everything here makes the service harder to abuse and cheaper to run under load.

### Changed
- **AI narratives now have a per-visitor daily allowance.** A single heavy user (or a script) can no longer burn through the day's AI generation for everyone — each visitor and each signed-in account gets its own daily budget on top of a global ceiling, and signed-in users get a larger allowance.

### Security
- **Rate limiting and the AI spend cap now fail *closed*.** If the cache layer is unreachable, the service falls back to conservative in-process limits instead of removing all limits.
- **Anonymous analysis is always rate-limited** now, even in a deployment that hasn't set the internal proxy secret — a conservative backstop replaces the previous "skip".
- **The visitor's IP is read from the platform's spoof-proof header**, so per-IP limits can't be evaded by forging a header.
- **Internal request secrets and visitor IP addresses are stripped from error reports** before they reach our error-tracking service.
- **A corrupted or key-rotated login session now prompts a clean re-login** instead of returning a server error.
- **Continuous-integration runs with least-privilege permissions**, and the example environment file no longer ships an insecure cookie default.

## [1.0.3] — 2026-07-18

Hotfix — `/analyze/{username}` no longer fails for hyper-active GitHub accounts whose contribution data trips GitHub's GraphQL query-cost limit.

### Fixed
- **Analyzing very active developers works again.** For accounts with an enormous volume of PR reviews (e.g. `antfu`), GitHub's GraphQL API rejects our `contributionsCollection` queries with `RESOURCE_LIMITS_EXCEEDED`, and the backend turned that into a 500. The fix spans both places those queries run: the GitHub client now keeps GitHub's *partial* responses (data returned alongside a single per-field error) instead of discarding the whole thing; the expensive PR-review count in ingestion is fetched in its own isolated query (so the merged-PR count and account badges still come through, only the review count degrades to 0); and the scoring engine's review-depth and cross-repo contribution signals now null-guard the same partial data and degrade to "no signal" instead of crashing. (Sentry `SKILL-ISSUE-BACKEND-4`.)

## [1.0.2] — 2026-07-13

Security & hardening slice — a full audit of the repo + Vercel and its remediation. (v1.0.1 was the operational launch-ops milestone — the skillissue.tech domain cutover, tracked in `docs/LAUNCH.md` — and did not ship as a separate code release.)

### Added
- **A brand mark in the header.** Every page now carries the Skill Issue logo — a score-ring "S" matching the report-page score gauge — plus the wordmark in the top-left, linking home.
- **A new favicon and Apple touch icon** built from the same score-ring motif, so the browser-tab icon finally matches the site instead of the old generic placeholder.

### Changed
- **The homepage 100 / 6 / 0 stats now read at full strength** instead of half-dimmed, so "0 hallucinations" lands as the trust signal it's meant to be.
- **The report page's save/share controls and the "analyze another" search box now share one row on desktop** — share actions on the left, search on the right — instead of stacking as two full-width rows with dead space beside the search box. Below 1024px they still stack, so tablets and phones are unchanged.

### Fixed
- **Saved analyses refresh on schedule again.** The nightly refresh job silently failed on every run — it rejected the scheduler's request method and never executed — so saved profiles went stale until a manual re-analyze. It now runs as intended, and has more headroom to finish large batches.
- **Example-profile photos fall back to the person's initial** when GitHub's avatar fails to load, instead of showing a broken-image icon.

### Security
- **Stronger HTTP security headers** — HSTS now covers subdomains and is preload-eligible, and the Content-Security-Policy no longer allows `unsafe-eval`.
- **Patched known CVEs in backend dependencies** — Starlette (4 advisories), FastAPI, cryptography, joserfc (JWT), and pydantic-settings upgraded to fixed versions. All tests pass on the new stack.
- **Updated web dependencies to clear known npm security advisories** (transitive packages only — no behavior change).

---

## [1.0.0] — 2026-05-29

First stable release. Caps the v0.9.x beta-hardening line with launch polish.

### Added
- **Rich link previews for the homepage.** Sharing the site now renders a branded Open Graph / Twitter card (image, title, description).
- **The search box is focused on arrival** (desktop), so you can type a username immediately.
- **Analyze another profile without leaving a report** — a search box now lives on the report page.

### Changed
- Removed unused starter assets.

### Fixed
- **Mentor-mode advice no longer shows raw field names** (e.g. `engineering_maturity`) — it reads in plain English.
- **Tighter spacing at the top of the mobile landing page.**
- **The creator scorecard no longer overflows horizontally on mobile.**

---

## [0.9.8] — 2026-05-29

### Added
- **Launch landing sections.** Beneath the hero: a "see it in action" row of example profiles linking to live reports, a "how it works" methodology section, and a "Star on GitHub" call-to-action.

---

## [0.9.7] — 2026-05-28

### Added
- **Privacy Policy and Terms of Service.** Plain-language legal pages at `/privacy` and `/terms`, linked from a new site-wide footer.

---

## [0.9.6] — 2026-05-28

### Added
- **Load-test harness** (`backend/loadtest/`) — a reusable open-loop load tester for the backend warm `/analyze` path, reporting latency percentiles, error rate, and achieved throughput against pass/fail thresholds. Includes a runbook for a local 100 RPS warm-cache run and for pointing at a deployed target.

---

## [0.9.5] — 2026-05-28

### Security
- **Full pre-launch security review — no high or critical findings.** Authorization (ownership checks on every mutation), session encryption, OAuth CSRF protection, SQL-injection safety, output escaping, and SSRF protection on user-supplied input were all verified sound.

### Changed
- **Tightened the GitHub sign-in permission to read-only.** Sign-in previously requested a scope that technically allowed writing to your public repositories; it now requests read-only access only, since Skill Issue exclusively reads public data. (Existing sessions are unaffected; the narrower permission applies on next sign-in.)
- **Added HTTP security headers** (`X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`) plus a report-only Content-Security-Policy as a baseline for hardening before public launch.

---

## [0.9.4] — 2026-05-28

### Changed
- **Database connection pool size is now configurable** via the `DB_POOL_SIZE` and `DB_MAX_OVERFLOW` environment variables (defaults unchanged at 5 each), so it can be tuned in production without a redeploy. Telemetry showed no connection-pool pressure at current scale, so this ships the capability without changing the running defaults.

### Fixed
- **Search button no longer sticks on a spinner after pressing browser Back.** Returning to the landing page from a report could leave the analyze button spinning and its input disabled. The v0.9.3 attempt fixed the wrong mechanism; this is the real fix.

---

## [0.9.3] — 2026-05-28

### Added
- **Delete saved analyses.** Each card on your history page (`/me`) now has a ✕ to remove an analysis, with a brief **Undo** in case you change your mind.
- **Creator flair.** The project's creator account gets a distinguished golden scorecard (gold ring, chips, and badges) and a "CREATOR · SKILL ISSUE" tag — on the report page and the shareable card, so the person who built Skill Issue is recognizable on their own report.

### Fixed
- **Stuck search spinner.** After analyzing a profile and pressing the browser Back button, the landing-page search button could stay stuck spinning (and the input disabled). It now resets correctly when the page is restored.

---

## [0.9.2] — 2026-05-27

### Added
- **Rate limiting on analysis and narrative requests.** Anonymous visitors are limited per IP; signed-in users get a higher per-account limit (they analyze with their own GitHub token). Exceeding a limit returns a clear, on-voice "slow down" page with a retry hint instead of a generic error. Defaults: 20 analyses / 30 narratives per hour for anonymous visitors, 60 / 90 for signed-in users — all tunable via env vars without a redeploy.

### Changed
- The internal rate-limit counter is now keyed by a generic subject (`user:<id>` or `ip:<addr>`), shared across the force-refresh, analyze, and narrative limits.

### Notes
- New env var `INTERNAL_PROXY_SECRET` (set the same value on the frontend and backend) lets the site attribute analysis requests to the real visitor IP rather than the server's. Until it's set, anonymous analysis is **not** IP-limited — so real visitors are never throttled by mistake — while narrative and signed-in limits stay active.
- All cache layers remain fail-open: if Redis is unavailable, requests are allowed rather than blocked.

---

## [0.9.1] — 2026-05-27

### Fixed
- **`/me/analyses` N+1 query.** The list endpoint was issuing one `SELECT AnalysisRun` per row inside the serializer loop (21 round-trips per 20-row page). `list_user_analyses` already JOINed `AnalysisRun` via `latest_run_id` but was discarding the join result; it now returns `tuple[list[tuple[Analysis, AnalysisRun | None]], int]` so the route consumes the joined row directly. Net: 1 query per page instead of 1+N. No JSON contract change.

### Added
- **`REPORT_SCHEMA_VERSION` constant** in `app/cache/keys.py`. Layer A Report cache keys now carry a per-namespace version prefix: composed key shape is `si:v1:report:v1:<lowercased-username>`. Bumping `REPORT_SCHEMA_VERSION` on future `Report`-shape changes invalidates only the report namespace — no more silent ~6h of cross-namespace Pydantic validation warnings on every schema bump, and no need to bump global `KEY_PREFIX` (which would nuke GH/narrative/lock/budget caches too).

### Notes
- Existing `si:v1:report:<username>` keys orphan in Upstash until their 6h TTL expires. No manual cache purge needed; the new keys win on first request, and old keys GC at TTL with bounded memory cost.
- The `Analysis` model is unchanged. The N+1 fix is purely at the persistence/router layer; no new relationship, no new query path.

---

## [0.9.0] — 2026-05-26

### Added
- **Bounded GitHub fan-out in `ingest_profile`.** A new per-call `asyncio.Semaphore(settings.gh_ingest_concurrency)` (default 8) wraps both `asyncio.gather` blocks — the up-to-20 root-contents enrichment and the up-to-10 commit-history fetch. A single analysis can no longer burst past GitHub's secondary rate-limit threshold, and anonymous-token sharing scales to more analyses/hr before the 5000/hr ceiling bites. Sequential `list_languages` loop is intentionally untouched (already bounded by construction; parallelizing it would *increase* peak concurrent for the same cost). Opens the v0.9.x Beta hardening family.
- **`GH_INGEST_CONCURRENCY` env var** (optional, default `8`). Tune in prod without redeploy: raise if Layer A cache hit-rate is high and you want lower analysis latency; lower if you're hitting 403s. Backend env only.

### Tests
- 2 new in `tests/test_ingestion.py` against a `FakeGitHubClient` that records max in-flight calls across a 50-repo synthetic profile. Default-cap test asserts `max_in_flight ≤ 8`; override-cap test (`Settings(gh_ingest_concurrency=2)` via monkeypatch) asserts `max_in_flight ≤ 2`. Suite: 261 → 263 non-DB-fixture pass.

### Notes
- This is the first slice of the v0.9.x Beta hardening family. Decomposed 2026-05-26 into: bounded fan-out (this) → `/me/analyses` N+1 + Layer A cache schema version → DB pool tune → rate limiting + abuse heuristics → security review + load test → legal docs. Each slice is shippable in isolation.
- Tail latency on heavy profiles increases by ~500ms on a cold cache (3 batches of 8 instead of 1 batch of 20). Layer A's 6h Report cache absorbs this cost — first hit per user pays it once, subsequent hits are sub-200ms. RUM via PostHog (v0.8.0) will surface real-user impact post-deploy.
- `_gated` uses Python 3.12 PEP 695 generic syntax (`async def _gated[T](sem, coro)`) instead of legacy `TypeVar` — eliminates one import + satisfies ruff `UP047`.

---

## [0.8.7] — 2026-05-26

### Changed
- **Root project configuration migrated from `vercel.json` to typed `vercel.ts`.** Uses `@vercel/config/v1`'s `VercelConfig` type so a typo in `experimentalServices`, `crons`, or `git.deploymentEnabled` is caught at typecheck time instead of at deploy time. No behavioral change — same two services (`frontend` Next.js, `backend` FastAPI), same nightly cron at `03:00 UTC`, same branch-deploy filter blocking `feat/*`, `fix/*`, `chore/*`, `docs/*`, `ops/*`, `style/*`, `refactor/*`, `test/*` from auto-deploying. Tracks Vercel's 2026-02-27 recommended config form.

### Added
- **Root `package.json`** (`private: true`) holding `@vercel/config` and `typescript` as devDeps. Lets Vercel resolve the typed config at build time and lets local/CI `tsc` typecheck `vercel.ts` standalone.
- **Root `tsconfig.json`** scoped to `vercel.ts` only — no JSX, no DOM lib, no project references. Independent of the frontend's tsconfig.
- **CI job** `Config (vercel.ts typecheck)` in `.github/workflows/ci.yml` runs `npm ci` + `npx tsc --noEmit -p .` so config regressions fail pre-merge.

### Removed
- **Root `vercel.json`.** Replaced by `vercel.ts`. (`backend/vercel.json` is unchanged — per-function static config has no logic to type.)

### Notes
- `@vercel/config@0.5.0` already types `experimentalServices` on `VercelConfig` — the spec's planned file-local intersection-type fallback was not needed. Migration shipped as a clean `export const config: VercelConfig = { … }` literal.
- `npm audit` reports three high-severity advisories in `@vercel/config`'s transitive `path-to-regexp` via `@vercel/routing-utils`. Runtime blast radius is zero — `@vercel/config` is a devDep that only executes inside Vercel's build pipeline parsing our static config; `npm audit --omit=dev` reports clean. `npm audit fix --force` would downgrade to `0.0.32` (two minors back) — accepting the advisory until Vercel publishes a patched upstream.

---

## [0.8.6] — 2026-05-25

### Added
- **`/share/[slug]` Partial Prerendering via Next 16 Cache Components.** Public share pages now serve from a per-slug cache tagged `share:<slug>`. Backend share-toggle endpoints (`POST /analyses/{id}/share` and `DELETE /analyses/{id}/share`) schedule a fire-and-forget webhook to a new frontend route `POST /api/revalidate`, which calls `revalidateTag(tag, { expire: 0 })` for immediate invalidation. A revoked slug 404s on the next request — no stale window. Closes v0.7.1's deferred share-page caching.
- **Backend `app/share/webhook.py::revalidate_share_slug(slug)`** — fire-and-forget POST to `${FRONTEND_BASE_URL}/api/revalidate` with `X-Revalidate-Secret` header and `{tag: "share:<slug>"}` body. 5s timeout. All failures (4xx, timeout, network) logged + swallowed — never blocks the toggle's HTTP response. Reads through `settings_module.settings` so test reassignment is observed at call time.
- **Backend `share_analysis` + `revoke_share` schedule the webhook via FastAPI `BackgroundTasks`** so it fires after the response is sent. Empty-removed-slug case (already-revoked) intentionally skips scheduling.
- **`revoke_share_slug` now returns the removed slug `str`** (was `None`) so the caller can pass it to the webhook. Empty string when nothing was shared.
- **Frontend `POST /api/revalidate` route.** Constant-time `crypto.timingSafeEqual` against `process.env.REVALIDATE_SECRET`. Tag regex `^share:[A-Za-z0-9_-]{1,64}$` prevents the endpoint from being a generic revalidation gadget even if the secret leaks. Returns 401 on missing/wrong secret, 400 on bad tag, 204 on success.
- **`next.config.ts` enables `cacheComponents: true`** — required for `'use cache'` directive support and PPR.
- **`og-card-data.ts::fetchSharedPayload(slug)`** — `'use cache'` + `cacheTag(\`share:${slug}\`)` + `cacheLife({ revalidate: 3600 })`. 3600s fallback bounds staleness if the webhook ever silently fails. `fetchReportForSlug` now delegates to this so the OG image route (`/share/[slug]/opengraph-image.tsx`) automatically shares the same cache + invalidation as the page.
- **Two new env vars:** `FRONTEND_BASE_URL` (backend only) and `REVALIDATE_SECRET` (both sides; constant-time compared). Either unset → graceful degradation: the 3600s `cacheLife` absorbs the gap.

### Changed
- **`/share/[slug]/page.tsx` migrates from `force-dynamic` to PPR.** The data fetch lives in a `<Suspense>`-wrapped child component (`SharedContent`); `await params` happens inside that boundary so the page shell prerenders cleanly. Build output confirms `◐ Partial Prerender` treatment. A new `SharedSkeleton` provides the suspense fallback.
- **`/me/page.tsx` and `/u/[username]/card/page.tsx` drop `force-dynamic`** — incompatible with `cacheComponents: true`. Both pages remain auto-dynamic via existing `cookies()` / `params` consumption; no behavior change.
- **`tests/test/setup.ts` stubs `next/cache`** (`cacheTag` / `cacheLife` / `revalidateTag`) as no-ops in vitest — they throw outside the Next runtime when `cacheComponents` is enabled.

### Tests
- 5 backend webhook tests via respx (`tests/share/test_webhook.py`): unconfigured no-op, happy path request shape, 4xx swallow, timeout swallow, tag prefix guarantee.
- 1 DB-fixture persistence test asserting `revoke_share_slug` returns the removed slug + `""` on double-revoke.
- 3 DB-fixture share-router tests asserting `BackgroundTasks.add_task` scheduling for POST (new slug), DELETE (just-removed slug), and double-DELETE-doesn't-schedule.
- 5 frontend vitest cases for `/api/revalidate`: 401 missing secret, 401 wrong secret, 400 missing tag, 400 bad-prefix tag, 204 + `revalidateTag` call shape (asserting `{ expire: 0 }`).
- Suite: 256 → 261 non-DB backend (5 webhook). 37 → 42 frontend vitest.

### Provisioning gate (before tagging)
- Generate `REVALIDATE_SECRET` via `python -c "import secrets; print(secrets.token_hex(32))"`. Paste into Vercel as **Sensitive** on **both** `frontend` and `backend` services, Production + Preview. Same value byte-for-byte.
- Set `FRONTEND_BASE_URL=https://skill-issue-tau.vercel.app` on the **backend** service env (no trailing slash), Production + Preview.

### Notes
- The webhook is fire-and-forget by design: failure to invalidate logs + Sentry-tags but never affects the share toggle's user-facing response. Worst case under sustained webhook failure is up to 1 hour of stale read until the `cacheLife` fallback fires.
- 404 results are NOT cached, so a re-share with a brand-new slug works on first hit without manual cache priming.

---

## [0.8.5] — 2026-05-25

### Added
- **CI pipeline** — `.github/workflows/ci.yml` runs on every pull request and every push to `main`. Backend job: `uv sync --frozen --dev` → `ruff check .` → `ruff format --check .` → `pytest -q` (non-DB-fixture path; the DB-fixture suite still requires `TEST_DATABASE_URL` against a Neon branch and is left as a separate Vercel-deploy-side check). Frontend job: `npm ci` → `npm run lint` → `npx tsc --noEmit` → `npm run test:run` → `npm run build` (with `NEXT_PUBLIC_BACKEND_URL=http://ci-placeholder` so module-level env reads don't crash the build). Concurrency group cancels stale in-progress runs when a new push lands on the same ref. Pairs naturally with v0.8.3's "regression caught only post-deploy via Sentry" lesson — that loop now closes pre-merge.

### Fixed
- **`backend/requirements.txt` was missing 9 of 15 direct runtime deps** (`alembic`, `asyncpg`, `authlib`, `cryptography`, `openai`, `sentry-sdk`, `sqlalchemy`, `structlog`, `upstash-redis`). Production survived only because `@vercel/python` resolves through `pyproject.toml` + `uv.lock`; any developer/contributor / Docker build / CI matrix using `pip install -r requirements.txt` would have produced a broken environment. Regenerated via `uv export --no-hashes --no-dev` so the file matches the locked closure (138 lines, was 82).

### Notes
- The CI run takes ~3-4 minutes on a cold cache and ~90 s warm — comfortably within GitHub Actions' free-tier minutes budget for the open-source repo.
- DB-fixture tests still skip in CI for now; adding a `services: postgres:` block + setting `TEST_DATABASE_URL` is a v0.8.x patch once Neon branch-per-PR provisioning lands (separate from CI scope here).

---

## [0.8.4] — 2026-05-25

### Fixed
- **Persisted narratives were silently mislabelled.** The SSE persistence path in `app/routers/narrative.py` always wrote `provider="openai"` and `is_fallback=False`, regardless of whether the live LLM produced the text or the deterministic fallback did. In production that meant every Groq narrative was tagged "openai" and no row ever reflected a budget-exhaust or upstream-error fallback. Both columns are now derived honestly:
  - `is_fallback` is propagated through a new `NarrativeStreamMeta` dataclass that `NarrativeService.stream_narrative` writes to and the route reads after the stream finishes. Per-request state, no service-singleton race.
  - `provider` is derived from `settings.narrative_base_url` via a new `_resolve_provider` helper: `groq` for `*.groq.com`, `openrouter` for `*.openrouter.ai`, `cerebras` for `*.cerebras.ai`, `openai` for `*.openai.com` and the default, `openai-compatible` for anything else (so unknown providers are never silently mislabeled).
  - `model_name` is now `NULL` on fallback rows (matched the column's design intent — it only applies to real LLM rows).
- **Stale narrative mode CHECK constraint.** The original v0.5.0 schema allowed `mode IN ('roast','mentor','recruiter','cto','career')` but the latter three were dropped in v0.6.0 (2026-05-19). New Alembic migration `20260525_0002_trim_narrative_mode_check.py` tightens the constraint to `('roast','mentor')` and reverses cleanly via `downgrade()`. Model in `app/db/models.py` mirrors the new constraint.
- **GitHub `User-Agent` was frozen at `skill-issue/0.1.0`** (the v0.1.0 ingestion-MVP slice) despite seven minor releases shipping since. Now derived from `app.settings.VERSION` so traffic to api.github.com is attributed honestly to whatever version is actually deployed.

### Changed
- `app/narrative/service.py::stream_narrative` accepts an optional `meta: NarrativeStreamMeta` kwarg. Calls without `meta` (every existing test, every existing internal caller) work unchanged — the iterator still yields `str`, the SSE serializer stays the same.
- `app/routers/narrative.py` lifts the `from app.db.models import AnalysisRun` import out of `event_generator` into module scope.

### Tests
- 4 new unit tests in `tests/narrative/test_service.py` covering `meta.is_fallback` / `meta.fallback_reason` / `meta.cache_hit` propagation across all four paths (cache hit, budget exhaust, live stream, error fallback).
- 9 new parametrized cases in `tests/narrative/test_provider_resolution.py` covering the URL → provider mapping including the unknown-host `openai-compatible` fallback.
- Suite: 243 → 256 non-DB-fixture pass.

### Notes
- This is a hotfix that interpolates ahead of the originally-planned v0.8.4 (`revalidateTag` ISR). PLAN.md downstream shifted: `revalidateTag` → v0.8.6, `vercel.json → vercel.ts` → v0.8.7. Matches the v0.7.x and v0.8.3 hotfix precedent.
- Existing rows in `narratives` carrying the misattribution are not retroactively fixed by this release. A separate backfill (if anyone ever queries this column historically) would be SQL-only; not worth a migration since the data is dev/staging-only at this point.

---

## [0.8.3] — 2026-05-24

### Fixed
- **Analysis crashed with a generic 5xx for any GitHub profile that owned an empty repo.** Real-user report: `mohit-sharma2` (3 public repos, 2 of them `size=0`) failed analysis with a 409 surfaced through the frontend boundary. Root cause: GitHub returns `409 Conflict — "Git Repository is empty."` (not 404) on `/contents` and `/commits` endpoints when a repo has no commits yet. Our ingestion fan-out (`asyncio.gather` over all repos' commits/contents) blew up on the first 409 and never recovered.
- **Patched five `GitHubClient` methods** to treat 409 the same as the already-handled 404 — return `[]` or `None` gracefully: `list_commits`, `list_recent_commits_sample`, `get_repo_root_contents`, `list_workflow_files`, `get_repo_readme_text`. Plus `get_license` defensively, same family.

### Changed
- **`_CACHEABLE_STATUSES`** in `app/github/client.py` adds `409` so subsequent ingest calls for the same empty repo skip the GitHub round-trip. A repo doesn't become un-empty often, and even when it does, the Layer A Report cache TTL (6h) bounds staleness.
- Backend `pyproject.toml` + `app/settings.py::VERSION` + `frontend/package.json` synced at `0.8.3`. Frontend results-view footer + landing pill literals bumped.

### Notes
- This is a hotfix that interpolates ahead of the originally-planned v0.8.3 (`revalidateTag` ISR). PLAN.md downstream shifted: `revalidateTag` → v0.8.4, `vercel.json → vercel.ts` → v0.8.5. Matches the v0.7.x hotfix precedent (v0.7.3 org detection / v0.7.4 mobile badges / v0.7.5 mode toggle).
- The triggering Sentry event ID was `9925df962012425d85c6e8d99ca0448d` against `release=0.8.2` — captured by the v0.8.0 observability slice working as designed.

### Tests
- 3 new respx cases: `test_get_repo_root_contents_returns_empty_for_empty_repo_409`, `test_list_recent_commits_sample_returns_empty_on_409_empty_repo`, `test_list_commits_returns_empty_on_409_empty_repo`. The existing 404 test kept as `test_get_repo_root_contents_returns_empty_for_empty_repo_404` for defence-in-depth across GitHub API shifts.
- Suite: 240 → 243 non-DB-fixture pass.

---

## [0.8.2] — 2026-05-23

### Added
- **Manual Force-Refresh button** on every `/me` grid row. Click → `POST /me/refresh/{username}` → synchronous re-ingest via the existing `get_report_for_user` pipeline (cold call, ~5-10s) → new `analysis_runs` row → Layer A Redis cache write-through → fresh Report rendered inline. Complements v0.8.1's nightly cron for the impatient case.
- **`POST /me/refresh/{username}`** route — auth-required, ownership-strict (must be in the caller's `analyses`), rate-limited at 10 per UTC-hour per user. 429 returns `{detail: "rate_limited", retry_after_seconds: N}` + `Retry-After` header. Body returned via `JSONResponse` so FastAPI doesn't wrap it.
- **`app/cache/rate_limit.py`** — generic `try_increment_counter(cache, name, user_id, limit, hour_bucket)` returning `RateLimitResult(allowed, current, limit)`. INCR + EXPIRE-on-first-write so keys self-clean after the bucket rolls over. Reusable for v0.9.0's other limits.
- **`NAMESPACE_RATE_LIMIT`** + `rate_limit_key(name, user_id, hour_bucket)` in `app/cache/keys.py`. Keys take the shape `si:v1:rate_limit:force_refresh:<user_id>:<YYYY-MM-DD-HH>`.
- **`get_user_analysis_by_target(db, user_id, target_login)`** ownership helper in `app/persistence/analyses.py`. Case-insensitive match (mirrors v0.5.0's case-mismatch fix).
- **`<RefreshButton>`** client component — `idle → pending → success | error | rate_limited` state machine, `RefreshCw` spinner during pending, `e.preventDefault()` + `e.stopPropagation()` stop nested-Link navigation. Embedded inside the existing server-rendered `<HistoryCard>` so the row's static content stays SEO-friendly.
- **PostHog `force_refresh_clicked` event** — `target_login`, `duration_ms`, `success` properties. Fires on every settled state (success / error / rate-limited).
- **13 new tests** — 4 backend rate-limit (`tests/cache/test_rate_limit.py`), 4 backend keys (`tests/cache/test_keys_rate_limit.py`), 5 backend refresh router (`tests/routers/test_refresh.py`), 3 frontend `<RefreshButton>`, 1 events surface row. Backend suite grows 231 → 240 non-DB-fixture pass; frontend 34 → 37 vitest.

### Changed
- `Settings.force_refresh_per_user_per_hour: int = 10` — env-overridable. Default conservative enough that no production override is expected at the 100-users/day operating ceiling.
- Backend `pyproject.toml` + `app/settings.py::VERSION` + `frontend/package.json` synced at `0.8.2`. Frontend results-view footer literal `v0.8.1` → `v0.8.2`.

### Notes
- No new env vars, no new accounts. Reuses Upstash (v0.7.0), session auth (v0.5.0), `get_report_for_user` (v0.7.0), `record_run` (v0.5.0), PostHog (v0.8.0).
- The rate limit is insurance against malicious spam (a single user could otherwise burn ~3000 GH calls/min through the existing 5000/hr ceiling). At the project's 100-users/day operating ceiling, normal use never hits the cap.
- Layer A's case-insensitive `target_login` keying means user X's force-refresh of `octocat` warms the cache for user Y's saved `octocat` too — N:1 GH-call savings come for free.
- `trackForceRefreshClicked` was folded into the same commit as `<RefreshButton>` (Task 7) because the component imports it dynamically — splitting them would have left a dangling import between commits.

---

## [0.8.1] — 2026-05-22

### Added
- **Nightly cron re-ingestion** for every saved analysis. `POST /cron/refresh-saved-analyses` fires once daily at 03:00 UTC, refreshes up to 25 oldest-stale analyses per fire (cap by 24h staleness window + 240s wall-clock deadline), and write-throughs the v0.7.0 Layer A Redis cache so concurrent reads benefit. Each refresh resolves a GitHub token via the owner's most-recently-used unexpired session (decrypted from AES-GCM at-rest); falls back to `GITHUB_TOKEN` when no usable session exists.
- **`/cron/refresh-saved-analyses` bearer-authed route** in a new `app/routers/cron.py`. Constant-time bearer compare via `hmac.compare_digest`. Returns 503 when `CRON_SECRET` is unset on the backend (prod misconfig visible at first fire), 401 for missing/wrong bearer.
- **`CRON_SECRET` env var** documented in `docs/DEPLOY.md`. Vercel Cron injects `Authorization: Bearer ${CRON_SECRET}` automatically.
- **`app/cron/` package** — `RefreshOutcome` + `RefreshChunkSummary` dataclasses, `run_refresh_chunk` orchestrator with deadline guard + per-row exception isolation + rate-limit-cliff stop, `resolve_token_for_analysis` (`USER_SESSION` / `APP_FALLBACK` enum).
- **`app/persistence/refresh.py`** with `iter_stale_analyses(db, *, limit, stale_after_hours=24)` — LEFT JOIN onto `analysis_runs` via `latest_run_id`, oldest-first, `nulls_first` so analyses with no run sort before stale-but-run ones.
- **Cron event taxonomy** in `docs/OBSERVABILITY.md` — five named events (`cron.refresh_started`, `_succeeded`, `_skipped`, `_rate_limited`, `_chunk_complete`) with severity + Sentry treatment per row.
- **13 new backend tests** across `tests/cron/test_tokens.py` (4), `tests/cron/test_refresh.py` (5), `tests/cron/test_cache_writethrough.py` (1), `tests/persistence/test_refresh.py` (3), `tests/routers/test_cron.py` (4). Suite grows from 221 to 231 non-DB-fixture pass.

### Security
- **`happy-dom` `^15` → `^20`** to clear GHSA-37j7-fg3j-429f (VM Context Escape can lead to Remote Code Execution). Dev-only test environment — we never feed untrusted HTML through it, so real blast radius is nil — but AGENTS.md rule 1 ("modern tools always") + the critical severity made the bump cheap. 34/34 vitest still passes. Remaining `npm audit` is two moderate advisories inside Next 16.2.6's transitive `postcss`, cleared when Next 16.3 ships.

### Changed
- **`ruff format` pass on 51 backend files.** `ruff check` was being enforced post-v0.8.0 but `ruff format` had silently drifted across the v0.5.0 → v0.8.0 commits. Pure whitespace/style normalization, no behavior change. `docs/TECH_STACK.md` now notes that `ruff check` and `ruff format` are independent passes.
- **Backend dep refresh** (`uv lock --upgrade`, all within existing `>=` constraints): ruff 0.15.13 → 0.15.14, starlette 1.0.0 → 1.0.1, openai 2.37 → 2.38, joserfc 1.6.5 → 1.6.7, jiter 0.14 → 0.15, click 8.3.3 → 8.4.1, certifi 2026.4.22 → 2026.5.20, greenlet 3.5.0 → 3.5.1, idna 3.15 → 3.16, watchfiles 1.1.1 → 1.2.0.
- **Frontend dep refresh** (`npm update`, within `^` ranges — `package.json` unchanged): @base-ui/react 1.4.1 → 1.5.0, framer-motion 12.38 → 12.40, shadcn 4.7 → 4.8, @types/react 19.2.14 → 19.2.15. Side effect: `qs` transitive DoS advisory cleared.
- Backend `pyproject.toml` + `app/settings.py::VERSION` + `frontend/package.json` synced at `0.8.1`. Frontend results-view footer literal `v0.8.0` → `v0.8.1`.

### Notes
- `CRON_SECRET` provisioning is the gating user action — generate with `python -c "import secrets; print(secrets.token_hex(32))"` and paste into Vercel Production + Preview as Sensitive.
- Out of scope per PLAN siblings: manual "Force refresh" button (v0.8.2), `revalidateTag` for `/share/[slug]` (v0.8.3), `vercel.json → vercel.ts` (v0.8.4).
- Sentry alert rules + literal `event=cron.*` keys are deferred to a v0.8.x patch alongside the source-map upload work.

---

## [0.8.0] — 2026-05-22

### Added
- **Sentry — backend project (`skill-issue-backend`)** with FastAPI + asyncpg + httpx + logging integrations. PII scrub (`before_send`) strips `Cookie` / `Authorization` / `x-vercel-id` headers, `access_token` / `access_token_ct` / `oauth_state` / `oauth_code` / `session_id` / `email` fields from every event. Idempotent `init_sentry` guards against double-initialisation.
- **Sentry — frontend project (`skill-issue-frontend`)** via `@sentry/nextjs` 10.x. Three runtime targets covered: browser (`sentry.client.ts`), Node server-component (`sentry.server.ts`), edge (`sentry.edge.ts`). Source maps generated but upload disabled by default (`sourcemaps: { disable: true }` — lands in a v0.8.x patch when `SENTRY_AUTH_TOKEN` is provisioned). `onRequestError` Next 16 hook captures unhandled server errors. Browser + server share a single PII scrub list at `frontend/src/observability/scrub.ts`.
- **PostHog (`skill-issue`)** product analytics + real-user web vitals capture. Five named events: `analyze_submitted`, `share_toggled`, `share_card_copied`, `mode_toggled`, `sign_in_clicked`. Typed helpers in `frontend/src/observability/events.ts` are the only public contract — bare `track()` is marked `@internal`. Anonymous viewers use PostHog's auto-distinct-ID; signed-in viewers identified by the opaque `si_session` cookie value (never GitHub login or email). `<ObservabilityProvider>` wraps the layout; `<SessionIdentifier>` is Suspense-isolated for React 19 `use()` semantics.
- **Real-user web vitals** (LCP / CLS / INP / FCP / TTFB) captured by PostHog per visitor with element selectors — closes v0.7.2's open "couldn't ID the prod LCP element" gap. Free tier covers 12-month retention.
- **`structlog`** JSON renderer in prod, console in dev. Every log line carries the `request_id` from the new `RequestIDMiddleware` (UUID4, also echoed in `X-Request-ID` response header). RFC 7230 whitespace is stripped from incoming `X-Request-ID` so upstream trace chains aren't broken.
- **`RequestIDMiddleware`** — pure ASGI, binds the request_id into structlog's contextvars + Sentry's `isolation_scope` per-request. Honours an incoming `X-Request-ID` header when it's a valid UUID. Clears contextvars in a `finally` block so a mid-flight exception can't leak state.
- **`docs/OBSERVABILITY.md`** — error-budget classes (critical / acceptable / noise), alert intent, event taxonomy, cross-tool correlation guide, PII contract.
- **On-voice 404 page** (`app/not-found.tsx`) — Skill-Issue-voiced copy + CTAs to landing and the GitHub repo. Project design-system tokens (`glass`, `text-muted-foreground`, grid background) instead of generic neutrals.
- **`Sentry.captureException` hook** in `app/error.tsx` so every unhandled client error reaches Sentry with the source-mapped stack.
- **`@axe-core/cli`** dev dep. Baseline + post-fix audit captured at `docs/superpowers/measurements/2026-05-22-v0.8.0-axe-baseline.md`. **Zero critical, zero serious, zero moderate** axe issues across `/`, `/u/octocat`, `/u/octocat/card`, `/me`, `/this-does-not-exist` (the spec only required zero critical — we cleared the higher bar).

### Changed
- Backend `lifespan` now calls `init_logging()` + `init_sentry()` at startup before the DB ping.
- `RequestIDMiddleware` added to the FastAPI middleware stack — runs first on requests (outermost), so CORS rejections also get tagged with a request_id.
- `next.config.ts` left as a plain `NextConfig` export. The `withSentryConfig` wrapper was attempted but reverted in commit `3304087` post-tag — its `ignoreListedFrames` feature throws `TypeError: path argument must be of type string` when `SENTRY_ORG`/`SENTRY_PROJECT` are unset, which they will be until we provision `SENTRY_AUTH_TOKEN` for source-map upload. Runtime Sentry init lives in `instrumentation.ts` + `sentry.{client,server,edge}.ts` and is unaffected. A v0.8.x patch re-adds the wrapper once those three auth-token-related env vars are provisioned.
- `layout.tsx` wraps children in `<ObservabilityProvider>` with a Suspense-isolated `<SessionIdentifier>` so PostHog identification waits for `useSession()` to resolve without blocking child render.
- **Accessibility hardening on 4 pages**: `<div>` → `<main>` on `/u/[username]/not-found.tsx`, `/u/[username]/error.tsx`, root `/not-found.tsx`; added `sr-only` `<h1>` to `/u/[username]/loading.tsx` and `/me/loading.tsx`. Closes `landmark-one-main`, `page-has-heading-one`, and `region` axe rules. Added explicit `text-foreground` to the 404 GitHub link (was 2.38:1 contrast in headless light mode).
- Frontend version strings (`v0.7.5 → v0.8.0`) updated in the landing pill + results footer.
- Backend `pyproject.toml` + `app/settings.py::VERSION` + frontend `package.json` synced at `0.8.0`.

### Notes
- **Free-tier discipline.** Every new tool used a permanent free tier — Sentry (5K errors/mo + 50 replays/mo), PostHog (1M events/mo + 12-month retention), structlog + axe-core (OSS). No expiring trials, no 30-day-retention-only services.
- **Deferred slices.** Five originally-co-located PLAN items moved to focused v0.8.x patches: cron re-ingestion (v0.8.1), manual "Force refresh" (v0.8.2), `/share/[slug]` ISR + `revalidateTag` (v0.8.3), `vercel.json → vercel.ts` migration (v0.8.4). Sentry alert rules deferred to a v0.8.x patch once a week of baseline data is captured. CI integration of `@axe-core/cli` also deferred to a v0.8.x patch.

### Security
- Sentry's `send_default_pii` is explicitly `False` on both frontend and backend; even if a future SDK upgrade defaults this on, our `before_send` / `beforeSend` scrub will still drop the listed fields.
- The frontend PII scrub list is hoisted to a single source of truth (`frontend/src/observability/scrub.ts`) consumed by both client and server Sentry init — eliminates contract drift.
- `x-vercel-id` added to the scrub list on both frontend and backend (was missing from frontend in initial implementation, caught by code review).

---

## [0.7.5] — 2026-05-21

### Fixed
- **Roast / Mentor mode toggle was visibly asymmetric on mobile.** Container had `inline-flex` (sizes to content on desktop), but its parent in `NarrativeCard` uses `flex-col` on mobile (`align-items: stretch` by default), so the toggle stretched to fill the full row width while the two pills kept their natural `min-w-[7.5rem]` widths — leaving uneven empty space and making the active pill look disproportionately larger than the inactive one.
- **Fix:** container now uses `flex w-full sm:inline-flex sm:w-auto`, and each pill switches to `flex-1 sm:flex-none sm:min-w-[7.5rem]`. Result: on mobile the toggle fills its row and the two pills split it 50/50 (perfectly symmetric); on desktop the toggle keeps its natural compact size next to the heading. Same `layoutId` spring animation between modes; same Roast/Mentor colour treatment.

---

## [0.7.4] — 2026-05-21

### Fixed
- **Badge evidence was unreachable on mobile.** `BadgeRow` used `@base-ui/react/tooltip`, which is hover/focus-only and doesn't fire on touch — mobile users had no way to discover what a given badge meant. Switched to `@base-ui/react/popover` with `openOnHover delay={150} closeDelay={50}`, which gives every behaviour we wanted in one primitive: tap toggles on touch, hover peeks on desktop, focus + Enter/Space works for keyboard users. Cursor changed `cursor-help` → `cursor-pointer` to signal it's actually clickable. Same evidence content, same animated popup; mobile users can now read the same explanation desktop users always could.

---

## [0.7.3] — 2026-05-21

### Fixed
- **Analyzing a GitHub organization (e.g. `apache`, `microsoft`, `google`) crashed with a generic 500 + misleading "API may be down" frontend copy.** Root cause: GitHub's REST `/users/{login}` endpoint returns the same shape for users and orgs (orgs are a special account type), so our ingestion happily called the GraphQL `user(login:)` query — which returns `{"user": null}` for orgs. The downstream `pinned.get("user", {}).get("pinnedItems", {})` chain null-deref'd (the `.get("user", {})` default only fires when the *key* is absent; it returns the actual `None` when the value is null), the catch-all `except Exception` in `_live_ingest` swallowed it into a generic 500, and the frontend's `error.tsx` showed its hardcoded "API may be down" copy.
- **Detection now happens at ingestion entry.** New `NotAnIndividualError` in `app/ingestion/profile.py`, raised when `/users/{login}` returns `"type": "Organization"`. The dependency layer maps it to a 422 with detail `"'<login>' is a GitHub organization, not a user. Skill Issue scores individual developers — try a username instead."`
- **Frontend surfaces the 422 specifically.** New `<NotAnIndividual>` component (server-rendered, no JS) shows the actual detail message + Building2 icon + "Try a username" / "View on GitHub" CTAs. Routes through `page.tsx`'s typed result discriminator rather than Next's error boundary (which strips response detail in prod).
- Backend test coverage: `test_ingest_profile_rejects_organizations` (mocks `apache` org response, asserts `NotAnIndividualError` raised with the expected message shape).

### Changed
- Backend version bumped to `0.7.3` in `pyproject.toml` + `app/settings.py`.
- Frontend version strings (landing pill, results footer) bumped to `v0.7.3`.

---

## [0.7.2] — 2026-05-21

### Performance — prod-certified

Methodology corrected: measurements run directly against `https://skill-issue-tau.vercel.app/u/octocat`, 5 Lighthouse runs, median of the cold-start-filtered result. Full numbers in [`docs/superpowers/measurements/2026-05-21-v0.7.2-prod-certified.md`](./docs/superpowers/measurements/2026-05-21-v0.7.2-prod-certified.md).

| Metric | v0.7.1 prod | **v0.7.2 prod** | Budget | Pass? |
| --- | --- | --- | --- | --- |
| Performance | 90 | **94** / 100 | ≥ 95 | ⚠️ −1 (2/5 runs ≥95) |
| LCP | 2,804 ms | **2,773 ms** | ≤ 2,500 | ❌ +273 |
| TTI | 2,866 ms | **2,816 ms** | ≤ 2,500 | ❌ +316 |
| CLS | 0.080 | **0** | ≤ 0.1 | ✅ perfect |
| TBT | 228 ms | ~155 ms | — | ✅ |

**CLS structurally fixed** (both anonymous shifts eliminated). Perf score 90 → 94, TBT halved. LCP/TTI improved at the margin but remain ~10% over the strict budget — the remaining gap will be revisited with real-user metrics once v0.8.0's Sentry/PostHog land (Lighthouse-on-localhost-clicking-prod-URL has a wide noise floor; RUM is the right surface).

### Changed
- **`loading.tsx` skeleton rewritten to match `ResultsView` structure.** Lighthouse traced the 0.080 anonymous CLS to `div.min-h-screen` (the ResultsView wrapper). Root cause: skeleton had wrong section order vs the real ResultsView and was missing three components entirely (SaveShareControls, NarrativeCard, footer). When the backend `fetch` resolved, the layout reshuffled — the big-section moved from skeleton slot 2 to ResultsView slot 5, plus three new sections appeared. Skeleton now mirrors ResultsView's render order and approximate heights for every section. Skeleton → real swap is now a pure content swap with no layout shift.
- **`SiteHeader` reserves height** with `min-h-[3.75rem]` and a sized `<div className="h-9" />` Suspense fallback (was `null`). Before: header height was effectively just `py-3` padding until `useSession()` hydrated, then expanded ~36 px when the auth pill mounted — that growth pushed `div.min-h-screen` down and was the second 0.040 of the 0.080 CLS. Now the header has its hydrated height from first paint, no shift.
- **`NarrativeCard` dynamic-imported** in `results-view.tsx` (`ssr: false`). Below-the-fold component that pulls a heavy SSE-streaming client + `useSyncExternalStore` + `localStorage` subscription. CLS-safe placeholder reserves the real card's height. Initial bundle: 874 → 866 KB uncompressed (−8 KB); larger win is moving SSE client setup off the initial paint path.
- **Frontend version strings** bumped `v0.7.1 → v0.7.2` (landing pill, results footer).
- **Backend `pyproject.toml` + runtime `VERSION` constant** bumped to `0.7.2`.

### Notes
- **Methodology lesson, take two.** v0.7.1 used localhost Lighthouse and over-claimed (perf 94 locally vs 90 on prod). v0.7.2 uses prod-URL Lighthouse from the start — the honest median is 94 with substantial variance (runs span 61 to 96 perf, dominated by cold-start state). Lighthouse-on-localhost-clicking-prod has a wide noise floor; v0.8.0's RUM (Sentry/PostHog) will provide the tighter distribution needed for confident perf-budget claims.
- **Iteration cap respected.** Plan allowed up to two iterations on a stuck budget; we used both (header fix after skeleton fix; dynamic NarrativeCard after that). The third option (LCP element identification) requires PageSpeed Insights' web UI or Chrome DevTools — both deferred to v0.8.0 where they pair with the observability work.

---

## [0.7.1] — 2026-05-21

### Performance — prod-certified, partial budget pass

Re-measured against the live deploy after v0.7.1 went out. Localhost numbers (committed initially as "94/100 median") were measurement artifact — zero-network-latency localhost + simulated 4G doesn't model real WAN. Honest prod-certified numbers below; full breakdown in [final measurement report § "CORRECTION"](./docs/superpowers/measurements/2026-05-21-v0.7.1-final.md#correction-prod-certified-measurements-2026-05-21-post-deploy).

| Metric | Prod median (3 runs) | Budget | Pass? |
| --- | --- | --- | --- |
| Performance | **90** / 100 | ≥ 95 | ❌ −5 |
| LCP | **2,804 ms** | ≤ 2,500 | ❌ +304 |
| TTI | **2,866 ms** | ≤ 2,500 | ❌ +366 |
| CLS | **0.080** | ≤ 0.1 | ✅ |
| TBT | 228 ms | — | — |

v0.7.1's wins are real (the bundle changes are objectively in the build) but the budget was not fully hit. CLS passes; perf score / LCP / TTI fall ~5-15% short. Scheduled [v0.7.2](./PLAN.md) as a measurement-driven gap-closer (identify prod LCP element + the deterministic 0.080 anonymous CLS source).

- **First-load JS on `/u/[username]`:** 908 KB → **874 KB** uncompressed (−34 KB / ~10 KB gzipped). Wins split between the framer-motion `domAnimation` shrink and the @base-ui/react `optimizePackageImports` transform (150 KB chunk → 103 KB).

### Added
- **Turbopack-native bundle analyzer.** `npm run analyze` invokes `next experimental-analyze --output`; reports land under `.next/diagnostics/analyze/`. The webpack-only `@next/bundle-analyzer` does not work under Turbopack — we use the native one instead.
- **`experimental.optimizePackageImports`** in `next.config.ts` for `lucide-react` and `@base-ui/react` — tree-shakes the barrel imports the components actually use.
- **`images.remotePatterns` for `avatars.githubusercontent.com`** in `next.config.ts` — required by the avatar-image conversion below.
- **`scripts/chunk-stats.mjs`** (frontend) — small node script that reads Turbopack's `route-bundle-stats.json` and prints per-route top-N chunks with their disk sizes. Used to track bundle wins between optimizations without spelunking through the analyzer HTML by hand.
- **Per-slice measurement reports** under `docs/superpowers/measurements/` (baseline + final) capturing raw Lighthouse + bundle numbers.
- **Vitest cases** for `FramerProvider` (1) and `ShareAttribution` (2). Frontend suite is now 25/25 passing.

### Changed
- **LazyMotion features**: `domMax` → `domAnimation`. We use `m.div`/`m.circle`/`m.span` with `initial`/`animate`/`transition` only — no drag, no `AnimatePresence` shared layout, no `whileTap` springs. `domAnimation` covers the entire surface.
- **GitHub avatars** in `site-header.tsx` and `share-attribution.tsx` switched from plain `<img>` (eslint-disabled) to `next/image` with explicit width/height. Reserves layout boxes before the bytes arrive. (Note: the prod CLS=0.080 measured anonymously isn't from these avatars — anonymous viewers don't render them. The remaining shift source is open and tracked in v0.7.2.) Vercel image pipeline serves WebP/AVIF as a bonus.
- **Roast prompt rewritten for harder direct-address comedy** ([`d2a6812`](https://github.com/Shaan-alpha/Skill-Issue/commit/d2a6812)). Voice flipped from wry-observational ("the profile shows...") to second-person late-night-monologue ("you shipped X / your bio reads like Y"). Soft-profanity budget raised from 1 to 2–3 per response when they land a punchline. New "EVERYTHING ELSE IS GREEN" permission block tells the model to be confident-and-unfair on purpose. Few-shot anchors rewritten — Student (26/100) leads with the score itself and a rule-of-three on zeros; Senior (78/100, low recruiter signal) directly mocks the Dockerfile-tier bio. (Originally landed pre-v0.7.1; rolled into this release.)
- **Stale frontend version strings** updated from `v0.5.0` / `v0.4.0` to `v0.7.0`/`v0.7.1` ([`page.tsx`](frontend/src/app/page.tsx), [`results-view.tsx`](frontend/src/components/results-view.tsx)). (Pre-v0.7.1 housekeeping.)
- **Backend `pyproject.toml` version** caught up from a stale `0.4.0` to `0.7.1` — now tracks the runtime `VERSION` constant.

### Removed
- Two empty stray directories `backend/appauth/` and `backend/testsauth/` (untracked typo leftovers — never in git history). Pre-v0.7.1 housekeeping.

### Deferred
- **ISR on `/share/[slug]`** dropped from this slice. `export const revalidate = N` caches the rendered HTML, so a revoked slug would stay viewable for up to N seconds — the perf win isn't worth the revocation-correctness gap. The right answer is on-demand revalidation via `revalidateTag` from the backend's share-toggle endpoint; that lands in v0.8.0 alongside the cron + observability work that already needs a backend↔frontend invalidation channel.

### Notes
- **Measurement methodology lesson.** Initial certification was based on localhost `next start` against a warm in-process cache — that environment has zero network latency and Lighthouse's simulated 4G doesn't bridge the gap. The prod re-measurement (above) showed the local numbers were optimistic by ~800 ms on LCP. Future perf slices certify against the deploy URL or a tunnelled prod build, not localhost.
- One iteration attempted to close the gap by stripping the `m.div` opacity-fade entry animations on the aggregate-score and engineering-report panels. Reverted: cinematic animations are a non-negotiable product requirement (AGENTS.md rule 1). v0.7.2 will revisit with a smarter approach (defer below-fold work, identify the actual LCP element on prod, address the deterministic 0.080 CLS).

---

## [0.7.0] — 2026-05-20

### Added
- **Upstash Redis caching** across four fail-open layers:
  - **Layer A:** Full scored `Report` keyed by lowercased username, 6h TTL. Warm `/analyze/{user}` p95 drops from ~8s to ≤200ms.
  - **Layer B:** Singleflight `SET NX` lock around cold-cache misses — concurrent requests for the same username queue instead of fanning out parallel ingest jobs.
  - **Layer C:** Per-endpoint GitHub API response cache (profile 1h, repos 15min, languages 1h, contents 30min, commits 5min, GraphQL 15min). Stretches each user's 5000/hr GitHub rate-limit budget.
  - **Layer D:** Narrative cache + daily budget shared across Fluid Compute instances via Redis instead of per-instance `OrderedDict` / counter.
- **`GET /health` now reports `cache: up | down | unconfigured`** alongside `db` and `version`.
- **`app/cache/` module** — `RedisCache` (async fail-open JSON cache), `singleflight()` context manager, key helpers + per-endpoint TTL constants.
- **55 new backend tests** across `tests/cache/`, `tests/github/test_client_cache.py`, `tests/narrative/test_cache_redis.py`, `tests/narrative/test_budget_redis.py`, `tests/test_report_cache.py`, `tests/test_cache_integration.py`. `FakeRedis` stub with fault-injection hooks for fail-open assertions.
- **`upstash-redis` Python dep** for the REST API client (HTTP-based, Fluid-Compute-friendly).
- **Two settings fields:** `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN`. Optional — when unset, every cache integration short-circuits to today's behaviour.

### Changed
- `GitHubClient.__init__` gains an optional `cache=` parameter. `_request` short-circuits GET requests through the cache when one is supplied; returns a `_CachedResponse` that mimics the `httpx.Response` surface used downstream.
- `NarrativeCache` and `DailyBudget` gain optional Redis backends behind the existing interfaces (in-process is the test-only fallback). `NarrativeService` calls the async API (`aget` / `aput` / `atry_consume`).
- `_USERNAME_RE` validation now runs *before* the cache lookup in `get_report_for_user`; the live-ingest path moves into a private `_live_ingest` helper so the cache wrap stays readable.
- Test infrastructure: `FakeRedis` + `fake_cache` fixtures lifted into top-level `backend/tests/conftest.py`. Autouse fixture clears the `@lru_cache` singletons (`get_cache`, `get_daily_budget`, `get_narrative_cache`, `get_narrative_service`) before and after each test so monkey-patched overrides actually fire.

### Notes
- No new MCP/plugin permissions required — Upstash account is user-provisioned and the two env vars are pasted into Vercel manually.
- Cron-driven background re-ingestion and the manual "Force refresh" button land in v0.8.0 alongside Sentry, so silent cron failures stay visible.
- Live `≤ 200ms p95` validation deferred to post-deploy — Upstash must be provisioned and env vars set on Vercel before warm-cache benefits show up in production.

---

## [0.6.0] — 2026-05-19

### Added
- **GitHub Receipts™.** Every analysis now produces a single canonical 1200×630 dark scorecard PNG. The card shows avatar + GitHub handle, tier name + sub-rank, the 100-point score in the tier accent colour, and the top 3 badges. Pasting an analysis URL into X, LinkedIn, Discord, or any rich-link surface shows the card inline.
- **Auto-wired OpenGraph + Twitter meta tags.** Both `/u/[username]` and `/share/[slug]` page heads now carry `og:image` and `twitter:image` tags (with `og:image:width=1200`, `og:image:height=630`, `og:image:alt`, `twitter:image:alt`, etc.) — generated by Next 16's `opengraph-image.tsx` and `twitter-image.tsx` file conventions.
- **`/u/[username]/card` preview page.** Embeds the card at correct aspect ratio with **Copy PNG** / **Download PNG** / **Copy URL** actions. Mobile-responsive at 320 / 375 / 414 / 768. Back link returns to the canonical report.
- **Inline "Share card" buttons.** Added to `save-share-controls.tsx` (signed-in viewers on `/u/[username]`) and `share-attribution.tsx` (any viewer on `/share/[slug]`).
- **First frontend test framework.** Vitest 3 + happy-dom + Testing Library + jest-dom matchers. ~20 new unit tests cover the OG palette, data fetchers, OgCard component, and CardActions interactions.
- **Bundled Inter Medium + Bold fonts** for satori (`frontend/public/fonts/`), licensed under SIL OFL 1.1 with attribution in the fonts README.

### Changed
- Narrative fallback now distinguishes daily-cap exhaustion (`[AI narrator offline — daily cap reached]`) from transient upstream errors (`[AI narrator offline — upstream hiccup]`). Quota-error responses no longer pretend the daily cap was hit. (Landed pre-v0.6.0.)
- Pruned merged-and-shipped feature branches (`feat/v0.1.0-backend-mvp`, `feat/v0.2.0-frontend-shell`, `feat/v0.3.0-identity-signals`, `feat/v0.5.0-auth-persistence`) from local + origin. `main` is the only long-lived branch going forward. (Landed pre-v0.6.0.)
- **Roadmap pivot.** Recruiter / CTO / Career narrative modes formally dropped — Roast + Mentor are the canonical two modes. Downstream slices renumber: v0.7.0 Caching, v0.8.0 Polish + Observability, v0.9.0 Beta hardening, v1.0.0 launch.

---

## [0.5.0] — 2026-05-18

### Added
- **GitHub OAuth sign-in.** Server-side OAuth flow with `read:user public_repo` scopes. Opaque server-side sessions stored in Postgres; the user's access token is encrypted at rest with AES-GCM.
- **Neon Postgres persistence.** Five tables (`users`, `sessions`, `analyses`, `analysis_runs`, `narratives`) provisioned via a single hand-authored Alembic migration. Anonymous flow unchanged.
- **Signed-in ingestion uses the user's GitHub token.** Each signed-in user gets a dedicated 5000/hr GitHub rate-limit budget instead of sharing the project's app-token quota.
- **`/me` history page.** Saved analyses listed in a sortable grid (recent / highest / lowest). Mobile responsive at 320 / 375 / 414 / 768.
- **`/share/[slug]` public read-only view.** Each saved analysis can be shared via an opt-in 12-character base64url slug (~72-bit entropy). Revoking generates a fresh slug, so old URLs stay revoked.
- **Save & Share controls** on `/u/[username]` for signed-in viewers. Anonymous viewers see no chrome change.
- **`/health` reports DB status.** Returns `{status, version, db}` so a flapping DB surfaces at the front door instead of cascading.
- **Site header** with sign-in pill / avatar menu (Base UI `Menu`), suspense-wrapped for clean SSR.
- **`NARRATIVE_BASE_URL` env var.** `NarrativeLLM` now accepts a custom OpenAI-compatible base URL so the narrative layer can run against Groq, OpenRouter, Cerebras, vLLM/Ollama, or any other OpenAI-compatible provider. Leaving the env var unset preserves the OpenAI default.
- **Vercel multi-service deployment.** Root `vercel.json` declares both `frontend` and `backend` services via `experimentalServices`. One Vercel project hosts both; the previous two-project layout retires.
- **`tools/compare_narratives.py`.** One-command local 4-way Groq model comparison (`llama-3.3-70b-versatile`, `openai/gpt-oss-120b`, `meta-llama/llama-4-maverick-17b-128e-instruct`, `moonshotai/kimi-k2-instruct-0905`) — runs ingestion + scoring through every candidate model, prints side-by-side outputs for manual quality judgement. Strips `<think>...</think>` blocks from reasoning models.

### Changed
- **Narrative provider switched to Groq + `llama-3.3-70b-versatile`** as the production default. Free tier, OpenAI-compatible, ~95% GPT-4o quality on creative writing, faster inference. OpenAI remains a drop-in alternative — only `NARRATIVE_BASE_URL` (Groq endpoint) and `NARRATIVE_MODEL` (Groq model id) change in env vars.
- **Sharpened roast & mentor system prompts.** Word target trimmed (roast 120-200, mentor 140-220) so outputs don't ramble; explicit failure-modes lists ("if it could appear on a LinkedIn endorsement, delete it"; banned vocabulary "keep grinding"/"you got this"/"exciting journey"/...); soft profanity allowed in roast for emphasis (`shit`, `crap`, `bullshit`, `hell`, `goddamn`, `holy hell`, `jesus`) with hard limits (no slurs, no -isms, no violent language, never insult the human's intelligence or worth); per-mode temperature (roast 0.95, mentor 0.55); evidence-rich payload now passes the full per-bucket `{points, max_points, evidence[]}` so the model can cite specific signals; tier ladder anchored in both system prompts to prevent invented tier names ("Senior Builder" hallucination); few-shot examples upgraded from ~50-word terse anchors to ~250-word evidence-dense anchors.
- `NarrativeCard` uses `useSyncExternalStore` against `localStorage` instead of `useEffect` setState — eliminates React 19's `react-hooks/set-state-in-effect` warning and adds free cross-tab sync. (Pre-v0.5.0 audit.)
- FastAPI route handlers (`/analyze`, `/narrative`) use the modern `Annotated[T, Depends(...)]` pattern. (Pre-v0.5.0 audit.)
- `react` / `react-dom` bumped `19.2.4` → `19.2.6` (patch). (Pre-v0.5.0 audit.)
- CORS middleware now allows `POST`, `DELETE`, and credentials so cookies round-trip from the frontend.

### Fixed
- **Neon Postgres URL scheme normalization.** Vercel's Neon integration emits `postgresql://...?sslmode=require&channel_binding=require` — SQLAlchemy without an explicit dialect tried to load `psycopg2` (not installed) and the function crashed at module load. `app.db.engine._normalize_async_url` now coerces any of `postgres://`, `postgresql://`, `postgresql+psycopg2://`, or `postgresql+psycopg://` to `postgresql+asyncpg://`, strips libpq-only query params asyncpg doesn't understand (`sslmode`, `channel_binding`, `gssencmode`, `target_session_attrs`, etc.), and opts into TLS via asyncpg's own `ssl=True` connect arg when the original URL signalled it.
- **OAuth state cookie path.** Previously set to `/auth`, which didn't match the Vercel multi-service callback URL `/_/backend/auth/callback`; the browser dropped the cookie and every callback hit returned `{"error":"invalid_state"}`. Cookie path is now `/` — matches everywhere, kept short-lived (10-min TTL) anyway so the broader scope is fine.
- **Share URL pointed at backend JSON, not frontend page.** `_public_share_url` derived its base from `OAUTH_REDIRECT_URL`, which on multi-service deploys includes the `/_/backend` service prefix. Switched to the first origin in `CORS_ALLOW_ORIGINS` — the frontend's canonical origin. Share URL is now `https://<host>/share/<slug>` (Next.js page) instead of `https://<host>/_/backend/share/<slug>` (raw JSON).
- **Save/Share controls rendered disabled** for signed-in viewers because `/u/[username]/page.tsx` looked up the analysis row by URL slug case (e.g. `shaan-alpha`) while the backend stored `target_login` as GitHub's canonical case (`Shaan-alpha`). No match → `analysisId = null` → button disabled. Now passes `report.username` (canonical case from the backend response) into the hint lookup AND compares case-insensitively as defence in depth.
- Cleared all 16 outstanding backend ruff warnings without regressing tests. (Pre-v0.5.0 audit.)

### Security
- GitHub access tokens never stored in plaintext. AES-GCM encryption at rest with a per-environment `SESSION_TOKEN_ENC_KEY`.
- OAuth state token bound to a short-lived `httpOnly` cookie + constant-time compare against the query param (CSRF defence per RFC 6749 §10.12).
- Share slug enumeration mitigated by 72-bit `secrets.token_urlsafe` entropy and identical 404 response for missing-vs-revoked slugs.
- `/auth/callback` never honours a `redirect_to` parameter — hard-coded `302 /` closes off open-redirect phishing.

---

## [0.4.0] — 2026-05-16

### Added
- **AI Narrative Layer** with real-time streaming Roast Mode and Mentor Mode breakdowns wrapping every engineering report.
- **SSE Streaming API (`/narrative/{username}`)** delivering prompt-injection-hardened, on-voice AI commentary token by token with zero perceived latency.
- **In-process LRU Caching** ensuring instant repeat visits and seamless mode toggling.
- **Daily Budget & Fallback Engine** protecting OpenAI quotas while maintaining a 100% resilient UI via high-quality deterministic fallback copy when offline.
- **Cinematic UI Controls** featuring a smooth `layoutId`-animated Mode Pill Toggle, live typing cursor indicator, and ambient glow effects matching the Apple HIG / Linear aesthetic standard.

---

## [0.3.0] — 2026-05-16

### Added
- **7-tier ladder** replacing the old multi-axis category model: Hobbyist · Student Builder · Entry-Level Engineer · Professional Developer · Senior Engineer · Staff Engineer · Principal Engineer. Band semantics `[lower, upper)` except Principal which includes 100.
- **Intra-tier sub-rank (1–100)** rendered alongside the tier name (e.g. "Senior Engineer · 47/100").
- **Position bar** on the results page: minimal-marker style with tier dividers, "X pts to <next tier>" caption, `role="progressbar"` semantics, lazy-loaded framer-motion animation.
- **Eight stackable badges**, all deterministic: OSS Contributor, PR Master, Maintainer, Star Magnet, Polyglot, Long-haul, Indie Hacker, Toolmaker. Each ships with a one-line evidence string.
- **Tier-gated depth signals**:
  - Professional+: per-repo license (SPDX-validated), workflow file counts, README length.
  - Senior+: PR review depth (avg body length across last 25 reviews), dependency file detection.
  - Staff+: commit message quality sampling, cross-repo contribution count.
- Two-pass scoring engine: base file-existence scoring → tier-gated enrichment → re-score on enriched profile.

### Fixed
- **`repo_quality.license_majority` (4 pts).** Deferred since v0.1.0. Finally fires when ≥50% of the top 10 non-fork repos carry an SPDX-recognised license. Makes the 100/100 ceiling reachable for the first time.

### Changed
- **Breaking — `/analyze/{username}` response shape.** `report.category: DeveloperCategory` removed; replaced with `report.tier: TierInfo` and `report.badges: list[Badge]`. Frontend types updated in lockstep. No live persistence exists yet, so no migration story is needed.

---

## [0.2.0] — 2026-05-15

### Added
- Next.js 16 + React 19 + Tailwind 4 frontend with landing page (`/`) and results route (`/u/[username]`). Mobile-first responsive across all breakpoints.
- `LazyMotion` (`framer-motion`) wired through a `FramerProvider` so animation features are lazy-loaded — smaller initial JS bundle.
- Loading skeleton mirroring the results layout (no layout jump between loading and loaded states).
- Segment-level `not-found.tsx` (on-voice "no such GitHub user") and `error.tsx` (retry + home, with optional digest reference) boundaries for `/u/[username]`.
- Search bar that accepts `github.com/<user>` URLs, `@user` shorthand, and validates the username pattern client-side before navigating.
- Backend `/analyze/{username}` GitHub-username validator — invalid input returns a clean 400 instead of a stack trace.
- Backend CORS middleware. Allowed origins configurable via `CORS_ALLOW_ORIGINS`; preview-deploy URLs supported via `CORS_ALLOW_ORIGIN_REGEX`.
- End-to-end integration test (`tests/test_analyze_e2e.py`) covering happy-path, 404 (unknown user), 400 (invalid username across 8 shapes), and 500 (missing token).
- Per-repo signal detection: ingestion now fetches each repo's root contents and populates `has_readme`, `has_tests`, `has_ci`, and `deployment_hints` (Dockerfile, vercel.json, fly.toml, netlify.toml, render.yaml, serverless, Heroku, Cloudflare, etc.).

### Fixed
- `/analyze` no longer wraps every exception as a 404. Real "not found" returns 404, GitHub HTTP errors return 502, anything else returns 500 with the full traceback logged.
- `consistency.score` previously crashed on `strptime(datetime, ...)` and `learning_trajectory.score` crashed comparing naive vs aware datetimes. Root cause: ingestion produced `YYYY-MM-DD` strings that Pydantic coerced into naive datetimes. Ingestion now writes tz-aware UTC datetimes directly.
- **Scoring engine signals now actually fire.** `_repo_from_rest` previously hardcoded `has_readme`, `has_tests`, and `has_ci` to `False` and only ever appended `"pinned"` to `deployment_hints`. ~28 of 100 scoring points were unreachable in production. Fixed by enriching the top 20 non-fork repos with their root-tree contents.
- A11y: minimum readable font size raised to `12px` (`text-xs`) for badges, the analysis ID line, the metadata grid, the error-digest line, and the footer.
- A11y: `aria-hidden="true"` on decorative icons in `SearchBar`, `ResultsView`, `not-found.tsx`, and `error.tsx`; `aria-label` on the external profile link.
- A11y: `ResultsView` semantic heading structure cleaned up — single `<main>` with a screen-reader-only `<h1>`, `<h2>` for sections.
- Performance: tightened animation timings in `ResultsView` so the aggregate score paints faster (LCP target < 2.5s).

### Changed
- `Report` JSON shape exposed to the frontend now uses `breakdown.<bucket>.points / max_points` — the previous draft type (`total_score`, `score`, `max_score`, untyped `evidence`) was wrong and would have crashed the UI.

---

## [0.1.0] — 2026-05-15

### Added
- Backend MVP skeleton using FastAPI, Pydantic v2, and `uv`.
- Async GitHub client with REST/GraphQL support and robust rate-limit handling.
- Deterministic scoring engine with scorers for `repo_quality` (30 pts), `engineering_maturity` (20 pts), `oss_collab` (15 pts), `consistency` (10 pts), `recruiter_signal` (15 pts), and `learning_trajectory` (10 pts).
- Ingestion layer for GitHub profiles, pinned repositories, language statistics, external PR/review activity, multi-repo commit patterns, and professional verification markers.
- REST API endpoint `/analyze/{username}` for end-to-end ingestion and scoring.
- Scoring engine orchestrator that aggregates 6 category scorers into a final weighted scorecard with automated developer categorization (e.g., Senior Engineer, OSS Contributor).
- Unit testing suite with fixture profiles for every scorer and integration tests for the scoring engine.


---

## [0.0.1] — 2026-05-15

### Added
- Automated GitHub Release pipeline at [`.github/workflows/release.yml`](./.github/workflows/release.yml). Pushing a `vX.Y.Z` tag now extracts the matching CHANGELOG section and publishes it as a GitHub Release. Prerelease tags (e.g. `v0.1.0-rc.1`) are flagged as prereleases automatically.

### Changed
- [`AGENTS.md`](./AGENTS.md) rule 3 extended: every version bump — minor and patch alike — must ship as a GitHub Release. There are no internal-only version bumps. Changelog entries are now written as public release notes, not internal logs.

### Notes
- This is the first patch release. It exists to install the release pipeline itself, so future version bumps automatically produce public releases.

---

## [0.0.0] — 2026-05-15

### Added
- Initial repository scaffolding.
- `README.md` — project intro and documentation index.
- `AGENTS.md` — the five rules of engagement for every agent and contributor.
- `CLAUDE.md` — Claude-specific pointer to `AGENTS.md`.
- `PLAN.md` — full versioned roadmap from v0.0.0 → v1.0.0.
- `CHANGELOG.md` — this file.
- `ARCHITECTURE.md` — system design and MCP ecosystem.
- `docs/PRODUCT_VISION.md` — personality, scoring rubric, voice.
- `docs/TECH_STACK.md` — every dependency and why.
- `docs/PROGRESS_LOG.md` — running narrative log.
- `.gitignore` — Node, Python, env, and OS noise.
- Persistent agent memory entries under `~/.claude/projects/.../memory/` for the five durable rules and the project profile.

### Decided
- **Backend host: Vercel Functions (Fluid Compute).** Single dashboard with the frontend, OIDC env handoff, native marketplace integration with Neon + Upstash. Long re-ingestion (v0.7.0+) will be chunked via Vercel Cron.

### Notes
- No application code yet. Repository contains only documentation, license, and configuration.
- All future work proceeds version-by-version per `PLAN.md`.

---

<!--
Template for new releases:

## [X.Y.Z] — YYYY-MM-DD

### Added
- ...

### Changed
- ...

### Fixed
- ...

### Removed
- ...

### Security
- ...
-->
