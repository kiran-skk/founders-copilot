from functools import lru_cache
from pathlib import Path

from fastapi import Depends

from founders_copilot.integrations.anthropic_provider import AnthropicProvider
from founders_copilot.interface.service import ApplicationService
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.registry import AgentRegistry, build_default_registry
from founders_copilot.shared.llm_provider import LLMProvider

_DB_PATH = Path("founders_copilot.db")

# Single shared connection for the local-first dev target (ADR-007). Revisit if/when
# concurrent access patterns actually require per-request connections or Postgres.
_repository = SqliteStrategyGraphRepository(_DB_PATH, check_same_thread=False)
_registry = build_default_registry()


def get_repository() -> SqliteStrategyGraphRepository:
    return _repository


def get_registry() -> AgentRegistry:
    return _registry


@lru_cache(maxsize=1)
def get_llm_provider() -> LLMProvider:
    """Constructed lazily, on first actual use — not a module-level singleton
    like `_repository`/`_registry`. `AsyncAnthropic` validates `ANTHROPIC_API_KEY`
    at construction; eagerly constructing this at import time would crash
    `/health` and every read-only endpoint if the key isn't set
    (docs/frontend_architecture.md §8). `ApplicationService` only calls this
    inside `run_engagement()`, the one path that actually needs it.
    """
    return AnthropicProvider()


def get_service(
    repository: SqliteStrategyGraphRepository = Depends(get_repository),
    registry: AgentRegistry = Depends(get_registry),
) -> ApplicationService:
    return ApplicationService(repository, registry, get_llm_provider)
