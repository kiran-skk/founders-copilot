from pathlib import Path

from founders_copilot.agents.customer_discovery.schemas import CustomerDiscoveryOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "customer_discovery_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    product = sources["product"]
    research = sources["research"]
    # Repository reads always deserialize `payload` as the base AgentOutput —
    # dict access is correct here, see agents/product/agent.py for the same note.
    product_summary = product.payload.facts.get("product_summary", "")
    value_proposition = product.payload.recommendation.get("value_proposition", "")
    market_summary = research.payload.facts.get("market_summary", "")
    return (
        f"Product profile:\n{product_summary}\n\n"
        f"Value proposition: {value_proposition}\n\n"
        f"Market context:\n{market_summary}"
    )


CUSTOMER_DISCOVERY_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="customer_discovery",
        version="1.0",
        reads=["product", "research"],
        writes="customer_discovery",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=CustomerDiscoveryOutput,
    build_user_message=_build_user_message,
)
