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
