# Red Team + Resilience — Design Note

Written before any Milestone 9 code, per the same discipline as `docs/icp_scoring.md` and `docs/founder_decision_investor.md`. Milestone 9 has two halves that are easy to conflate but are architecturally separate: Red Team (a new agent) and Planner resilience (retry/escalation logic that has been deferred since Milestone 3 — see the "Milestone 6/9 scope" comment already sitting in `planner.py`). This note covers both, and how they connect.

## 1. What constitutes a contradiction

Not every disagreement is a contradiction. ADR-023 already establishes that Founder Decision and Investor are *expected* to diverge — they optimize for different objectives, and `alignment: PARTIAL` or `NONE` is the design working, not a defect. Red Team must not treat ordinary differing judgment as an issue; if it flagged every partial alignment, it would spam every engagement, since partial alignment is the common case, not the exception.

A genuine contradiction is narrower: two CURRENT records make claims that cannot both be true, or a downstream recommendation relies on an upstream claim its own source doesn't actually support. Concretely:
- A downstream agent's `recommendation` treats an upstream `LOW_CONFIDENCE` or tied result as settled (e.g. GTM Strategy commits confidently to a segment ICP Scoring tie-broke away from, per `icp_scoring.md` §6).
- Two regions' `facts` assert incompatible claims about the same underlying reality (e.g. Pricing's `comparable_price_points` characterizes a competitor as low-cost while Competitive Intel's `positioning` for the same competitor says premium).
- A region's `reasoning` doesn't actually support its own `recommendation` — the chain breaks internally, independent of any other region.

