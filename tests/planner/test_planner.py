from typing import TypeVar
from uuid import UUID

from pydantic import BaseModel

from founders_copilot.agents.research.schemas import ResearchFacts, ResearchOutput
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.planner import Planner
from founders_copilot.planner.registry import build_default_registry
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, EventType, PlannerState, RecordStatus
from founders_copilot.shared.strategy_graph import Provenance

T = TypeVar("T", bound=BaseModel)


class _FakeLLMProvider:
    """Test double for LLMProvider — never calls a live API (roadmap Milestone 3.9)."""

    def __init__(self, response: BaseModel) -> None:
        self._response = response

    async def generate(
        self, *, system_prompt: str, user_message: str, response_model: type[T]
    ) -> T:
        assert isinstance(self._response, response_model)
        return self._response


def _seed_founder_input(
    repository: StrategyGraphRepository, engagement_id: UUID, run_id: UUID, raw_input: str
) -> None:
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=100,
        confidence_reason="Provided directly by the founder",
        facts={"raw_input": raw_input},
    )
    provenance = Provenance(created_by_agent="founder", agent_manifest_version="n/a", run_id=run_id)
    record = repository.create_candidate(engagement_id, "founder_input", output, provenance)
    repository.promote_record(record.record_id)


async def test_dispatch_research_agent_produces_current_record() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "A payments API for developers.")

    canned = ResearchOutput(
        status=AgentStatus.SUCCESS,
        confidence=85,
        confidence_reason="Well-documented market",
        facts=ResearchFacts(market_summary="Developer payments infrastructure is mature."),
    )
    planner = Planner(repo, _FakeLLMProvider(canned), build_default_registry())

    record = await planner.dispatch(engagement.id, run.id, "research")

    assert record.record_status == RecordStatus.CURRENT
    assert record.region == "research"
    assert record.provenance.source_versions == {"founder_input": 1}
    assert planner.state_machine.state == PlannerState.ACCEPT

    current = repo.get_current(engagement.id, "research")
    assert current is not None
    assert current.record_id == record.record_id

    events = repo.get_events(engagement.id)
    assert any(e.event_type == EventType.RECORD_PROMOTED for e in events)


async def test_dispatch_leaves_low_confidence_candidate_unpromoted() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "Something vague.")

    canned = ResearchOutput(
        status=AgentStatus.LOW_CONFIDENCE,
        confidence=20,
        confidence_reason="Founder input too vague to research meaningfully",
        facts=ResearchFacts(market_summary="Insufficient information."),
    )
    planner = Planner(repo, _FakeLLMProvider(canned), build_default_registry())

    record = await planner.dispatch(engagement.id, run.id, "research")

    assert record.record_status == RecordStatus.CANDIDATE
    assert repo.get_current(engagement.id, "research") is None
    assert planner.state_machine.state == PlannerState.RETRY
