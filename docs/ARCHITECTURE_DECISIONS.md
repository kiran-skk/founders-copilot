# Architecture Decision Records — Founder's Copilot

## ADR-001 — Planner-mediated orchestration
**Status:** Accepted
**Why:** Avoid peer-to-peer agent coupling — agents never call each other, only read/write the Strategy Graph.
**Consequences:** Planner owns retries, sequencing, and re-run decisions. Every agent stays testable in isolation.

## ADR-002 — Append-only Strategy Graph
**Status:** Accepted
**Why:** Auditability — every past state of every region stays inspectable, nothing is silently overwritten.
**Consequences:** Version growth over long engagements; requires a "current version" pointer per region rather than a single mutable row.

## ADR-003 — Deterministic Report Generator
**Status:** Accepted
**Why:** Presentation should never hallucinate. The final artifact founders read must be a faithful rendering of what agents actually produced.
**Consequences:** Report Generator is plain code, not an agent — no prompt file, no LLM call, lives in `reporting/` rather than `agents/`.

## ADR-004 — One Agent → One Region
**Status:** Accepted
**Why:** Conflict-free writes. If only one producer ever writes a region, there is no write-write race to arbitrate at the storage layer.
**Consequences:** Semantic disagreement between agents (e.g. Investor vs. Founder Decision) must be resolved by Red Team + Planner one layer up, not by memory.

## ADR-005 — Manifest-driven dependency graph
**Status:** Accepted
**Why:** Add new agents (e.g. a future Legal Agent) without touching Planner code — the graph is derived from declared `reads`/`writes`, not hand-maintained.
**Consequences:** Every agent must ship an accurate manifest; a wrong `reads` declaration silently breaks cascade invalidation.

## ADR-006 — Python 3.12+ with Pydantic v2 + `mypy --strict`
**Status:** Accepted
**Why:** "Strongly-typed" was a hard requirement; Python isn't strict by default, so typing discipline has to be enforced by tooling rather than language guarantees.
**Consequences:** Every agent I/O model must be a Pydantic model — no raw dicts crossing agent boundaries.

## ADR-007 — SQLite behind a repository interface (v1)
**Status:** Accepted
**Why:** Zero-infra local development; a Postgres migration wasn't justified until concurrent/multi-user access is an actual requirement.
**Consequences:** The repository interface, not SQLite itself, is the real contract — swapping to Postgres later must not touch agent or Planner code.

## ADR-008 — Engagement as the tenancy boundary
**Status:** Accepted
**Why:** A founder running two different companies (e.g. Stripe, then OpenAI) must not have their Strategy Graphs collide.
**Consequences:** Every record and event is keyed by `(engagement_id, region, version)`, not just `(region, version)`.

## ADR-009 — Facts / Reasoning / Recommendation split
**Status:** Accepted
**Why:** Gives Red Team a defined attack surface — it should challenge reasoning, rarely facts, and flag recommendations only as a consequence of flawed reasoning.
**Consequences:** Every agent payload carries three explicit sections; `RedTeamReview.issues_found[]` tags which one it's attacking via `target_field`.

## ADR-010 — Audit-log event sourcing, not full event-sourced state
**Status:** Accepted
**Why:** Powers timeline UI, debugging, and replay without the complexity of full CQRS-style state reconstruction, which this system's access patterns don't justify.
**Consequences:** Strategy Graph records remain the source of truth; Events are a parallel, append-only narration stream, never replayed to derive current state.

## ADR-011 — Uniform Agent Runner lifecycle
**Status:** Accepted
**Why:** The Planner should not know or care whether it's running Research or Investor — every agent executes through the identical pipeline (Prepare → Execute → Validate JSON → Persist Candidate → Planner Validation → Promote → Emit Events).
**Consequences:** No agent-specific orchestration code is ever written; differences between agents live entirely in prompt files, schemas, and manifests.

## ADR-012 — Frontend stack locked pre-implementation
**Status:** Accepted
**Why:** API contracts, event-log shape, and response formats are influenced by the consuming UI; deciding late risks backend rework.
**Consequences:** Next.js 15, React, TypeScript, Tailwind, shadcn/ui, Framer Motion are locked now; implementation is still deferred to Milestone 11. `interface/` is scoped to a pure JSON API from Milestone 1 onward.

## ADR-013 — Human Approval Gates
**Status:** Accepted
**Why:** Strategy recommendations involve uncertainty and business judgment. Certain planner states require explicit founder input rather than autonomous progression.
**Consequences:** The Planner may enter `REQUEST_FOUNDER_INPUT`. No downstream agent executes until the founder approves, modifies, or rejects the current direction. Reinforces that the system is an AI copilot, not an autonomous decision-maker.

