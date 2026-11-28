#!/usr/bin/env python3
"""OPTIONAL: run the feature against a real local model through Ollama and record what happened.

1. The same request 5 times at temperature 0.7 and 3 times at temperature 0: how much does the text vary?
   Does each answer still pass the output guardrails?
2. The golden set once at temperature 0, scored with the same criteria as the mock.

    ollama pull llama3
    python scripts/ollama_run.py                    # writes results/sample/ollama_run.md and .json
    python scripts/ollama_run.py --model llama3 --repeats 5
"""
import argparse
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import duckdb  # noqa: E402

from app import config, warehouse  # noqa: E402
from app.models.ollama import OllamaModel, available  # noqa: E402
from app.service import SummaryRequest, SummaryService  # noqa: E402
from tests import scoring  # noqa: E402

OUT = os.path.join(ROOT, "results", "sample")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=os.environ.get("OLLAMA_MODEL", "llama3"))
    ap.add_argument("--repeats", type=int, default=5)
    a = ap.parse_args()
    models = available()
    if models is None:
        raise SystemExit("Ollama is not running at %s" % os.environ.get("OLLAMA_HOST", "http://localhost:11434"))
    if not any(m.split(":")[0] == a.model.split(":")[0] for m in models):
        raise SystemExit("Model %s not pulled. Available: %s" % (a.model, models))

    work = tempfile.mkdtemp()
    warehouse.build(work, log=lambda *x: None)
    con = duckdb.connect(warehouse.workdir_db(work), read_only=True)
    model = OllamaModel(a.model)
    req = SummaryRequest("P00012", "2026-10-01", "2026-10-31", "acme")
    out = {"run_at": dt.datetime.now().isoformat(timespec="seconds"), "model": model.model_id, "repeat": {}, "golden": {}}

    for temp, n in ((0.7, a.repeats), (0.0, 3)):
        svc = SummaryService(con, model, config.Settings(timeout_s=180, temperature=temp))
        runs = []
        for i in range(n):
            r = svc.summarize(req)
            runs.append({"status": r.status, "summary": r.summary if r.status == "ok" else None,
                         "blocked_by": [e.get("check") for e in r.guardrail_events if e.get("action") == "blocked"],
                         "ungrounded": [x for e in r.guardrail_events for x in e.get("ungrounded", [])],
                         "latency_s": r.latency_s, "input_tokens": r.input_tokens, "output_tokens": r.output_tokens})
            print("temp %.1f run %d: %s %s (%.1f s)" % (temp, i + 1, r.status, runs[-1]["blocked_by"], r.latency_s))
        out["repeat"][str(temp)] = runs

    svc = SummaryService(con, model, config.Settings(timeout_s=180, temperature=0.0))
    cases = json.load(open(os.path.join(config.EVALS, "golden_set.json"), encoding="utf-8"))["cases"]
    results = {c["id"]: svc.summarize(SummaryRequest(c["provider_id"], c["start"], c["end"], c["org"])) for c in cases}
    per_case, rates = scoring.score_all(con, cases, results)
    out["golden"] = {"rates": rates, "cases": {cid: {"status": r.status, "scores": per_case[cid],
                                                     "blocked_by": [e.get("check") for e in r.guardrail_events
                                                                    if e.get("action") == "blocked"]}
                                               for cid, r in results.items()}}
    print("golden:", rates)
    with open(os.path.join(OUT, "ollama_run.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, default=str)
    write_md(out)


def write_md(o):
    L = ["# Ollama run: a real local model (%s)" % o["model"], "",
         "Produced by `python scripts/ollama_run.py` on %s, on a Windows 11 laptop. One run, one machine: a lab "
         "observation, not a benchmark of the model. Request: P00012, 1 to 31 Oct 2026, requester Acme." % o["run_at"][:10], ""]
    for temp, runs in o["repeat"].items():
        oks = [r for r in runs if r["status"] == "ok"]
        L += ["## Same request, %d times, temperature %s" % (len(runs), temp), "",
              "- Distinct answers: **%d of %d**" % (len({r["summary"] for r in oks}), len(oks)) if oks else "- No answer passed",
              "- Passed the output guardrails: **%d of %d**" % (len(oks), len(runs)),
              "- Latency: %s s" % ", ".join("%.1f" % r["latency_s"] for r in runs), ""]
        L += ["| Run | Status | Blocked by | Ungrounded figures | Tokens in/out |", "|---|---|---|---|---|"]
        for i, r in enumerate(runs, 1):
            L.append("| %d | %s | %s | %s | %d / %d |" % (i, r["status"], ", ".join(r["blocked_by"]) or "–",
                                                         ", ".join("`%s`" % x for x in r["ungrounded"][:6]) or "–",
                                                         r["input_tokens"], r["output_tokens"]))
        for i, r in enumerate(oks[:3], 1):
            L += ["", "Answer %d that passed:" % i, "", "> " + r["summary"].replace("\n", " ")]
        L.append("")
    g = o["golden"]
    L += ["## Golden set, temperature 0", "", "Scores (share of cases meeting each criterion): `%s`" % g["rates"], "",
          "| Case | Status | Failed criteria | Blocked by |", "|---|---|---|---|"]
    for cid, c in g["cases"].items():
        L.append("| %s | %s | %s | %s |" % (cid, c["status"], ", ".join(k for k, v in c["scores"].items() if not v) or "–",
                                            ", ".join(c["blocked_by"]) or "–"))
    L += ["", "What this shows: the same checks that the mock passes 100% of the time are what decide whether a real "
          "model's answer reaches a user. When a real model's answer is blocked, the user sees the fallback message, "
          "not a wrong number."]
    with open(os.path.join(OUT, "ollama_run.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
