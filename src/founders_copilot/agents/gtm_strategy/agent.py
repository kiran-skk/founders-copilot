from pathlib import Path

from founders_copilot.agents.gtm_strategy.schemas import GTMStrategyOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "gtm_strategy_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    product = sources["product"]
    icp_scoring = sources["icp_scoring"]
    pricing = sources["pricing"]
    messaging = sources["messaging"]

    value_proposition = product.payload.recommendation.get("value_proposition", "")

    primary_icp = icp_scoring.payload.recommendation.get("primary_icp")
    tie_triggered = icp_scoring.payload.recommendation.get("tie_break_triggered", False)

    recommended_price_point = pricing.payload.recommendation.get("recommended_price_point", "")
    primary_message = messaging.payload.recommendation.get("primary_message", "")
    tagline = messaging.payload.recommendation.get("tagline", "")

    icp_line = "tie, no primary ICP selected" if tie_triggered else primary_icp or "not yet scored"
    return (
        f"Product value proposition:\n{value_proposition}\n\n"
        f"ICP Scoring result: {icp_line}\n\n"
        f"Recommended price point: {recommended_price_point}\n\n"
        f"Primary message: {primary_message}\n"
        f"Tagline: {tagline}"
    )


GTM_STRATEGY_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="gtm_strategy",
        version="1.0",
        reads=["product", "icp_scoring", "pricing", "messaging"],
        writes="gtm_strategy",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=GTMStrategyOutput,
    build_user_message=_build_user_message,
)
