#!/usr/bin/env python3
"""Record evals/baseline.json: the fingerprints and scores of the current prompt, model and data.

Run this ONLY after a deliberate change (new prompt version, new model, new data) has been evaluated
and approved. The regression tests (tests/test_09_regression.py) fail whenever the prompt template,
the model id, the data or a golden prompt differs from this file, or when a score drops below it.

    python scripts/update_baseline.py                 # mock model, clean mode
"""
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import duckdb  # noqa: E402

from app import prompt, warehouse  # noqa: E402
from app.models import get_model  # noqa: E402
from app.service import SummaryRequest, SummaryService  # noqa: E402
from tests import scoring  # noqa: E402


def main():
    work = tempfile.mkdtemp()
    warehouse.build(work, log=lambda *a: None)
    con = duckdb.connect(warehouse.workdir_db(work), read_only=True)
    model = get_model("mock")
    svc = SummaryService(con, model)
    cases = json.load(open(os.path.join(ROOT, "evals", "golden_set.json"), encoding="utf-8"))["cases"]
    results = {c["id"]: svc.summarize(SummaryRequest(c["provider_id"], c["start"], c["end"], c["org"]))
               for c in cases}
    per_case, rates = scoring.score_all(con, cases, results)
    base = {
        "recorded_on": dt.date.today().isoformat(),
        "note": "Approved baseline. Change only after the new prompt, model or data has been evaluated.",
        "template_version": prompt.TEMPLATE_VERSION,
        "template_sha": prompt.template_sha(),
        "model_id": model.model_id,
        "data_fingerprint": warehouse.data_fingerprint(con),
        "scores": rates,
        "cases": {cid: {"status": r.status, "prompt_sha": r.prompt_sha,
                        "facts": {k: v for k, v in (r.facts or {}).items()}}
                  for cid, r in results.items()},
    }
    path = os.path.join(ROOT, "evals", "baseline.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(base, f, indent=1, sort_keys=True, default=str)
        f.write("\n")
    print("Wrote %s  scores=%s" % (path, rates))


if __name__ == "__main__":
    main()
