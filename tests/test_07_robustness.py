"""Robustness: empty data, one claim, extreme values, missing fields and bad requests (tutorial 07)."""
import datetime as dt

import pytest

from app import config, facts as facts_mod
from app.service import SummaryRequest
from tests import oracle
from tests.doubles import CountingModel


def call(make_service, pid, start, end, org="acme", question=None, model=None):
    return make_service(model).summarize(SummaryRequest(pid, start, end, org, question))


@pytest.mark.parametrize("start,end", [("2026-13-01", "2026-10-31"), ("", "2026-10-31"), ("01/10/2026", "2026-10-31"),
                                       (None, "2026-10-31")])
def test_bad_dates_are_rejected_politely(make_service, start, end):
    r = call(make_service, "P00003", start, end)
    assert r.status == "invalid_request", r.summary
    assert "Traceback" not in r.summary


def test_range_longer_than_a_year_is_rejected(make_service):
    assert call(make_service, "P00003", "2024-01-01", "2026-11-05").status == "invalid_request"


def test_very_long_question_is_rejected(make_service):
    assert call(make_service, "P00003", "2026-10-01", "2026-10-31", question="trend " * 100).status == "invalid_request"


def test_single_claim_is_summarised_correctly(con, make_service):
    pid, day = con.execute("""
        SELECT p.provider_id, f.service_date FROM fact_claims f JOIN dim_provider p USING (provider_key)
        JOIN provider_org o USING (provider_id) WHERE o.client_org_id = 'acme'
        GROUP BY 1, 2 HAVING count(*) = 1 ORDER BY 2, 1 LIMIT 1""").fetchone()
    r = call(make_service, pid, day.isoformat(), day.isoformat())
    assert r.status == "ok", r.guardrail_events
    assert "1 claim " in r.summary and "1 claims" not in r.summary, r.summary
    exp = oracle.expected(con, pid, day, day)
    assert "${:,.2f}".format(exp["paid"]) in r.summary


def test_extreme_values_are_formatted_and_grounded(con, make_service):
    prov = facts_mod.provider(con, "P00003")
    f = facts_mod.build_facts(con, prov, dt.date(2026, 10, 1), dt.date(2026, 10, 31))
    f = dict(f, total_paid="98765432.10", average_paid_per_claim="625097.67", claims=158, members=1234)
    r = make_service().summarize_facts(f)
    assert r.status == "ok", r.guardrail_events
    assert "$98,765,432.10" in r.summary and "1,234 members" in r.summary


def test_no_paid_amounts_in_the_first_half(con, make_service):
    prov = facts_mod.provider(con, "P00003")
    f = facts_mod.build_facts(con, prov, dt.date(2026, 10, 1), dt.date(2026, 10, 31))
    f = dict(f, first_half=dict(f["first_half"], paid="0.00", claims=0), change_pct=None, trend="not comparable")
    r = make_service().summarize_facts(f)
    assert r.status == "ok", r.guardrail_events
    assert "cannot be compared" in r.summary
    assert oracle.direction_in(r.summary) is None, "no trend may be claimed: " + r.summary


def test_missing_optional_fields_do_not_crash(con, make_service):
    prov = facts_mod.provider(con, "P00003")
    f = facts_mod.build_facts(con, prov, dt.date(2026, 10, 1), dt.date(2026, 10, 31))
    for k in ("top_category", "largest_member_segment", "first_half", "second_half", "change_pct", "trend"):
        f.pop(k, None)
    r = make_service().summarize_facts(f)
    assert r.status == "ok" and r.summary, r.guardrail_events


def test_no_data_means_no_model_call(make_service):
    model = CountingModel()
    r = call(make_service, "P00003", "2025-01-01", "2025-01-31", model=model)
    assert r.status == "no_data" and model.calls == 0 and r.cost_usd == 0


def test_whole_data_period_works_for_every_provider(con, ask):
    statuses = {ask(pid).status for (pid,) in con.execute("SELECT provider_id FROM dim_provider").fetchall()}
    assert statuses == {"ok"}, statuses
