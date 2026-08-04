from collections.abc import Callable
from dataclasses import dataclass

from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.strategy_graph import StrategyGraphRecord


@dataclass(frozen=True)
class AgentDefinition:
    """The declarative bundle the Agent Runner executes: prompt, response schema,
    and manifest — nothing else. No agent has its own executable orchestration
    logic (ADR-011); `build_user_message` is data-shaping, not orchestration.
    """

    manifest: AgentManifest
    system_prompt: str
    response_model: type[AgentOutput]
    build_user_message: Callable[[dict[str, StrategyGraphRecord]], str]
