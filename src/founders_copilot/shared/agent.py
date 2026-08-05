from collections.abc import Callable
from dataclasses import dataclass

from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.strategy_graph import StrategyGraphRecord


def _identity_transform(
    raw: AgentOutput, _sources: dict[str, StrategyGraphRecord]
) -> AgentOutput:
    return raw


@dataclass(frozen=True)
class AgentDefinition:
    """The declarative bundle the Agent Runner executes: prompt, response schema,
    and manifest — nothing else. No agent has its own executable orchestration
    logic (ADR-011); `build_user_message` is data-shaping, not orchestration.

    `transform` defaults to identity — the LLM's output *is* the final payload.
    Agents needing deterministic post-processing (weighting, totals, tie-break,
    confidence ceilings — starting with ICP Scoring) supply a real one. The
    arithmetic never happens inside the LLM call (ADR-021).

    `AgentDefinition` is deliberately not generic over its response/output types
    (matching the same tradeoff as `AgentOutput`'s field narrowing, see
    `agent_output.py`) — a real per-agent `transform` is typed against its own
    specific raw/final models and paired with a `type: ignore[arg-type]` at the
    construction site. Safe by construction (each `AgentDefinition` always pairs
    its `response_model` and `transform` together), not statically provable
    without generics that no second agent yet justifies building.
    """

    manifest: AgentManifest
    system_prompt: str
    response_model: type[AgentOutput]
    build_user_message: Callable[[dict[str, StrategyGraphRecord]], str]
    transform: Callable[[AgentOutput, dict[str, StrategyGraphRecord]], AgentOutput] = (
        _identity_transform
    )
