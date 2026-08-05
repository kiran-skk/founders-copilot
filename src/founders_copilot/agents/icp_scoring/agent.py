from pathlib import Path

from founders_copilot.agents.icp_scoring.schemas import ICPRawOutput
from founders_copilot.agents.icp_scoring.transform import build_icp_output
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "icp_scoring_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    product = sources["product"]
    research = sources["research"]
    customer_discovery = sources["customer_discovery"]
    competitive_intel = sources["competitive_intel"]

    value_proposition = product.payload.recommendation.get("value_proposition", "")
    market_summary = research.payload.facts.get("market_summary", "")
    segments = customer_discovery.payload.facts.get("segments", [])
    segment_lines = "\n".join(
        f"- {s.get('name', '')}: pains={s.get('pain_points', [])}, "
        f"jobs_to_be_done={s.get('jobs_to_be_done', [])}, "
        f"evidence_strength={s.get('evidence_strength', 0)}"
        for s in segments
    )
    market_gaps = competitive_intel.payload.recommendation.get("market_gaps", [])

    return (
        f"Product value proposition (direct from Product Agent):\n{value_proposition}\n\n"
        f"Market context:\n{market_summary}\n\n"
        f"Candidate customer segments from Customer Discovery:\n{segment_lines}\n\n"
        f"Competitive whitespace identified by Competitive Intelligence:\n"
        f"{', '.join(market_gaps) if market_gaps else 'none identified'}"
    )


ICP_SCORING_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="icp_scoring",
        version="1.0",
        reads=["research", "product", "customer_discovery", "competitive_intel"],
        writes="icp_scoring",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=ICPRawOutput,
    build_user_message=_build_user_message,
    transform=build_icp_output,  # type: ignore[arg-type]  # see shared/agent.py
)
