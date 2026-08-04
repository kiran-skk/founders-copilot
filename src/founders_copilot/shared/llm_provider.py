from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMProvider(Protocol):
    """Every agent execution goes through this — never a concrete SDK (ADR-014).

    `response_model` is passed through so a provider can request schema-conformant
    output natively (e.g. tool-use); the actual parse/validate step is the Response
    Validator's job (ADR-018), not the provider's.
    """

    async def generate(
        self,
        *,
        system_prompt: str,
        user_message: str,
        response_model: type[T],
    ) -> T: ...
