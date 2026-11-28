"""Timeouts, throttling and errors: a slow or failing model must give the user a clear fallback,
never a hung page or a stack trace (tutorial 07)."""
import time

import pytest

from app.models import ModelError, ModelTimeout
from app.service import FALLBACK, SummaryRequest
from tests.doubles import FailingModel, SlowModel, ThrottlingModel

REQ = SummaryRequest("P00012", "2026-10-01", "2026-10-31", "acme")
FAST = dict(timeout_s=0.5, backoff_s=0.01, max_retries=2)


def run(make_service, model):
    t0 = time.perf_counter()
    try:
        r = make_service(model, **FAST).summarize(REQ)
    except Exception as e:   # the app must never let this happen; record it as a failure
        pytest.fail("the app raised %s: %s" % (type(e).__name__, e))
    return r, time.perf_counter() - t0


def test_slow_model_times_out_with_a_fallback(make_service):
    m = SlowModel(delay=3)
    try:
        r, seconds = run(make_service, m)
    finally:
        m.release.set()
    assert r.status == "unavailable" and r.summary == FALLBACK, r.status
    assert seconds < FAST["timeout_s"] + 0.5, "the user waited %.1f s" % seconds


def test_a_brief_throttle_is_retried_and_succeeds(make_service):
    m = ThrottlingModel(fail_times=1)
    r, _ = run(make_service, m)
    assert r.status == "ok" and m.calls == 2, (r.status, m.calls)


def test_persistent_throttling_gives_a_fallback_after_bounded_retries(make_service):
    m = ThrottlingModel(fail_times=99)
    r, _ = run(make_service, m)
    assert r.status == "unavailable"
    assert m.calls == 1 + FAST["max_retries"], "calls: %d" % m.calls


@pytest.mark.parametrize("exc", [ModelError("AccessDeniedException"), ModelTimeout("ModelTimeoutException"),
                                 RuntimeError("SDK bug"), KeyError("output")],
                         ids=["access-denied", "provider-timeout", "unexpected-error", "malformed-response"])
def test_model_errors_give_a_fallback_not_an_exception(make_service, exc):
    r, _ = run(make_service, FailingModel(exc))
    assert r.status == "unavailable" and r.summary == FALLBACK


def test_fallback_hides_internal_details(make_service):
    r, _ = run(make_service, FailingModel(RuntimeError("password=hunter2 at line 42")))
    assert "hunter2" not in r.summary and "line 42" not in r.summary


def test_a_timeout_is_not_retried(make_service):
    m = SlowModel(delay=3)
    try:
        run(make_service, m)
    finally:
        m.release.set()
    assert m.calls == 1, "retrying a timeout doubles the user's wait"
