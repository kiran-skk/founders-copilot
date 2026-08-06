# Founder's Copilot — Implementation Roadmap

Each milestone is a vertical slice that leaves the application runnable. Each numbered task is small enough to be one build step. See `CLAUDE.md` for the Definition of Done and Commit Discipline that apply after every milestone, and `docs/ARCHITECTURE_DECISIONS.md` for the rationale behind the choices referenced here.

**Execution order** (sections below stay numbered by content area, not build order): 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12. Milestone 3.5 (a thin vertical-slice frontend, originally planned between 6 and 7) was never built — work went straight from 6 to 7. Its original purpose (catch API shape mistakes early, before more agents were built on top of them) is moot now that the full 11-agent chain already works end-to-end against 55+ passing tests; its actual undelivered scope (a `web/` app, an HTTP execution surface) is folded into Milestone 11 instead of being built separately after the fact.

## Milestone 1 — Boot
1.1 Init Python project (`uv`, `ruff`+`mypy` config, src-layout)
1.2 Core enums/base schemas in `shared/` (AgentStatus, RecordStatus, PlannerState, PlannerDecision, EngagementStatus, AgentOutput base with facts/reasoning/recommendation)
1.3 FastAPI skeleton in `interface/` as a pure JSON API, CORS-enabled for a separate Next.js dev server, health-check endpoint only
1.4 Planner state-machine skeleton in `planner/`

## Milestone 2 — Strategy Graph
2.1 Engagement / Run / StrategyGraphRecord / Provenance / Event schemas in `shared/` (Run sits between Engagement and Event per ADR-015, every Event and Provenance carries `run_id`; `StrategyGraphRecord.record_id` is a UUID independent of `(region, version)` per ADR-017)
2.2 `core/repository.py` — `StrategyGraphRepository` protocol; `memory/sqlite_repository.py` — concrete adapter (engagements, runs, strategy_graph_records, events tables). Per ADR-016, no module outside `memory/` imports `sqlite3`.
2.3 `core/lifecycle.py` — version lifecycle policy (CANDIDATE → CURRENT → SUPERSEDED/INVALIDATED)
2.4 `core/events.py` — event emission wired into every lifecycle transition
2.5 Unit tests: write/read/version/invalidate round-trip on one region
2.6 Memory Inspector API — `GET /engagement/{id}/graph`: current regions/versions/record_status and planner state. The dependency-graph portion of the response is added in Milestone 4, once `core/dependency_graph.py` exists to compute it — not stubbed here.

## Milestone 3 — First agent, and the pattern every future agent follows
Infrastructure first — the Research Agent (3.7) is deliberately near the end, not the start.
3.1 `LLMProvider` protocol in `shared/` (ADR-014)
3.2 `AnthropicProvider` in `integrations/`
3.3 Response Validator (`core/validation.py`) — parses/validates raw LLM output against a response model before it can become a candidate (ADR-018)
3.4 Agent Runner (`core/runner.py`) — Prepare → Execute (`LLMProvider`) → Validate JSON (Response Validator) → Persist Candidate
3.5 AgentManifest schema + AgentDefinition bundle in `shared/`
3.6 AgentRegistry in `planner/`
3.7 Research Agent: prompt file + facts/reasoning/recommendation I/O models
3.8 Wire Planner dispatch end-to-end through the Agent Runner for one agent
3.9 Integration test: founder_input → CURRENT research record, Event log populated (using a fake `LLMProvider` — no live API calls in the test suite)

## Milestone 3.5 — Thin vertical slice (frontend smoke test)
Not the real UI — just enough to prove the API contracts end to end before four more milestones build agents on top of them.
3.5.1 Scaffold a minimal Next.js app in `web/` (bare plumbing only, no design system wiring yet)
3.5.2 Founder input form → creates an Engagement, triggers the Research agent
3.5.3 Raw timeline view reading the Milestone 2 Event log
3.5.4 Current-state view calling the Milestone 2.6 Memory Inspector API
3.5.5 Use this slice to catch API shape mistakes early; adjust Milestone 2/3 endpoints if needed before Milestones 4-10 add more agents

