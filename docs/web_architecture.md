# Web Architecture — Design Note

Written before any Phase B code, per ADR-027 and the same discipline as `docs/icp_scoring.md`, `docs/founder_decision_investor.md`, `docs/report_generator.md`, and `docs/frontend_architecture.md`. That earlier note locked the *boundary* (pages, endpoints, DTOs, React Query ownership per page). This one locks the *inside* of `web/` — how the app is organized once code exists.

## 1. Directory structure

```
web/src/
  app/                # Next.js App Router: routes only, no business logic
    dashboard/
    graph/
    timeline/
    planner/
    report/
    layout.tsx         # <App> shell: <Sidebar> + page content
  components/          # shared, business-agnostic UI (Button, Card, Badge, ...)
  features/            # one folder per page, per §2
    dashboard/
    graph/
    timeline/
    planner/
    report/
  hooks/                # cross-feature hooks only (e.g. useEngagementId from the URL)
  lib/
    api.ts              # the one typed API client (§4)
    queryKeys.ts         # centralized React Query key factory (§4)
  providers/
    QueryProvider.tsx
  types/
    dto.ts               # mirrors interface/schemas.py's DTOs, nothing else
```

`app/` stays thin by construction — a route file imports a `features/<name>` component and renders it, it doesn't itself fetch or compute anything. This mirrors `interface/app.py`'s own shape (route handlers thin, `ApplicationService` does the work) on the frontend side.

## 2. Component ownership

- **`app/layout.tsx`** — the `<App>` shell: `<Sidebar>` (page navigation, per `frontend_architecture.md`'s five-page map) plus a slot for page content. Owns no data.
- **`features/<page>/`** — one folder per page (`dashboard`, `graph`, `timeline`, `planner`, `report`). Each folder's top-level component is the one that owns that page's React Query hook (`frontend_architecture.md` §5) and passes data down as props. A `RegionCard` inside `features/graph/` is the one documented exception — its own on-demand detail query, not a page-level fetch (§5 of that note).
- **`components/`** — shared, business-agnostic UI (buttons, cards, badges, layout primitives). A component here must never import from `features/` or know what an "engagement" or a "region" is — if it needs that knowledge, it belongs in `features/`, not `components/`.

## 3. State ownership

Three kinds of state, each with exactly one owner — no fourth kind introduced speculatively:

- **Server state** — React Query, exclusively. Every DTO the API returns lives in the query cache, not in `useState`.
- **Local UI state** — component `useState`/`useReducer` for things that are purely presentational (an expanded `RegionCard`, a form's in-progress input before submit).
- **URL state** — the active engagement ID and the active page live in the URL (Next.js route params), not in a store. Refreshing the page or sharing a link must reproduce the same view.

**No global state library** (Redux, Zustand, Jotai, ...) until a concrete cross-page need appears that these three don't cover. Per ADR-027, this is a default to revisit only against an actual requirement, not a speculative capability to build ahead of one.

## 4. API layer

```
lib/api.ts        — one typed function per endpoint in frontend_architecture.md §2, each
                     returning a type from types/dto.ts. No component calls fetch() directly;
                     no component constructs a URL string.
lib/queryKeys.ts   — a query key factory (e.g. queryKeys.engagement(id), queryKeys.graph(id)),
                     so cache invalidation after POST /run doesn't rely on hand-typed key arrays
                     scattered across features/.
```

`lib/api.ts` is the frontend's mirror of `interface/service.py`: the one seam every feature goes through, never bypassed. A feature hook (`useEngagementGraph`, `useRunEngagement`, ...) wraps a `lib/api.ts` function in `useQuery`/`useMutation` — the hook lives in the feature folder that owns it (§2), the underlying HTTP call lives in `lib/api.ts`.

## 5. Error handling

Every page-level query renders exactly four states, explicitly — no state left implicit or collapsed into another:

```
loading  → skeleton or spinner, never blank
empty    → e.g. "No regions yet — run the engagement to populate the Strategy Graph"
error    → the actual error (a 503 from POST /run because ANTHROPIC_API_KEY isn't
           configured is a different message than a 404), plus a retry action
success  → the real content
```

"Empty" and "error" are deliberately distinct states, not folded together — a freshly created engagement with no regions yet is not a failure, and treating it like one would misrepresent a normal, expected state as broken. This is the same "everything is explicit" instinct `frontend_architecture.md` §6 already named for the UI generally, applied specifically to the states every query can be in.

## 6. Styling

Tailwind for layout/spacing/typography, shadcn/ui for component primitives (built on Radix, so accessibility isn't reinvented per component), Framer Motion for the transitions explicitly called for in the roadmap (Timeline, state changes) — not applied ambiently everywhere. No design-token layer beyond Tailwind's own theme config until a second consumer of those tokens exists (e.g. a design system shared with another app) — one more instance of not building an abstraction ahead of a second real need.

## 7. Rules

- No component calls `fetch`/`axios`/etc. directly — only `lib/api.ts` does, and only React Query hooks call `lib/api.ts`.
- No component receives or holds a backend domain model — only `types/dto.ts` shapes, matching `interface/schemas.py` field-for-field (ADR-027, `frontend_architecture.md` §2a).
- `features/<page>/` owns that page's UI and data; it does not import from another feature folder. Shared logic moves to `components/`, `hooks/`, or `lib/` instead of being imported cross-feature.
- `components/` stays business-agnostic — no component there imports from `features/` or references domain vocabulary ("engagement," "region," "planner state").
