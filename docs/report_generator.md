# Report Generator — Design Note

Written before any Milestone 10 code, per the same discipline as every design note since `docs/icp_scoring.md`. ADR-003 already settled that this is plain code, not an agent; ADR-026 (added alongside this note) makes explicit the specific failure mode that rule exists to prevent — a report that quietly fills a gap stops being a faithful projection and becomes an interpretation, which is worse than an ugly report because the gap-filling is invisible to the reader.

**Naming:** the module stays `reporting/`, matching ADR-003 — renaming it would touch that ADR, the roadmap, and `architecture.md` for no functional gain, the same call made for Founder Decision/Investor in Milestone 8. It's described here as functioning like a projection engine because that's the more accurate mental model, not because the name is changing.

## 1. ReportProjection

Renamed from the working title `ProjectionModel` to `ReportProjection` — this is the report-specific projection; a future `TimelineProjection` or `DashboardProjection` over the same Strategy Graph would be a sibling, not a variant of this one, so the name should say what it's for.

Building it before any renderer is the right order — it's the one thing every output format (Markdown now, PDF per roadmap 10.3, anything later) consumes, so it's the layer that actually has to be correct. It's assembled by plain code reading `repository.get_all_current(engagement_id)` — no LLM call, no agent, nothing new in `core/` (this is exactly `reporting/` staying an adapter over the same repository every other layer already depends on). It is renderer-agnostic by construction: it holds structured data, never a Markdown or PDF fragment — `ReportProjection.markdown` is exactly the kind of field that must never exist. `MarkdownRenderer`/`PDFRenderer` each take a `ReportProjection` and produce their own output; neither is privileged over the other.

```
RegionProjection:
  region: str
  available: bool                 # False iff no CURRENT record exists for this region
  status: AgentStatus | None       # None iff available is False
  confidence: int | None
  facts: dict[str, Any] | None
  recommendation: dict[str, Any] | None
  assumptions: list[str]
  open_questions: list[str]
  version: int | None

ExecutiveSummaryProjection:       # see §3 — a projection, not a synthesis
  founder_decision: str | None
  founder_expected_upside: str | None
  investor_alignment: str | None
  investor_read: str | None
  gtm_summary: str | None

ProjectionMetadata:
  generated_at: datetime
  engagement_id: UUID
  planner_state: PlannerState     # Engagement.current_planner_state, as-is
  graph_version: int              # Engagement.graph_version, as-is
  report_version: int             # count of prior REPORT_GENERATED events + 1

ReportProjection:
  metadata: ProjectionMetadata
  company_name: str
  executive_summary: ExecutiveSummaryProjection
  sections: list[RegionProjection]   # always in SECTION_ORDER (see §2), independent of storage order
```

`facts`/`recommendation` stay `dict[str, Any]` here deliberately — the same repository round-trip limitation every agent's `build_user_message` already works around (documented in `agent_output.py`), and a renderer formatting already-validated JSON has no need for the narrower per-agent Pydantic types.

`sections` is a `list`, not a dict keyed by region — order is part of the contract (§2), and a list makes that explicit rather than relying on Python's dict-preserves-insertion-order behavior as an implicit guarantee. The builder iterates a fixed `SECTION_ORDER` tuple (a module-level constant in `reporting/`, not derived from the `AgentRegistry` — `reporting/` has no reason to import `planner/` or trigger every agent's prompt-file read just to learn a sort order) rather than whatever order `repository.get_all_current()` happens to return, which is exactly what makes ordering independent of storage/insertion order (§6).

`graph_version` is included as-is, honestly: nothing in the codebase currently increments `Engagement.graph_version` on writes, so it reads `0` for every engagement today. That's a pre-existing gap unrelated to this milestone, not something Milestone 10 fixes — `ReportProjection` faithfully reflects whatever the field currently holds, per ADR-026, rather than papering over it.

`generated_at` is not simply `datetime.now(UTC)` called inline — the builder accepts an optional `now: datetime` override (defaulting to real time) so the determinism test (§6) can hold time fixed across two builds instead of comparing timestamps that are trivially different by construction.

## 2. Section order

Mirrors the Strategy Graph's own dependency chain, with Red Team last — not because it's least important, but because it's the one section that comments on every other section rather than standing on its own:

```
Executive Summary → Research → Product → Customer Discovery → Competitive Intel
→ ICP Scoring → Pricing → Messaging → GTM Strategy → Founder Decision → Investor
→ Red Team Findings
```

