# Founder's Copilot — Architecture

## Design Principle

> Every component in Founder's Copilot must be independently replaceable. An individual agent, prompt, LLM provider, or storage backend should be swappable without requiring changes to the Planner or the remaining system.

This is Dependency Inversion applied to AI orchestration: the Planner coordinates capabilities through **manifests**, not concrete implementations. Replacing a Pricing Agent, switching LLM providers, or adding a new agent (e.g. Legal) requires no change to orchestration logic — only a new manifest and registry entry.

## System Overview

A multi-agent platform that takes a founder from raw product idea to a defensible, evidence-backed GTM strategy, through a Planner-orchestrated pipeline of narrow domain-expert agents, all reasoning over a shared, versioned **Strategy Graph** (internally: shared memory).

Layers: Interface → Planner → Specialist Agent Pool → Strategy Graph (shared memory) → Integrations.

Agents never call each other directly. They read from and write to the Strategy Graph; the Planner alone decides sequencing and owns memory evolution.

## Orchestration

```
Planner → Research → Product → Customer Discovery → Competitive Intel → ICP Scoring
        → Pricing → Messaging → GTM Strategy → Founder Decision → Investor → Red Team
        → Planner (dependency check / re-run decision)
        → Report Generator (deterministic, not an agent)
```

**Planner state machine:** `DISPATCH → VALIDATE → (ACCEPT | RETRY) → next DISPATCH or COMPLETE`
**Planner decisions:** `RUN_AGENT | RETRY_AGENT | REQUEST_FOUNDER_INPUT | STOP | GENERATE_REPORT`

Escalation (Milestone 9) is not a `PlannerState` leaf — it's `PlannerDecision.REQUEST_FOUNDER_INPUT` combined with an `EngagementStatus` transition to `AWAITING_FOUNDER_INPUT`. The per-dispatch state machine only ever tracks whether one agent's own call is in flight, validated, or accepted; escalating is a Run/Engagement-level outcome, not another leaf of that per-dispatch cycle.

Agents are never imported directly — Planner dispatches through an `AgentRegistry` keyed by agent name, built from each agent's `AgentManifest` (reads/writes/retryable/max_retries/critical). The dependency graph between agents is derived from manifests, not hand-maintained.

## Engagement

Every run is scoped to an `Engagement` (id, company_name, status, current_planner_state, graph_version, root_founder_input_version). One founder can run multiple engagements (e.g. pivoting from one company idea to another) without collision — every Strategy Graph record and Event is keyed by `(engagement_id, region, version)`.

## Strategy Graph (shared memory)

Versioned, append-only, region-based storage — not a graph database; the dependency graph is computed over relational storage from agent manifests plus each record's recorded `source_versions`.

- **Regions:** founder_input, research, product, customer_discovery, competitive_intel, icp_scoring, pricing, messaging, gtm_strategy, founder_decision, investor, red_team, planner, metadata.
- **Record lifecycle:** `CANDIDATE → CURRENT → SUPERSEDED | INVALIDATED`. Agents only ever create CANDIDATE versions in their own region; only the Planner promotes/supersedes/invalidates.
- **Staleness:** a CURRENT record is stale if any entry in its `source_versions` no longer matches the CURRENT version of that region — the same principle an incremental build system uses to decide what needs rebuilding. Planner re-scans and re-queues stale producers after every promotion or invalidation.
- **Conflict resolution by construction:** one writer per region, sequenced by the Planner, means no write-write races at the storage layer. Semantic disagreement (e.g. Investor vs. Founder Decision) is resolved one layer up, by Red Team + Planner, not by memory arbitration.
- **Event log:** append-only audit/timeline log alongside records (agent started/completed, record promoted/invalidated, planner state changed, retries, founder input requested, report generated). Records remain the queryable source of truth; Events exist for timeline UI, debugging, and replay — not for full event-sourced state reconstruction, which isn't justified by this system's access patterns.

## Agent Output Contract

Every agent's payload extends a common base and splits into three parts so Red Team has a defined attack surface:

```
AgentOutput:
  status: AgentStatus            # SUCCESS | LOW_CONFIDENCE | NEEDS_HUMAN | FAILED
  confidence: int
  confidence_reason: str
  assumptions: list[str]
  open_questions: list[str]
  source_versions: dict[str, int]
  facts: ...          # agent-specific, sourced/observed data
  reasoning: str        # the inferential chain — Red Team's primary target
  recommendation: ...  # agent-specific decision artifact (may be minimal for early-pipeline agents)
```

## Tech Stack

Python 3.12+, strict typing via Pydantic v2 + `mypy --strict`; Anthropic SDK for LLM calls; SQLite behind a repository interface for the Strategy Graph; FastAPI for the interface layer; `uv` + `ruff` for tooling; pytest for tests. Frontend framework deliberately undecided until the roadmap requires one (Sprint 11).
