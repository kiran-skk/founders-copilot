from typing import TypeVar
from uuid import UUID

from pydantic import BaseModel

from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.planner import Planner
from founders_copilot.planner.registry import AgentRegistry
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, DispatchStatus, EngagementStatus, EventType

T = TypeVar("T", bound=BaseModel)

# Every real registered agent is critical=True (roadmap follow-up: no agent
# is optional yet) — testing "a non-critical agent's failure doesn't halt
# the sequence" needs a fake registry, since the real one can't exercise
# that branch at all today.


def _agent_definition(
    name: str, *, critical: bool, reads: list[str] | None = None
) -> AgentDefinition:
    return AgentDefinition(
        manifest=AgentManifest(
            name=name, version="1.0", reads=reads or [], writes=name, critical=critical
        ),
        system_prompt="x",
        response_model=AgentOutput,
        build_user_message=lambda _sources: "x",
    )


def _fake_registry(*definitions: AgentDefinition) -> AgentRegistry:
    registry = AgentRegistry()
    for definition in definitions:
        registry.register(definition)
    return registry


def _non_success_output(status: AgentStatus = AgentStatus.LOW_CONFIDENCE) -> AgentOutput:
    return AgentOutput(status=status, confidence=10, confidence_reason="x")


def _success_output() -> AgentOutput:
    return AgentOutput(status=AgentStatus.SUCCESS, confidence=90, confidence_reason="x")


class _SequentialLLMProvider:
    """Test double returning one canned response per call, in order."""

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


class _NeverCalledLLMProvider:
    """Fails the test loudly if the LLM is ever actually invoked."""

    async def generate(
        self, *, system_prompt: str, user_message: str, response_model: type[T]
    ) -> T:
        raise AssertionError("the LLM should never be called for a blocked dispatch")


def _engagement_and_run(repo: StrategyGraphRepository) -> tuple[UUID, UUID]:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    return engagement.id, run.id


async def test_critical_agent_failure_halts_the_sequence() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement_id, run_id = _engagement_and_run(repo)

    registry = _fake_registry(
        _agent_definition("alpha", critical=True),
        _agent_definition("beta", critical=True),
    )
    provider = _SequentialLLMProvider([_non_success_output()])
    planner = Planner(repo, provider, registry)

    results = await planner.run_sequence(engagement_id, run_id, ["alpha", "beta"])

    # Only "alpha" was dispatched — "beta" never ran, so only one canned
    # response needed to be queued.
    assert len(results) == 1
    assert results[0].status != DispatchStatus.SUCCESS


async def test_non_critical_agent_failure_does_not_halt_the_sequence() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement_id, run_id = _engagement_and_run(repo)

    registry = _fake_registry(
        _agent_definition("alpha", critical=False),
        _agent_definition("beta", critical=True),
    )
    provider = _SequentialLLMProvider([_non_success_output(), _success_output()])
    planner = Planner(repo, provider, registry)

    results = await planner.run_sequence(engagement_id, run_id, ["alpha", "beta"])

    assert len(results) == 2
    assert results[0].status != DispatchStatus.SUCCESS
    assert results[1].status == DispatchStatus.SUCCESS

    engagement_after = repo.get_engagement(engagement_id)
    assert engagement_after.status != EngagementStatus.AWAITING_FOUNDER_INPUT


async def test_critical_agent_failure_emits_a_founder_input_requested_event() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement_id, run_id = _engagement_and_run(repo)

    registry = _fake_registry(_agent_definition("alpha", critical=True))
    provider = _SequentialLLMProvider([_non_success_output()])
    planner = Planner(repo, provider, registry)

    await planner.run_sequence(engagement_id, run_id, ["alpha"])

    event_types = {e.event_type for e in repo.get_events(engagement_id)}
    assert EventType.FOUNDER_INPUT_REQUESTED in event_types


async def test_critical_agent_failure_sets_engagement_awaiting_founder_input() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement_id, run_id = _engagement_and_run(repo)

    registry = _fake_registry(_agent_definition("alpha", critical=True))
    provider = _SequentialLLMProvider([_non_success_output()])
    planner = Planner(repo, provider, registry)

    await planner.run_sequence(engagement_id, run_id, ["alpha"])

    engagement_after = repo.get_engagement(engagement_id)
    assert engagement_after.status == EngagementStatus.AWAITING_FOUNDER_INPUT


async def test_dispatch_blocks_without_calling_the_llm_when_a_required_input_is_missing() -> None:
    """The other half of this same fix: a required upstream input that was
    never promoted is caught before the LLM is even called, rather than
    crashing deep inside an agent's own prompt-building code (the original
    bug this whole investigation started from)."""
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement_id, run_id = _engagement_and_run(repo)

    registry = _fake_registry(
        _agent_definition("alpha", critical=True, reads=["founder_input"])
    )
    planner = Planner(repo, _NeverCalledLLMProvider(), registry)

    result = await planner.dispatch(engagement_id, run_id, "alpha")

    assert result.status == DispatchStatus.BLOCKED
    assert result.record is None


async def test_blocked_dispatch_in_a_sequence_also_halts_for_a_critical_agent() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement_id, run_id = _engagement_and_run(repo)

    registry = _fake_registry(
        _agent_definition("alpha", critical=True, reads=["founder_input"]),
        _agent_definition("beta", critical=True),
    )
    planner = Planner(repo, _NeverCalledLLMProvider(), registry)

    results = await planner.run_sequence(engagement_id, run_id, ["alpha", "beta"])

    assert len(results) == 1
    assert results[0].status == DispatchStatus.BLOCKED
    engagement_after = repo.get_engagement(engagement_id)
    assert engagement_after.status == EngagementStatus.AWAITING_FOUNDER_INPUT
