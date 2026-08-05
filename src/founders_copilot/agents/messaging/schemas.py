from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class MessagingFacts(BaseModel):
    key_messages: list[str] = Field(default_factory=list)
    differentiators: list[str] = Field(default_factory=list)


class MessagingRecommendation(BaseModel):
    primary_message: str
    tagline: str


class MessagingOutput(AgentOutput):
    """Messaging Agent's output (Phase 4)."""

    facts: MessagingFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: MessagingRecommendation  # type: ignore[assignment]
