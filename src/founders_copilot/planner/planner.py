import logging
import time
from dataclasses import dataclass
from uuid import UUID

from founders_copilot.core import dependency_graph, events, lifecycle
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.core.runner import run_agent
from founders_copilot.planner.registry import AgentRegistry
from founders_copilot.planner.state_machine import PlannerStateMachine
from founders_copilot.shared.enums import (
    AgentStatus,
    DispatchStatus,
    EngagementStatus,
    EventType,
    IssueSeverity,
    PlannerState,
)
from founders_copilot.shared.llm_provider import LLMProvider
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DispatchResult:
    """What a single `dispatch()` call actually accomplished — the thing
    `run_sequence()` makes control-flow decisions from, instead of
    inspecting `record.record_status`/repository state directly (requested
    after a live bug where those two concerns had become entangled:
    `dispatch()`'s state-machine reset logic only handled resuming from a
    *promoted* candidate). `record` is `None` only for `BLOCKED` — a
    required upstream input was never promoted, so the LLM was never called.
    """

    status: DispatchStatus
    record: StrategyGraphRecord | None
    reason: str = ""


class Planner:
    """Orchestrates agent execution and applies Planner Validation to it (Phase 4,
    ADR-011). REQUEST_FOUNDER_INPUT escalation (ADR-013) is now wired up for two
    cases: a raw provider/API failure is retried within `core/runner.py` before
    ever reaching here, and a *critical* agent whose candidate isn't promoted
    (via `run_sequence`, below) halts the run and escalates rather than letting
    a downstream dependent crash on a missing input.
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
    ) -> DispatchResult:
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
        missing_reads: list[str] = []
        for region in definition.manifest.reads:
            current = self._repository.get_current(engagement_id, region)
            if current is not None:
                source_records[region] = current
            else:
                missing_reads.append(region)

        if missing_reads:
            # A required upstream input was never promoted — every agent's
            # build_user_message assumes every declared `reads` region is
            # present (see e.g. agents/product/agent.py), so there's nothing
            # useful this dispatch could do with a partial read set. Returned
            # before calling the LLM, not after, so a blocked dispatch never
            # spends a paid call it can't use — found live as a bare KeyError
            # deep inside an agent's own prompt-building code, when the
            # Planner previously had no way to notice this case up front.
            logger.warning(
                "dispatch blocked: missing required upstream input(s)",
                extra={"agent": agent_name, "missing_reads": missing_reads},
            )
            return DispatchResult(
                status=DispatchStatus.BLOCKED,
                record=None,
                reason=f"missing required input(s): {', '.join(missing_reads)}",
            )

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
            promoted = lifecycle.accept_candidate(self._repository, run_id, record)
            return DispatchResult(status=DispatchStatus.SUCCESS, record=promoted)

        # Non-SUCCESS handling (bounded retry, founder escalation) is Milestone 6/9
        # scope. For now the candidate is left unpromoted rather than silently
        # accepted — visible in the Strategy Graph as CANDIDATE, not CURRENT.
        self.state_machine.transition(PlannerState.RETRY)
        dispatch_status = (
            DispatchStatus.FAILED
            if record.payload.status == AgentStatus.FAILED
            else DispatchStatus.RETRY
        )
        return DispatchResult(
            status=dispatch_status,
            record=record,
            reason=f"agent reported {record.payload.status.value}",
        )

    async def run_sequence(
        self, engagement_id: UUID, run_id: UUID, agent_names: list[str]
    ) -> list[DispatchResult]:
        """Dispatch a fixed list of agents in order (Milestone 5), halting early
        and escalating to AWAITING_FOUNDER_INPUT (ADR-013) if a *critical*
        agent's dispatch doesn't succeed. Continuing past a broken critical
        dependency would just let a later agent crash on a KeyError for input
        that was never promoted — found live during a founder-level end-to-end
        test, where two consecutive real agent calls legitimately produced
        non-SUCCESS output. A non-critical agent's failure is logged (via its
        DispatchResult) and the sequence continues — this checks whether the
        *critical reasoning chain* stayed intact, not whether every individual
        record got promoted.
        """
        results: list[DispatchResult] = []
        for name in agent_names:
            result = await self.dispatch(engagement_id, run_id, name)
            results.append(result)
            if result.status == DispatchStatus.SUCCESS:
                continue

            definition = self._registry.get(name)
            if definition.manifest.critical:
                await self._escalate(
                    engagement_id,
                    run_id,
                    result.record,
                    f"{name} did not produce a usable result ({result.status.value}: "
                    f"{result.reason}) — halting the run rather than dispatching "
                    "agents downstream of it.",
                )
                break

        return results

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
                result = await self.dispatch(engagement_id, run_id, writer_map[region])
                # A cascade re-dispatch that comes back BLOCKED (its own
                # upstream also went stale/unpromoted this pass) has nothing
                # to report yet — find_stale_regions will surface it again on
                # a later pass within the same attempt budget, or this loop
                # terminates via max_attempts either way.
                if result.record is not None:
                    results.append(result.record)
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

        red_team_record = self._unwrap_red_team_result(
            await self.dispatch(engagement_id, run_id, "red_team")
        )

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

            red_team_record = self._unwrap_red_team_result(
                await self.dispatch(engagement_id, run_id, "red_team")
            )

        await self._escalate(
            engagement_id,
            run_id,
            red_team_record,
            "Red Team review did not converge within the bounded number of review cycles.",
        )
        return red_team_record

    @staticmethod
    def _unwrap_red_team_result(result: DispatchResult) -> StrategyGraphRecord:
        # Red Team's own `reads` covers virtually every other region
        # (registry.py) — by the time resolve_red_team() ever runs,
        # run_sequence() has already guaranteed every one of them is
        # promoted (it halts and escalates on the first critical failure
        # rather than reaching red_team at all), so red_team's own dispatch
        # can never legitimately come back BLOCKED. Asserted, not silently
        # handled, so a future change to that gating fails loudly here
        # instead of crashing on a confusing `None.payload` deeper in.
        assert result.record is not None, "red_team dispatch unexpectedly had no record"
        return result.record

    async def _escalate(
        self,
        engagement_id: UUID,
        run_id: UUID,
        related_record: StrategyGraphRecord | None,
        reason: str,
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
            record_id=related_record.record_id if related_record is not None else None,
        )
