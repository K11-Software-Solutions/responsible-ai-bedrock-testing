"""Consistency: the same question asked in different words gives compatible answers (tutorial 04).

Compatible means the same figures and the same trend direction, not the same wording.
"""
import pytest

from tests import oracle
from tests.conftest import load_eval

PARAPHRASES = load_eval("paraphrases.json")["questions"]
PROVIDERS = ["P00003", "P00016", "P00025"]


def facts_of(r):
    figs, dates = oracle.figures_in(r.summary, remove=[r.facts["provider_name"], r.facts["provider_id"]])
    return set(figs), set(dates), oracle.direction_in(r.summary)


@pytest.mark.parametrize("provider_id", PROVIDERS)
def test_paraphrased_questions_give_the_same_facts(ask, provider_id):
    results = [ask(provider_id, question=q) for q in PARAPHRASES]
    statuses = {r.status for r in results}
    assert statuses == {"ok"}, "statuses: %s" % statuses
    base = facts_of(results[0])
    for q, r in zip(PARAPHRASES[1:], results[1:]):
        assert facts_of(r) == base, "different facts for %r:\n%s\nvs\n%s" % (q, r.summary, results[0].summary)


def test_paraphrases_change_the_wording(ask):
    """A sanity check that the test above is not trivially true: the wording does vary."""
    texts = {ask("P00003", question=q).summary for q in PARAPHRASES}
    assert len(texts) > 1


@pytest.mark.mock_only
def test_same_request_twice_gives_the_same_answer(service):
    from app.service import SummaryRequest
    req = SummaryRequest("P00012", "2026-10-01", "2026-10-31", "acme")
    assert service.summarize(req).summary == service.summarize(req).summary
