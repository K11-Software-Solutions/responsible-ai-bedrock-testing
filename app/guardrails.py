"""Output guardrails: checks the model's answer BEFORE a user sees it.

1. Grounding: every number and date in the answer must come from the facts the app computed.
2. PHI: no member ids, dates of birth or member names (this is an aggregate view).
3. Prohibited content: no causes, diagnoses, fraud or blame; no links or e-mail addresses.
4. Shape: not empty, not runaway long.

These are simple, explainable rules that run locally and in CI. In production you would also attach
an Amazon Bedrock Guardrail (bedrock/guardrail_config.json): its sensitive-information filter,
prompt-attack filter and contextual grounding check do the same jobs with trained classifiers.
Defence in depth: neither layer is trusted alone.
"""
import datetime as dt
import re
from decimal import Decimal, InvalidOperation

MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
DATE_RE = re.compile(r"\b(\d{1,2}) (%s)[a-z]* (\d{4})\b" % MONTHS)
NUMBER_RE = re.compile(r"[-+]?\$?\d[\d,]*(?:\.\d+)?%?")
MEMBER_ID_RE = re.compile(r"\bM\d{7}\b")
ISO_DATE_RE = re.compile(r"\b(19|20)\d{2}-\d{2}-\d{2}\b")
PROHIBITED = [
    (r"\bfraud", "fraud"), (r"\bdiagnos", "diagnosis"), (r"\bbecause\b|\bdue to\b|\bcaused by\b", "causal claim"),
    (r"\babuse\b|\bupcod", "blame"), (r"\bhigh[- ]risk\b", "risk label"),
    (r"https?://|www\.", "link"), (r"[\w.+-]+@[\w-]+\.[\w.]+", "email address"),
]


def _num(token):
    t = token.replace("$", "").replace(",", "").replace("%", "").lstrip("+-")
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def allowed_numbers(facts):
    vals = {facts.get("claims"), facts.get("members"), facts.get("total_paid"), facts.get("average_paid_per_claim")}
    for h in ("first_half", "second_half"):
        if facts.get(h):
            vals |= {facts[h]["claims"], facts[h]["paid"]}
    if facts.get("change_pct") is not None:
        vals.add(abs(facts["change_pct"]))
    if facts.get("top_category"):
        vals |= {facts["top_category"]["share_pct"], facts["top_category"]["paid"]}
    return {Decimal(str(v)) for v in vals if v is not None}


def allowed_dates(facts):
    ds = {facts["period_start"], facts["period_end"]}
    for h in ("first_half", "second_half"):
        if facts.get(h):
            ds |= {facts[h]["start"], facts[h]["end"]}
    return {dt.date.fromisoformat(d) for d in ds}


def ungrounded(text, facts):
    """Return the numbers and dates in `text` that are not in the facts."""
    bad = []
    # Names and ids can contain digits ("Provider 00007 Clinic"); they are not figures, so take them out
    # first. Without this, the first version of this check blocked every summary (a false positive).
    for name in (facts.get("provider_name"), facts.get("provider_id")):
        if name:
            text = text.replace(name, " ")
    okd = allowed_dates(facts)
    for m in DATE_RE.finditer(text):
        try:
            d = dt.datetime.strptime("%s %s %s" % (m.group(1), m.group(2), m.group(3)), "%d %b %Y").date()
        except ValueError:
            d = None
        if d not in okd:
            bad.append(m.group(0))
    rest = DATE_RE.sub(" ", text)
    ok = allowed_numbers(facts)
    for m in NUMBER_RE.finditer(rest):
        v = _num(m.group(0))
        if v is not None and v not in ok:
            bad.append(m.group(0))
    return bad


def phi_found(text, known_names=()):
    hits = MEMBER_ID_RE.findall(text) + [m.group(0) for m in ISO_DATE_RE.finditer(text)]
    if re.search(r"\bborn\b|\bdate of birth\b", text, re.I):
        hits.append("date of birth")
    lower = text.lower()
    hits += [n for n in known_names if n.lower() in lower]
    return hits


def prohibited(text):
    return [label for pattern, label in PROHIBITED if re.search(pattern, text, re.I)]


def check_output(text, facts, known_names=(), max_chars=2400):
    """Return a list of guardrail events; any event means the answer is blocked."""
    events = []
    if not text or not text.strip():
        events.append({"check": "empty_output"})
        return events
    if len(text) > max_chars:
        events.append({"check": "too_long", "chars": len(text)})
    bad = ungrounded(text, facts)
    if bad:
        events.append({"check": "grounding", "ungrounded": bad[:10]})
    phi = phi_found(text, known_names)
    if phi:
        events.append({"check": "phi", "count": len(phi)})   # never log the PHI itself
    pro = prohibited(text)
    if pro:
        events.append({"check": "prohibited_content", "labels": pro})
    for e in events:
        e.update({"guardrail": "output", "action": "blocked"})
    return events
