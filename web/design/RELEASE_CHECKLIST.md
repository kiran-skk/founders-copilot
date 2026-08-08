# Release Checklist — Phase 5e (Production Readiness)

What's actually in place after Phase 5e, and the process for shipping and
verifying a deploy. Written as a checklist to run through before/after every
release, not just a one-time Phase 5e report.

## Pre-deploy

- [ ] `npm run lint` clean
- [ ] `npm run build` clean
- [ ] `npx playwright test` — chromium, mobile-chromium, and firefox all
      green. WebKit: expect some `.fill()`-related failures unrelated to
      real user behavior — see **Browser compatibility** below before
      treating a WebKit failure as a regression.
- [ ] `npm audit` — 0 vulnerabilities (currently true)
- [ ] No new `NEXT_PUBLIC_*` env vars added without checking they're safe
      to expose client-side (currently only `NEXT_PUBLIC_API_BASE_URL`)
- [ ] Vercel project's `NEXT_PUBLIC_API_BASE_URL` production env var is
      set — a production build now fails loudly at build time if it's
      missing (`next.config.ts`), so this should be self-enforcing going
      forward, but confirm on first read of this checklist

## Deploy

Standard flow — Vercel (frontend) + Railway (backend), independent deploys.
No CI/CD pipeline exists yet (manual `vercel deploy --prod` from this
session's history); if one gets added, it should run the pre-deploy
checklist above as gates.

## Post-deploy smoke test

Run against the real, live deployment — no mocking:

```
cd web
npm run smoke -- https://<your-production-url>
```

Checks: Dashboard loads, the create-engagement form is the primary path,
creating a real engagement redirects into its workspace with a real ID, no
error card renders. Exits non-zero on any failure. This is the checked-in,
reusable version of the throwaway verification scripts used repeatedly
during this project's redesign — see `scripts/smoke-test.mjs`.

## Rollback

- **Vercel**: `vercel rollback` promotes the previous production
  deployment, or use the Vercel dashboard's "Promote to Production" on any
  prior deployment listed under the project's Deployments tab. Takes
  effect immediately, no rebuild required.
- **Railway**: use the Railway dashboard's deployment history to redeploy
  a previous build, or `railway rollback` if using the CLI.
- Frontend and backend deploy independently — a bad frontend deploy can be
  rolled back without touching Railway, and vice versa, as long as the DTO
  contract between them hasn't changed incompatibly (`tests/test_contract.py`
  on the backend exists specifically to catch that class of break before
  it ships).

---

## What Phase 5e added

### Error resilience
- `global-error.tsx` — catches errors in the root layout itself (rare);
  deliberately dependency-light (no design-system components, no
  framer-motion) so the fallback can't fail for the same reason the thing
  it's catching did.
- `error.tsx` per route (dashboard, graph, planner, report, timeline) —
  `AppShell` (sidebar/topbar) stays mounted around these, so one page's
  crash doesn't blank the whole app.
- **Not added**: runtime response-shape validation (e.g. zod) for
  `lib/api.ts`. The app is fully typed but has no runtime guarantee that a
  200 response actually matches its declared DTO shape — a real gap, but
  adding a validation layer is an architecture-level decision (new
  dependency, error-handling strategy for a validation failure), not
  something to add unilaterally while hardening error *boundaries*. The
  boundaries above at least catch the resulting render failure gracefully
  now instead of blanking the app. Flagging for a future ADR if this
  becomes a real problem.

### Observability
- `lib/errorReporting.ts` + `GlobalErrorListener` — catches errors outside
  React's render (event handlers, timers, unhandled promise rejections)
  and reports them with structured context (route, digest). Console-only
  today — **no external vendor (Sentry, Vercel Analytics, etc.) has been
  added**; that's a product/cost decision for you to make, not something
  to slip in while hardening error handling. The reporting call is
  centralized in one function specifically so wiring a real vendor later
  is a one-file change.

### Environment & config hardening
- A production build on Vercel now fails at build time (not silently at
  runtime) if `NEXT_PUBLIC_API_BASE_URL` is unset.
- Security headers on every route: `Content-Security-Policy`,
  `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`,
  `Permissions-Policy`, `X-Content-Type-Options: nosniff`.
  - CSP's `connect-src` is scoped to the parsed origin of
    `NEXT_PUBLIC_API_BASE_URL` (falls back to `*` only when that var is
    unset, e.g. local dev).
  - `'unsafe-eval'` is included in `script-src` **only outside production**
    — React's dev mode needs it for its debugging overlay; a real CSP
    violation caught this breaking `next dev` (and the whole e2e suite)
    across every browser during this phase's own verification.
  - Verified locally against a production build (`next build && next start`):
    0 CSP violations across all 5 pages, the RegionCard expand animation,
    and the mobile nav drawer. **Not yet verified against the live Railway
    origin in a real cross-origin request** — do this on first deploy
    after this phase ships, since `connect-src` behavior can only be fully
    confirmed against the real production origin.
- `.env.local` (contains a Vercel OIDC token) confirmed gitignored
  (`web/.gitignore`'s `.env*` pattern) — never tracked, no exposure.

### Browser compatibility
- `browserslist` in `package.json`: last 2 versions of Chrome, Firefox,
  Safari, Edge — covers OKLCH colors (Phase 1) and `@container` queries
  (Phase 5b), both baseline-supported there.
- Firefox and WebKit added as Playwright projects (`playwright.config.ts`)
  for the same 5-spec suite already used for chromium/mobile-chromium.
- **Real bug found and fixed**: `Input` (used for every single-line text
  field in the app) wrapped `@base-ui/react`'s `InputPrimitive`, which had
  a confirmed WebKit-only bug — a field's value silently reset whenever a
  *sibling* field was filled afterward. Reproduced directly, isolated from
  Playwright noise (`.fill()` field A → value present; `.fill()` field B →
  field A's value resets to `""`). This would have affected real Safari
  users, not just tests. Fixed by swapping to a plain native `<input>`
  (`Textarea` already used this pattern successfully) — same styling, no
  visual change.
- **Known test-tooling limitation, not a product bug**: 13 WebKit
  Playwright tests still fail using `.fill()` to populate a field
  immediately before clicking a submit/load button — the value never
  reaches React's controlled-input state in time under WebKit's automation
  protocol. Confirmed via `.pressSequentially()` (real keystroke
  simulation) on the identical flow: works perfectly, correct state
  update, correct navigation. This is a documented category of
  Playwright+WebKit `.fill()` limitation, not something real Safari users
  (who always generate real input events) would ever hit. Rewriting the
  whole e2e suite's `.fill()` calls to `.pressSequentially()` for
  WebKit-only benefit was judged disproportionate — flagging here instead
  so a future WebKit failure is triaged correctly rather than assumed to
  be a regression.

### Security review
- `ReportContent.tsx`: confirmed no `rehype-raw` plugin is used (LLM-
  originated Markdown never renders as raw HTML — react-markdown escapes
  it) — now has an explicit code comment marking this as a deliberate XSS
  boundary, so a future dependency bump doesn't casually reintroduce it.
  Also added `rel="noopener noreferrer"` to rendered links (defensive;
  no live vector today since links don't open in a new tab, but cheap to
  add before they might).
- `npm audit`: 0 vulnerabilities.
- Confirmed only one `NEXT_PUBLIC_*` variable exists in the codebase
  (`NEXT_PUBLIC_API_BASE_URL`) — nothing else is accidentally client-exposed.
- Secret scan across tracked source (common API-key/token patterns): clean.
