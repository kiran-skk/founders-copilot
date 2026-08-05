# Frontend Architecture — Design Note

Written before any Milestone 11 code, per the same discipline as every design note since `docs/icp_scoring.md`. Covers only what you asked for: state hierarchy, API ownership, page map, component hierarchy, and React Query ownership — not screens, not components in detail.

## 0. A gap this note surfaces, not silently works around

Roadmap 11.1 says "Apply the locked design system... to the existing `web/` app," building on Milestone 3.5's thin slice. **Milestone 3.5 was never built** — there is no `web/` directory, and looking back through the actual milestone sequence, work went straight from Milestone 6 to Milestone 7 without it. Flagging this now because it changes what Milestone 11 actually is: not "polish an existing app," but the app itself, starting from zero.

More significantly: **the FastAPI interface layer can't support the page map below yet.** Today `interface/app.py` exposes exactly two routes:
- `GET /health`
- `GET /engagement/{id}/graph` — the Milestone 4.5 Developer Debug View, a single bundled snapshot (regions + events + stale regions + capability graph all in one response)

There is no way, via HTTP, to create an engagement, submit founder input, trigger the Planner to actually run anything, or fetch a generated report. `interface/dependencies.py` doesn't even construct an `LLMProvider` — every agent dispatch so far in this project has happened directly in Python (tests, not through the API). Your "one API per screen" rule (§2) is the right target, but getting there requires building the endpoints first, not just consuming ones that already exist. This is real Milestone 11 scope, not a detour from it — it directly supports the UI, which is the bar you set for adding backend work at this stage.

## 1. State hierarchy

Mirrors the backend exactly, per your instruction:

```
Application → Engagement → Strategy Graph → Region → Record
```

No parallel frontend data model. A `Record` on the frontend is the same shape `StrategyGraphRecord` already is on the backend (status, confidence, version, facts, recommendation) — the API layer's job is to expose that shape, not reshape it into something UI-specific. Reusing `reporting/projection.py`'s `RegionProjection` shape for the Strategy Graph page's per-region data (rather than a third, UI-only shape) keeps this honest.

## 2. API layer (new — see §0) and ownership

Locked down to your exact list — nothing more:

| Page | Route | Backend behind it |
|---|---|---|
| Dashboard | `POST /engagements`, `GET /engagements/{id}` | `repository.create_engagement` + `create_candidate`/`promote_record` for `founder_input` (POST); `repository.get_engagement` (GET) |
| Strategy Graph | `GET /engagements/{id}/graph`, `GET /engagements/{id}/regions/{region}` | `/graph`'s behavior is unchanged from Milestone 4.5, but its path is renamed from `/engagement/{id}/graph` (singular) to match every other Milestone 11 route — a mixed singular/plural prefix across the same API was worse than a one-line rename; the one pre-existing test asserting the old path was updated alongside it. `/regions/{region}` is new: one region's CURRENT record + history, so `RegionCard` (§4) can fetch its own detail without the page pulling the entire graph just to expand one card |
| Timeline | `GET /engagements/{id}/events` | `repository.get_events` |
| Planner | `GET /engagements/{id}/planner`, `POST /engagements/{id}/run` | `engagement.current_planner_state` + `find_stale_regions` (GET); `Planner.run_sequence`/`cascade_rerun`/`resolve_red_team` (POST) |
| Report | `GET /engagements/{id}/report?format=markdown\|pdf` | `reporting/projection.py` + the matching renderer — **first time `reporting/` is wired to the interface at all**, it's only ever been called directly from tests |

`POST /engagements/{id}/run` is the one genuinely new design decision: dispatching the full 11-agent chain takes real wall-clock time (real LLM calls, not the fake provider tests use). For v1, this is a **synchronous, blocking** endpoint — call it, wait, get the final state back — matching exactly how `Planner.run_sequence()` is already called in every test. No job queue, no polling endpoint, no websocket. That's a deliberate, named limitation for Milestone 12 to reconsider if a real engagement's full chain proves too slow for a blocking HTTP call in practice — not something to solve speculatively now.

`interface/dependencies.py` gets one new singleton: an `AnthropicProvider` reading `ANTHROPIC_API_KEY` from the environment (the SDK's own default when `api_key=None` — `integrations/anthropic_provider.py` already supports this, it's just never been constructed outside a test).

## 2a. DTOs — React never sees an internal model

Every endpoint above returns its own response schema, defined in `interface/schemas.py` — extending the pattern already established there (`GraphSnapshot`, `RegionSnapshot`, `EventSnapshot`), not introducing a new one. None of them are `StrategyGraphRecord`, `AgentOutput`, or `Engagement` serialized directly, even where the shape looks similar today. The point isn't that today's shapes differ — it's that a future backend refactor (a field rename, a new lifecycle status) shouldn't force a frontend change unless the DTO's own contract actually changed. `interface/schemas.py` is the seam; nothing downstream of it reaches back past it.

## 3. Page map

Exactly your five, nothing more:

```
Dashboard → Strategy Graph → Timeline → Planner → Report
```

## 4. Component hierarchy

```
<App>
  <Sidebar>
  <Dashboard>
    <NewEngagementForm>
    <EngagementSummary>     # GET /engagements/{id} — no list-all endpoint in v1, see §7
  <Timeline>
    <EventList>
  <StrategyGraph>
    <PlannerStatus>
    <RegionGrid>
      <RegionCard>          # summary from useEngagementGraph(id); its own detail fetch on expand (useRegion(id, region))
  <Report>
    <ReportViewer>           # renders the Markdown response; a "Download PDF" link hits ?format=pdf directly, no client-side rendering
  <Planner>
    <PlannerStatus>
    <RunButton>               # POST /engagements/{id}/run
```

