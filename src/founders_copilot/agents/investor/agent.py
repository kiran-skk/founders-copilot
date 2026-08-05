from pathlib import Path

from founders_copilot.agents.investor.schemas import InvestorOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "investor_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    founder_decision = sources["founder_decision"]
    icp_scoring = sources["icp_scoring"]
    pricing = sources["pricing"]
    gtm_strategy = sources["gtm_strategy"]
    research = sources["research"]

    decision = founder_decision.payload.recommendation.get("decision", "")
    decision_why = founder_decision.payload.recommendation.get("why", [])

    primary_icp = icp_scoring.payload.recommendation.get("primary_icp")
    tie_triggered = icp_scoring.payload.recommendation.get("tie_break_triggered", False)
    icp_line = "tie, no primary ICP selected" if tie_triggered else primary_icp or "not yet scored"

    recommended_price_point = pricing.payload.recommendation.get("recommended_price_point", "")
    gtm_summary = gtm_strategy.payload.recommendation.get("gtm_summary", "")
    market_summary = research.payload.facts.get("market_summary", "")

    return (
        f"Founder Decision's committed decision: {decision}\n"
        f"Why: {decision_why}\n\n"
        f"ICP Scoring result: {icp_line}\n\n"
        f"Recommended price point: {recommended_price_point}\n\n"
        f"GTM plan: {gtm_summary}\n\n"
        f"Market context:\n{market_summary}"
    )


INVESTOR_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="investor",
        version="1.0",
        reads=["founder_decision", "icp_scoring", "pricing", "gtm_strategy", "research"],
        writes="investor",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=InvestorOutput,
    build_user_message=_build_user_message,
)
