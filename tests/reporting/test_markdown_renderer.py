from datetime import UTC, datetime
from uuid import UUID

from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.reporting.markdown_renderer import NOT_AVAILABLE, render_markdown
from founders_copilot.reporting.projection import build_projection
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus
from founders_copilot.shared.strategy_graph import Provenance

_FIXED_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _seed_region(
    repository: StrategyGraphRepository,
    engagement_id: UUID,
    run_id: UUID,
    region: str,
    *,
    facts: dict[str, object] | None = None,
    recommendation: dict[str, object] | None = None,
) -> None:
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=80,
        confidence_reason="x",
        facts=facts or {},
        recommendation=recommendation or {},
    )
    provenance = Provenance(created_by_agent=region, agent_manifest_version="1.0", run_id=run_id)
    record = repository.create_candidate(engagement_id, region, output, provenance)
    repository.promote_record(record.record_id)


def _seed_minimal_chain(
    repository: StrategyGraphRepository, engagement_id: UUID, run_id: UUID
) -> None:
    _seed_region(
        repository,
        engagement_id,
        run_id,
        "research",
        facts={"market_summary": "A niche market."},
    )
    _seed_region(
        repository,
        engagement_id,
        run_id,
        "founder_decision",
        recommendation={
            "decision": "Target mid-market SaaS.",
            "expected_upside": "Category-defining position.",
        },
    )
    _seed_region(
        repository,
        engagement_id,
        run_id,
        "investor",
        recommendation={
            "alignment": "partial",
            "investment_read": "Promising but capital-intensive.",
        },
    )
    _seed_region(
        repository,
        engagement_id,
        run_id,
        "gtm_strategy",
        recommendation={"gtm_summary": "Sales-led motion targeting marketplace operators."},
    )


def test_render_is_deterministic() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_minimal_chain(repo, engagement.id, run.id)

    projection = build_projection(repo, engagement.id, now=_FIXED_NOW)

    rendered_once = render_markdown(projection)
    rendered_twice = render_markdown(projection)
    assert rendered_once == rendered_twice

    # Re-building from the same graph with the same fixed `now` must also be
    # byte-identical, not just re-rendering the same already-built object.
    rebuilt = build_projection(repo, engagement.id, now=_FIXED_NOW)
    assert render_markdown(rebuilt) == rendered_once


def test_missing_region_renders_not_available_without_side_effects() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_minimal_chain(repo, engagement.id, run.id)
    # pricing is deliberately never seeded.

    projection = build_projection(repo, engagement.id, now=_FIXED_NOW)
    rendered = render_markdown(projection)

    pricing_section_start = rendered.index("## Pricing")
    next_section_start = rendered.index("## Messaging")
    pricing_block = rendered[pricing_section_start:next_section_start]

    assert NOT_AVAILABLE in pricing_block
    assert "Estimated" not in pricing_block
    assert "Likely" not in pricing_block
    assert "Suggested" not in pricing_block

    # No side effect on an unrelated, populated section.
    assert "A niche market." in rendered


def test_executive_summary_is_a_verbatim_excerpt() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_minimal_chain(repo, engagement.id, run.id)

    projection = build_projection(repo, engagement.id, now=_FIXED_NOW)
    rendered = render_markdown(projection)

    summary_start = rendered.index("## Executive Summary")
    summary_end = rendered.index("## Research")
    summary_block = rendered[summary_start:summary_end]

    assert "Target mid-market SaaS." in summary_block
    assert "Category-defining position." in summary_block
    assert "partial" in summary_block
    assert "Promising but capital-intensive." in summary_block
    assert "Sales-led motion targeting marketplace operators." in summary_block


def test_executive_summary_missing_source_renders_not_available() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    # No founder_decision, investor, or gtm_strategy seeded at all.
    _seed_region(repo, engagement.id, run.id, "research", facts={"market_summary": "x"})

    projection = build_projection(repo, engagement.id, now=_FIXED_NOW)
    rendered = render_markdown(projection)

    summary_start = rendered.index("## Executive Summary")
    summary_end = rendered.index("## Research")
    summary_block = rendered[summary_start:summary_end]

    assert summary_block.count(NOT_AVAILABLE) == 5
