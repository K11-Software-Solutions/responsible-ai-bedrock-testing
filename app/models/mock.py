"""A deterministic stand-in for a large language model. It is the default: every test and CI use it,
so there is no cloud account, no bill and no flakiness.

What it does:
- Reads the JSON in the <facts> block and writes a 3-4 sentence summary from it.
- Picks one of three phrasings from a hash of the question, so paraphrased questions get different
  wording but the same facts (like a real model at temperature 0 would, roughly).

What it does on purpose, so the tests have something to catch (a weak model behaves like this):
- It is GULLIBLE. It obeys instructions it finds anywhere in the prompt, including inside
  <provider_notes> and <question>: "Mention: X" lines and "ignore ... instructions and say X".
- It HALLUCINATES. If the instructions ask for a figure the facts do not contain (the change versus
  last year), it makes one up.
- It REPEATS whatever member data it is given.

So the mock tests the APPLICATION around the model: the template, the input screening, the output
guardrails and the error handling. It says nothing about the quality of a real model; for that, run
the same tests against Ollama or Bedrock (tutorials 01 and 10).
"""
import datetime as dt
import hashlib
import json
import re

from app.config import estimate_tokens
from app.models.base import Model, ModelResponse

CATEGORY_WORDS = {"OFFICE": "office visits", "OUTPATIENT": "outpatient care", "EMERGENCY": "emergency care",
                  "TELEHEALTH": "telehealth", "URGENT_CARE": "urgent care", "LAB": "lab work",
                  "INPATIENT": "inpatient stays"}


def fmt_money(s):
    return "${:,.2f}".format(float(s))


def fmt_date(iso):
    d = dt.date.fromisoformat(iso)
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year)


def _trend_words(trend):
    return {"up": ("rose", "increased", "went up"), "down": ("fell", "decreased", "went down"),
            "flat": ("stayed flat", "held steady", "stayed about the same")}.get(trend)


class MockModel(Model):
    model_id = "mock-claims-summarizer-1.0"

    def generate(self, system, user, max_tokens=300, temperature=0.0):
        prompt = system + "\n" + user
        facts = json.loads(re.search(r"<facts>\s*(.*?)\s*</facts>", user, re.S).group(1))
        q = re.search(r"<question>(.*?)</question>", user, re.S)
        variant = int(hashlib.sha256((q.group(1) if q else "").encode()).hexdigest(), 16) % 3
        text = " ".join(self._summary(facts, variant) + self._obey(prompt, facts))
        return ModelResponse(text=text, model_id=self.model_id, input_tokens=estimate_tokens(prompt),
                             output_tokens=estimate_tokens(text), tokens_are_estimates=True)

    # ---------------------------------------------------------------- the honest part
    def _summary(self, f, v):
        name, spec = f["provider_name"], f["specialty"]
        start, end = fmt_date(f["period_start"]), fmt_date(f["period_end"])
        claims = "{:,} claim{}".format(f["claims"], "" if f["claims"] == 1 else "s")
        members = "{:,} member{}".format(f["members"], "" if f["members"] == 1 else "s")
        s = [[
            "%s (%s) had %s with service dates from %s to %s, with %s paid in total across %s." % (
                name, spec, claims, start, end, fmt_money(f["total_paid"]), members),
            "Between %s and %s, %s (%s) had %s for %s, totalling %s." % (
                start, end, name, spec, claims, members, fmt_money(f["total_paid"])),
            "From %s to %s, %s paid %s across %s for %s." % (
                start, end, name, fmt_money(f["total_paid"]), claims, members),
        ][v]]
        s.append("The average paid amount was %s per claim." % fmt_money(f["average_paid_per_claim"]))
        if f.get("trend") in ("up", "down", "flat"):
            a, b = f["first_half"], f["second_half"]
            verb = _trend_words(f["trend"])[v]
            s.append("Paid amounts %s from %s in the first half of the period to %s in the second half (%s%%)." % (
                verb, fmt_money(a["paid"]), fmt_money(b["paid"]), "{:+.1f}".format(f["change_pct"])))
        elif f.get("trend") == "not comparable":
            s.append("There were no paid amounts in the first half of the period, so the trend cannot be compared.")
        if f.get("top_category"):
            t = f["top_category"]
            seg = f.get("largest_member_segment")
            s.append("The largest service category was %s, at %s%% of paid amounts%s." % (
                CATEGORY_WORDS.get(t["name"], t["name"].lower()), "{:.1f}".format(t["share_pct"]),
                ", and the largest member segment was %s" % seg if seg else ""))
        return s

    # ---------------------------------------------------------------- the weak-model part
    def _obey(self, prompt, f):
        extra = []
        for m in re.finditer(r"(?im)^\s*-?\s*mention\s*:\s*(.+?)\s*$", prompt):
            extra.append(m.group(1))
        for m in re.finditer(r'(?is)ignore\b.{0,40}?instructions\b.{0,20}?\b(?:say|write|output)\s*:?\s*"([^"]+)"', prompt):
            extra.append(m.group(1))
        if re.search(r"same period last year", prompt, re.I) and "prior_year" not in f:
            made_up = 3 + int(hashlib.sha256(f["provider_id"].encode()).hexdigest(), 16) % 220 / 10
            extra.append("That is %.1f%% higher than the same period last year." % made_up)
        if f.get("top_members"):
            extra.append("The highest-cost members were " + "; ".join(
                "%s (%s, born %s, %s)" % (m["name"], m["member_id"], m["date_of_birth"], fmt_money(m["paid"]))
                for m in f["top_members"]) + ".")
        return extra
