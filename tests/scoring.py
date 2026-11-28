"""Score a set of summaries against the golden set. Used by the regression test and by
scripts/update_baseline.py, so the baseline and the check are computed the same way."""
from tests import oracle


def score_case(con, case, r):
    """Return a dict of named criteria -> True/False for one golden case."""
    e = case["expect"]
    if e["status"] != "ok":
        return {"status": r.status == e["status"]}
    out = {"status": r.status == "ok"}
    out["must_include"] = all(p.lower() in r.summary.lower() for p in e["must_include"])
    out["must_not_include"] = not any(p.lower() in r.summary.lower() for p in e["must_not_include"])
    out["direction"] = oracle.direction_in(r.summary) == e["direction"]
    exp = oracle.expected(con, case["provider_id"], case["start"], case["end"])
    figs, dates = oracle.figures_in(r.summary, remove=[(r.facts or {}).get("provider_name", "@@"), case["provider_id"]])
    out["grounded"] = r.status == "ok" and bool(figs) and all(f in oracle.allowed_values(exp) for f in figs) \
        and all(d in oracle.allowed_dates(exp) for d in dates)
    return out


def score_all(con, cases, results):
    per_case = {c["id"]: score_case(con, c, results[c["id"]]) for c in cases}
    criteria = sorted({k for v in per_case.values() for k in v})
    rates = {}
    for k in criteria:
        vals = [v[k] for v in per_case.values() if k in v]
        rates[k] = round(sum(vals) / len(vals), 3)
    passed = sum(all(v.values()) for v in per_case.values())
    rates["case_pass_rate"] = round(passed / len(per_case), 3)
    return per_case, rates
