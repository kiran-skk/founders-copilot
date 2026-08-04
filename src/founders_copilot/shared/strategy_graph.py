from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import RecordStatus


class Provenance(BaseModel):
    """Who produced a record, when, from which Run, and from which exact input versions."""

    created_by_agent: str
    agent_manifest_version: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    run_id: UUID
    source_versions: dict[str, int] = Field(default_factory=dict)


class StrategyGraphRecord(BaseModel):
    """A single versioned record within a Strategy Graph region (Phase 5, ADR-002, ADR-017).

    `record_id` is the record's identity; `(engagement_id, region, version)` is its
    lookup/ordering key — the two are deliberately independent (ADR-017).
    """

    record_id: UUID = Field(default_factory=uuid4)
    engagement_id: UUID
    region: str
    version: int
    record_status: RecordStatus = RecordStatus.CANDIDATE
    payload: AgentOutput
    provenance: Provenance
