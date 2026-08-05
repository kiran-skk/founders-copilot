import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.engagement import Engagement, Run
from founders_copilot.shared.enums import EngagementStatus, EventType, PlannerState, RecordStatus
from founders_copilot.shared.events import Event
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord

_SCHEMA = """
CREATE TABLE IF NOT EXISTS engagements (
    id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    status TEXT NOT NULL,
    current_planner_state TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    graph_version INTEGER NOT NULL,
    root_founder_input_version INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    engagement_id TEXT NOT NULL REFERENCES engagements(id),
    run_number INTEGER NOT NULL,
    trigger TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT
);

CREATE TABLE IF NOT EXISTS strategy_graph_records (
    record_id TEXT PRIMARY KEY,
    engagement_id TEXT NOT NULL REFERENCES engagements(id),
    region TEXT NOT NULL,
    version INTEGER NOT NULL,
    record_status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    provenance_json TEXT NOT NULL,
    UNIQUE(engagement_id, region, version)
);

CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    engagement_id TEXT NOT NULL REFERENCES engagements(id),
    run_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    agent TEXT,
    record_id TEXT,
    planner_state TEXT,
    message TEXT NOT NULL
);
"""


class SqliteStrategyGraphRepository:
    """Concrete `StrategyGraphRepository` adapter (ADR-016, ADR-007).

    The only module in the codebase allowed to import `sqlite3`.
    """

    def __init__(self, db_path: str | Path = ":memory:", *, check_same_thread: bool = True) -> None:
        self._conn = sqlite3.connect(str(db_path), check_same_thread=check_same_thread)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def create_engagement(self, company_name: str) -> Engagement:
        engagement = Engagement(company_name=company_name)
        self._conn.execute(
            "INSERT INTO engagements VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                str(engagement.id),
                engagement.company_name,
                engagement.status.value,
                engagement.current_planner_state.value,
                engagement.created_at.isoformat(),
                engagement.updated_at.isoformat(),
                engagement.graph_version,
                engagement.root_founder_input_version,
            ),
        )
        self._conn.commit()
        return engagement

    def get_engagement(self, engagement_id: UUID) -> Engagement:
        row = self._conn.execute(
            "SELECT * FROM engagements WHERE id = ?", (str(engagement_id),)
        ).fetchone()
        if row is None:
            raise KeyError(f"No engagement {engagement_id}")
        return Engagement(
            id=UUID(row["id"]),
            company_name=row["company_name"],
            status=EngagementStatus(row["status"]),
            current_planner_state=PlannerState(row["current_planner_state"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            graph_version=row["graph_version"],
            root_founder_input_version=row["root_founder_input_version"],
        )

    def update_engagement_status(self, engagement_id: UUID, status: EngagementStatus) -> Engagement:
        self._conn.execute(
            "UPDATE engagements SET status = ? WHERE id = ?",
            (status.value, str(engagement_id)),
        )
        self._conn.commit()
        return self.get_engagement(engagement_id)

    def create_run(self, engagement_id: UUID, trigger: str) -> Run:
        count_row = self._conn.execute(
            "SELECT COUNT(*) AS n FROM runs WHERE engagement_id = ?", (str(engagement_id),)
        ).fetchone()
        run = Run(engagement_id=engagement_id, run_number=count_row["n"] + 1, trigger=trigger)
        self._conn.execute(
            "INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                str(run.id),
                str(run.engagement_id),
                run.run_number,
                run.trigger,
                run.status.value,
                run.started_at.isoformat(),
                run.ended_at.isoformat() if run.ended_at else None,
            ),
        )
        self._conn.commit()
        return run

    def create_candidate(
        self,
        engagement_id: UUID,
        region: str,
        payload: AgentOutput,
        provenance: Provenance,
    ) -> StrategyGraphRecord:
        version_row = self._conn.execute(
            "SELECT COALESCE(MAX(version), 0) AS max_version FROM strategy_graph_records "
            "WHERE engagement_id = ? AND region = ?",
            (str(engagement_id), region),
        ).fetchone()
        record = StrategyGraphRecord(
            engagement_id=engagement_id,
            region=region,
            version=version_row["max_version"] + 1,
            record_status=RecordStatus.CANDIDATE,
            payload=payload,
            provenance=provenance,
        )
        self._conn.execute(
            "INSERT INTO strategy_graph_records VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                str(record.record_id),
                str(record.engagement_id),
                record.region,
                record.version,
                record.record_status.value,
                record.payload.model_dump_json(),
                record.provenance.model_dump_json(),
            ),
        )
        self._conn.commit()
        return record

    def promote_record(self, record_id: UUID) -> StrategyGraphRecord:
        record = self._get_record(record_id)
        prior = self.get_current(record.engagement_id, record.region)
        if prior is not None and prior.record_id != record.record_id:
            self._set_status(prior.record_id, RecordStatus.SUPERSEDED)
        self._set_status(record.record_id, RecordStatus.CURRENT)
        return self._get_record(record_id)

    def invalidate_record(self, record_id: UUID) -> StrategyGraphRecord:
        self._set_status(record_id, RecordStatus.INVALIDATED)
        return self._get_record(record_id)

    def get_current(self, engagement_id: UUID, region: str) -> StrategyGraphRecord | None:
        row = self._conn.execute(
            "SELECT * FROM strategy_graph_records "
            "WHERE engagement_id = ? AND region = ? AND record_status = ?",
            (str(engagement_id), region, RecordStatus.CURRENT.value),
        ).fetchone()
        return self._row_to_record(row) if row is not None else None

    def get_history(self, engagement_id: UUID, region: str) -> list[StrategyGraphRecord]:
        rows = self._conn.execute(
            "SELECT * FROM strategy_graph_records "
            "WHERE engagement_id = ? AND region = ? ORDER BY version",
            (str(engagement_id), region),
        ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def get_all_current(self, engagement_id: UUID) -> dict[str, StrategyGraphRecord]:
        rows = self._conn.execute(
            "SELECT * FROM strategy_graph_records WHERE engagement_id = ? AND record_status = ?",
            (str(engagement_id), RecordStatus.CURRENT.value),
        ).fetchall()
        return {row["region"]: self._row_to_record(row) for row in rows}

    def append_event(self, event: Event) -> Event:
        self._conn.execute(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                str(event.id),
                str(event.engagement_id),
                str(event.run_id),
                event.event_type.value,
                event.timestamp.isoformat(),
                event.agent,
                str(event.record_id) if event.record_id else None,
                event.planner_state.value if event.planner_state else None,
                event.message,
            ),
        )
        self._conn.commit()
        return event

    def get_events(self, engagement_id: UUID) -> list[Event]:
        rows = self._conn.execute(
            "SELECT * FROM events WHERE engagement_id = ? ORDER BY timestamp",
            (str(engagement_id),),
        ).fetchall()
        return [
            Event(
                id=UUID(row["id"]),
                engagement_id=UUID(row["engagement_id"]),
                run_id=UUID(row["run_id"]),
                event_type=EventType(row["event_type"]),
                timestamp=datetime.fromisoformat(row["timestamp"]),
                agent=row["agent"],
                record_id=UUID(row["record_id"]) if row["record_id"] else None,
                planner_state=PlannerState(row["planner_state"]) if row["planner_state"] else None,
                message=row["message"],
            )
            for row in rows
        ]

    def _get_record(self, record_id: UUID) -> StrategyGraphRecord:
        row = self._conn.execute(
            "SELECT * FROM strategy_graph_records WHERE record_id = ?", (str(record_id),)
        ).fetchone()
        if row is None:
            raise KeyError(f"No record {record_id}")
        return self._row_to_record(row)

    def _set_status(self, record_id: UUID, status: RecordStatus) -> None:
        self._conn.execute(
            "UPDATE strategy_graph_records SET record_status = ? WHERE record_id = ?",
            (status.value, str(record_id)),
        )
        self._conn.commit()

    def _row_to_record(self, row: sqlite3.Row) -> StrategyGraphRecord:
        return StrategyGraphRecord(
            record_id=UUID(row["record_id"]),
            engagement_id=UUID(row["engagement_id"]),
            region=row["region"],
            version=row["version"],
            record_status=RecordStatus(row["record_status"]),
            payload=AgentOutput.model_validate_json(row["payload_json"]),
            provenance=Provenance.model_validate_json(row["provenance_json"]),
        )
