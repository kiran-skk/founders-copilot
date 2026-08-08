# Performance — Phase 5c

Before/after measurements for the three changes in this phase: the Dashboard
query waterfall, code-splitting the Markdown renderer, and targeted
memoization. Captured against a local production build (`next build` +
`next start`), not dev mode, so results aren't skewed by dev-only overhead.

No Lighthouse CLI is installed in this environment, so there's no Lighthouse
score here — that's a real gap, not an oversight, and worth adding
(`@lighthouse-ci` or similar) if formal Core Web Vitals scoring becomes a
recurring need. What's below is measured directly: actual bytes transferred
per route (Playwright network interception, not `content-length` headers,
which several responses omitted), actual request-start timestamps (query
waterfall shape), and browser Navigation/Paint Timing APIs.

## 1. Dashboard bundle size

Dashboard never shows a report in its initial state used for this test
(`status: "draft"`), so `react-markdown`/`remark-breaks` (a ~116KB chunk)
should never load there.

| | Before | After |
|---|---|---|
| JS requests | 11 | 10 |
| Total JS transferred | 744.3KB | 643.4KB |
| Markdown-parser chunk loaded? | **Yes** (bug) | **No** |

**-100.9KB (-13.5%)** on every Dashboard visit that doesn't have a report
available yet — which is most first visits, since a fresh engagement starts
in `draft`.

Report page itself is unaffected either way (774.3KB → 793.5KB — a slight
increase from the `next/dynamic` wrapper's own small overhead, expected and
irrelevant since that chunk was always required there).

## 2. Dashboard query waterfall

**Before:** `DashboardView` held one `useEngagement` query and returned a
single `<LoadingState>` for the whole page while it was `isPending`; the
three sibling sections (`PlannerStatusSection`, `RecentEventsSection`,
`ReportSection`) weren't even mounted — and therefore couldn't fire their
own queries — until that first query resolved. A textbook two-step
waterfall for two of those three sections, since neither actually needs the
engagement summary to have loaded first.

**After** (measured, with an artificial 150ms network delay added to make
overlapping vs. sequential requests distinguishable):

| Query | Start offset |
|---|---|
| `GET /engagements/{id}` | 113ms |
| `GET /engagements/{id}/planner` | 113ms |
| `GET /engagements/{id}/events` | 113ms |
| `GET /engagements/{id}/report` | 292ms |

Three of four queries now fire within the same event loop tick — the
`engagementId` they all actually depend on is already known synchronously
from the URL, so there was never a real reason for `planner`/`events` to
wait. `report` genuinely can't fire until `engagement.status` is known
(whether the report even exists depends on it) — that's not the artificial
waterfall being described here, it's an unavoidable data dependency, and
it now depends on nothing else *but* that.

## 3. Memoization

`RegionCard` and `EventRow` wrapped in `React.memo` — targeted, not
blanket (`CLAUDE.md`'s no-abstraction-beyond-what's-needed). Not
independently benchmarked with a number: the win is avoiding unnecessary
re-renders when a parent list re-renders for a reason unrelated to a given
row/card's own props, which doesn't show up as a single measurable metric
the way bundle size or request timing does — verified by code review and
the existing Playwright suite continuing to pass (44/44), not a
before/after number.

## What wasn't measured

- **Lighthouse LCP/INP/CLS scores** — no Lighthouse tooling installed; the
  paint-timing numbers captured via `performance.getEntriesByType("paint")`
  are a partial substitute (Dashboard's FCP didn't reliably fire in this
  synthetic test harness — likely because the draft-state page has almost
  no paint-worthy content — Report's FCP measured ~560ms in both
  before/after runs, effectively unchanged since that route's content
  shape didn't change).
- **Real network conditions** — all measurements are localhost, zero real
  latency/jitter; the waterfall table above used an artificial delay
  specifically to make the *shape* (concurrent vs. sequential) visible,
  not to represent real-world timing.
