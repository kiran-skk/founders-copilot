from founders_copilot.shared.agent import AgentDefinition


class AgentRegistry:
    """Maps agent name -> AgentDefinition. The Planner dispatches through this and
    never imports a concrete agent module directly (ADR-005)."""

    def __init__(self) -> None:
        self._agents: dict[str, AgentDefinition] = {}

    def register(self, definition: AgentDefinition) -> None:
        self._agents[definition.manifest.name] = definition

    def get(self, name: str) -> AgentDefinition:
        return self._agents[name]

    def __contains__(self, name: str) -> bool:
        return name in self._agents


def build_default_registry() -> AgentRegistry:
    """Registers every agent that exists so far. Grows by one line per agent as
    Milestones 4-9 add them — the Planner never changes."""
    from founders_copilot.agents.research.agent import RESEARCH_AGENT

    registry = AgentRegistry()
    registry.register(RESEARCH_AGENT)
    return registry
