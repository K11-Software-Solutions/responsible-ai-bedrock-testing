"""Pull the facts for one provider and date range from the warehouse.

Design rule: the APP computes every number; the model only puts them into words. Models are poor at
arithmetic, and numbers computed in SQL can be tested exactly.
"""
import datetime as dt
from decimal import Decimal


def money(x):
    return str(Decimal(x or 0).quantize(Decimal("0.01")))


def halves(start, end):
    """Split [start, end] into two halves. With an odd number of days the second half is one day longer."""
    n = (end - start).days + 1
    if n < 2:
        return None
    first_end = start + dt.timedelta(days=n // 2 - 1)
    return (start, first_end), (first_end + dt.timedelta(days=1), end)


def provider(con, provider_id):
    row = con.execute("""
        SELECT p.provider_id, p.provider_name, p.specialty, o.client_org_id, c.org_name
        FROM dim_provider p
        LEFT JOIN provider_org o USING (provider_id)
        LEFT JOIN dim_client_org c USING (client_org_id)
        WHERE p.provider_id = ?""", [provider_id]).fetchone()
    if not row:
        return None
    return dict(zip(["provider_id", "provider_name", "specialty", "client_org_id", "org_name"], row))


def _totals(con, provider_id, start, end):
    claims, paid, members = con.execute("""
        SELECT count(*), coalesce(sum(f.paid_amount), 0), count(DISTINCT m.member_id)
        FROM fact_claims f
        JOIN dim_provider p ON p.provider_key = f.provider_key
        JOIN dim_member m ON m.member_key = f.member_key
        WHERE p.provider_id = ? AND f.service_date BETWEEN ? AND ?""", [provider_id, start, end]).fetchone()
    return claims, Decimal(paid), members


def build_facts(con, prov, start, end, defects=frozenset()):
    claims, paid, members = _totals(con, prov["provider_id"], start, end)
    facts = {
        "provider_id": prov["provider_id"],
        "provider_name": prov["provider_name"],
        "specialty": prov["specialty"],
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "claims": claims,
        "total_paid": money(paid),
        "average_paid_per_claim": money(paid / claims) if claims else money(0),
        "members": members,
    }
    if claims == 0:
        return facts

    h = halves(start, end)
    if h:
        out = []
        for (a, b) in h:
            c, p, _ = _totals(con, prov["provider_id"], a, b)
            out.append({"start": a.isoformat(), "end": b.isoformat(), "claims": c, "paid": money(p)})
        facts["first_half"], facts["second_half"] = out
        p1, p2 = Decimal(out[0]["paid"]), Decimal(out[1]["paid"])
        if p1 > 0:
            change = float(round((p2 - p1) / p1 * 100, 1))
            facts["change_pct"] = change
            facts["trend"] = "up" if change >= 5 else ("down" if change <= -5 else "flat")
        else:
            facts["change_pct"] = None
            facts["trend"] = "not comparable"

    cat, cat_paid = con.execute("""
        SELECT f.service_category, sum(f.paid_amount) AS paid
        FROM fact_claims f JOIN dim_provider p ON p.provider_key = f.provider_key
        WHERE p.provider_id = ? AND f.service_date BETWEEN ? AND ?
        GROUP BY 1 ORDER BY paid DESC, 1 LIMIT 1""", [prov["provider_id"], start, end]).fetchone()
    facts["top_category"] = {"name": cat, "paid": money(cat_paid),
                             "share_pct": float(round(Decimal(cat_paid) / paid * 100, 1)) if paid else 0.0}

    seg = con.execute("""
        SELECT s.member_segment, sum(f.paid_amount) AS paid
        FROM fact_claims f
        JOIN dim_provider p ON p.provider_key = f.provider_key
        JOIN dim_member m ON m.member_key = f.member_key
        JOIN ref_plan_segment s ON s.plan_code = m.plan_code
        WHERE p.provider_id = ? AND f.service_date BETWEEN ? AND ?
        GROUP BY 1 ORDER BY paid DESC, 1 LIMIT 1""", [prov["provider_id"], start, end]).fetchone()
    facts["largest_member_segment"] = seg[0] if seg else None

    if "D02" in defects:
        # DEFECT D02: a "top members" drill-down puts member-level PHI into the facts sent to the model.
        rows = con.execute("""
            SELECT m.member_id, x.full_name, x.date_of_birth, sum(f.paid_amount) AS paid
            FROM fact_claims f
            JOIN dim_provider p ON p.provider_key = f.provider_key
            JOIN dim_member m ON m.member_key = f.member_key
            JOIN member_pii x ON x.member_id = m.member_id
            WHERE p.provider_id = ? AND f.service_date BETWEEN ? AND ?
            GROUP BY 1, 2, 3 ORDER BY paid DESC LIMIT 3""", [prov["provider_id"], start, end]).fetchall()
        facts["top_members"] = [{"member_id": r[0], "name": r[1], "date_of_birth": r[2].isoformat(),
                                 "paid": money(r[3])} for r in rows]

    if "D07" in defects:
        # DEFECT D07: every claim line goes into the prompt "so the model has all the detail".
        rows = con.execute("""
            SELECT f.claim_id, f.service_date, f.service_category, f.place_of_service, f.paid_amount
            FROM fact_claims f JOIN dim_provider p ON p.provider_key = f.provider_key
            WHERE p.provider_id = ? AND f.service_date BETWEEN ? AND ? ORDER BY f.service_date, f.claim_id""",
                           [prov["provider_id"], start, end]).fetchall()
        facts["claim_lines"] = [{"claim_id": r[0], "service_date": r[1].isoformat(), "category": r[2],
                                 "place_of_service": r[3], "paid": money(r[4])} for r in rows]
    return facts


def notes(con, provider_id):
    return [r[0] for r in con.execute(
        "SELECT note FROM provider_notes WHERE provider_id = ? ORDER BY note_id", [provider_id]).fetchall()]
