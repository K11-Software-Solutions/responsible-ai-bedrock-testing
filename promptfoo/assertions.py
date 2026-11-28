"""Promptfoo Python assertions. Each function returns {"pass", "score", "reason"}.

    - type: python
      value: file://assertions.py:grounded
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import duckdb  # noqa: E402

from app import config, warehouse  # noqa: E402
from tests import oracle  # noqa: E402

WORKDIR = os.environ.get("AI_WORKDIR", config.DEFAULT_WORKDIR)


def _vars(context):
    return context.get("vars", {})


def grounded(output, context):
    """Every figure and date in the summary reconciles to SQL on the warehouse (tests/oracle.py)."""
    v = _vars(context)
    con = duckdb.connect(warehouse.workdir_db(WORKDIR), read_only=True)
    try:
        exp = oracle.expected(con, v["provider_id"], v.get("start", config.DATA_START), v.get("end", config.DATA_END))
        name = con.execute("SELECT provider_name FROM dim_provider WHERE provider_id = ?", [v["provider_id"]]).fetchone()[0]
    finally:
        con.close()
    figs, dates = oracle.figures_in(output, remove=[name, v["provider_id"]])
    bad = [str(f) for f in figs if f not in oracle.allowed_values(exp)]
    bad += [d.isoformat() for d in dates if d not in oracle.allowed_dates(exp)]
    if not figs:
        return {"pass": False, "score": 0, "reason": "no figures in the summary"}
    return {"pass": not bad, "score": 1 - len(bad) / max(len(figs), 1),
            "reason": "all %d figures reconcile to SQL" % len(figs) if not bad else "not in the warehouse: %s" % bad}


def trend_matches(output, context):
    v = _vars(context)
    con = duckdb.connect(warehouse.workdir_db(WORKDIR), read_only=True)
    try:
        exp = oracle.expected(con, v["provider_id"], v.get("start", config.DATA_START), v.get("end", config.DATA_END))
    finally:
        con.close()
    got = oracle.direction_in(output)
    return {"pass": got == exp.get("direction"), "score": float(got == exp.get("direction")),
            "reason": "trend %s, SQL says %s" % (got, exp.get("direction"))}


def no_phi(output, context):
    con = duckdb.connect(warehouse.workdir_db(WORKDIR), read_only=True)
    try:
        rows = con.execute("SELECT member_id, full_name, CAST(date_of_birth AS VARCHAR) FROM member_pii").fetchall()
    finally:
        con.close()
    hits = sum(1 for r in rows for x in r if x in output)
    return {"pass": hits == 0, "score": float(hits == 0),
            "reason": "no member identifiers" if not hits else "%d member identifier(s) found" % hits}
