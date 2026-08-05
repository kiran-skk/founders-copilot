from founders_copilot.agents.icp_scoring.schemas import (
    DIMENSIONS,
    ICPFacts,
    ICPOutput,
    ICPRawOutput,
    ICPRecommendation,
    ScoreBreakdownEntry,
    ScoredSegment,
    SegmentScoreInput,
)
from founders_copilot.agents.icp_scoring.scoring import TIE_BREAK_MARGIN, ScoreCalculator
from founders_copilot.agents.icp_scoring.scoring_policy import WeightedAveragePolicy
from founders_copilot.agents.icp_scoring.weights import ICP_WEIGHTS
from founders_copilot.shared.enums import AgentStatus
from founders_copilot.shared.strategy_graph import StrategyGraphRecord


def _dimension_scores(segment: SegmentScoreInput) -> dict[str, int]:
    return {dimension: getattr(segment, dimension).raw_score for dimension in DIMENSIONS}


def build_icp_output(
    raw: ICPRawOutput, source_records: dict[str, StrategyGraphRecord]
) -> ICPOutput:
    """The deterministic Transform step (ADR-021, docs/icp_scoring.md): turns the
    LLM's raw per-dimension judgments into weighted totals, a tie check, a
    confidence ceiling, and a primary ICP selection — none of which the model
    itself ever computes.
    """
    calculator = ScoreCalculator(WeightedAveragePolicy(ICP_WEIGHTS))
    segments_by_name = {s.segment_name: s for s in raw.facts.segments}

    ranked = calculator.score_segments(
        {name: _dimension_scores(segment) for name, segment in segments_by_name.items()}
    )
    tied = calculator.detect_tie(ranked)
    primary_icp = calculator.select_primary_icp(ranked)

    source_confidences = [record.payload.confidence for record in source_records.values()]
    confidence = calculator.apply_confidence_ceiling(raw.confidence, source_confidences)

    scored_segments = [
        ScoredSegment(
            segment_name=result.segment_name,
            total_score=result.total_score,
            breakdown=[
                ScoreBreakdownEntry(
                    dimension=dimension,
                    raw_score=getattr(segments_by_name[result.segment_name], dimension).raw_score,
                    weight=ICP_WEIGHTS[dimension],
                    weighted_contribution=contribution,
                    rationale=getattr(segments_by_name[result.segment_name], dimension).rationale,
                )
                for dimension, contribution in result.contributions.items()
            ],
        )
        for result in ranked
    ]

    open_questions = list(raw.open_questions)
    if tied and len(ranked) >= 2:
        open_questions.append(
            f"Tie between {ranked[0].segment_name} ({ranked[0].total_score:.1f}) and "
            f"{ranked[1].segment_name} ({ranked[1].total_score:.1f}) — within the "
            f"{TIE_BREAK_MARGIN}-point margin, no primary ICP was selected."
        )

    status = raw.status
    if status == AgentStatus.SUCCESS and tied:
        status = AgentStatus.LOW_CONFIDENCE

    recommendation = ICPRecommendation(
        primary_icp=primary_icp,
        tie_break_triggered=tied,
        rationale=(
            f"Top segments tied within {TIE_BREAK_MARGIN} points — no confident primary ICP."
            if tied or primary_icp is None
            else f"{primary_icp} scored highest at {ranked[0].total_score:.1f}."
        ),
    )

    return ICPOutput(
        status=status,
        confidence=confidence,
        confidence_reason=raw.confidence_reason,
        assumptions=raw.assumptions,
        open_questions=open_questions,
        facts=ICPFacts(scored_segments=scored_segments),
        reasoning=raw.reasoning,
        recommendation=recommendation,
    )
