import logging
import time
import uuid
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from founders_copilot.config import settings
from founders_copilot.core.runner import ProviderExecutionError
from founders_copilot.core.validation import ResponseValidationError
from founders_copilot.interface.dependencies import get_service
from founders_copilot.interface.schemas import (
    CreateEngagementRequest,
    EngagementSummaryDTO,
    EventSnapshot,
    GraphSnapshot,
    PlannerStatusDTO,
    ReasoningStepDTO,
    RegionDebugInfo,
    RegionDetailDTO,
    RegionDispatchStatusDTO,
    RegionHistoryEntry,
    RegionSnapshot,
    RunResultDTO,
)
from founders_copilot.interface.service import ApplicationService, LLMProviderUnavailableError
from founders_copilot.logging_config import configure_logging, request_id_var
from founders_copilot.shared.engagement import Engagement

configure_logging()
logger = logging.getLogger("founders_copilot.interface")

app = FastAPI(title="Founder's Copilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging(request: Request, call_next):  # type: ignore[no-untyped-def]
    """Milestone 12.4 — a request ID (returned as X-Request-ID, and readable
    by every log line emitted while handling this request via
    logging_config.request_id_var) plus request timing. Not analytics —
    developer observability for a single running instance."""
    request_id = str(uuid.uuid4())
    token = request_id_var.set(request_id)
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - start) * 1000
        logger.exception(
            "request failed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "duration_ms": round(duration_ms, 1),
            },
        )
        raise
    else:
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "request completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 1),
            },
        )
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        request_id_var.reset(token)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/engagements", response_model=EngagementSummaryDTO, status_code=201)
def create_engagement(
    request: CreateEngagementRequest,
    service: ApplicationService = Depends(get_service),
) -> EngagementSummaryDTO:
    engagement = service.create_engagement(request.company_name, request.founder_brief)
    return _to_engagement_summary(engagement)