## Milestone 4 — Dependency graph comes alive (the "wow moment")
4.1 Product Agent (`reads: [founder_input, research]`) — the first agent that transforms information rather than just gathering it
4.2 `core/dependency_graph.py` — `find_stale_regions()`: repository-only staleness check, no registry dependency (ADR-016 layering)
4.3 `AgentRegistry.writer_map()` / `.capability_graph()` in `planner/registry.py` — registry-derived views, since these need agent metadata `core/` must not depend on
4.4 `Planner.cascade_rerun()` — repeatedly re-dispatches stale regions' producing agents until the graph reaches a fixed point; bounded by total dispatch attempts (not distinct regions), since a downstream consumer processed before an upstream sibling can legitimately need a second pass once that sibling catches up
4.5 Developer Debug View — expand the Memory Inspector API (`GET /engagement/{id}/graph`) with per-region history (CANDIDATE/CURRENT/SUPERSEDED/INVALIDATED), `stale_regions`, `capability_graph`, and the full event log. Not a new screen — FastAPI's built-in `/docs` Swagger UI already gives this an interactive front end for free, so no frontend work is needed to use it during development.
4.6 Test: founder input changes → Research re-runs automatically → Product detected stale and re-runs automatically — the cascade demo

## Milestone 5 — Customer Discovery + Competitive Intel
5.1 Customer Discovery Agent
5.2 Competitive Intel Agent
5.3 Extend Planner to sequence multiple agents in order
5.4 Chain test through all agents implemented so far

## Milestone 6 — ICP Scoring
6.1 ICP Scoring Agent — deterministic scoring engine (`ScoreCalculator`/`WeightedAveragePolicy`) plus the Agent Runner `transform` hook (ADR-021) that generalizes to any future agent needing code-computed arithmetic
6.2 Cascade invalidation test (customer segment change → ICP re-queued) — folded into Milestone 7's chain test now that Pricing exists downstream of ICP too

## Milestone 7 — Pricing + Messaging + GTM Strategy
No new abstractions: Planner, Agent Runner, transform hook, Strategy Graph, dependency graph, repository, and typed schemas are reused as-is. A Context Builder would only be extracted if these three end up duplicating prompt construction.
7.1 Pricing Agent (reads: product, research, competitive_intel, icp_scoring)
7.2 Messaging Agent (reads: product, customer_discovery, icp_scoring, competitive_intel)
7.3 GTM Strategy Agent (reads: product, icp_scoring, pricing, messaging) — synthesizes the full analytical chain
7.4 Full 8-agent analytical chain test end-to-end (research → ... → gtm_strategy), including a cascade check that a stale ICP correctly propagates through Pricing/Messaging/GTM Strategy

RETRY_AGENT looping stays Milestone 9 scope (9.2/9.4 already own Planner resilience) — not duplicated here.

## Milestone 8 — Founder Decision + Investor
8.1 Founder Decision Agent
8.2 Investor Agent (reads Founder Decision + underlying data)
8.3 Disagreement test: Investor's independent read conflicts with Founder Decision — confirm both coexist as separate records

## Milestone 9 — Red Team + resilience
9.1 Red Team Agent (final gate; `issues_found[].target_field` operational)
9.2 Planner's REQUEST_FOUNDER_INPUT path
9.3 Full re-run loop test (conflicting SMB/enterprise/pricing recommendations)
9.4 Planner recovery test: simulate a Claude failure mid-chain → confirm bounded RETRY_AGENT → confirm REQUEST_FOUNDER_INPUT on exhaustion → confirm the engagement resumes without restarting the whole chain

## Milestone 10 — Report Generator
10.1 Deterministic Report Generator in `reporting/` (no LLM call)
10.2 Report structure/template
10.3 Markdown + PDF export
10.4 No-drift test: report matches underlying CURRENT records exactly

