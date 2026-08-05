import logging
import time
from collections.abc import Callable
from uuid import UUID

from founders_copilot.core import lifecycle
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.llm_provider import LLMProvider
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord

logger = logging.getLogger(__name__)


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
    # non-conforming response raises ResponseValidationError before this line returns.
    start = time.perf_counter()
    raw_output = await llm_provider.generate(
        system_prompt=system_prompt,
        user_message=user_message,
        response_model=response_model,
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