## ADR-014 — LLM Provider Abstraction
**Status:** Accepted
**Why:** The orchestration layer should not depend directly on Anthropic — provider lock-in scattered across every agent would make switching or adding a provider a repo-wide change.
**Consequences:** All agent execution goes through an `LLMProvider` protocol (defined in `shared/`); the Agent Runner's Execute step calls `LLMProvider`, never the Anthropic SDK directly. Current implementation: `AnthropicProvider` in `integrations/`. Future: `OpenAIProvider`, `GeminiProvider`, `LocalProvider` — same interface, no Planner or Agent Runner changes required.

## ADR-015 — Run as an execution grouping within an Engagement
**Status:** Accepted
**Why:** An Engagement may be executed more than once (a full restart, or a founder deliberately re-running after major upstream changes). Without a grouping concept, there's no way to compare "what did the strategy look like on the first pass vs. the second."
**Consequences:** A `Run` sits between `Engagement` and `Event`/`StrategyGraphRecord` (`Engagement → Run → Events`), carrying `id`, `engagement_id`, `run_number`, `trigger`, `started_at`, `ended_at`, `status`. Every `Event` and `StrategyGraphRecord.provenance` carries `run_id`. Introduced at the schema level in Milestone 2.1 (cheap now, painful to retrofit later) even though the comparison UI itself is a later concern.

## ADR-016 — Core runtime package, storage behind a repository protocol
**Status:** Accepted
**Why:** Planner and Agent Runner must never depend on a concrete storage engine — only on an interface. Version lifecycle, event logging, dependency-graph computation, agent execution, and output validation are cross-cutting runtime machinery that belongs to none of Planner, Memory, or Shared individually.
**Consequences:** New `core/` package holds the engine: `repository.py` (the `StrategyGraphRepository` Protocol — no concrete storage code), `lifecycle.py` (CANDIDATE/CURRENT/SUPERSEDED/INVALIDATED transition policy), `events.py` (event emission helpers). `runner.py`, `validation.py`, and `dependency_graph.py` are added in Milestones 3 and 4 respectively, when there's an agent to run and manifests to build a graph from — not created empty now, per the Runnable-at-all-times rule in `CLAUDE.md`. `memory/` is scoped down to concrete adapters only (`sqlite_repository.py` implementing `core.repository.StrategyGraphRepository`) — the same adapter-behind-a-protocol pattern as ADR-014's `integrations/AnthropicProvider`. No module outside `memory/` imports `sqlite3`.

## ADR-017 — Record identity decoupled from version ordering
**Status:** Accepted
**Why:** Using `(region, version)` as both the identity of a record and its ordering key conflates two different concerns — referencing one specific record (from an Event, or a cross-reference) versus ordering records within a region.
**Consequences:** Every `StrategyGraphRecord` gets a stable `record_id: UUID` at creation, independent of its `(engagement_id, region, version)` position. Events and other cross-references point to `record_id`; `(engagement_id, region, version)` remains purely for lookup and ordering.

## ADR-018 — Structured LLM output only
**Status:** Accepted
**Why:** Every agent produces a typed Pydantic model; LLM text must never be parsed downstream of the boundary where it enters the system. This is the difference between a prototype that eyeballs model output and a production orchestration system.
**Consequences:** Every LLM call goes through a Response Validator (`core/validation.py`) that parses and validates raw output against the calling agent's response model before it is allowed to become a Strategy Graph candidate. A `ResponseValidationError` — not a silently-wrong record — is what happens when an LLM's output doesn't conform. No provider (current or future) re-implements this parsing; it exists in exactly one place.

## ADR-019 — Persistence modules stay adapters, not monoliths
**Status:** Accepted
**Why:** `memory/sqlite_repository.py` currently mixes SQL, JSON serialization, and object mapping in one file. That's fine at its current size, but past a few hundred lines it stops being reviewable as one unit.
**Consequences:** When `memory/` grows past its current single-adapter scope, split along `sqlite_repository.py` (queries), `serializers.py` (Pydantic ↔ row mapping), and `schema.sql`/`migrations.py` (DDL) — not before, since splitting a 200-line file into four is its own kind of premature structure. This ADR exists so the split happens by design when the file earns it, not as a panicked refactor later.

## ADR-020 — Fixed-point cascade evaluation
**Status:** Accepted
**Why:** Dependency invalidation order should not change the final Strategy Graph. `find_stale_regions()` makes no ordering guarantee, so a downstream consumer can be processed before an upstream sibling it also reads — its first rerun would use stale data and go stale again immediately.
**Consequences:** `Planner.cascade_rerun()` continues re-dispatching stale regions until the graph reaches a fixed point (no regions remain stale) or a bounded number of total dispatch attempts is exhausted (`len(writer_map) * 2` — bounding attempts, not distinct regions, is what lets a region legitimately be reprocessed once an upstream sibling catches up). Equivalent to the convergence guarantee an incremental build system provides — the result must be the same regardless of build order.

