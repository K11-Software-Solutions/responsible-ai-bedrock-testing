"""Model providers behind one interface. 'mock' is the default and needs nothing installed."""
from app.models.base import Model, ModelError, ModelResponse, ModelThrottled, ModelTimeout  # noqa: F401

NAMES = ("mock", "ollama", "bedrock")


def get_model(name="mock", **kwargs):
    if name == "mock":
        from app.models.mock import MockModel
        return MockModel()
    if name == "ollama":
        from app.models.ollama import OllamaModel
        return OllamaModel(**kwargs)
    if name == "bedrock":
        from app.models.bedrock import BedrockModel
        return BedrockModel(**kwargs)
    raise ValueError("model must be one of %s, not %r" % (", ".join(NAMES), name))