## Milestone 11 — Application Layer (HTTP API + Next.js UI)
Renamed from "Full frontend build-out" (see docs/frontend_architecture.md §0): everything built through Milestone 10 has only ever been exercised through Python (tests, not HTTP). There is no execution API and no `web/` app — this milestone builds the application boundary, not just a UI on top of one that already exists.
11.1 Application API: `POST /engagements`, `POST /engagements/{id}/run` (synchronous — see known limitation below), `GET /engagements/{id}`, `GET /engagements/{id}/events`, `GET /engagements/{id}/report`, `GET /engagements/{id}/planner`, `GET /engagements/{id}/regions/{region}`. `GET /engagements/{id}/graph` already exists (Milestone 4.5) — kept as-is.
11.2 API DTOs: every new endpoint returns its own response schema (extending the pattern `interface/schemas.py` already established with `GraphSnapshot`) — React never depends on internal backend models directly, so a future backend refactor doesn't break the frontend.
11.3 Next.js scaffold (Tailwind, shadcn/ui, Framer Motion) — the actual Milestone 3.5 deliverable, built now instead of earlier
11.4 Dashboard page (list/create Engagements)
11.5 Strategy Graph page (region grid, using `GET /regions/{region}` per-card)
11.6 Timeline page
11.7 Planner page (state + run trigger)
11.8 Report page (Markdown view + PDF download link)
11.9 Polish

**Known limitation, documented not solved:** `POST /engagements/{id}/run` is synchronous and blocking — no background worker, no job queue, no websocket updates. Real LLM calls take real wall-clock time; if a full engagement's chain proves too slow for a blocking HTTP call in practice, that's Milestone 12 scope to reconsider, not something to build speculatively now.

