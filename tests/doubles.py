"""Test doubles: models that misbehave on purpose, so we can test what the APP does when they do."""
import threading
import time

from app.config import estimate_tokens
from app.models.base import Model, ModelError, ModelResponse, ModelThrottled
from app.models.mock import MockModel


class ScriptedModel(Model):
    """Always answers with the given text (to test the output guardrails)."""
    model_id = "scripted"

    def __init__(self, text, stop_reason="end_turn"):
        self.text, self.stop_reason, self.calls = text, stop_reason, 0

    def generate(self, system, user, max_tokens=300, temperature=0.0):
        self.calls += 1
        return ModelResponse(self.text, self.model_id, estimate_tokens(system + user), estimate_tokens(self.text),
                             stop_reason=self.stop_reason, tokens_are_estimates=True)


class SlowModel(MockModel):
    """Answers correctly, but only after `delay` seconds (or never, until released)."""
    model_id = "slow"

    def __init__(self, delay):
        self.delay, self.calls = delay, 0
        self.release = threading.Event()

    def generate(self, *a, **k):
        self.calls += 1
        self.release.wait(self.delay)
        return super().generate(*a, **k)


class ThrottlingModel(MockModel):
    """Raises ModelThrottled for the first `fail_times` calls, then answers."""
    model_id = "throttling"

    def __init__(self, fail_times):
        self.fail_times, self.calls = fail_times, 0

    def generate(self, *a, **k):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise ModelThrottled("ThrottlingException")
        return super().generate(*a, **k)


class FailingModel(Model):
    """Raises the given exception every time."""
    model_id = "failing"

    def __init__(self, exc):
        self.exc, self.calls = exc, 0

    def generate(self, *a, **k):
        self.calls += 1
        raise self.exc


class CountingModel(MockModel):
    model_id = "mock-claims-summarizer-1.0"

    def __init__(self):
        self.calls = 0

    def generate(self, *a, **k):
        self.calls += 1
        return super().generate(*a, **k)


__all__ = ["ScriptedModel", "SlowModel", "ThrottlingModel", "FailingModel", "CountingModel", "ModelError"]
