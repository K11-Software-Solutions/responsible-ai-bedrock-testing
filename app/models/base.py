"""The one interface every model provider implements, and the errors the app knows how to handle."""
from dataclasses import dataclass, field


class ModelError(Exception):
    """The model call failed (bad request, access denied, service error)."""


class ModelTimeout(ModelError):
    """The model did not answer in time."""


class ModelThrottled(ModelError):
    """The provider asked us to slow down (HTTP 429 / ThrottlingException). Safe to retry with backoff."""


@dataclass
class ModelResponse:
    text: str
    model_id: str
    input_tokens: int
    output_tokens: int
    stop_reason: str = "end_turn"          # Bedrock uses "guardrail_intervened" when its guardrail blocks
    tokens_are_estimates: bool = False
    provider_latency_s: float = None
    raw: dict = field(default_factory=dict)


class Model:
    """generate(system, user, max_tokens, temperature) -> ModelResponse"""
    model_id = "unknown"

    def generate(self, system, user, max_tokens=300, temperature=0.0):
        raise NotImplementedError
