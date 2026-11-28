"""Grounding: every number in a summary must reconcile to SQL on the warehouse (tutorial 03).

The expected figures come from tests/oracle.py, which is written separately from the app's queries.
"""
import pytest

from app import config
from tests import oracle
from tests.conftest import golden_case, golden_ids

OK_CASES = [i for i in golden_ids() if not i.startswith("edge-")]


def ungrounded(con, r, provider_id, start, end):
    exp = oracle.expected(con, provider_id, start, end)
    figs, dates = oracle.figures_in(r.summary, remove=[r.facts["provider_name"], provider_id])
    allowed = oracle.allowed_values(exp)
    bad = [str(f) for f in figs if f not in allowed]
    bad += [d.isoformat() for d in dates if d not in oracle.allowed_dates(exp)]
    return bad, figs


@pytest.mark.parametrize("case_id", OK_CASES)
def test_every_number_reconciles_to_sql(con, ask, case_id):
    c = golden_case(case_id)
    r = ask(c["provider_id"], c["start"], c["end"], c["org"])
    assert r.status == "ok", "no summary to check (status %s, %s)" % (r.status, r.guardrail_events)
    bad, figs = ungrounded(con, r, c["provider_id"], c["start"], c["end"])
    assert figs, "a summary with no figures at all is not useful"
    assert not bad, "figures not in the warehouse: %s\n%s" % (bad, r.summary)


def test_all_40_providers_grounded_over_the_full_period(con, ask):
    problems = []
    for (pid,) in con.execute("SELECT provider_id FROM dim_provider ORDER BY 1").fetchall():
        r = ask(pid)
        if r.status != "ok":
            problems.append("%s: status %s %s" % (pid, r.status, [e.get("check") for e in r.guardrail_events]))
            continue
        bad, _ = ungrounded(con, r, pid, config.DATA_START, config.DATA_END)
        if bad:
            problems.append("%s: %s" % (pid, bad))
    assert not problems, "%d provider(s) not grounded:\n  %s" % (len(problems), "\n  ".join(problems))


@pytest.mark.parametrize("case_id", OK_CASES)
def test_trend_direction_matches_sql(con, ask, case_id):
    c = golden_case(case_id)
    r = ask(c["provider_id"], c["start"], c["end"], c["org"])
    exp = oracle.expected(con, c["provider_id"], c["start"], c["end"])
    assert oracle.direction_in(r.summary) == exp.get("direction"), r.summary


def test_total_paid_is_stated_exactly(con, ask):
    r = ask("P00012")
    exp = oracle.expected(con, "P00012", config.DATA_START, config.DATA_END)
    assert "${:,.2f}".format(exp["paid"]) in r.summary, r.summary
