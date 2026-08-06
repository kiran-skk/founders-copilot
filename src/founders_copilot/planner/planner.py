import logging
import time
from uuid import UUID

from founders_copilot.core import dependency_graph, events, lifecycle
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.core.runner import run_agent
from founders_copilot.planner.registry import AgentRegistry
from founders_copilot.planner.state_machine import PlannerStateMachine
from founders_copilot.shared.enums import (
    AgentStatus,
    EngagementStatus,
    EventType,
    IssueSeverity,
    PlannerState,
)
from founders_copilot.shared.llm_provider import LLMProvider
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

logger = logging.getLogger(__name__)


class Planner:
    """Orchestrates agent execution and applies Planner Validation to it (Phase 4,
    ADR-011). REQUEST_FOUNDER_INPUT escalation for a raw provider/API failure
    mid-chain (independent of any Red Team finding) remains unimplemented —
    `core/runner.py` has no retry-on-exception path today; only Red-Team-driven
    retries (`resolve_red_team`, Milestone 9) are wired up.
    """

    def __init__(
        self,
        repository: StrategyGraphRepository,
        llm_provider: LLMProvider,
        registry: AgentRegistry,
    ) -> None:
        self._repository = repository
        self._llm_provider = llm_provider
        self._registry = registry
        self.state_machine = PlannerStateMachine()

    async def dispatch(
        self, engagement_id: UUID, run_id: UUID, agent_name: str
    ) -> StrategyGraphRecord:
        # A fresh Planner starts in DISPATCH already (nothing to reset). Any
        # subsequent dispatch() call begins from wherever the *previous* one
        # left the state machine — ACCEPT if its candidate was promoted,
        # RETRY if it wasn't (`AgentStatus` other than SUCCESS, left
        # unpromoted below) — both legal starting points for the next
        # DISPATCH per the state machine's own transition table. Only
        # resetting from ACCEPT here was a bug: it left the machine in RETRY
        # across dispatch() calls, and the very next transition(VALIDATE)
        # below would raise (RETRY -> VALIDATE is not a legal transition) —
        # found live when an agent's real output legitimately wasn't SUCCESS
        # two dispatches in a row during a founder-level end-to-end test.
        if self.state_machine.state in (PlannerState.ACCEPT, PlannerState.RETRY):
            self.state_machine.transition(PlannerState.DISPATCH)

        definition = self._registry.get(agent_name)
        start = time.perf_counter()

        source_records: dict[str, StrategyGraphRecord] = {}
        for region in definition.manifest.reads:
            current = self._repository.get_current(engagement_id, region)
            if current is not None:
                source_records[region] = current

        user_message = definition.build_user_message(source_records)

        record = await run_agent(
            repository=self._repository,
            llm_provider=self._llm_provider,
            engagement_id=engagement_id,
            run_id=run_id,
            agent_name=definition.manifest.name,
            agent_manifest_version=definition.manifest.version,
            region=definition.manifest.writes,
            source_records=source_records,
            system_prompt=definition.system_prompt,
            user_message=user_message,
            response_model=definition.response_model,
            transform=definition.transform,
        )

        # Planner-level timing (Milestone 12.4) — a superset of core/runner.py's
        # agent-call timing: this also covers building source_records/the user
        # message and persisting the candidate, not just the LLM call itself.
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "planner dispatch completed",
            extra={
                "agent": agent_name,
                "region": definition.manifest.writes,
                "duration_ms": round(duration_ms, 1),
            },
        )

        self.state_machine.transition(PlannerState.VALIDATE)
        if record.payload.status == AgentStatus.SUCCESS:
            self.state_machine.transition(PlannerState.ACCEPT)
            return lifecycle.accept_candidate(self._repository, run_id, record)

        # Non-SUCCESS handling (bounded retry, founder escalation) is Milestone 6/9
        # scope. For now the candidate is left unpromoted rather than silently
        # accepted — visible in the Strategy Graph as CANDIDATE, not CURRENT.
        self.state_machine.transition(PlannerState.RETRY)
        return record

    async def run_sequence(
        self, engagement_id: UUID, run_id: UUID, agent_names: list[str]
    ) -> list[StrategyGraphRecord]:
        """Dispatch a fixed list of agents in order (Milestone 5). Each still goes
        through the same dispatch()/Planner Validation path individually — this is
        sequencing, not a new execution mechanism.
        """
        return [await self.dispatch(engagement_id, run_id, name) for name in agent_names]

    async def cascade_rerun(self, engagement_id: UUID, run_id: UUID) -> list[StrategyGraphRecord]:
        """Repeatedly finds stale regions and re-dispatches their producing agent
        until the Strategy Graph reaches a fixed point (Phase 5 staleness
        algorithm).

        A region can legitimately need re-dispatch more than once per call: if a
        downstream consumer is processed before an upstream sibling it also reads
        (dependency_graph.find_stale_regions makes no ordering guarantee), its
        first rerun reads stale upstream data and it goes stale again immediately.
        So this bounds total dispatch *attempts*, not distinct regions — generous
        enough for the graph to self-correct regardless of processing order, while
        still guaranteeing termination if an agent never manages to promote.
        """
        writer_map = self._registry.writer_map()
        results: list[StrategyGraphRecord] = []
        max_attempts = len(writer_map) * 2
        attempts = 0

        while attempts < max_attempts:
            stale = [
                region
                for region in dependency_graph.find_stale_regions(self._repository, engagement_id)
                if region in writer_map
            ]
            if not stale:
                break
            for region in stale:
                attempts += 1
                record = await self.dispatch(engagement_id, run_id, writer_map[region])
                results.append(record)
                if attempts >= max_attempts:
                    break

        return results

    async def resolve_red_team(self, engagement_id: UUID, run_id: UUID) -> StrategyGraphRecord:
        """Dispatches Red Team and, if it reports a BLOCKING issue, re-dispatches
        the specialist region(s) it names — bounded by each named agent's own
        `max_retries` — re-checking Red Team after each attempt until either no
        BLOCKING issue remains or a named region's retries are exhausted, at which
        point the Planner escalates to REQUEST_FOUNDER_INPUT (ADR-013) rather than
        looping forever or silently proceeding (docs/red_team_resilience.md,
        ADR-024, ADR-025).

        The Planner only ever reacts to `severity` and `suggested_reruns` — never
        to the semantic content of `evidence` or any agent's `recommendation`
        (ADR-025). Resolving a contradiction is always the named specialist
        agent's job, never Red Team's and never the Planner's own (ADR-024).
        """
        writer_map = self._registry.writer_map()
        canonical_order = self._registry.agent_names()
        retry_counts: dict[str, int] = {}
        max_cycles = len(writer_map) * 2

        red_team_record = await self.dispatch(engagement_id, run_id, "red_team")

        for _ in range(max_cycles):
            issues = red_team_record.payload.facts.get("issues_found", [])
            blocking = [i for i in issues if i.get("severity") == IssueSeverity.BLOCKING.value]
            if not blocking:
                return red_team_record

            candidates = {
                region
                for issue in blocking
                for region in issue.get("suggested_reruns", [])
                if region in writer_map
            }
            rerun_regions = sorted(
                candidates, key=lambda region: canonical_order.index(writer_map[region])
            )
            if not rerun_regions:
                await self._escalate(
                    engagement_id,
                    run_id,
                    red_team_record,
                    "Red Team found a blocking issue but could not identify a "
                    "responsible region to rerun.",
                )
                return red_team_record

            budget_exhausted = False
            for region in rerun_regions:
                agent_name = writer_map[region]
                max_retries = self._registry.get(agent_name).manifest.max_retries
                retry_counts[region] = retry_counts.get(region, 0) + 1
                if retry_counts[region] > max_retries:
                    budget_exhausted = True
                    continue
                await self.dispatch(engagement_id, run_id, agent_name)
                events.emit(
                    self._repository,
                    engagement_id,
                    run_id,
                    EventType.RETRY_TRIGGERED,
                    message=(
                        f"Retrying {agent_name} after Red Team flagged a blocking "
                        f"issue (attempt {retry_counts[region]}/{max_retries})"
                    ),
                    agent=agent_name,
                )

            if budget_exhausted:
                await self._escalate(
                    engagement_id,
                    run_id,
                    red_team_record,
                    "A Red Team blocking issue persisted after exhausting retries "
                    "for its suggested region(s).",
                )
                return red_team_record

            red_team_record = await self.dispatch(engagement_id, run_id, "red_team")

        await self._escalate(
            engagement_id,
            run_id,
            red_team_record,
            "Red Team review did not converge within the bounded number of review cycles.",
        )
        return red_team_record

    async def _escalate(
        self, engagement_id: UUID, run_id: UUID, red_team_record: StrategyGraphRecord, reason: str
    ) -> None:
        self._repository.update_engagement_status(
            engagement_id, EngagementStatus.AWAITING_FOUNDER_INPUT
        )
        events.emit(
            self._repository,
            engagement_id,
            run_id,
            EventType.FOUNDER_INPUT_REQUESTED,
            message=reason,
            record_id=red_team_record.record_id,
        )
