from uuid import UUID

from founders_copilot.core import lifecycle
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.llm_provider import LLMProvider
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord


async def run_agent[T: AgentOutput](
    *,
    repository: StrategyGraphRepository,
    llm_provider: LLMProvider,
    engagement_id: UUID,
    run_id: UUID,
    agent_name: str,
    agent_manifest_version: str,
    region: str,
    reads: list[str],
    system_prompt: str,
    user_message: str,
    response_model: type[T],
) -> StrategyGraphRecord:
    """The uniform pipeline every agent executes through (ADR-011):
    Prepare -> Execute -> Validate JSON -> Persist Candidate.

    Planner Validation, Promote, and Emit Events happen afterward, driven by the
    Planner itself (ADR-011) — this function never promotes a record.
    """
    # Prepare: capture the exact version of each source region this run reads,
    # so the resulting record's provenance is precise (ADR-017, Phase 5 staleness check).
    source_versions: dict[str, int] = {}
    for source_region in reads:
        current = repository.get_current(engagement_id, source_region)
        if current is not None:
            source_versions[source_region] = current.version

    # Execute + Validate JSON: the provider requests schema-conformant output and
    # hands it to the Response Validator (ADR-018) before returning here — a
    # non-conforming response raises ResponseValidationError before this line returns.
    output = await llm_provider.generate(
        system_prompt=system_prompt,
        user_message=user_message,
        response_model=response_model,
    )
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
