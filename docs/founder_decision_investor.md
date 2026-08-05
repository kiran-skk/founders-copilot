# Founder Decision + Investor — Design Note

Written before any Milestone 8 code, per the same discipline as `docs/icp_scoring.md`. Founder Decision and Investor are not two more analytical agents extending the chain — per your framing, they're executive synthesis agents, reasoning over what the chain already produced rather than adding a new domain of analysis to it.

## 0. Shape of the milestone: parallel, not sequential

They read and write different regions and neither consumes the other's output except Investor reading Founder Decision — but conceptually both are independent viewpoints over the same Strategy Graph, not a two-step pipeline:

```
                  Strategy Graph
                        │
        ┌───────────────┴───────────────┐
        ▼                               ▼
Founder Decision              Investor Readiness
   (execution risk)              (return risk)
        └───────────────┬───────────────┘
                        ▼
                    Red Team (M9)
                        ▼
                     Planner
```

They execute sequentially within a `Run` for implementation convenience (Investor's manifest reads `founder_decision`, so it must dispatch after) — not because Investor is subordinate to Founder Decision's judgment. It reads Founder Decision's record the same way it reads any other source region: as data to evaluate independently, not a conclusion to ratify.

**Naming:** internally these stay `founder_decision` and `investor` (region/manifest names) — renaming either is pure churn across the registry, tests, `architecture.md`'s region list, and the roadmap for no functional gain. The distinction you're after — *should I build this* vs. *would I fund this* — is carried in the prompts and the `decision`/`investment_read` framing instead: Founder Decision's system prompt frames its output explicitly as an **operating decision**, Investor's as an **investment decision**. Same conceptual clarity, no rename tax.

## 1. What Founder Decision uniquely decides

GTM Strategy already answered "what should we do" (motion, channels, 90-day plan). Founder Decision does not re-answer that — per ADR-022, it consumes GTM Strategy's output as given. Its unique question is a level up: **should the founder actually commit to this**, given their own stated constraints? Concretely: proceed / adjust / hold, and what the concrete next actions and risks are from an operator's seat — resourcing, timing, whether the plan fits the stage and constraints the founder described in `founder_input`, not whether the plan is analytically sound (that's already been judged).

This is the first agent to read `founder_input` for anything beyond bootstrapping Research — it's the one place the founder's own stated constraints (budget, timeline, team size, risk tolerance, if mentioned) get weighed against the analytical output.

## 2. What Investor uniquely evaluates

Per the roadmap (8.2), Investor reads Founder Decision plus underlying data — it does not read Founder Decision's conclusion and rubber-stamp it; it applies independent judgment to the same underlying facts. Its unique lens is external and capital-allocator-shaped: market size/ceiling, defensibility, whether the unit economics implied by Pricing are fundable, whether the chosen segment is venture-scale — concerns a founder optimizing for "can we execute this" wouldn't necessarily weigh the same way.

## 3. Where disagreement is expected

Founder Decision optimizes for **execution risk** (can we do this with what we have). Investor optimizes for **market/return risk** (is this an attractive, scalable bet). These are genuinely different questions, so divergence is a sign the design is working, not a bug to eliminate:
- Founder Decision: "proceed — achievable with current resources." Investor: "this segment is too narrow to be venture-scale."
- Founder Decision hedges on execution risk. Investor reads the same underlying ICP/Pricing data as a strong signal.

## 4. How the Planner should react

It shouldn't adjudicate. Per the roadmap's own Milestone 8.3 test ("confirm both coexist as separate records"), this is the same posture ADR-022 already establishes for every downstream agent: consume, don't recompute, don't force convergence. Nothing in `PlannerDecision` (`shared/enums.py`) models a resolution step today, and Milestone 8 doesn't need to add one — the Planner keeps doing exactly what it already does: dispatch, validate structurally (ADR-018), promote. Both `founder_decision` and `investor` become CURRENT records independently.

What Investor's schema *should* do is make disagreement legible as data rather than a silent parallel opinion — a three-valued `alignment: FULL | PARTIAL | NONE` plus `alignment_reasons`, not a boolean. A boolean forces "the investor agrees with 70% of the strategy" into a single agree/disagree bit, throwing away exactly the information Red Team (Milestone 9) and the founder need to weigh it. Formally reconciling or flagging the conflict for the founder is Red Team's job (per ADR-009/ADR-013's original design) — not Founder Decision's, not Investor's, and not the Planner's. Milestone 8 produces the disagreement, legibly; Milestone 9 is what surfaces it as an issue. This posture — the two viewpoints stay independent and unreconciled by design — is significant enough to warrant its own ADR (ADR-023, added alongside this milestone).

## 5. Proposed manifests

```
Founder Decision:
  reads: [founder_input, product, icp_scoring, pricing, messaging, gtm_strategy]
  writes: founder_decision

Investor:
  reads: [founder_decision, icp_scoring, pricing, gtm_strategy, research]
  writes: investor
```

Investor deliberately does not read `messaging` — messaging is an execution artifact (how to say it), not something an external capital allocator's read depends on.

## 6. Output shape (conceptual — not final Pydantic code)

Founder Decision produces a decision record, not a hedge — something a CEO could act on directly: what to commit to, why, the expected up/downside, how long the commitment stands before it's worth revisiting, and what would trigger that revisit. `assumptions` and `open_questions` already exist on the `AgentOutput` base (ADR-009) — the schema below doesn't re-declare them.

```
FounderDecisionFacts:
  required_capabilities: list[str]   # what executing this decision actually requires

FounderDecisionRecommendation:
  decision: str            # e.g. "Target Mid-Market SaaS" — a concrete commitment, not proceed/hold
  why: list[str]
  expected_upside: str
  expected_downside: str
  decision_horizon: str    # e.g. "12 months"
  revisit_if: list[str]    # concrete trigger conditions, e.g. "CAC exceeds ₹80k"

InvestorFacts:
  capital_risks: list[str]
  market_risks: list[str]

InvestorRecommendation:
  investment_read: str
  alignment: AlignmentLevel        # FULL | PARTIAL | NONE
  alignment_reasons: list[str]
```

Both extend the standard `AgentOutput` base exactly like every prior agent — no new base-schema shape needed. `AlignmentLevel` is a small `StrEnum` local to the Investor agent's schema module, the same pattern `AgentStatus` already establishes at the shared level — this one doesn't need to be shared since no other agent currently needs a three-way alignment judgment.

Deliberately no numeric fundability score (no `7.3/10`, no `82%`) — see §7.

## 7. Explicitly out of scope for Milestone 8

- Any Planner-level disagreement-resolution decision type — stays data-level per §4; revisit only if Red Team's Milestone 9 design turns out to need one.
- An auto-generated founder-facing verdict reconciling both agents' reads — that's the Report Generator's job (Milestone 10), not either agent's.
- A numeric fundability score computed deterministically — these are qualitative, non-additive judgments, not weighted dimensions over a fixed set of factors, so an ADR-021-style `transform` step isn't justified by ADR-021's own scope (it exists for weighted-sum arithmetic, not general qualitative synthesis).