## 3. Executive Summary is a projection too, not an exception

This needs to be stated explicitly because it's the one section that could quietly violate ADR-026 by accident: "summary" sounds like synthesis, and synthesis is exactly what this layer is forbidden from doing. The Executive Summary is not new prose — it's a fixed, deterministic *excerpt* of specific fields that already exist verbatim elsewhere in the graph:

```
Executive Summary renders exactly:
  Founder Decision's recommendation.decision (verbatim)
  Founder Decision's recommendation.expected_upside (verbatim)
  Investor's recommendation.alignment + recommendation.investment_read (verbatim)
  GTM Strategy's recommendation.gtm_summary (verbatim)
```

If any of those four regions is unavailable, that line of the summary reads "Not available" like any other missing section (§4) — the Executive Summary never bridges a gap by paraphrasing what *is* present into a guess about what's missing.

## 4. Missing regions

A region with no CURRENT record renders as an explicit, fixed string — never a plausible-sounding gap-fill:

```
## Pricing
Not available
```

Never `Estimated Pricing`, `Likely Pricing`, or any other synthesized placeholder. `RegionProjection.available = False` is the one signal every renderer checks before touching that section's `facts`/`recommendation` (which are `None` in that case, not empty dicts — `None` fails loudly if a renderer tries to format it without checking `available` first; an empty dict wouldn't).

## 5. Renderers in scope for Milestone 10

Per roadmap 10.3: Markdown first (pure string templating over `ReportProjection`, no new dependency), then PDF via `fpdf2` — pure Python, no system-level dependency (unlike `weasyprint`, which needs Pango/Cairo installed).

Two things had to be pinned deliberately to keep the PDF renderer as deterministic as the Markdown one, both worth recording since they weren't obvious going in:
- `fpdf2` embeds a creation-date in the PDF's own metadata, defaulting to wall-clock time — pinned to `projection.metadata.generated_at` instead, or two PDFs built from the identical `ReportProjection` would never be byte-identical.
- Compression is left off (`pdf.set_compression(False)`). Reports are small, and a greppable PDF content stream is a genuinely useful property for a tool built around ADR-026's no-hallucination guarantee (the missing-region test can assert directly on the PDF bytes), not just an implementation detail.

`fpdf2` was installed directly into the project's venv via `pip` for this milestone (`uv` itself wasn't reachable in the execution environment this was built in). `pyproject.toml`'s `dependencies` list has been updated, but `uv.lock` has **not** been regenerated — running `uv lock` (or `uv sync`) once is a required manual step before this is fully consistent with how the rest of the project is managed.

## 6. Tests required before Milestone 10 is done (ADR-026)

- **Determinism**: build one `ReportProjection` from a fixed Strategy Graph (fixed `now`), render it to Markdown twice, assert byte-identical output. (roadmap 10.4's "no-drift" test is the record-level version of this; this is the render-level version.)
- **Order-independence**: populate two Strategy Graphs with identical CURRENT content but in a different dispatch/insertion order, assert both produce structurally identical `sections` ordering (and identical rendered Markdown, modulo `metadata`) — the report must never depend on `sqlite3`'s row-return order, only on `SECTION_ORDER`.
- **History exclusion**: promote a region through CURRENT → SUPERSEDED → CURRENT (a second version), assert the projection reflects only the latest CURRENT version's content — never a superseded value, even though `repository.get_history()` still has both.
- **No hallucination on a missing region**: build a Strategy Graph missing `pricing`, project it, assert the Pricing section is exactly the fixed "Not available" string — and that no other section's content changed as a side effect of the gap.

## 7. Explicitly out of scope for Milestone 10

- HTML and API renderers — not in the original roadmap for this milestone; `ProjectionModel` is built so they're a future renderer against the same model, not a redesign, whenever they're actually needed.
- Multiple report *types* (Executive Summary as its own document, Technical Appendix, Investor Deck, Board Memo, One-Pager) — all would be different projections of the same `ProjectionModel`/Strategy Graph, which is exactly why building the model first matters, but none are built now.
- Any partial-report support for an engagement mid-run (e.g. generating a report while agents are still stale/pending) — Milestone 10 assumes `GENERATE_REPORT` is reached the way `architecture.md`'s orchestration diagram already implies: after the full chain, after Red Team, with the Planner having decided nothing is stale and nothing is blocking.
