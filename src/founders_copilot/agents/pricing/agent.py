from pathlib import Path

from founders_copilot.agents.pricing.schemas import PricingOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "pricing_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    product = sources["product"]
    research = sources["research"]
    competitive_intel = sources["competitive_intel"]
    icp_scoring = sources["icp_scoring"]

    value_proposition = product.payload.recommendation.get("value_proposition", "")
    market_summary = research.payload.facts.get("market_summary", "")
    competitors = competitive_intel.payload.facts.get("competitors", [])
    competitor_lines = "\n".join(
        f"- {c.get('name', '')}: {c.get('positioning', '')}" for c in competitors
    )

    primary_icp = icp_scoring.payload.recommendation.get("primary_icp")
    tie_triggered = icp_scoring.payload.recommendation.get("tie_break_triggered", False)
    icp_confidence = icp_scoring.payload.confidence

    return (
        f"Product value proposition:\n{value_proposition}\n\n"
        f"Market context:\n{market_summary}\n\n"
        f"Known competitor positioning:\n{competitor_lines or 'none identified'}\n\n"
        f"ICP Scoring result: "
        f"{'tie, no primary ICP selected' if tie_triggered else primary_icp or 'not yet scored'} "
        f"(confidence: {icp_confidence})"
    )


PRICING_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="pricing",
        version="1.0",
        reads=["product", "research", "competitive_intel", "icp_scoring"],
        writes="pricing",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=PricingOutput,
    build_user_message=_build_user_message,
)
