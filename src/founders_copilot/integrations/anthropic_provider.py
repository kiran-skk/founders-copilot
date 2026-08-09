import json
import logging
from typing import TypeVar

from anthropic import AsyncAnthropic
from anthropic.types import TextBlock, ToolUseBlock
from pydantic import BaseModel

from founders_copilot.config import settings
from founders_copilot.core.validation import validate_response

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_RESULT_TOOL_NAME = "emit_result"
_DEFAULT_MODEL = "claude-sonnet-5"
_MAX_TOKENS = 4096


class AnthropicProvider:
    """Concrete `LLMProvider` adapter using Claude (ADR-014).

    Forces schema-conformant output via tool-use rather than hoping the model's
    prose happens to be parseable JSON, then hands the raw result to the shared
    Response Validator (ADR-018) rather than validating inline.
    """

    def __init__(self, *, api_key: str | None = None, model: str = _DEFAULT_MODEL) -> None:
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def generate(
        self,
        *,
        system_prompt: str,
        user_message: str,
        response_model: type[T],
    ) -> T:
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=_MAX_TOKENS,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            tools=[
                {
                    "name": _RESULT_TOOL_NAME,
                    "description": f"Emit a {response_model.__name__} result.",
                    "input_schema": response_model.model_json_schema(),
                }
            ],
            tool_choice={"type": "tool", "name": _RESULT_TOOL_NAME},
        )

        if settings.enable_usage_telemetry:
            # Cost/reliability benchmark tooling (ADR pending on whether
            # this becomes permanent observability) — gated so routine
            # operation doesn't log a line per LLM call. Enable via
            # ENABLE_USAGE_TELEMETRY=true.
            logger.info(
                "llm call usage",
                extra={
                    "model": response.model,
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                },
            )

        tool_use = next(
            (block for block in response.content if isinstance(block, ToolUseBlock)), None
        )
        if tool_use is None:
            text = next(
                (block.text for block in response.content if isinstance(block, TextBlock)), ""
            )
            raise ValueError(f"Claude did not return a tool call; got text instead: {text!r}")

        return validate_response(json.dumps(tool_use.input), response_model)
