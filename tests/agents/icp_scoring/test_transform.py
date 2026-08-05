from uuid import uuid4

from founders_copilot.agents.icp_scoring.schemas import (
    DimensionScore,
    ICPRawFacts,
    ICPRawOutput,
    SegmentScoreInput,
)
from founders_copilot.agents.icp_scoring.transform import build_icp_output
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, RecordStatus
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord


def _source_record(region: str, confidence: int) -> StrategyGraphRecord:
    payload = AgentOutput(status=AgentStatus.SUCCESS, confidence=confidence, confidence_reason="x")
    provenance = Provenance(created_by_agent=region, agent_manifest_version="1.0", run_id=uuid4())
    return StrategyGraphRecord(
        engagement_id=uuid4(),
        region=region,
        version=1,
        record_status=RecordStatus.CURRENT,
        payload=payload,
        provenance=provenance,
    )


def _sources(*confidences: int) -> dict[str, StrategyGraphRecord]:
    names = ["research", "product", "customer_discovery", "competitive_intel"]
    return {
        name: _source_record(name, confidence)
        for name, confidence in zip(names, confidences, strict=True)
    }


def _segment(name: str, wtp: int, rationale_suffix: str = "v1") -> SegmentScoreInput:
    def dim(score: int) -> DimensionScore:
        return DimensionScore(raw_score=score, rationale=f"reason {rationale_suffix}")

    return SegmentScoreInput(
        segment_name=name,
        pain_intensity=dim(90),
        product_fit=dim(80),
        market_accessibility=dim(60),
        competitive_whitespace=dim(70),
        willingness_to_pay_proxy=dim(wtp),
    )


def _raw_output(segments: list[SegmentScoreInput], confidence: int = 90) -> ICPRawOutput:
    return ICPRawOutput(
        status=AgentStatus.SUCCESS,
        confidence=confidence,
        confidence_reason="x",
        facts=ICPRawFacts(segments=segments),
    )


def test_changing_rationale_does_not_change_score() -> None:
    sources = _sources(95, 95, 95, 95)
    segment = _segment("Segment A", wtp=50, rationale_suffix="v1")
    reworded = _segment("Segment A", wtp=50, rationale_suffix="a totally different explanation")

    output_1 = build_icp_output(_raw_output([segment]), sources)
    output_2 = build_icp_output(_raw_output([reworded]), sources)

    assert (
        output_1.facts.scored_segments[0].total_score
        == output_2.facts.scored_segments[0].total_score
    )


def test_changing_rationale_does_not_change_winner() -> None:
    sources = _sources(95, 95, 95, 95)
    # Segment B scores low across every dimension so the margin is well clear of
    # the 5-point tie threshold — this test is about rationale, not tie-breaking.
    low = DimensionScore(raw_score=20, rationale="v1")
    a = _segment("Segment A", wtp=50, rationale_suffix="v1")
    b = SegmentScoreInput(
        segment_name="Segment B",
        pain_intensity=low,
        product_fit=low,
        market_accessibility=low,
        competitive_whitespace=low,
        willingness_to_pay_proxy=low,
    )
    a_reworded = _segment("Segment A", wtp=50, rationale_suffix="completely different wording")
    b_reworded = b.model_copy(
        update={"pain_intensity": DimensionScore(raw_score=20, rationale="also different")}
    )

    output_1 = build_icp_output(_raw_output([a, b]), sources)
    output_2 = build_icp_output(_raw_output([a_reworded, b_reworded]), sources)

    assert output_1.recommendation.primary_icp == output_2.recommendation.primary_icp == "Segment A"


def test_confidence_ceiling_applied_from_real_source_records() -> None:
    sources = _sources(95, 60, 90, 85)  # min = 60, from Product
    output = build_icp_output(
        _raw_output([_segment("Segment A", wtp=50)], confidence=95), sources
    )

    assert output.confidence <= 60


def test_tie_sets_low_confidence_and_no_primary_icp() -> None:
    sources = _sources(90, 90, 90, 90)
    a = _segment("Segment A", wtp=50)
    b = _segment("Segment A twin", wtp=50)  # identical dimension scores -> tie

    output = build_icp_output(_raw_output([a, b]), sources)

    assert output.status == AgentStatus.LOW_CONFIDENCE
    assert output.recommendation.primary_icp is None
    assert output.recommendation.tie_break_triggered is True
    assert any("Tie" in q for q in output.open_questions)


def test_breakdown_includes_weight_and_contribution_not_supplied_by_llm() -> None:
    sources = _sources(90, 90, 90, 90)
    output = build_icp_output(_raw_output([_segment("Segment A", wtp=50)]), sources)

    entry = output.facts.scored_segments[0].breakdown[0]
    assert entry.weight > 0
    assert entry.weighted_contribution == entry.raw_score * entry.weight
