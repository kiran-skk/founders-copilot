from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from founders_copilot.core.dependency_graph import find_stale_regions
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.planner.planner import Planner
from founders_copilot.planner.registry import AgentRegistry
from founders_copilot.reporting.markdown_renderer import render_markdown
from founders_copilot.reporting.pdf_renderer import render_pdf
from founders_copilot.reporting.projection import build_projection
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.engagement import Engagement, Run
from founders_copilot.shared.enums import AgentStatus, DispatchStatus
from founders_copilot.shared.events import Event
from founders_copilot.shared.llm_provider import LLMProvider
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord


class LLMProviderUnavailableError(RuntimeError):
    """Raised when the LLM provider can't be constructed (e.g. no API key
    configured) — kept distinct from a generic exception so the route layer can
    map it to a 503 rather than a bare 500."""


@dataclass(frozen=True)
class DispatchedRegion:
    """One region's outcome from a run — `dispatched_regions` used to be a
    flat list of names, which the frontend then rendered as uniformly
    "success" regardless of what actually happened (a real bug, not a
    display choice: a halted run's last entry is the one that *didn't*
    succeed). Carrying `status` alongside `region` lets the caller show the
    true per-region outcome instead of assuming success from presence in
    the list."""

    region: str
    status: DispatchStatus


@dataclass(frozen=True)
class RunOutcome:
    engagement: Engagement
    dispatched_regions: list[DispatchedRegion]
    # None when run_sequence halted early (a critical agent's candidate
    # wasn't promoted) — Red Team never reviews an incomplete graph; see
    # run_engagement().
    red_team_record: StrategyGraphRecord | None
    stale_regions: list[str]


@dataclass(frozen=True)
class RegionDetail:
    region: str
    current: StrategyGraphRecord | None
    history: list[StrategyGraphRecord]


@dataclass(frozen=True)
class GraphData:
    """Ingredients for the Developer Debug View (Milestone 4.5) `GraphSnapshot`
    DTO — unchanged behavior, moved here from `app.py` so the route stays thin
    like every other Milestone 11 endpoint (docs/frontend_architecture.md §8)."""

    engagement: Engagement
    known_regions: list[str]
    current_by_region: dict[str, StrategyGraphRecord | None]
    history_by_region: dict[str, list[StrategyGraphRecord]]
    stale_regions: list[str]
    capability_graph: dict[str, list[str]]
    events: list[Event]


