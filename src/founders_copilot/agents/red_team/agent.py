from pathlib import Path

from founders_copilot.agents.red_team.schemas import RedTeamOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "red_team_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    founder_input = sources["founder_input"]
    research = sources["research"]
    product = sources["product"]
    customer_discovery = sources["customer_discovery"]
    competitive_intel = sources["competitive_intel"]
    icp_scoring = sources["icp_scoring"]
    pricing = sources["pricing"]
    messaging = sources["messaging"]
    gtm_strategy = sources["gtm_strategy"]
    founder_decision = sources["founder_decision"]
    investor = sources["investor"]

    segments = customer_discovery.payload.facts.get("segments", [])
    segment_lines = "\n".join(
        f"- {s.get('name', '')}: pains={s.get('pain_points', [])}, "
        f"jobs_to_be_done={s.get('jobs_to_be_done', [])}"
        for s in segments
    )
    competitors = competitive_intel.payload.facts.get("competitors", [])
    competitor_lines = "\n".join(
        f"- {c.get('name', '')}: {c.get('positioning', '')}, "
        f"strengths={c.get('strengths', [])}, weaknesses={c.get('weaknesses', [])}"
        for c in competitors
    )
    scored_segments = icp_scoring.payload.facts.get("scored_segments", [])
    icp_lines = "\n".join(
        f"- {s.get('segment_name', '')}: total_score={s.get('total_score', '')}"
        for s in scored_segments
    )

    value_proposition = product.payload.recommendation.get("value_proposition", "")
    price_point = pricing.payload.recommendation.get("recommended_price_point", "")
    expected_upside = founder_decision.payload.recommendation.get("expected_upside", "")
    expected_downside = founder_decision.payload.recommendation.get("expected_downside", "")

    return (
        f"Founder's original input:\n{founder_input.payload.facts.get('raw_input', '')}\n\n"
        f"Research market summary:\n{research.payload.facts.get('market_summary', '')}\n\n"
        f"Product: {product.payload.facts.get('product_summary', '')} "
        f"({product.payload.facts.get('category', '')})\n"
        f"Product value proposition: {value_proposition}\n\n"
        f"Customer Discovery segments:\n{segment_lines}\n"
        f"Most promising segment: "
        f"{customer_discovery.payload.recommendation.get('most_promising_segment', '')}\n\n"
        f"Competitive Intel:\n{competitor_lines}\n"
        f"Market gaps: {competitive_intel.payload.recommendation.get('market_gaps', [])}\n\n"
        f"ICP Scoring:\n{icp_lines}\n"
        f"Primary ICP: {icp_scoring.payload.recommendation.get('primary_icp')} "
        f"(tie_break_triggered={icp_scoring.payload.recommendation.get('tie_break_triggered')})\n\n"
        f"Pricing: {pricing.payload.facts.get('pricing_model', '')}, "
        f"comparable price points={pricing.payload.facts.get('comparable_price_points', [])}\n"
        f"Recommended price point: {price_point}\n\n"
        f"Messaging: key messages={messaging.payload.facts.get('key_messages', [])}, "
        f"differentiators={messaging.payload.facts.get('differentiators', [])}\n"
        f"Primary message: {messaging.payload.recommendation.get('primary_message', '')}\n\n"
        f"GTM motion: {gtm_strategy.payload.facts.get('gtm_motion', '')}, "
        f"channels={gtm_strategy.payload.facts.get('key_channels', [])}\n"
        f"GTM summary: {gtm_strategy.payload.recommendation.get('gtm_summary', '')}\n\n"
        f"Founder Decision: {founder_decision.payload.recommendation.get('decision', '')}\n"
        f"Why: {founder_decision.payload.recommendation.get('why', [])}\n"
        f"Expected upside: {expected_upside}\n"
        f"Expected downside: {expected_downside}\n\n"
        f"Investor read: {investor.payload.recommendation.get('investment_read', '')}\n"
        f"Alignment with Founder Decision: {investor.payload.recommendation.get('alignment', '')}\n"
        f"Alignment reasons: {investor.payload.recommendation.get('alignment_reasons', [])}\n"
        f"Capital risks: {investor.payload.facts.get('capital_risks', [])}\n"
        f"Market risks: {investor.payload.facts.get('market_risks', [])}"
    )


RED_TEAM_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="red_team",
        version="1.0",
        reads=[
            "founder_input",
            "research",
            "product",
            "customer_discovery",
            "competitive_intel",
            "icp_scoring",
            "pricing",
            "messaging",
            "gtm_strategy",
            "founder_decision",
            "investor",
        ],
        writes="red_team",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=RedTeamOutput,
    build_user_message=_build_user_message,
)
