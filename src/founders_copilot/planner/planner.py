from uuid import UUID

from founders_copilot.core import dependency_graph, lifecycle
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.core.runner import run_agent
from founders_copilot.planner.registry import AgentRegistry
from founders_copilot.planner.state_machine import PlannerStateMachine
from founders_copilot.shared.enums import AgentStatus, PlannerState
from founders_copilot.shared.llm_provider import LLMProvider
from founders_copilot.shared.strategy_graph import StrategyGraphRecord


class Planner:
    """Orchestrates agent execution and applies Planner Validation to it (Phase 4,
    ADR-011). RETRY_AGENT looping and REQUEST_FOUNDER_INPUT escalation are
    Milestone 6/9 scope — non-SUCCESS candidates are currently left unpromoted.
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
        if self.state_machine.state == PlannerState.ACCEPT:
            self.state_machine.transition(PlannerState.DISPATCH)

        definition = self._registry.get(agent_name)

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