@app.get("/engagements/{engagement_id}", response_model=EngagementSummaryDTO)
def get_engagement(
    engagement_id: UUID, service: ApplicationService = Depends(get_service)
) -> EngagementSummaryDTO:
    try:
        engagement = service.get_engagement(engagement_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Engagement not found") from exc
    return _to_engagement_summary(engagement)


@app.post("/engagements/{engagement_id}/run", response_model=RunResultDTO)
async def run_engagement(
    engagement_id: UUID, service: ApplicationService = Depends(get_service)
) -> RunResultDTO:
    try:
        outcome = await service.run_engagement(engagement_id)
    except KeyError as exc:
        # `from exc` preserves the chain on the exception object, but the
        # 404 response and the request-completed log line never surface
        # it — so it's otherwise invisible which lookup actually failed.
        logger.warning("run_engagement: lookup failed", extra={"error": str(exc)})
        raise HTTPException(status_code=404, detail="Engagement not found") from exc
    except LLMProviderUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ProviderExecutionError as exc:
        # The provider itself failed on every retry attempt (Milestone 12.5) —
        # distinct from it being unconfigured (503 above): the upstream
        # service was reachable-in-principle but didn't respond successfully.
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ResponseValidationError as exc:
        # The provider responded, but its content didn't conform to the
        # agent's schema — reaching here means either envelope normalization
        # plus the bounded, prompt-strengthened retries in
        # core/runner.py's _generate_with_retry were all exhausted, or the
        # failure was classified non-structural (never retried; see
        # ResponseValidationError.is_structural). Same 502 semantics as
        # ProviderExecutionError: upstream responded, just not usably.
        logger.warning(
            "run_engagement: response validation failed",
            extra={"agent_output_model": exc.response_model.__name__, "error": exc.errors},
        )
        # The full detail (exc.errors, raw Pydantic validation output) is
        # logged above for debugging — the HTTP response gets a clean
        # message instead. str(exc) used to be forwarded directly here,
        # which meant a real end user could see a pydantic.dev docs link
        # and internal field names (found live via production benchmark
        # testing, twice, across independent engagements).
        raise HTTPException(
            status_code=502,
            detail=(
                f"The {exc.response_model.__name__.removesuffix('Output')} agent could not "
                "produce a usable result after multiple attempts. Please try again."
            ),
        ) from exc

    # None when the run halted early on a critical agent (Planner.run_sequence
    # escalated to AWAITING_FOUNDER_INPUT rather than reviewing an incomplete
    # graph) — outcome.engagement.status already reflects that; there's just
    # no Red Team verdict to report alongside it.
    red_team_recommendation = (
        outcome.red_team_record.payload.recommendation if outcome.red_team_record else None
    )
    return RunResultDTO(
        engagement_id=outcome.engagement.id,
        status=outcome.engagement.status,
        dispatched_regions=[
            RegionDispatchStatusDTO(region=r.region, status=r.status)
            for r in outcome.dispatched_regions
        ],
        red_team_verdict=(
            red_team_recommendation.get("overall_verdict") if red_team_recommendation else None
        ),
        proceed_to_report=(
            red_team_recommendation.get("proceed_to_report") if red_team_recommendation else None
        ),
        stale_regions=outcome.stale_regions,
    )


@app.get("/engagements/{engagement_id}/graph", response_model=GraphSnapshot)
def get_engagement_graph(
    engagement_id: UUID, service: ApplicationService = Depends(get_service)
) -> GraphSnapshot:
    """The Developer Debug View (Milestone 4.5) — browsable via FastAPI's `/docs`."""
    try:
        data = service.get_graph_data(engagement_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Engagement not found") from exc

    regions = [
        RegionDebugInfo(
            region=region,
            current=(
                RegionSnapshot(
                    version=current.version,
                    record_status=current.record_status,
                    confidence=current.payload.confidence,
                )
                if (current := data.current_by_region[region]) is not None
                else None
            ),
            history=[
                RegionHistoryEntry(
                    version=r.version,
                    record_status=r.record_status,
                    confidence=r.payload.confidence,
                )
                for r in data.history_by_region[region]
            ],
        )
        for region in data.known_regions
    ]

    events = [
        EventSnapshot(
            event_type=e.event_type,
            timestamp=e.timestamp,
            agent=e.agent,
            planner_state=e.planner_state,
            message=e.message,
        )
        for e in data.events
    ]

    return GraphSnapshot(
        engagement_id=data.engagement.id,
        planner_state=data.engagement.current_planner_state,
        regions=regions,
        stale_regions=data.stale_regions,
        capability_graph=data.capability_graph,
        events=events,
    )


@app.get("/engagements/{engagement_id}/regions/{region}", response_model=RegionDetailDTO)
def get_region(
    engagement_id: UUID, region: str, service: ApplicationService = Depends(get_service)
) -> RegionDetailDTO:
    try:
        detail = service.get_region(engagement_id, region)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Engagement not found") from exc
    current = detail.current
    return RegionDetailDTO(
        region=detail.region,
        available=current is not None,
        current=(
            RegionSnapshot(
                version=current.version,
                record_status=current.record_status,
                confidence=current.payload.confidence,
            )
            if current is not None
            else None
        ),
        facts=current.payload.facts if current is not None else None,
        recommendation=current.payload.recommendation if current is not None else None,
        confidence_reason=current.payload.confidence_reason if current is not None else None,
        assumptions=current.payload.assumptions if current is not None else [],
        open_questions=current.payload.open_questions if current is not None else [],
        reasoning=(
            [
                ReasoningStepDTO(
                    statement=step.statement, evidence=step.evidence, confidence=step.confidence
                )
                for step in current.payload.reasoning
            ]
            if current is not None
            else []
        ),
        source_versions=current.payload.source_versions if current is not None else {},
        history=[
            RegionHistoryEntry(
                version=r.version, record_status=r.record_status, confidence=r.payload.confidence
            )
            for r in detail.history
        ],
    )


@app.get("/engagements/{engagement_id}/events", response_model=list[EventSnapshot])
def get_events(
    engagement_id: UUID, service: ApplicationService = Depends(get_service)
) -> list[EventSnapshot]:
    try:
        events = service.get_events(engagement_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Engagement not found") from exc
    return [
        EventSnapshot(
            event_type=e.event_type,
            timestamp=e.timestamp,
            agent=e.agent,
            planner_state=e.planner_state,
            message=e.message,
        )
        for e in events
    ]


@app.get("/engagements/{engagement_id}/planner", response_model=PlannerStatusDTO)
def get_planner_status(
    engagement_id: UUID, service: ApplicationService = Depends(get_service)
) -> PlannerStatusDTO:
    try:
        engagement, stale_regions = service.get_planner_status(engagement_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Engagement not found") from exc
    return PlannerStatusDTO(
        engagement_id=engagement.id,
        status=engagement.status,
        planner_state=engagement.current_planner_state,
        stale_regions=stale_regions,
    )


@app.get("/engagements/{engagement_id}/report")
def get_report(
    engagement_id: UUID,
    format: Literal["markdown", "pdf"] = "markdown",
    service: ApplicationService = Depends(get_service),
) -> Response:
    try:
        content = service.get_report(engagement_id, format)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Engagement not found") from exc
    if format == "pdf":
        return Response(content=content, media_type="application/pdf")
    return PlainTextResponse(content=content)


def _to_engagement_summary(engagement: Engagement) -> EngagementSummaryDTO:
    return EngagementSummaryDTO(
        engagement_id=engagement.id,
        company_name=engagement.company_name,
        status=engagement.status,
        planner_state=engagement.current_planner_state,
        created_at=engagement.created_at,
    )