Founder/Investor alignment is only a contradiction if the *evidence behind* the divergence is inconsistent (e.g. Investor's stated capital risk cites a team size that contradicts `founder_input`) — not merely because `alignment != FULL`. The `alignment` field itself already makes ordinary divergence visible; Red Team's job starts where that transparency isn't enough on its own.

## 2. Severity levels

Two, not a finer gradient — matching the two actions the Planner can actually take (§4):

- **`BLOCKING`** — the contradiction undermines a downstream recommendation's validity closely enough that generating a report over it would mislead the founder. Warrants a rerun.
- **`WARNING`** — worth the founder knowing, but doesn't invalidate anything downstream. Carried into the report as-is (Milestone 10), never triggers a rerun.

A third "informational" tier was considered and rejected: anything not worth a rerun and not worth surfacing to the founder isn't a finding, it's noise, and shouldn't be in `issues_found` at all.

## 3. Which contradictions trigger reruns; which only generate founder warnings

- `BLOCKING` issues carry `suggested_reruns: list[str]`, not a single region — Red Team can legitimately identify a contradiction without confidently isolating one owner (e.g. an inconsistent ICP fed by weak/conflicting evidence from both Research and Customer Discovery). The Planner resolves this deterministically, not Red Team:
  - one candidate → rerun it
  - multiple candidates → rerun in dependency order (each region's position in the registry's canonical registration order, which is already dependency-ordered — no separate topological-sort step needed)
  - empty → nothing to retry, escalate immediately rather than guessing an owner
  
  Each named region is re-dispatched bounded by *that agent's own* `max_retries` (`AgentManifest`, already exists, never wired to an actual loop — this is the "Milestone 6/9 scope" comment in `planner.py` finally getting built).
- If a `BLOCKING` issue is still present after every named region's retries are exhausted, the Planner escalates to `REQUEST_FOUNDER_INPUT` (ADR-013) rather than looping forever or silently proceeding — the `Engagement` moves to `AWAITING_FOUNDER_INPUT`.
- `WARNING` issues never trigger anything. They ride along into the eventual report (Milestone 10) verbatim — the founder sees them, the system doesn't act on them.
- Red Team only ever *names* rerun targets; it does not perform one and does not produce the revised output itself (ADR-024, ADR-025). The specialist agent that owns the affected region is what actually reruns.

## 4. How the Planner consumes a Red Team review

Red Team is dispatched like any other agent — same `dispatch()` path, same Response Validation, same promotion to CURRENT for its own `red_team` region. Its manifest reads every other region (the one agent for which that's appropriate, since its entire job is cross-region consistency) and writes only `red_team`.

What's new is what the Planner does *after* Red Team's record is CURRENT — this is the actual Milestone 9 Planner work, not a new agent-dispatch mechanism:

```
Red Team promoted (CURRENT)
        │
        ▼
Planner reads red_team.facts.issues_found
        │
        ├── no BLOCKING issues → proceed toward GENERATE_REPORT (Milestone 10 wiring)
        │
        └── BLOCKING issue(s) exist
                │
                ▼
        Union suggested_reruns across all blocking issues,
        deduplicated, sorted into dependency order
                │
                ├── empty → REQUEST_FOUNDER_INPUT immediately
                │
                ▼
        For each named region (in dependency order):
          RETRY_AGENT → re-dispatch that specialist
          (bounded by that agent's own manifest max_retries)
                │
                ├── every named region still had budget → re-run Red Team, loop back to the top
                │
                └── any named region's retries exhausted → REQUEST_FOUNDER_INPUT (ADR-013)
```

This reuses existing mechanisms end to end: `PlannerDecision` already has `RETRY_AGENT`, `REQUEST_FOUNDER_INPUT`, and `GENERATE_REPORT` (`shared/enums.py`) — Milestone 9 wires Planner logic that actually reaches them from a Red Team finding, rather than adding new states. `cascade_rerun()`'s fixed-point pattern (ADR-020) is the template for the resolve → re-check → loop shape above, not a new algorithm. The whole resolution loop is additionally bounded by a `len(writer_map) * 2` cycle cap, the same defensive formula ADR-020 uses — per-region retry budgets already guarantee termination, but an explicit outer bound costs nothing and keeps every loop in this system provably finite the same way, not just this one by informal argument.

## 5. Output shape (conceptual — not final Pydantic code)

```
Issue:
  target_region: str
  target_field: str        # "facts" | "reasoning" | "recommendation" (ADR-009)
  severity: IssueSeverity  # BLOCKING | WARNING
  evidence: str            # the specific conflicting claims, citing both sides
  suggested_reruns: list[str]   # zero or more region names; only meaningful when severity is BLOCKING

RedTeamFacts:
  issues_found: list[Issue]

RedTeamRecommendation:
  overall_verdict: str
  proceed_to_report: bool  # False iff any BLOCKING issue remains unresolved
```

## 6. Explicitly out of scope for Milestone 9

- Red Team producing or editing any other region's `facts`/`recommendation` — forbidden by ADR-024/ADR-025, not just deferred.
- A third severity tier — rejected in §2, not merely postponed.
- Cross-engagement learning (Red Team getting better at spotting contradictions over time, across engagements) — no mechanism for that exists anywhere in this system yet, and one agent's design note isn't the place to introduce it.
- Retry accounting by raw provider/API failure (a `Claude` call itself erroring or timing out mid-chain, independent of any Red Team finding) — `core/runner.py` has no try/except around `llm_provider.generate()` today, so this is a distinct resilience gap from the Red Team retry loop this milestone builds. Provider failures and reasoning-contradiction failures belong in different layers (Agent Runner vs. Red Team/Planner) with different shapes (backoff vs. cross-region review) — explicitly assigned to Milestone 12 (`docs/roadmap.md` 12.5), not built here.

## 7. Noted for later (not incorporated into Milestone 9 — the design above stands as-is)

- **Issue identity** (`id: str` on `Issue`): would let the Planner and any future UI refer to "RT-001" instead of comparing free-form evidence strings across Red Team re-runs. Not needed by the retry mechanism as designed — retry budgets are tracked per *region*, not per issue — but worth adding once a founder-facing view needs to track an issue's resolution across review cycles.
