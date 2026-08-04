from uuid import UUID

from founders_copilot.core.repository import StrategyGraphRepository


def find_stale_regions(repository: StrategyGraphRepository, engagement_id: UUID) -> list[str]:
    """A CURRENT record is stale if any region in its recorded source_versions no
    longer matches that region's current CURRENT version — the same principle an
    incremental build system uses to decide what needs rebuilding (Phase 5).

    Deliberately repository-only: no `AgentRegistry` import here. `core/` must
    never depend on `planner/` (ADR-016) — registry-derived views (who writes a
    region, who reads it) live on `AgentRegistry` itself.
    """
    current = repository.get_all_current(engagement_id)
    stale: list[str] = []
    for region, record in current.items():
        for source_region, consumed_version in record.provenance.source_versions.items():
            latest = current.get(source_region)
            if latest is None or latest.version != consumed_version:
                stale.append(region)
                break
    return stale
