from pathlib import Path

from founders_copilot.agents.product.schemas import ProductOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "product_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    founder_input = sources["founder_input"]
    research = sources["research"]
    # Repository reads always deserialize `payload` as the base AgentOutput (facts
    # as dict[str, Any]), even for a record originally written as a narrower
    # subclass — see the "Future considerations" note in docs/roadmap.md. Dict
    # access is correct here, not a shortcut.
    raw_input = founder_input.payload.facts.get("raw_input", "")
    market_summary = research.payload.facts.get("market_summary", "")
    key_trends = research.payload.facts.get("key_trends", [])
    trends_text = ", ".join(key_trends) if key_trends else "none identified"
    return (
        f"The founder describes their product/idea as follows:\n\n{raw_input}\n\n"
        f"Research has established this market context:\n"
        f"- Summary: {market_summary}\n"
        f"- Key trends: {trends_text}"
    )


PRODUCT_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="product",
        version="1.0",
        reads=["founder_input", "research"],
        writes="product",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=ProductOutput,
    build_user_message=_build_user_message,
)
