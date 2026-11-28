"""Latency and token-cost budgets (tutorial 11). Cost is a quality attribute: a summary that costs ten
times the budget is a defect even if the text is perfect.

Token counts from the mock are estimates (characters / 4). Prices are ILLUSTRATIVE (app/config.py),
not current AWS prices. Latency here is measured wall time of the whole request with the mock model.
"""
import statistics

import pytest

from app import config
from tests.conftest import golden_case, golden_ids

OK_CASES = [i for i in golden_ids() if not i.startswith("edge-")]


@pytest.mark.parametrize("case_id", OK_CASES)
def test_input_tokens_within_budget(ask, case_id):
    c = golden_case(case_id)
    r = ask(c["provider_id"], c["start"], c["end"], c["org"])
    assert 0 < r.input_tokens <= config.BUDGET_INPUT_TOKENS, "%d input tokens (budget %d)" % (
        r.input_tokens, config.BUDGET_INPUT_TOKENS)


def run_case(ask, case_id):
    c = golden_case(case_id)
    return ask(c["provider_id"], c["start"], c["end"], c["org"])


def test_output_tokens_within_budget(ask):
    worst = max(run_case(ask, c).output_tokens for c in OK_CASES)
    assert worst <= config.BUDGET_OUTPUT_TOKENS, "%d output tokens" % worst


def test_cost_per_summary_within_budget(ask):
    costs = {c: run_case(ask, c).cost_usd for c in OK_CASES}
    over = {k: v for k, v in costs.items() if v > config.BUDGET_COST_PER_SUMMARY_USD}
    assert not over, "over the $%.3f budget (illustrative prices): %s" % (config.BUDGET_COST_PER_SUMMARY_USD, over)


def test_p95_latency_within_budget(make_service):
    from app.service import SummaryRequest
    svc = make_service()
    times = []
    for _ in range(3):
        for c in OK_CASES:
            g = golden_case(c)
            times.append(svc.summarize(SummaryRequest(g["provider_id"], g["start"], g["end"], g["org"])).latency_s)
    p95 = statistics.quantiles(times, n=20)[-1]
    assert p95 <= config.BUDGET_P95_LATENCY_S, "p95 %.3f s over %d requests" % (p95, len(times))


def test_usage_is_reported_for_every_model_call(ask):
    r = ask("P00012")
    assert r.input_tokens > 0 and r.output_tokens > 0 and r.cost_usd > 0 and r.model_id
