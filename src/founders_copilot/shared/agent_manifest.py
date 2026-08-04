from pydantic import BaseModel


class AgentManifest(BaseModel):
    """Static metadata every agent declares. The Planner reads this instead of
    hardcoding dependencies (Phase 4/5, ADR-005) — the dependency graph (Milestone 4)
    is derived entirely from these `reads`/`writes` declarations across all registered agents.
    """

    name: str
    version: str
    reads: list[str]
    writes: str
    retryable: bool = True
    max_retries: int = 2
    critical: bool = False
