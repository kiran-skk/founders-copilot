from typing import Protocol
from uuid import UUID

from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.engagement import Engagement, Run
from founders_copilot.shared.enums import EngagementStatus
from founders_copilot.shared.events import Event
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord


class StrategyGraphRepository(Protocol):
    """The only interface Planner, Agent Runner, and the rest of `core/` may depend on.

    No module outside `memory/` may import a concrete storage driver (ADR-016).
    Dependency-graph computation is deliberately not part of this protocol — it's
    derived from manifests plus `get_all_current`, not a raw storage primitive.
    """

    def create_engagement(self, company_name: str) -> Engagement: ...

    def get_engagement(self, engagement_id: UUID) -> Engagement: ...

    def update_engagement_status(
        self, engagement_id: UUID, status: EngagementStatus
    ) -> Engagement: ...

    def create_run(self, engagement_id: UUID, trigger: str) -> Run: ...

    def create_candidate(
        self,
        engagement_id: UUID,
        region: str,
        payload: AgentOutput,
        provenance: Provenance,
    ) -> StrategyGraphRecord: ...

    def promote_record(self, record_id: UUID) -> StrategyGraphRecord: ...

    def invalidate_record(self, record_id: UUID) -> StrategyGraphRecord: ...

    def get_current(self, engagement_id: UUID, region: str) -> StrategyGraphRecord | None: ...

    def get_history(self, engagement_id: UUID, region: str) -> list[StrategyGraphRecord]: ...

    def get_all_current(self, engagement_id: UUID) -> dict[str, StrategyGraphRecord]: ...

    def append_event(self, event: Event) -> Event: ...

    def get_events(self, engagement_id: UUID) -> list[Event]: ...
