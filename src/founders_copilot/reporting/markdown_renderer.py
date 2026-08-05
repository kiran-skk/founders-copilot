from typing import Any, Final

from founders_copilot.reporting.projection import (
    ExecutiveSummaryProjection,
    ProjectionMetadata,
    RegionProjection,
    ReportProjection,
)

NOT_AVAILABLE: Final[str] = "Not available"

REGION_TITLES: Final[dict[str, str]] = {
    "research": "Research",
    "product": "Product",
    "customer_discovery": "Customer Discovery",
    "competitive_intel": "Competitive Intelligence",
    "icp_scoring": "ICP Scoring",
    "pricing": "Pricing",
    "messaging": "Messaging",
    "gtm_strategy": "GTM Strategy",
    "founder_decision": "Founder Decision",
    "investor": "Investor",
    "red_team": "Red Team Findings",
}


def render_markdown(projection: ReportProjection) -> str:
    """Pure formatting over an already-built `ReportProjection` — no data access,
    no reasoning, no wording changes (ADR-026). A missing region always renders
    the fixed `NOT_AVAILABLE` string, never a synthesized placeholder.
    """
    lines: list[str] = [f"# {projection.company_name} — GTM Strategy Report", ""]
    lines += _render_executive_summary(projection.executive_summary)
    for section in projection.sections:
        lines += _render_region(section)
    lines += _render_metadata(projection.metadata)
    return "\n".join(lines)


def _render_executive_summary(summary: ExecutiveSummaryProjection) -> list[str]:
    return [
        "## Executive Summary",
        "",
        f"**Decision:** {summary.founder_decision or NOT_AVAILABLE}",
        f"**Expected Upside:** {summary.founder_expected_upside or NOT_AVAILABLE}",
        f"**Investor Alignment:** {summary.investor_alignment or NOT_AVAILABLE}",
        f"**Investor Read:** {summary.investor_read or NOT_AVAILABLE}",
        f"**GTM Summary:** {summary.gtm_summary or NOT_AVAILABLE}",
        "",
    ]


def _render_region(section: RegionProjection) -> list[str]:
    title = REGION_TITLES.get(section.region, section.region)
    lines = [f"## {title}", ""]
    if not section.available:
        lines.append(NOT_AVAILABLE)
        lines.append("")
        return lines

    status = section.status.value if section.status is not None else ""
    lines.append(f"**Status:** {status}")
    lines.append(f"**Confidence:** {section.confidence}")
    lines.append("")
    lines.append("**Facts:**")
    lines += _render_dict(section.facts or {})
    lines.append("")
    lines.append("**Recommendation:**")
    lines += _render_dict(section.recommendation or {})
    if section.assumptions:
        lines.append("")
        lines.append("**Assumptions:**")
        lines += [f"- {a}" for a in section.assumptions]
    if section.open_questions:
        lines.append("")
        lines.append("**Open Questions:**")
        lines += [f"- {q}" for q in section.open_questions]
    lines.append("")
    return lines


def _render_dict(data: dict[str, Any]) -> list[str]:
    return [f"- {key}: {value}" for key, value in data.items()]


def _render_metadata(metadata: ProjectionMetadata) -> list[str]:
    return [
        "---",
        f"Generated at: {metadata.generated_at.isoformat()}",
        f"Report version: {metadata.report_version}",
        f"Graph version: {metadata.graph_version}",
        f"Planner state: {metadata.planner_state.value}",
    ]
