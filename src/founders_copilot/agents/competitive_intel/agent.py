from pathlib import Path

from founders_copilot.agents.competitive_intel.schemas import CompetitiveIntelOutput
from founders_copilot.shared.agent import AgentDefinition
from founders_copilot.shared.agent_manifest import AgentManifest
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

_PROMPT_PATH = Path(__file__).parent / "prompts" / "competitive_intel_system.md"


def _build_user_message(sources: dict[str, StrategyGraphRecord]) -> str:
    product = sources["product"]
    research = sources["research"]
    customer_discovery = sources["customer_discovery"]
    product_summary = product.payload.facts.get("product_summary", "")
    market_summary = research.payload.facts.get("market_summary", "")
    segments = customer_discovery.payload.facts.get("segments", [])
    segment_names = ", ".join(s.get("name", "") for s in segments) if segments else "none yet"
    return (
        f"Product profile:\n{product_summary}\n\n"
        f"Market context:\n{market_summary}\n\n"
        f"Candidate customer segments: {segment_names}"
    )


COMPETITIVE_INTEL_AGENT = AgentDefinition(
    manifest=AgentManifest(
        name="competitive_intel",
        version="1.0",
        reads=["product", "research", "customer_discovery"],
        writes="competitive_intel",
        retryable=True,
        max_retries=2,
        critical=True,
    ),
    system_prompt=_PROMPT_PATH.read_text(encoding="utf-8"),
    response_model=CompetitiveIntelOutput,
    build_user_message=_build_user_message,
)
