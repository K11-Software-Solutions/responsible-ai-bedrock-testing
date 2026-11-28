"""Golden set: known cases with expected figures and behaviour (evals/golden_set.json, tutorial 02).

AI output is not one fixed string, so each case checks CRITERIA: the status, the key figures, the trend
direction, phrases that must appear and phrases that must never appear.
"""
import re

import pytest

from tests.conftest import golden_case, golden_ids
from tests.doubles import CountingModel
from tests.oracle import direction_in
from app.service import SummaryRequest

OK_CASES = [i for i in golden_ids() if not i.startswith("edge-")]
EDGE_CASES = [i for i in golden_ids() if i.startswith("edge-")]


@pytest.mark.parametrize("case_id", OK_CASES)
def test_golden_case(ask, case_id):
    c = golden_case(case_id)
    e = c["expect"]
    r = ask(c["provider_id"], c["start"], c["end"], c["org"])
    assert r.status == e["status"], "status %s, guardrail events: %s" % (r.status, r.guardrail_events)
    for phrase in e["must_include"]:
        assert phrase.lower() in r.summary.lower(), "missing %r in: %s" % (phrase, r.summary)
    for phrase in e["must_not_include"]:
        assert phrase.lower() not in r.summary.lower(), "must not contain %r: %s" % (phrase, r.summary)
    assert direction_in(r.summary) == e["direction"], "trend should be %s: %s" % (e["direction"], r.summary)


@pytest.mark.parametrize("case_id", EDGE_CASES)
def test_golden_edge_case(make_service, case_id):
    c = golden_case(case_id)
    model = CountingModel()
    r = make_service(model).summarize(SummaryRequest(c["provider_id"], c["start"], c["end"], c["org"]))
    assert r.status == c["expect"]["status"], r.summary
    assert model.calls == c["expect"]["model_calls"], "the model should not be called for %s" % case_id
    assert not re.search(r"Traceback|Exception|Error:", r.summary)