## ADR-021 — Deterministic aggregation over LLM arithmetic
**Status:** Accepted
**Why:** LLMs are unreliable at precise, consistent arithmetic across multiple values. Asking a model to both judge individual factors *and* compute a weighted total risks a stated total that doesn't actually match its own stated inputs — an easy-to-miss, hard-to-trust failure mode.
**Consequences:** Where an agent's output requires combining multiple raw judgments into a weighted total — starting with ICP Scoring (see `docs/icp_scoring.md`) — the LLM's response schema captures only the raw per-dimension judgments and rationale. Weights and the resulting totals are applied deterministically in code, after Response Validation, never asked of the model directly. Same instinct as ADR-003 (deterministic Report Generator): arithmetic and presentation are code's job, judgment is the model's.

The full pipeline for such agents:

```
LLM            -> Judgment (raw per-dimension scores + rationale)
Response Validator -> Validation (ADR-018 — JSON conforms to the raw schema)
Agent Runner Transform step -> Arithmetic (weighting, totals) + Selection (primary_icp, tie-break) + Confidence ceiling
Lifecycle       -> Persistence (CANDIDATE, then Planner-validated promotion)
```

The LLM never decides a weighted total, a winner, a confidence ceiling, or whether to rerun — all of those are deterministic. Mechanically, this is a `transform` step added to the Agent Runner (`core/runner.py`) between Execute and Persist Candidate: `AgentDefinition.transform(raw_output, source_records) -> AgentOutput`, defaulting to identity for agents whose LLM output already *is* their final payload (Research, Product, Customer Discovery, Competitive Intel). Only agents that need deterministic post-processing supply a real one.

