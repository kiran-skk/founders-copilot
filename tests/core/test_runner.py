from typing import TypeVar

import pytest
from pydantic import BaseModel

from founders_copilot.core.runner import ProviderExecutionError, run_agent
from founders_copilot.core.validation import ResponseValidationError
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

T = TypeVar("T", bound=BaseModel)


class _FlakyProvider:
    """Fails a fixed number of times, then succeeds — or fails forever."""

    def __init__(self, failures_before_success: int) -> None:
        self.failures_before_success = failures_before_success
        self.call_count = 0

    async def generate(
        self, *, system_prompt: str, user_message: str, response_model: type[T]
    ) -> T:
        self.call_count += 1
        if self.call_count <= self.failures_before_success:
            raise ConnectionError("simulated network failure")
        return response_model(  # type: ignore[return-value]
            status=AgentStatus.SUCCESS, confidence=80, confidence_reason="x"
        )


class _AlwaysInvalidProvider:
    """Simulates a call that succeeds at the transport level but returns
    schema-nonconformant content — ResponseValidationError, not a network
    failure, so it must never be retried."""

    call_count = 0

    async def generate(
        self, *, system_prompt: str, user_message: str, response_model: type[T]
    ) -> T:
        self.call_count += 1
        raise ResponseValidationError(response_model, "not json", "invalid")


def _identity(raw: AgentOutput, _sources: dict) -> AgentOutput:  # type: ignore[type-arg]
    return raw


@pytest.fixture(autouse=True)
def _no_real_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    # The retry loop's backoff would otherwise really sleep 1s + 2s per test.
    import founders_copilot.core.runner as runner_module

    async def _instant_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(runner_module.asyncio, "sleep", _instant_sleep)


async def _run(provider: object) -> StrategyGraphRecord:
    repo = SqliteStrategyGraphRepository(":memory:", check_same_thread=False)
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    return await run_agent(
        repository=repo,
        llm_provider=provider,  # type: ignore[arg-type]
        engagement_id=engagement.id,
        run_id=run.id,
        agent_name="research",
        agent_manifest_version="1.0",
        region="research",
        source_records={},
        system_prompt="x",
        user_message="x",
        response_model=AgentOutput,
        transform=_identity,
    )


async def test_succeeds_on_the_first_attempt_without_retrying() -> None:
    provider = _FlakyProvider(failures_before_success=0)
    record = await _run(provider)

    assert record.payload.status == AgentStatus.SUCCESS
    assert provider.call_count == 1


async def test_retries_transient_failures_and_eventually_succeeds() -> None:
    provider = _FlakyProvider(failures_before_success=2)
    record = await _run(provider)

    assert record.payload.status == AgentStatus.SUCCESS
    assert provider.call_count == 3  # 2 failures + 1 success, within _MAX_PROVIDER_ATTEMPTS


async def test_raises_provider_execution_error_after_exhausting_retries() -> None:
    provider = _FlakyProvider(failures_before_success=99)

    with pytest.raises(ProviderExecutionError):
        await _run(provider)

    assert provider.call_count == 3  # _MAX_PROVIDER_ATTEMPTS, not attempted forever


async def test_response_validation_error_is_never_retried() -> None:
    provider = _AlwaysInvalidProvider()

    with pytest.raises(ResponseValidationError):
        await _run(provider)

    assert provider.call_count == 1
