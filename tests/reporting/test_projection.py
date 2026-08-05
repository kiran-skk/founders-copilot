from datetime import UTC, datetime
from uuid import UUID

from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.reporting.projection import SECTION_ORDER, build_projection
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, EventType
from founders_copilot.shared.events import Event
from founders_copilot.shared.strategy_graph import Provenance

_FIXED_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _seed_region(
    repository: StrategyGraphRepository,
    engagement_id: UUID,
    run_id: UUID,
    region: str,
    *,
    confidence: int = 80,
    facts: dict[str, object] | None = None,
    recommendation: dict[str, object] | None = None,
) -> None:
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=confidence,
        confidence_reason="x",
        facts=facts or {},
        recommendation=recommendation or {},
    )
    provenance = Provenance(created_by_agent=region, agent_manifest_version="1.0", run_id=run_id)
    record = repository.create_candidate(engagement_id, region, output, provenance)
    repository.promote_record(record.record_id)


def test_missing_region_projects_as_unavailable() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_region(
        repo, engagement.id, run.id, "research", facts={"market_summary": "A niche market."}
    )

    projection = build_projection(repo, engagement.id, now=_FIXED_NOW)

    assert [s.region for s in projection.sections] == list(SECTION_ORDER)

    research_section = next(s for s in projection.sections if s.region == "research")
    assert research_section.available is True
    assert research_section.facts == {"market_summary": "A niche market."}

    pricing_section = next(s for s in projection.sections if s.region == "pricing")
    assert pricing_section.available is False
    assert pricing_section.facts is None
    assert pricing_section.recommendation is None
    assert pricing_section.status is None
    assert pricing_section.version is None


def test_projection_is_independent_of_insertion_order() -> None:
    repo_a = SqliteStrategyGraphRepository(":memory:")
    engagement_a = repo_a.create_engagement("Stripe")
    run_a = repo_a.create_run(engagement_a.id, "initial")
    _seed_region(repo_a, engagement_a.id, run_a.id, "research", facts={"market_summary": "x"})
    _seed_region(
        repo_a,
        engagement_a.id,
        run_a.id,
        "pricing",
        recommendation={"recommended_price_point": "$0.30"},
    )

    repo_b = SqliteStrategyGraphRepository(":memory:")
    engagement_b = repo_b.create_engagement("Stripe")
    run_b = repo_b.create_run(engagement_b.id, "initial")
    # Same content, seeded in the reverse order.
    _seed_region(
        repo_b,
        engagement_b.id,
        run_b.id,
        "pricing",
        recommendation={"recommended_price_point": "$0.30"},
    )
    _seed_region(repo_b, engagement_b.id, run_b.id, "research", facts={"market_summary": "x"})

    projection_a = build_projection(repo_a, engagement_a.id, now=_FIXED_NOW)
    projection_b = build_projection(repo_b, engagement_b.id, now=_FIXED_NOW)

    regions_a = [s.region for s in projection_a.sections]
    regions_b = [s.region for s in projection_b.sections]
    assert regions_a == regions_b == list(SECTION_ORDER)

    for section_a, section_b in zip(projection_a.sections, projection_b.sections, strict=True):
        assert section_a.available == section_b.available
        assert section_a.facts == section_b.facts
        assert section_a.recommendation == section_b.recommendation


def test_projection_reflects_only_the_latest_current_version() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_region(
        repo,
        engagement.id,
        run.id,
        "pricing",
        recommendation={"recommended_price_point": "$0.30"},
    )
    _seed_region(
        repo,
        engagement.id,
        run.id,
        "pricing",
        recommendation={"recommended_price_point": "$0.20"},
    )

    projection = build_projection(repo, engagement.id, now=_FIXED_NOW)
    pricing_section = next(s for s in projection.sections if s.region == "pricing")

    assert pricing_section.version == 2
    assert pricing_section.recommendation == {"recommended_price_point": "$0.20"}

    history = repo.get_history(engagement.id, "pricing")
    assert len(history) == 2


def test_report_version_counts_prior_report_generated_events() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_region(repo, engagement.id, run.id, "research", facts={"market_summary": "x"})

    first = build_projection(repo, engagement.id, now=_FIXED_NOW)
    assert first.metadata.report_version == 1

    repo.append_event(
        Event(
            engagement_id=engagement.id,
            run_id=run.id,
            event_type=EventType.REPORT_GENERATED,
            message="Report generated.",
        )
    )

    second = build_projection(repo, engagement.id, now=_FIXED_NOW)
    assert second.metadata.report_version == 2
