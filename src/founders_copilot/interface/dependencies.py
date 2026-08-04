from pathlib import Path

from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository

_DB_PATH = Path("founders_copilot.db")

# Single shared connection for the local-first dev target (ADR-007). Revisit if/when
# concurrent access patterns actually require per-request connections or Postgres.
_repository = SqliteStrategyGraphRepository(_DB_PATH, check_same_thread=False)


def get_repository() -> SqliteStrategyGraphRepository:
    return _repository
