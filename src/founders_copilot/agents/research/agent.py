from pathlib import Path

from founders_copilot.agents.research.schemas import ResearchOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "research_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    # founder_input is written directly by the interface layer, not an agent, so its
    # payload is a plain AgentOutput with the founder's raw text under facts["raw_input"].
    founder_input = sources["founder_input"]
    raw_input = founder_input.payload.facts.get("raw_input", "")
    return f"The founder describes their product/idea as follows:\n\n{raw_input}"


RESEARCH_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="research",
        version="1.0",
        reads=["founder_input"],
        writes="research",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=ResearchOutput,
    build_user_message=_build_user_message,
)