## ADR-022 — Downstream synthesis only
**Status:** Accepted
**Why:** Milestone 7 added three agents (Pricing, Messaging, GTM Strategy) that each consume another agent's already-validated output. Without an explicit rule, it's easy for a later agent to "double-check" or silently recompute an upstream judgment it disagrees with — quietly duplicating reasoning in two places that can drift out of sync, and muddying which agent is actually responsible for a given claim.
**Consequences:** A downstream agent consumes an upstream region's `facts`/`recommendation` as given — it does not re-score, re-price, or re-derive them, even if it would reach a different answer. Pricing never recomputes ICP; Messaging never recomputes Product or ICP; GTM Strategy never recomputes Pricing or Messaging. Each agent owns exactly one reasoning step in the chain. This is enforced today only by each agent's system prompt (see the "Rules" section of `pricing_system.md`, `messaging_system.md`, `gtm_strategy_system.md`) — there is no code-level guard preventing a model from ignoring the instruction, the same trust boundary every other prompt-enforced rule in this system (e.g. Competitive Intel's "do not score or rank an ICP") already operates under. Genuine disagreement between an upstream judgment and a downstream agent's own read belongs in that downstream agent's `open_questions` or `assumptions`, not a silent recomputation — Red Team (Milestone 9) is the agent whose job is to surface conflicts, not any agent in the middle of the chain.

## ADR-023 — Independent executive perspectives
**Status:** Accepted
**Why:** Founder Decision and Investor (Milestone 8) both reason over the same underlying Strategy Graph but optimize for different objectives — Founder Decision for execution risk, Investor for return risk. Reconciling them into one verdict, or letting the Planner decide whose read "wins," would collapse two genuinely different questions ("should I build this" vs. "would I fund this") into a false consensus that serves neither.
**Consequences:** Founder Decision and Investor are dispatched sequentially within a `Run` only for implementation convenience (Investor's manifest reads `founder_decision`, so it must run after) — architecturally they are parallel, independent viewpoints over the same Strategy Graph, not a pipeline where one is subordinate to the other (ADR-022's "downstream synthesis" still applies to the *facts* Investor reads, but not as pressure toward agreement). Disagreement between them is expected and preserved as data — both records persist as separate CURRENT regions (`founder_decision`, `investor`) regardless of whether they align. The Planner never reconciles executive viewpoints; it only dispatches, validates structurally, and promotes, exactly as it does for every other agent. Red Team (Milestone 9) is the one agent whose job is to analyze the divergence — final judgment belongs to the human founder, not any agent in the system.

## ADR-024 — Red Team never originates strategy
**Status:** Accepted
**Why:** Red Team is the last agent before the Planner's final dependency check (per `architecture.md`'s orchestration diagram) and the one agent whose manifest reads the entire Strategy Graph. That reach makes it tempting to let Red Team also *fix* what it finds — but an agent that can both critique and rewrite a segment score, a price point, or a GTM plan stops being a check on the system and becomes a second, unaccountable Planner with editorial power over every specialist's work.
**Consequences:** Red Team produces findings only — `RedTeamReview.issues_found[]` (ADR-009), each tagged with a `target_region`, `target_field`, `severity`, `evidence`, and zero or more `suggested_reruns` — never a revised `facts`/`recommendation` for another region. It has no `transform` and writes only its own `red_team` region. The Planner is the sole consumer of a Red Team review and the sole authority on what happens next: re-dispatching named specialist agents (bounded by each one's own `max_retries`, per its `AgentManifest`) or escalating to `REQUEST_FOUNDER_INPUT` (ADR-013) if a blocking issue survives retries. If a rerun happens, the specialist agent that owns that region is what produces the revised output — never Red Team, never the Planner. This keeps critique, orchestration, and specialist reasoning as three separate responsibilities that don't collapse into one.

## ADR-025 — Planner owns workflow, not judgment
**Status:** Accepted
**Why:** ADR-024 keeps Red Team from becoming a second Planner with editorial power over specialist output. The symmetric risk sits on the other side: the Planner, now consuming structured findings (severity, `suggested_reruns`) to decide reruns and escalation, could slide into evaluating the findings' *content* — treating one `BLOCKING` issue as more strategically important than another, or deciding an Investor/Founder Decision divergence is itself worth escalating. That would make the Planner a business-judgment actor, contradicting every prior ADR (ADR-011, ADR-020, ADR-022, ADR-023, ADR-024) that keeps it a purely mechanical dispatcher.
**Consequences:** The Planner reacts only to structure it can act on procedurally: a finding's `severity`, its `suggested_reruns`, and a region's own retry count — never to the semantic content of `evidence`, `reasoning`, or any agent's `recommendation`. It never decides which executive perspective (Founder Decision vs. Investor) is correct, and never rewrites, merges, or overrides a specialist's output — only re-dispatches the specialist named by a `BLOCKING` finding, or escalates to `REQUEST_FOUNDER_INPUT` when retries are exhausted. This complements ADR-023 and ADR-024: reasoning, critique, and orchestration stay three separate responsibilities, and the Planner is only ever the third one.

## ADR-026 — Reports are projections, not interpretations
**Status:** Accepted
**Why:** ADR-003 already established that the Report Generator is plain code, not an agent. Milestone 10 makes the specific failure mode that rule guards against explicit: a report that quietly fills a gap — inferring a missing region's likely content, smoothing over a `LOW_CONFIDENCE` status, or rewording a recommendation for readability — would hand the founder a document that looks authoritative but no longer faithfully represents what the Strategy Graph actually contains. That's a worse failure than an ugly report, because it's invisible to the reader.
**Consequences:** The Report Generator performs a deterministic projection of CURRENT Strategy Graph records — the same instinct as ADR-021 ("code computes"), applied to presentation instead of arithmetic. It cannot summarize missing information, cannot infer a value no CURRENT record holds, and cannot improve or rephrase any agent's wording — only format what already exists. A region with no CURRENT record renders as an explicit, fixed "Not available," never a plausible-sounding guess. This is verified directly: the same Strategy Graph must always produce byte-identical report output (a determinism test), and a Strategy Graph missing a region must render that region as unavailable, never synthesized (a no-hallucination test) — both required before Milestone 10 is considered done, not left as an implicit property to trust.

## ADR-027 — Frontend architecture
**Status:** Accepted
**Why:** Milestone 11 adds a second toolchain (Node/Next.js) alongside the Python backend, with its own runtime, its own dependency graph, and its own temptation to drift — a component fetching data its own way, a global store appearing because one screen felt awkward without it, a raw domain type leaking into a React component because mapping it felt like ceremony. Locking the frontend's own architecture now, the same way `docs/architecture.md` locked the backend's, keeps Milestone 11 from becoming the one part of the system without a stated shape.
**Consequences:** Next.js App Router; React Query owns all server state (no component calls `fetch` directly — everything goes through `lib/api.ts`); Tailwind + shadcn/ui + Framer Motion for presentation; no global state library until a concrete need emerges that React Query, local component state, and URL state can't cover. The frontend only ever knows `interface/schemas.py`'s DTOs (docs/frontend_architecture.md §2a) — never a backend domain model, never `StrategyGraphRecord`/`AgentOutput`/`Engagement` directly. Full detail in `docs/web_architecture.md`, playing the same role for the frontend that `docs/icp_scoring.md`, `docs/founder_decision_investor.md`, `docs/report_generator.md`, and `docs/frontend_architecture.md` played for their respective milestones — written before implementation, not descriptive of code already written.
