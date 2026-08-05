import asyncio
import logging
import time
from collections.abc import Callable
from typing import Final
from uuid import UUID

from pydantic import BaseModel

from founders_copilot.core import lifecycle
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.core.validation import ResponseValidationError
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.llm_provider import LLMProvider
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord

logger = logging.getLogger(__name__)

_MAX_PROVIDER_ATTEMPTS: Final[int] = 3
_BACKOFF_BASE_SECONDS: Final[float] = 1.0


class ProviderExecutionError(Exception):
    """The LLM provider itself failed on every attempt (network error,
    timeout, rate limit, ...) — Milestone 12.5, the one Agent Runner failure
    mode that had no retry path (`docs/roadmap.md` 12.5). Distinct from
    `ResponseValidationError` (the call succeeded; the content didn't
    conform to the schema — retrying the identical prompt is unlikely to
    fix that, so it is never retried here) and distinct from Red Team's
    reasoning-contradiction retry loop (`Planner.resolve_red_team`,
    ADR-024/025), which reruns a specialist agent for a completely
    different reason.
    """


async def _generate_with_retry[M: BaseModel](
    llm_provider: LLMProvider,
    *,
    system_prompt: str,
    user_message: str,
    response_model: type[M],
    agent_name: str,
) -> M:
    last_error: Exception | None = None
    for attempt in range(1, _MAX_PROVIDER_ATTEMPTS + 1):
        try:
            return await llm_provider.generate(
                system_prompt=system_prompt,
                user_message=user_message,
                response_model=response_model,
            )
        except ResponseValidationError:
            raise
        except Exception as exc:  # deliberately broad, see docstring
            last_error = exc
            remaining = _MAX_PROVIDER_ATTEMPTS - attempt
            logger.warning(
                "provider call failed" + (", retrying" if remaining else ", exhausted retries"),
                extra={
                    "agent": agent_name,
                    "attempt": attempt,
                    "max_attempts": _MAX_PROVIDER_ATTEMPTS,
                    "error": str(exc),
                },
            )
            if remaining:
                await asyncio.sleep(_BACKOFF_BASE_SECONDS * (2 ** (attempt - 1)))

    raise ProviderExecutionError(
        f"{agent_name}: LLM provider failed after {_MAX_PROVIDER_ATTEMPTS} attempts: {last_error}"
    ) from last_error


async def run_agent[T: AgentOutput, R: AgentOutput](
    *,
    repository: StrategyGraphRepository,
    llm_provider: LLMProvider,
    engagement_id: UUID,
    run_id: UUID,
    agent_name: str,
    agent_manifest_version: str,
    region: str,
    source_records: dict[str, StrategyGraphRecord],
    system_prompt: str,
    user_message: str,
    response_model: type[T],
    transform: Callable[[T, dict[str, StrategyGraphRecord]], R],
) -> StrategyGraphRecord:
    """The uniform pipeline every agent executes through (ADR-011, extended by
    ADR-021): Prepare -> Execute -> Transform -> Persist Candidate.

    `transform` defaults to identity for agents whose LLM output *is* their final
    payload (Research, Product, ...). Agents needing deterministic post-processing
    (ICP Scoring: weighting, totals, tie-break, confidence ceiling) supply a real
    transform — the arithmetic never happens inside the LLM call (ADR-021).

    Planner Validation, Promote, and Emit Events happen afterward, driven by the
    Planner itself (ADR-011) — this function never promotes a record.
    """
    # Prepare: source_records is exactly what was read, from which precise
    # provenance follows (ADR-017, Phase 5 staleness check).
    source_versions = {name: record.version for name, record in source_records.items()}

    # Execute + Validate JSON: the provider requests schema-conformant output and
    # hands it to the Response Validator (ADR-018) before returning here — a
    # non-conforming response raises ResponseValidationError before this line
    # returns, without being retried (see _generate_with_retry). A raw provider
    # failure (network, timeout, rate limit) is retried with backoff up to
    # _MAX_PROVIDER_ATTEMPTS before raising ProviderExecutionError (Milestone 12.5).
    start = time.perf_counter()
    raw_output = await _generate_with_retry(
        llm_provider,
        system_prompt=system_prompt,
        user_message=user_message,
        response_model=response_model,
        agent_name=agent_name,
    )
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "agent call completed",
        extra={"agent": agent_name, "region": region, "duration_ms": round(duration_ms, 1)},
    )

    # Transform: deterministic post-processing (ADR-021). Identity for most agents.
    output = transform(raw_output, source_records)
    output.source_versions = source_versions

    # Persist Candidate
    provenance = Provenance(
        created_by_agent=agent_name,
        agent_manifest_version=agent_manifest_version,
        run_id=run_id,
        source_versions=source_versions,
    )
    return lifecycle.record_agent_output(
        repository, engagement_id, run_id, region, output, provenance
    )
