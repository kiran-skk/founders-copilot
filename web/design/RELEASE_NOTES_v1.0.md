# Founder's Copilot — v1.0.0 Release Notes

An AI Operating System for Go-To-Market Strategy: create an engagement,
dispatch a multi-agent analytical chain across GTM regions (research,
pricing, messaging, and more), and get an executive-ready strategy report —
with confidence, reasoning, and evidence attached to every conclusion, not
just the answer.

This is the first release that's a coherent product, not a collection of
working endpoints. Everything below shipped across this project's UI
redesign effort and the five-phase quality pass (Accessibility →
Responsiveness → Performance → Motion → Production Readiness) that followed
it.

## New

- **Engagement creation** — start from inside the product (company name +
  founder brief) instead of needing an out-of-band UUID. Minimal by design:
  no templates, no collaboration, no multi-step wizard.
- **Executive Dashboard** — engagement status, Planner state, recent
  events, and the report, in one view.
- **Strategy Graph** — every region's conclusion organized as Key Findings
  → Relationships/Dependencies → Recommendation → Risks & Open Questions →
  Confidence → Supporting Evidence. No raw agent names, internal IDs, or
  JSON exposed.
- **Planner** — trigger a run, see per-region dispatch outcomes (not an
  assumed blanket "success"), and the Red Team's verdict before a report
  is trusted.
- **Timeline** — the full, chronological, append-only event log for an
  engagement.
- **Reports** — real rendered Markdown (headings, lists, emphasis — not a
  monospace text dump) plus a PDF download.
- **Confidence as a first-class primitive** — a consistent 4-tier model
  everywhere confidence appears: High (proceed), Moderate (review
  assumptions), Low (requires founder input), Blocked (insufficient
  evidence) — not a bare percentage with different meaning by page.

## Improvements

- **Design system** — one shared vocabulary for status, confidence,
  spacing, typography, and presentation primitives (`DetailRow`,
  `EventList`, `StatusBadge`, `ConfidenceIndicator`, `StructuredDataView`)
  across every page.
- **Accessibility** — keyboard navigation, a skip-to-content link,
  `aria-current` on active nav, screen-reader–announced errors and form
  validation, a WCAG contrast fix, and `eslint-plugin-jsx-a11y` wired in
  to catch regressions going forward.
- **Responsiveness** — a mobile nav drawer (reusing the same sidebar, not
  a duplicate), container-query-based layouts (not viewport breakpoints,
  which silently misbehave when a component moves to a narrower context),
  verified with checked-in visual baselines across 4 breakpoints.
- **Performance** — the Dashboard's four data queries fire concurrently
  instead of an artificial two-step waterfall; the Markdown renderer
  (~116KB) now loads only where it's actually shown, not on every route;
  targeted memoization on the components that re-render most. Measured,
  not assumed — see `PERFORMANCE.md`.
- **Motion** — restrained, functional animation only: expand/collapse,
  a confidence-bar fill, loading-to-content cross-fades, subtle page
  transitions. Every animation respects `prefers-reduced-motion` globally,
  verified directly (not assumed).
- **Production hardening** — per-page error boundaries so one page's crash
  doesn't blank the app, structured error logging, security headers
  (CSP, X-Frame-Options, Referrer-Policy, and more), a build-time check
  that catches a missing API URL before it ever reaches production, and
  cross-browser test coverage (Chrome, Firefox, Safari engines).

## Fixed

- **Planner dispatch correctness** — a halted run used to report false
  success on downstream regions; it now halts and escalates correctly
  (`DispatchResult`/`DispatchStatus` refactor).
- **Status badge coverage** — `PlannerState.COMPLETE` was missing a badge
  mapping, caught in a full-app consistency audit.
- **Markdown rendering** — reports were plain unstyled text; multi-field
  sections separated by single newlines collapsed onto one run-on line
  under default Markdown rules.
- **Raw data exposure** — nested JSON objects (ICP scoring, facts,
  recommendations) were dumped via `JSON.stringify`; now rendered through
  a real structured-data view.
- **Dashboard load waterfall** — three independent queries were waiting on
  a fourth they didn't actually depend on.
- **A confirmed WebKit-only bug** in the shared `Input` component (a
  third-party primitive) that silently reset a field's value when a
  sibling field was filled — found by this release's new cross-browser
  test coverage, fixed by switching to a plain native `<input>`.
- **An unreachable CSS breakpoint** in the Strategy Graph's 3-column grid,
  caught by this release's visual-regression baselines, not by any
  automated test.

## Known limitations

Deliberately out of scope for v1.0 — a coherent MVP surface, not an
attempt to cover every product direction at once:

- **Collaboration** — no sharing, comments, or multi-user permissions.
- **Knowledge ingestion** — no document uploads or external connectors;
  the founder brief is the only input.
- **Decision Inbox** — no cross-engagement view of pending founder
  decisions.
- **Global search / command palette** — not present.
- **Notifications / watchlists** — no async notification when a run
  completes or needs input; the app must be open to see status changes.
- **Multi-workspace support** — one engagement at a time, no org-level
  workspace concept.
- **No background worker** — Planner runs execute synchronously; a real
  engagement's run can take a while with the requester's tab open.
- **No runtime API response validation** — the frontend trusts the
  backend's response shape matches its typed DTOs; a mismatch fails as an
  unhandled render error (now caught gracefully by error boundaries,
  but not prevented).
- **No formal Lighthouse/Core Web Vitals score** — no Lighthouse CLI is
  installed in this environment; performance was measured directly
  (bundle size, query timing, paint timing) instead.
- **WebKit test coverage has a known gap** — 13 Playwright tests fail
  under WebKit due to a `.fill()`-vs-controlled-input timing quirk in
  Playwright's WebKit automation, not a real product bug (verified: real
  keystroke simulation works correctly on the identical flow). See
  `RELEASE_CHECKLIST.md`.

## Upgrade path to v1.1

Recommended next steps, in rough priority order:

1. **Usability sessions** with real founders/strategy leads — the
   highest-leverage next input, now that the product surface is stable
   enough to test meaningfully.
2. **Observability vendor decision** — the error-reporting hook exists
   (`lib/errorReporting.ts`) but is console-only; wire a real service
   (Sentry, Vercel Analytics, or similar) once that's chosen.
3. **CSP verified against the live Railway origin** — the security headers
   were verified locally against mocked same-origin requests; confirm
   `connect-src` behaves correctly against the real cross-origin backend
   on first production deploy.
4. Everything in **Known limitations** above, prioritized by what
   usability sessions surface — not assumed in advance.
