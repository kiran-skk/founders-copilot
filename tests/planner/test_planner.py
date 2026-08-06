from typing import TypeVar
from uuid import UUID

from pydantic import BaseModel

from founders_copilot.agents.research.schemas import ResearchFacts, ResearchOutput
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.planner import Planner
from founders_copilot.planner.registry import build_default_registry
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import (
    AgentStatus,
    DispatchStatus,
    EventType,
    PlannerState,
    RecordStatus,
)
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


class _SequentialLLMProvider:
    """Test double returning one canned response per call, in order —
    for scenarios that dispatch more than one agent in sequence."""

    def __init__(self, responses: list[BaseModel]) -> None:
        self._responses = list(responses)
        self._index = 0

    async def generate(
        self, *, system_prompt: str, user_message: str, response_model: type[T]
    ) -> T:
        response = self._responses[self._index]
        self._index += 1
        assert isinstance(response, response_model)
        return response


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

    result = await planner.dispatch(engagement.id, run.id, "research")

    assert result.status == DispatchStatus.SUCCESS
    assert result.record is not None
    assert result.record.record_status == RecordStatus.CURRENT
    assert result.record.region == "research"
    assert result.record.provenance.source_versions == {"founder_input": 1}
    assert planner.state_machine.state == PlannerState.ACCEPT

    current = repo.get_current(engagement.id, "research")
    assert current is not None
    assert current.record_id == result.record.record_id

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

    result = await planner.dispatch(engagement.id, run.id, "research")

    assert result.status == DispatchStatus.RETRY
    assert result.record is not None
    assert result.record.record_status == RecordStatus.CANDIDATE
    assert repo.get_current(engagement.id, "research") is None
    assert planner.state_machine.state == PlannerState.RETRY


async def test_dispatch_after_a_retry_state_does_not_crash_the_state_machine() -> None:
    """Regression test: dispatch()'s reset guard only handled resuming from
    ACCEPT, not RETRY, even though RETRY -> DISPATCH is an already-legal
    transition. A second dispatch() call right after one that left an
    unpromoted (non-SUCCESS) candidate crashed with "Illegal Planner
    transition: retry -> validate" — found live during a founder-level
    end-to-end test where two consecutive real agent calls legitimately
    produced non-SUCCESS output.

    Dispatches "research" twice (rather than research -> product) so this
    isolates the state-machine bug from the separate, still-open question of
    what should happen when a *dependent* agent's required upstream input
    isn't promoted (research only reads founder_input, always present here;
    product would additionally read research, which a second real KeyError
    surfaces if that upstream promotion gap is exercised instead)."""
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "Something vague.")

    low_confidence_research = ResearchOutput(
        status=AgentStatus.LOW_CONFIDENCE,
        confidence=20,
        confidence_reason="Founder input too vague to research meaningfully",
        facts=ResearchFacts(market_summary="Insufficient information."),
    )
    successful_research = ResearchOutput(
        status=AgentStatus.SUCCESS,
        confidence=80,
        confidence_reason="Clear enough on the second pass",
        facts=ResearchFacts(market_summary="A real market."),
    )
    provider = _SequentialLLMProvider([low_confidence_research, successful_research])
    planner = Planner(repo, provider, build_default_registry())

    first = await planner.dispatch(engagement.id, run.id, "research")
    state_after_first = planner.state_machine.state
    assert first.status == DispatchStatus.RETRY
    assert first.record is not None
    assert first.record.record_status == RecordStatus.CANDIDATE
    assert state_after_first == PlannerState.RETRY

    second = await planner.dispatch(engagement.id, run.id, "research")
    state_after_second = planner.state_machine.state

    assert second.status == DispatchStatus.SUCCESS
    assert second.record is not None
    assert second.record.record_status == RecordStatus.CURRENT
    assert state_after_second == PlannerState.ACCEPT
