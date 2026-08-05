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

    def agent_names(self) -> list[str]:
        return list(self._agents)

    def writer_map(self) -> dict[str, str]:
        """region -> the single agent name that writes it (ADR-004)."""
        return {d.manifest.writes: name for name, d in self._agents.items()}

    def capability_graph(self) -> dict[str, list[str]]:
        """agent name -> regions it reads. The static topology every dependency
        computation is derived from (ADR-005) — never hand-maintained."""
        return {name: list(d.manifest.reads) for name, d in self._agents.items()}


def build_default_registry() -> AgentRegistry:
    """Registers every agent in the system, in dependency order. That order is
    also what `Planner.resolve_red_team()` relies on to rerun multiple
    Red-Team-named regions in dependency order (Milestone 9) — not hand-maintained
    separately."""
    from founders_copilot.agents.competitive_intel.agent import COMPETITIVE_INTEL_AGENT
    from founders_copilot.agents.customer_discovery.agent import CUSTOMER_DISCOVERY_AGENT
    from founders_copilot.agents.founder_decision.agent import FOUNDER_DECISION_AGENT
    from founders_copilot.agents.gtm_strategy.agent import GTM_STRATEGY_AGENT
    from founders_copilot.agents.icp_scoring.agent import ICP_SCORING_AGENT
    from founders_copilot.agents.investor.agent import INVESTOR_AGENT
    from founders_copilot.agents.messaging.agent import MESSAGING_AGENT
    from founders_copilot.agents.pricing.agent import PRICING_AGENT
    from founders_copilot.agents.product.agent import PRODUCT_AGENT
    from founders_copilot.agents.red_team.agent import RED_TEAM_AGENT
    from founders_copilot.agents.research.agent import RESEARCH_AGENT

    registry = AgentRegistry()
    registry.register(RESEARCH_AGENT)
    registry.register(PRODUCT_AGENT)
    registry.register(CUSTOMER_DISCOVERY_AGENT)
    registry.register(COMPETITIVE_INTEL_AGENT)
    registry.register(ICP_SCORING_AGENT)
    registry.register(PRICING_AGENT)
    registry.register(MESSAGING_AGENT)
    registry.register(GTM_STRATEGY_AGENT)
    registry.register(FOUNDER_DECISION_AGENT)
    registry.register(INVESTOR_AGENT)
    registry.register(RED_TEAM_AGENT)
    return registry
