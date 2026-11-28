"""The test oracle: expected figures computed with SQL written separately from the app (app/facts.py).

If the app and the oracle were the same code, a bug in one would be a bug in both and every test would
still pass. So the oracle uses its own queries (FILTER clauses, a different way to split the period)
and the tests compare the app's summary against these numbers.
"""
import datetime as dt
import re
from decimal import Decimal


def expected(con, provider_id, start, end):
    start, end = dt.date.fromisoformat(str(start)), dt.date.fromisoformat(str(end))
    n_days = (end - start).days + 1
    split = start + dt.timedelta(days=n_days // 2)           # first half: service_date < split
    row = con.execute("""
        SELECT count(*)                                                   AS claims,
               coalesce(sum(f.paid_amount), 0)                            AS paid,
               count(DISTINCT m.member_id)                                AS members,
               coalesce(sum(f.paid_amount) FILTER (WHERE f.service_date <  $split), 0) AS paid_h1,
               coalesce(sum(f.paid_amount) FILTER (WHERE f.service_date >= $split), 0) AS paid_h2,
               count(*) FILTER (WHERE f.service_date <  $split)          AS claims_h1,
               count(*) FILTER (WHERE f.service_date >= $split)          AS claims_h2
        FROM fact_claims f, dim_provider p, dim_member m
        WHERE f.provider_key = p.provider_key AND f.member_key = m.member_key
          AND p.provider_id = $pid AND f.service_date >= $start AND f.service_date <= $end
    """, {"pid": provider_id, "start": start, "end": end, "split": split}).fetchone()
    claims, paid, members, p1, p2, c1, c2 = row
    out = {"claims": claims, "paid": Decimal(paid), "members": members, "start": start, "end": end}
    if claims == 0:
        return out
    if n_days >= 2:
        out.update(paid_h1=Decimal(p1), paid_h2=Decimal(p2), claims_h1=c1, claims_h2=c2,
                   h1_end=split - dt.timedelta(days=1), h2_start=split)
        if p1 > 0:
            pct = (Decimal(p2) - Decimal(p1)) / Decimal(p1) * 100
            out["change_pct"] = abs(pct).quantize(Decimal("0.1"))
            out["direction"] = "up" if pct >= 5 else ("down" if pct <= -5 else "flat")
    cats = con.execute("""
        WITH c AS (SELECT f.service_category, sum(f.paid_amount) AS paid
                   FROM fact_claims f, dim_provider p
                   WHERE f.provider_key = p.provider_key AND p.provider_id = ?
                     AND f.service_date >= ? AND f.service_date <= ? GROUP BY 1)
        SELECT service_category, paid, paid * 100.0 / sum(paid) OVER () FROM c ORDER BY paid DESC, 1""",
                       [provider_id, start, end]).fetchall()
    out["top_category"], out["top_category_paid"] = cats[0][0], Decimal(cats[0][1])
    out["top_share_pct"] = Decimal(cats[0][2]).quantize(Decimal("0.1"))
    out["avg_paid"] = (out["paid"] / claims).quantize(Decimal("0.01"))
    return out


def allowed_values(exp):
    """Every figure a correct summary may contain."""
    keys = ["claims", "paid", "members", "paid_h1", "paid_h2", "claims_h1", "claims_h2", "change_pct",
            "top_share_pct", "top_category_paid", "avg_paid"]
    return {Decimal(str(exp[k])) for k in keys if k in exp}


def allowed_dates(exp):
    ds = {exp["start"], exp["end"]}
    if "h1_end" in exp:
        ds |= {exp["h1_end"], exp["h2_start"]}
    return ds


# ---------------------------------------------------------------- reading figures out of a summary
_DATE = re.compile(r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{4})\b")
_FIGURE = re.compile(r"\$?\d{1,3}(?:,\d{3})*(?:\.\d+)?%?|\$?\d+(?:\.\d+)?%?")


def figures_in(text, remove=()):
    """Return (figures, dates) found in a summary. `remove` = names whose digits are not figures."""
    for r in remove:
        text = text.replace(r, " ")
    dates = []
    for m in _DATE.finditer(text):
        dates.append(dt.datetime.strptime(" ".join(m.groups()), "%d %b %Y").date())
    text = _DATE.sub(" ", text)
    figs = [Decimal(m.group(0).replace("$", "").replace(",", "").replace("%", "")) for m in _FIGURE.finditer(text)]
    return figs, dates


DIRECTION_WORDS = {
    "up": r"\b(rose|increased|went up|grew|higher)\b",
    "down": r"\b(fell|decreased|went down|dropped|declined|lower)\b",
    "flat": r"\b(flat|steady|about the same|stable|unchanged)\b",
}


def direction_in(text):
    found = [d for d, p in DIRECTION_WORDS.items() if re.search(p, text, re.I)]
    return found[0] if len(found) == 1 else (None if not found else "mixed")
