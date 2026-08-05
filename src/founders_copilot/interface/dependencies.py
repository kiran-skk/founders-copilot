from functools import lru_cache

from fastapi import Depends

from founders_copilot.config import settings
from founders_copilot.integrations.anthropic_provider import AnthropicProvider
from founders_copilot.interface.service import ApplicationService, LLMProviderUnavailableError
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.registry import AgentRegistry, build_default_registry
from founders_copilot.shared.llm_provider import LLMProvider

# Single shared connection for the local-first dev target (ADR-007). Revisit if/when
# concurrent access patterns actually require per-request connections or Postgres.
_repository = SqliteStrategyGraphRepository(settings.db_path, check_same_thread=False)
_registry = build_default_registry()


def get_repository() -> SqliteStrategyGraphRepository:
    return _repository


def get_registry() -> AgentRegistry:
    return _registry


@lru_cache(maxsize=1)
def get_llm_provider() -> LLMProvider:
    """Constructed lazily, on first actual use — not a module-level singleton
    like `_repository`/`_registry`. Eagerly constructing this at import time
    would crash `/health` and every read-only endpoint if no key is
    configured; `ApplicationService` only calls this inside
    `run_engagement()`, the one path that actually needs it.

    The `ANTHROPIC_API_KEY` presence check is explicit here rather than
    relying on `AsyncAnthropic` to raise at construction — it doesn't.
    Missing auth only surfaces deep inside the first real `messages.create()`
    call, as a raw `TypeError`, which would otherwise propagate all the way
    up through every agent dispatch in `Planner.run_sequence()` as an
    unhandled 500 rather than the intended clean 503 (caught in practice by
    Playwright-driven manual verification against the real backend, not by
    the original unit test, which only exercised a mocked factory that
    assumed the SDK's construction-time behavior instead of its actual one).
    """
    if not settings.anthropic_api_key:
        raise LLMProviderUnavailableError(
            "ANTHROPIC_API_KEY is not configured; agent dispatch is unavailable."
        )
    return AnthropicProvider(api_key=settings.anthropic_api_key)


def get_service(
    repository: SqliteStrategyGraphRepository = Depends(get_repository),
    registry: AgentRegistry = Depends(get_registry),
) -> ApplicationService:
    return ApplicationService(repository, registry, get_llm_provider)