No business logic inside any component — `RegionCard` renders a DTO-shaped prop, it doesn't compute staleness or interpret status itself. `RegionCard` is the one component with its own query (`useRegion`), because "one route per page" doesn't mean *zero* per-component fetches when a component is itself an on-demand detail view (expand-to-see-history) rather than page content — the rule is no silent duplicate fetching of what the page already has, not a ban on every child ever calling `useQuery`.

## 5. React Query ownership

One query hook per page-level route, owned by the top-level page component; children consume props, they don't fetch — except `RegionCard`'s own on-demand detail query, per §4:

```
Dashboard    → useCreateEngagement() / useEngagement(id)
StrategyGraph → useEngagementGraph(id)   [+ RegionCard's own useRegion(id, region) on expand]
Timeline     → useEngagementEvents(id)
Planner      → useEngagementPlanner(id) / useRunEngagement(id)
Report       → useEngagementReport(id, format)
```

`EventList`, `ReportViewer`, `PlannerStatus`, etc. never call `useQuery` themselves.

## 6. UI philosophy

Carried over explicitly, not left implicit: the same "everything is explicit" instinct as the backend (ADR-018, ADR-026). No spinner-and-magic — every screen shows the actual mechanism: version numbers, confidence scores, `BLOCKING`/`WARNING` severities, retry counts, planner state. The Strategy Graph page in particular is a UI on top of the exact same data the Developer Debug View already exposes — not a new abstraction, a friendlier rendering of one that exists.

## 8. Request/response lifecycle

The last design artifact before any API code — one sequence per representative endpoint, not all eight (the GET-only ones not shown here are all a straight `Repository → DTO → Response`, with no intermediate layer worth diagramming).

```
POST /engagements
  → ApplicationService.create_engagement(company_name, founder_brief)
      → Repository.create_engagement, create_run
      → Repository.create_candidate("founder_input") + promote_record
  → EngagementSummaryDTO
  → 201

POST /engagements/{id}/run
  → ApplicationService.run_engagement(id)
      → constructs a fresh Planner (repository, LLMProvider, registry) — not
        the shared repository/registry singletons; a fresh Planner per call
        avoids one engagement's dispatch state leaking into another's
      → Planner.run_sequence(research → ... → investor)
      → Planner.resolve_red_team(...)   [handles its own retry/escalation loop, ADR-024/025]
  → RunResultDTO (dispatched_regions, red_team verdict, stale_regions, engagement status)
  → 200

GET /engagements/{id}/report?format=markdown|pdf
  → ApplicationService.get_report(id, format)
      → reporting/projection.build_projection(repository, id)
      → reporting/markdown_renderer.render_markdown  OR  reporting/pdf_renderer.render_pdf
  → PlainTextResponse (markdown)  OR  Response(media_type="application/pdf")
  → 200
```

`ApplicationService` is the seam every one of these goes through (`interface/service.py`) — no route handler calls `Planner` or `repository` directly. It has no FastAPI imports, so it's exactly as usable from a future CLI or batch runner as from HTTP, per your recommendation.

One thing this sequencing forced a real decision on: `AsyncAnthropic` (inside `AnthropicProvider`) validates `ANTHROPIC_API_KEY` at construction, not at first call. Constructing it eagerly as a module-level singleton (the same pattern used for `repository`/`registry`) would crash `/health` and every read-only endpoint if the key isn't set. `ApplicationService` instead receives a *factory* for the LLM provider, not an instance — it's only constructed, and only validated, inside `run_engagement()`, the one path that actually needs it. A missing key surfaces as a 503 from `POST /run` specifically, never as the whole API failing to start.

## 8a. `ApplicationService` is the frozen application contract

As of Milestone 11.1, this is the stable surface the Next.js app builds against — it doesn't reach around it to `Planner`/`repository`/`reporting/` directly, the same way no route handler does:

```python
class ApplicationService:
    create_engagement(company_name: str, founder_brief: str) -> Engagement
    get_engagement(engagement_id: UUID) -> Engagement
    run_engagement(engagement_id: UUID) -> RunOutcome           # async
    get_graph_data(engagement_id: UUID) -> GraphData
    get_region(engagement_id: UUID, region: str) -> RegionDetail
    get_events(engagement_id: UUID) -> list[Event]
    get_planner_status(engagement_id: UUID) -> tuple[Engagement, list[str]]
    get_report(engagement_id: UUID, report_format: Literal["markdown", "pdf"]) -> bytes | str
```

Evolving business logic means changing what's *behind* these methods, not adding a new place that calls `Planner`/`repository` directly. `interface/schemas.py`'s DTOs (§2a) are the HTTP-facing contract on top of this; this is the one underneath it.

## 7. Explicitly out of scope for Milestone 11

- Async job execution / polling / websockets for `POST /engagements/{id}/run` — named limitation, §2.
- `GET /engagements` (list-all) — not in the locked-down endpoint list; v1's Dashboard is a create-and-view-one flow, not a multi-engagement list. Revisit only once there's an actual need to switch between engagements from the UI.
- Any new backend capability not directly required by one of the five pages above — per your own stated bar for this stage.
- The one-page architecture diagram you mentioned for before Milestone 12 — noted, not built here; it belongs after the frontend exists to diagram.
