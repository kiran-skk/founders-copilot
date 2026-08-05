from datetime import UTC, datetime
from uuid import UUID

from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.reporting.pdf_renderer import render_pdf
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


def test_pdf_render_is_deterministic() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_region(
        repo, engagement.id, run.id, "research", facts={"market_summary": "A niche market."}
    )

    projection = build_projection(repo, engagement.id, now=_FIXED_NOW)

    rendered_once = render_pdf(projection)
    rendered_twice = render_pdf(projection)
    assert rendered_once == rendered_twice

    rebuilt = build_projection(repo, engagement.id, now=_FIXED_NOW)
    assert render_pdf(rebuilt) == rendered_once


def test_pdf_missing_region_renders_not_available() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_region(
        repo, engagement.id, run.id, "research", facts={"market_summary": "A niche market."}
    )
    # pricing is deliberately never seeded.

    projection = build_projection(repo, engagement.id, now=_FIXED_NOW)
    rendered = render_pdf(projection)

    assert b"Not available" in rendered
    assert b"Estimated" not in rendered
    assert b"Likely Pricing" not in rendered
