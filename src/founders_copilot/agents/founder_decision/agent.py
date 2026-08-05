from pathlib import Path

from founders_copilot.agents.founder_decision.schemas import FounderDecisionOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "founder_decision_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    founder_input = sources["founder_input"]
    product = sources["product"]
    icp_scoring = sources["icp_scoring"]
    pricing = sources["pricing"]
    messaging = sources["messaging"]
    gtm_strategy = sources["gtm_strategy"]

    raw_input = founder_input.payload.facts.get("raw_input", "")
    value_proposition = product.payload.recommendation.get("value_proposition", "")

    primary_icp = icp_scoring.payload.recommendation.get("primary_icp")
    tie_triggered = icp_scoring.payload.recommendation.get("tie_break_triggered", False)
    icp_line = "tie, no primary ICP selected" if tie_triggered else primary_icp or "not yet scored"

    recommended_price_point = pricing.payload.recommendation.get("recommended_price_point", "")
    primary_message = messaging.payload.recommendation.get("primary_message", "")
    gtm_summary = gtm_strategy.payload.recommendation.get("gtm_summary", "")
    first_90_days = gtm_strategy.payload.recommendation.get("first_90_days", [])

    return (
        f"Founder's original input:\n{raw_input}\n\n"
        f"Product value proposition:\n{value_proposition}\n\n"
        f"ICP Scoring result: {icp_line}\n\n"
        f"Recommended price point: {recommended_price_point}\n\n"
        f"Primary message: {primary_message}\n\n"
        f"GTM plan: {gtm_summary}\n"
        f"First 90 days: {first_90_days}"
    )


FOUNDER_DECISION_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="founder_decision",
        version="1.0",
        reads=["founder_input", "product", "icp_scoring", "pricing", "messaging", "gtm_strategy"],
        writes="founder_decision",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=FounderDecisionOutput,
    build_user_message=_build_user_message,
)