class ApplicationService:
    """The seam between the HTTP interface and the Planner/Repository/Reporting
    layers (Milestone 11, docs/frontend_architecture.md §8). No FastAPI imports —
    stays reusable outside HTTP (a future CLI or batch runner) exactly as
    intended, not just in principle.

    Returns domain objects, not DTOs — DTO construction is `interface/app.py`'s
    job (`interface/schemas.py` is the contract, per §2a), keeping this service
    equally usable by something that never wants a FastAPI response_model at all.
    """

    def __init__(
        self,
        repository: StrategyGraphRepository,
        registry: AgentRegistry,
        llm_provider_factory: Callable[[], LLMProvider],
    ) -> None:
        self._repository = repository
        self._registry = registry
        self._llm_provider_factory = llm_provider_factory

    def create_engagement(self, company_name: str, founder_brief: str) -> Engagement:
        engagement = self._repository.create_engagement(company_name)
        run = self._repository.create_run(engagement.id, "initial")
        self._seed_founder_input(engagement.id, run, founder_brief)
        return engagement

    def get_engagement(self, engagement_id: UUID) -> Engagement:
        return self._repository.get_engagement(engagement_id)

    async def run_engagement(self, engagement_id: UUID) -> RunOutcome:
        # Constructing the LLM provider is deferred to exactly this call (not
        # `__init__`, not a module-level singleton) — every read-only endpoint
        # must keep working without one configured
        # (docs/frontend_architecture.md §8). The factory itself raises
        # `LLMProviderUnavailableError` directly if `ANTHROPIC_API_KEY` isn't
        # set (`interface/dependencies.py`) — nothing to catch and re-wrap here.
        llm_provider = self._llm_provider_factory()

        # A fresh Planner per run, not a shared singleton — its state machine
        # tracks one dispatch at a time and has no business being shared across
        # concurrent engagements' runs.
        planner = Planner(self._repository, llm_provider, self._registry)
        run = self._repository.create_run(engagement_id, "manual_run")

        # Only (re-)dispatch a region if it has no current promoted record
        # yet, or find_stale_regions() says its inputs have moved on since
        # it last ran — otherwise a Run on an engagement that already has
        # some regions promoted would re-call the LLM for all of them from
        # scratch every time, multiplying cost with every retry for no
        # benefit (found live: an 8-attempt benchmark run re-billed three
        # already-successful regions on every attempt). Reuses the same
        # staleness check `Planner.cascade_rerun()` already relies on
        # (`core/dependency_graph.find_stale_regions`), just applied to the
        # main dispatch list instead of only the cascade path.
        stale = set(find_stale_regions(self._repository, engagement_id))
        agent_names = [
            name
            for name in self._registry.agent_names()
            if name != "red_team"
            and (
                self._repository.get_current(
                    engagement_id, self._registry.get(name).manifest.writes
                )
                is None
                or self._registry.get(name).manifest.writes in stale
            )
        ]
        dispatch_results = await planner.run_sequence(engagement_id, run.id, agent_names)
        dispatched_regions = [
            # Not strict=True: dispatch_results is a *prefix* of agent_names
            # by construction (run_sequence halts early on a critical
            # failure), so it's shorter exactly when a run was halted —
            # zip() truncating to the shorter iterable is the correct
            # pairing here, not an error case.
            DispatchedRegion(region=name, status=result.status)
            for name, result in zip(agent_names, dispatch_results, strict=False)
        ]

        red_team_record: StrategyGraphRecord | None = None
        if len(dispatch_results) == len(agent_names):
            # Every critical agent produced a usable result — only then does
            # Red Team review a complete graph. A halted sequence already
            # escalated to AWAITING_FOUNDER_INPUT (Planner.run_sequence)
            # rather than continuing into a broken dependency chain; running
            # Red Team over an incomplete graph would mean reviewing
            # reasoning the founder hasn't actually seen yet.
            red_team_record = await planner.resolve_red_team(engagement_id, run.id)

        engagement = self._repository.get_engagement(engagement_id)
        stale_regions = find_stale_regions(self._repository, engagement_id)
        return RunOutcome(
            engagement=engagement,
            dispatched_regions=dispatched_regions,
            red_team_record=red_team_record,
            stale_regions=stale_regions,
        )

    def get_graph_data(self, engagement_id: UUID) -> GraphData:
        engagement = self._repository.get_engagement(engagement_id)
        # founder_input is written directly by this service, not an agent, so it
        # has no entry in the registry's writer_map — included explicitly here,
        # exactly as the pre-Milestone-11 route handler did.
        known_regions = sorted({"founder_input"} | set(self._registry.writer_map()))
        current_by_region = {
            region: self._repository.get_current(engagement_id, region)
            for region in known_regions
        }
        history_by_region = {
            region: self._repository.get_history(engagement_id, region)
            for region in known_regions
        }
        return GraphData(
            engagement=engagement,
            known_regions=known_regions,
            current_by_region=current_by_region,
            history_by_region=history_by_region,
            stale_regions=find_stale_regions(self._repository, engagement_id),
            capability_graph=self._registry.capability_graph(),
            events=self._repository.get_events(engagement_id),
        )

    def get_events(self, engagement_id: UUID) -> list[Event]:
        # get_events(unknown_id) would otherwise just return [] — indistinguishable
        # from "no events yet" for a real engagement. Checking existence first
        # (raises KeyError, mapped to 404 by the route) keeps that a genuinely
        # different case from "this engagement doesn't exist."
        self._repository.get_engagement(engagement_id)
        return self._repository.get_events(engagement_id)

    def get_planner_status(self, engagement_id: UUID) -> tuple[Engagement, list[str]]:
        engagement = self._repository.get_engagement(engagement_id)
        stale_regions = find_stale_regions(self._repository, engagement_id)
        return engagement, stale_regions

    def get_region(self, engagement_id: UUID, region: str) -> RegionDetail:
        # Same existence check as get_events, same reason: get_current/get_history
        # return None/[] for any unknown engagement_id without checking it exists.
        self._repository.get_engagement(engagement_id)
        current = self._repository.get_current(engagement_id, region)
        history = self._repository.get_history(engagement_id, region)
        return RegionDetail(region=region, current=current, history=history)

    def get_report(
        self, engagement_id: UUID, report_format: Literal["markdown", "pdf"]
    ) -> bytes | str:
        # build_projection() itself calls repository.get_engagement() and lets
        # KeyError propagate for an unknown ID — the route maps it to 404.
        projection = build_projection(self._repository, engagement_id)
        if report_format == "pdf":
            return render_pdf(projection)
        return render_markdown(projection)

    def _seed_founder_input(self, engagement_id: UUID, run: Run, founder_brief: str) -> None:
        output = AgentOutput(
            status=AgentStatus.SUCCESS,
            confidence=100,
            confidence_reason="Provided directly by the founder",
            facts={"raw_input": founder_brief},
        )
        provenance = Provenance(
            created_by_agent="founder", agent_manifest_version="n/a", run_id=run.id
        )
        record = self._repository.create_candidate(
            engagement_id, "founder_input", output, provenance
        )
        self._repository.promote_record(record.record_id)
