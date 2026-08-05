from typing import Literal

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from founders_copilot.reporting.markdown_renderer import NOT_AVAILABLE, REGION_TITLES
from founders_copilot.reporting.projection import (
    ExecutiveSummaryProjection,
    ProjectionMetadata,
    RegionProjection,
    ReportProjection,
)

_HEADING_SIZE = 14
_LABEL_SIZE = 11
_BODY_SIZE = 10


def _safe(text: object) -> str:
    """fpdf2's core fonts (Helvetica) only support latin-1. Replacing unsupported
    characters rather than crashing keeps rendering deterministic and total
    (ADR-026) even if upstream content someday includes characters outside it —
    full Unicode font embedding is a future renderer concern, not this one's.
    """
    return str(text).encode("latin-1", "replace").decode("latin-1")


def _line(pdf: FPDF, text: object, *, size: int, bold: bool = False, italic: bool = False) -> None:
    """Every line resets the cursor to the left margin afterward (`new_x`/`new_y`)
    — `multi_cell`'s own default leaves the cursor at the cell's right edge,
    which starves the next line of horizontal width if left unset.
    """
    style: Literal["", "B", "I", "BI"]
    if bold and italic:
        style = "BI"
    elif bold:
        style = "B"
    elif italic:
        style = "I"
    else:
        style = ""
    pdf.set_font("Helvetica", style, size)
    pdf.multi_cell(0, 6, _safe(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def render_pdf(projection: ReportProjection) -> bytes:
    """Pure formatting over an already-built `ReportProjection`, mirroring
    `render_markdown`'s structure and content exactly — same data, different
    format (ADR-026). No data access, no reasoning, no wording changes.

    The PDF's embedded creation-date metadata is pinned to
    `projection.metadata.generated_at` rather than `fpdf2`'s default of the
    wall-clock time the PDF bytes happen to be produced — otherwise two PDFs
    built from the identical `ReportProjection` would never be byte-identical,
    breaking the same determinism guarantee `render_markdown` already has.
    """
    pdf = FPDF()
    pdf.set_creation_date(projection.metadata.generated_at)
    # Uncompressed: reports are small, and a greppable PDF content stream is a
    # useful property for a tool built around ADR-026's no-hallucination
    # guarantee, not just an implementation detail.
    pdf.set_compression(False)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    _line(
        pdf,
        f"{projection.company_name} - GTM Strategy Report",
        size=_HEADING_SIZE + 2,
        bold=True,
    )
    pdf.ln(2)

    _render_executive_summary(pdf, projection.executive_summary)
    for section in projection.sections:
        _render_region(pdf, section)
    _render_metadata(pdf, projection.metadata)

    return bytes(pdf.output())


def _heading(pdf: FPDF, text: str) -> None:
    _line(pdf, text, size=_HEADING_SIZE, bold=True)
    pdf.ln(1)


def _label_line(pdf: FPDF, label: str, value: object) -> None:
    _line(pdf, f"{label}: {value}", size=_LABEL_SIZE)


def _body_line(pdf: FPDF, text: str) -> None:
    _line(pdf, text, size=_BODY_SIZE)


def _render_dict(pdf: FPDF, data: dict[str, object]) -> None:
    for key, value in data.items():
        _body_line(pdf, f"- {key}: {value}")


def _render_executive_summary(pdf: FPDF, summary: ExecutiveSummaryProjection) -> None:
    _heading(pdf, "Executive Summary")
    _label_line(pdf, "Decision", summary.founder_decision or NOT_AVAILABLE)
    _label_line(pdf, "Expected Upside", summary.founder_expected_upside or NOT_AVAILABLE)
    _label_line(pdf, "Investor Alignment", summary.investor_alignment or NOT_AVAILABLE)
    _label_line(pdf, "Investor Read", summary.investor_read or NOT_AVAILABLE)
    _label_line(pdf, "GTM Summary", summary.gtm_summary or NOT_AVAILABLE)
    pdf.ln(3)


def _render_region(pdf: FPDF, section: RegionProjection) -> None:
    title = REGION_TITLES.get(section.region, section.region)
    _heading(pdf, title)

    if not section.available:
        _body_line(pdf, NOT_AVAILABLE)
        pdf.ln(3)
        return

    status = section.status.value if section.status is not None else ""
    _label_line(pdf, "Status", status)
    _label_line(pdf, "Confidence", section.confidence)

    _body_line(pdf, "Facts:")
    _render_dict(pdf, section.facts or {})
    _body_line(pdf, "Recommendation:")
    _render_dict(pdf, section.recommendation or {})

    if section.assumptions:
        _body_line(pdf, "Assumptions:")
        for assumption in section.assumptions:
            _body_line(pdf, f"- {assumption}")

    if section.open_questions:
        _body_line(pdf, "Open Questions:")
        for question in section.open_questions:
            _body_line(pdf, f"- {question}")

    pdf.ln(3)


def _render_metadata(pdf: FPDF, metadata: ProjectionMetadata) -> None:
    size = _BODY_SIZE - 1
    _line(pdf, f"Generated at: {metadata.generated_at.isoformat()}", size=size, italic=True)
    _line(pdf, f"Report version: {metadata.report_version}", size=size, italic=True)
    _line(pdf, f"Graph version: {metadata.graph_version}", size=size, italic=True)
    _line(pdf, f"Planner state: {metadata.planner_state.value}", size=size, italic=True)
