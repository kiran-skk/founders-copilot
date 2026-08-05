from pathlib import Path

from founders_copilot.agents.messaging.schemas import MessagingOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "messaging_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    product = sources["product"]
    customer_discovery = sources["customer_discovery"]
    icp_scoring = sources["icp_scoring"]
    competitive_intel = sources["competitive_intel"]

    value_proposition = product.payload.recommendation.get("value_proposition", "")
    segments = customer_discovery.payload.facts.get("segments", [])
    segment_lines = "\n".join(
        f"- {s.get('name', '')}: pains={s.get('pain_points', [])}, "
        f"jobs_to_be_done={s.get('jobs_to_be_done', [])}"
        for s in segments
    )

    primary_icp = icp_scoring.payload.recommendation.get("primary_icp")
    tie_triggered = icp_scoring.payload.recommendation.get("tie_break_triggered", False)

    competitors = competitive_intel.payload.facts.get("competitors", [])
    weakness_lines = "\n".join(
        f"- {c.get('name', '')}: {c.get('weaknesses', [])}" for c in competitors
    )

    icp_line = "tie, no primary ICP selected" if tie_triggered else primary_icp or "not yet scored"
    return (
        f"Product value proposition:\n{value_proposition}\n\n"
        f"Candidate segments:\n{segment_lines}\n\n"
        f"ICP Scoring result: {icp_line}\n\n"
        f"Competitor weaknesses to differentiate against:\n{weakness_lines or 'none identified'}"
    )


MESSAGING_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="messaging",
        version="1.0",
        reads=["product", "customer_discovery", "icp_scoring", "competitive_intel"],
        writes="messaging",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=MessagingOutput,
    build_user_message=_build_user_message,
)