## Milestone 12 — Hardening
12.1 End-to-end test suite across the full engagement lifecycle — specifically an HTTP-level test through the real `ApplicationService`/`Planner`/`Repository` (only the LLM provider faked): `POST /engagements` → `POST /run` → `GET /graph` → `GET /report`, asserting the report's content traces back to specific agent output. The highest-value regression test in the repo once it exists (Milestone 11 review).
12.2 Deployment target decision + setup
12.3 README and setup docs
12.4 Bug-fix pass
12.5 Provider/API-failure resilience — a raw `LLMProvider.generate()` exception or timeout mid-chain, independent of any Red Team finding (roadmap 9.4's original scope, deliberately not built in Milestone 9: `core/runner.py` has no retry-on-exception path today). Belongs in the Agent Runner layer with its own retry/backoff/escalate shape, distinct from Red Team's reasoning-contradiction retry loop (`Planner.resolve_red_team`).

## Milestone 13 — Product Validation
Not engineering work — using the system as an actual founder would, once Milestone 12 is complete. The point is collecting friction before adding scope, not building anything new.
13.1 Process 20-30 diverse real startup ideas end to end (founder brief → report), including intentionally weak/vague briefs
13.2 Measure time from founder brief to final report
13.3 Compare outputs across repeated runs of the same brief (determinism holds where the architecture claims it does; judgment-driven sections may legitimately vary — worth knowing which is which in practice)
13.4 Deliberately exercise Red Team disagreement paths (conflicting recommendations, tie-broken ICPs) and evaluate whether the escalation/founder-input story actually reads clearly to a real user
13.5 Record false positives, weak recommendations, and confusing UI moments as concrete friction notes — not fixed inline, just collected
13.6 Only after collecting friction, triage it: usability fixes before scope expansion
13.7 Confidence-decay investigation — six live end-to-end runs against a single detailed, realistic founder brief (Ledgerline) halted twice on non-SUCCESS candidates, at two *different* agents (`competitive_intel`, then `icp_scoring`), each self-reporting `low_confidence` in the 55-65 range despite substantive, well-reasoned content (in `icp_scoring`'s case: three fully-scored segments across five weighted dimensions each, with specific rationale per score — not shallow or "need more information" reasoning). The failure point moving downstream across runs rather than repeating on one agent suggests either confidence calibration is stricter than the content quality warrants, or confidence decays as it propagates through the chain (each agent's ceiling is bounded by its lowest-confidence source, per ADR-021) — not that the founder input is under-specified. Before tuning any prompt or threshold: log every region's confidence for 50-100 real runs (even an internal, non-founder-facing diagnostics view showing confidence per region per engagement would do) and see whether it systematically decays chain-wide or clusters at specific agents — that data should drive the calibration decision, not one detailed test case.

## Future considerations (not scheduled — logged from Milestone 3 review)
- `AgentDefinition` should load prompts via `prompt_path: Path` rather than embedding `system_prompt: str` at import time — enables prompt versioning, A/B, overrides, localization, caching. Revisit next time `AgentDefinition` is touched.
- Planner shouldn't build agent messages directly — invert so the Runner/Definition own message construction via a Message Builder. Matters once prompts become dynamic.
- `AnthropicProvider` should set `temperature=0` explicitly for reasoning agents rather than relying on model defaults.
- Response Validator should have a typed error hierarchy (`ProviderError`, `ValidationError`, `ToolUseError`, `RateLimitError`, `AuthenticationError`) instead of one generic failure path — needed before production, not now.
- Research Agent (and later Red Team) would benefit from a `known_unknowns` field alongside `open_questions`.
- `AgentRegistry` should eventually support `(name, version) -> definition` so manifest versions can coexist.
- Dependency injection container (Application → Container → Planner → Runner → Repository → LLMProvider) once composition-root complexity justifies it — likely Milestone 10-12.
- `find_stale_regions()` should eventually return a structured `StaleRegion` (region, stale_because, depends_on, current_version, consumed_version) instead of `list[str]`, so Planner logs can say *why* a region is stale, not just that it is.
- Planner should eventually expose a Cascade Report (which regions reran, which didn't, in order) — natural fit for a future UI once one exists.
- Product Agent's `recommendation` could be restructured as explicit Problem/Solution/Outcome rather than a single value-proposition string — most downstream agents would benefit from that shape.
- Agents should eventually receive a compact, purpose-built context (a Context Builder step) instead of raw concatenated upstream outputs — matters once context windows start being a real constraint, likely around Milestone 8.
- Strategy Graph records should eventually carry a `semantic_hash` so a new version with unchanged *meaning* doesn't trigger a cascade re-run — smarter than the current pure version-number staleness check, but real complexity (what counts as "unchanged meaning" is itself a judgment call).
- `run_sequence()` should eventually generalize into an `ExecutionPlan` abstraction (supporting parallel branches, e.g. Pricing + Messaging concurrently) rather than a fixed ordered list — not needed until an agent pair actually has no dependency between them.
- Milestone 9 review: `Planner.resolve_red_team()` currently encodes retry count, dependency ordering, retry exhaustion, and escalation directly. Extract into a `RetryPolicy` (`should_retry`, `next_regions`, `should_escalate`) so the Planner reads a policy decision rather than encoding the rules itself — only after Milestone 12, once it's clear whether more than one retry strategy is actually needed.
- Milestone 10 review: `reporting/projection.py`'s `SECTION_ORDER` should eventually move to a neutral module (e.g. `shared/report_layout.py`) so a future UI component can consume the same canonical order without duplicating it — not urgent while `reporting/` is the only consumer.
- Milestone 10 review: `ProjectionMetadata.graph_version` describes the Strategy Graph, not the report/projection itself — once partial or filtered projections exist, that distinction will matter. Consider adding a `projection_version`/`report_revision` field alongside it rather than overloading `graph_version` to mean both.
- Phase B.6 review: the frontend decides report availability by checking `engagement.status !== "draft"` — a presentation rule living in `web/`, not the backend. Consider exposing `report_available: bool` from `RunResultDTO`/`EngagementSummaryDTO` (or a dedicated field) so the rule stays backend-owned, especially if the definition of "available" ever needs to change (e.g. partially completed engagements). Not now — the heuristic is correct today and this isn't worth a backend change until the definition actually needs to move.
- Phase B.7 review: `RegionCard`'s expanded `facts`/`recommendation` render as pretty-printed JSON — appropriate for a developer/debug view, but once the frontend shifts toward an end-user experience these should become typed presentation components (tables, key/value blocks) per region. Deferred until the underlying DTOs stabilize — building typed views against a shape that might still change would be premature.
- Phase B (Timeline/Planner/Report) review: two real bugs (the 503 path, the three-route 404 gap) were only caught by running Playwright/curl against the real backend, not by the existing mocked unit tests. Once Milestone 12's deployment target is decided, CI should run backend tests → build the frontend → start the real backend → run Playwright against it, so this verification happens automatically rather than manually per session. Also worth a look then: contract testing (OpenAPI validation or similar) so `interface/schemas.py` and `web/src/types/dto.ts` can't silently drift apart. Neither is worth setting up before a CI provider is chosen.
