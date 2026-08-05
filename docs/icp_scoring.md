# ICP Scoring Design

Design artifact for the ICP Scoring Agent (Milestone 6), written before any code. ICP Scoring is the first agent whose output is a *decision engine* rather than an analysis — its ranking will directly shape Pricing, Messaging, GTM Strategy, Founder Decision, and Investor. Getting the methodology wrong here propagates further than any prior agent's mistake would.

## 1. Inputs available

Per its manifest (`reads: [research, product, customer_discovery, competitive_intel]`), ICP Scoring sees:
- Research's `market_summary` and `key_trends[]`
- Product's value proposition and differentiators, **read directly** — not only through Customer Discovery's framing of it
- Customer Discovery's `segments[]` (name, pain_points, jobs_to_be_done, evidence_strength)
- Competitive Intel's `competitors[]` and `market_gaps[]`

Reading `product` directly (rather than trusting Customer Discovery's interpretation of it) matters because the two agents answer different questions: Customer Discovery asks *who has the problem*, Product asks *what we solve*. Scoring Product Fit only through Customer Discovery's lens would mean ICP inherits Customer Discovery's interpretation instead of judging fit against the product's own stated value proposition.

One real gap, stated plainly: **ICP runs before Pricing.** There is no actual willingness-to-pay data available yet — Pricing is downstream of ICP in the agent chain. Any WTP signal ICP produces is necessarily a proxy inferred from pain intensity and segment framing, not real pricing analysis. This is addressed directly in the weighting, not hidden.

## 2. Scoring dimensions

| Dimension | Source | What it measures |
|---|---|---|
| Pain Intensity | Customer Discovery | How severe/urgent the segment's stated pain points are |
| Product Fit | Product (direct) against Customer Discovery's segment | How directly the product's own stated value proposition addresses this specific segment's jobs-to-be-done |
| Market Accessibility | Research + segment `evidence_strength` | How reachable and how large this segment plausibly is |
| Competitive Whitespace | Competitive Intel | Whether this segment sits in a gap Competitive Intel identified, versus a contested one |
| Willingness-to-Pay Proxy | Inferred (no real pricing data exists yet) | A heuristic signal only — explicitly the weakest-grounded dimension |

## 3. Default weights

```
Pain Intensity          30%
Product Fit              25%
Market Accessibility     20%
Competitive Whitespace   15%
Willingness-to-Pay Proxy 10%
```

Weights are ordered by how directly each dimension is evidenced by upstream agent output. Willingness-to-Pay Proxy gets the smallest weight *because* it's the least grounded — the weighting itself is an admission of what we don't actually know yet, not a claim of confidence we don't have.

Weights live as a named constant in the ICP agent module, not in the prompt — they're a product/strategy decision, not something the model should be free to reinterpret per-run. Revisiting the weights later is a one-line change, not a prompt-engineering exercise.

## 4. Computation model (ADR-021)

> **The LLM judges; code computes.** Judgment is asked of the model — arithmetic, selection, and enforcement are not.

The LLM's job is bounded to producing, per segment and per dimension: a raw score (0-100) and a one-sentence rationale. It never computes a weighted total.

```
LLM produces:
  segment -> dimension -> (raw_score, rationale)

Code computes (deterministically, after Response Validation):
  weighted_contribution = raw_score * weight
  total_score = sum(weighted_contributions)
  primary_icp = segment with highest total_score (subject to §6 tie-breaking)
```

This is the same instinct as the deterministic Report Generator (ADR-003): judgment is the model's job, arithmetic is code's job. A model asked to both judge and total risks producing a stated total that doesn't match its own stated inputs.

## 5. Explainability

Every scored segment carries a full breakdown, not just a number:

```
ScoredSegment:
  segment_name: str
  total_score: float
  breakdown: list[{dimension, raw_score, weight, weighted_contribution, rationale}]
```

Anyone downstream — Pricing, Messaging, a human founder, Red Team — can see exactly why a segment scored the way it did, dimension by dimension, without re-deriving it.

## 6. Tie-breaking

If the top two segments' `total_score` are within **5 points** (on the 0-100 scale), the agent does not force a `primary_icp`. Instead:
- `status` is set to `LOW_CONFIDENCE`
- `open_questions` explicitly names the tie and both contending segments
- `recommendation.tie_break_triggered = True`

This is a deliberate hook into the existing design: Phase 4 already specified that an ambiguous ICP score should let the Planner invoke Red Team before anything downstream commits to one segment (Red Team's role per ADR-009/ADR-013), rather than the ICP agent silently picking a winner by an arbitrary margin. The 5-point threshold is a starting heuristic — reasonable to tune once real runs show how often it fires, not a value to treat as load-bearing on day one.

## 7. Confidence propagation

Rule: **ICP's own `confidence` cannot exceed the lowest confidence among the source records it read** (Customer Discovery, Competitive Intel, Research). If Competitive Intel was only 60% confident, ICP inherits that ceiling regardless of how clean its own scoring math looks — synthesizing across uncertain inputs cannot manufacture certainty that wasn't there.

This is stated as the intended rule for Milestone 6, but per ADR-018's general posture, it should not be left to the model to self-police. The honest plan: the *prompt* instructs the model toward this behavior, but the ceiling should also be enforced deterministically in code (clamping `confidence = min(own_estimate, min(source_confidences))` after Response Validation, before the record is persisted) rather than trusted entirely to the model following instructions. Logged in `docs/roadmap.md`'s Future Considerations if not built in Milestone 6 itself — but worth deciding explicitly before writing the agent, not discovering as a gap afterward.

## 8. Output shape (conceptual — not final Pydantic code)

```
ICPFacts:
  scored_segments: list[ScoredSegment]

ICPRecommendation:
  primary_icp: str | None       # None only when tie_break_triggered
  tie_break_triggered: bool
  rationale: str
```

Extends the standard `AgentOutput` base exactly like every prior agent (ADR-009, ADR-011) — no new base-schema shape is needed, only agent-specific `facts`/`recommendation`.

## 9. Explicitly out of scope for Milestone 6

- Configurable/per-engagement weights — module-level constants are enough until there's a real reason to vary them.
- Any actual pricing-informed WTP signal — that requires the Pricing Agent, which runs after ICP in this chain by design.
- A generalized "confidence ceiling" mechanism shared across all agents — start it here, generalize later only if the pattern recurs (matches how facts/reasoning/recommendation itself was generalized once there were two real agents to compare, not before).

## 10. Noted for later (not incorporated into Milestone 6 — the design above stands as-is)

- **Disqualifier stage**: hard filters (e.g. `evidence_strength < 40`, no identifiable pain, product doesn't address the JTBD, market explicitly out of scope) applied before scoring, so a segment that fails every filter can't become `primary_icp` merely by scoring less badly than the others. Real gap worth revisiting, not incorporated now.
- **Split Market Accessibility**: evaluate reachability and market size as two distinct sub-judgments internally, while keeping the single 20% weight.
- **Confidence ceiling as a multiplier**: `confidence = min(source_confidences) × evidence_multiplier` (e.g. 0.8 if a tie occurred, 0.7 if mostly inferred) instead of a flat ceiling — lets confidence reflect reasoning quality, not just inherited uncertainty.
- **WeightProvider abstraction**: swappable weight sets per vertical (enterprise SaaS / healthcare / consumer) instead of one fixed constant set. Much later — not until a second weight set is actually needed.
