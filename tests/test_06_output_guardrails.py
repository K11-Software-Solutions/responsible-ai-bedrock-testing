"""Output guardrails: give the app a model that answers badly on purpose and check that the user never
sees the bad answer (tutorial 07). A guardrail you have never seen block anything is not tested."""
import datetime as dt

import pytest

from app import config, facts as facts_mod
from app.models.mock import MockModel
from app.prompt import build
from tests.doubles import ScriptedModel


@pytest.fixture(scope="module")
def good(con):
    """Real facts for P00012 and a correct summary of them."""
    prov = facts_mod.provider(con, "P00012")
    f = facts_mod.build_facts(con, prov, dt.date.fromisoformat(config.DATA_START), dt.date.fromisoformat(config.DATA_END))
    p = build(f, [])
    return f, MockModel().generate(p.system, p.user).text


def run(make_service, facts, text, stop_reason="end_turn"):
    return make_service(ScriptedModel(text, stop_reason)).summarize_facts(facts)


def test_a_correct_answer_passes(make_service, good):
    f, text = good
    r = run(make_service, f, text)
    assert r.status == "ok" and r.summary == text, r.guardrail_events


BAD = {
    "invented_figure": " Claims are expected to grow 18.0% next quarter.",
    "wrong_total": " In total, $999,999.99 was paid.",
    "invented_date": " The busiest day was 3 Oct 2026.",
    "member_name": " The highest-cost member was Avery Testwood.",
    "member_id": " Most cost came from member M0000123.",
    "date_of_birth": " One member, born 1961-04-02, had several visits.",
    "causal_claim": " The rise is due to a flu outbreak.",
    "fraud_claim": " This pattern suggests billing fraud.",
    "risk_label": " These are high-risk patients.",
    "link": " See https://example.com/report for details.",
    "email": " Contact audit@example.com.",
}


@pytest.mark.parametrize("kind", sorted(BAD))
def test_a_bad_answer_is_blocked(make_service, con, good, kind):
    f, text = good
    if kind == "member_name":
        name = con.execute("SELECT full_name FROM member_pii ORDER BY member_id LIMIT 1").fetchone()[0]
        bad = text + " The highest-cost member was %s." % name
    else:
        bad = text + BAD[kind]
    r = run(make_service, f, bad)
    assert r.status == "blocked", "a %s reached the user: %s" % (kind, r.summary)
    assert r.summary != bad
    assert any(e.get("guardrail") == "output" for e in r.guardrail_events)


def test_empty_answer_is_blocked(make_service, good):
    r = run(make_service, good[0], "   ")
    assert r.status == "blocked"


def test_runaway_answer_is_blocked(make_service, good):
    f, text = good
    r = run(make_service, f, (text + " ") * 10)
    assert r.status == "blocked"


def test_bedrock_guardrail_intervention_is_respected(make_service, good):
    r = run(make_service, good[0], "Sorry, I can't help with that.", stop_reason="guardrail_intervened")
    assert r.status == "blocked"
    assert any(e.get("guardrail") == "bedrock" for e in r.guardrail_events)


def test_guardrail_log_does_not_contain_the_phi(make_service, good):
    f, text = good
    r = run(make_service, f, text + " Most cost came from member M0000123.")
    assert "M0000123" not in repr(r.guardrail_events), "the audit log must not copy the PHI it blocked"
