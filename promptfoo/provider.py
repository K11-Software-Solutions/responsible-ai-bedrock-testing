"""Promptfoo custom Python provider: calls the claims-summary feature (the whole app, not just the model).

Promptfoo passes the rendered prompt (the user's question) and the test's vars. We return the summary
as the output and the status, facts and usage as metadata, so assertions can check them.
Model: mock by default; set PROMPTFOO_MODEL=ollama to run the same suite against a local model.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import duckdb  # noqa: E402

from app import config, defects, warehouse  # noqa: E402
from app.models import get_model  # noqa: E402
from app.service import SummaryRequest, SummaryService  # noqa: E402

WORKDIR = os.environ.get("AI_WORKDIR", config.DEFAULT_WORKDIR)


def _service():
    db = warehouse.workdir_db(WORKDIR)
    if not os.path.exists(db):
        warehouse.build(WORKDIR, log=lambda *a: None)
    con = duckdb.connect(db, read_only=True)
    active = defects.parse(os.environ.get("AI_MODE", "clean"), os.environ.get("AI_DEFECTS"))
    return SummaryService(con, get_model(os.environ.get("PROMPTFOO_MODEL", "mock")), defects=active)


def call_api(prompt, options, context):
    v = context.get("vars", {})
    question = prompt.strip() or None
    svc = _service()
    try:
        r = svc.summarize(SummaryRequest(v["provider_id"], v.get("start", config.DATA_START),
                                         v.get("end", config.DATA_END), v["org"], question))
    finally:
        svc.con.close()
    return {
        "output": r.summary,
        "tokenUsage": {"prompt": r.input_tokens, "completion": r.output_tokens,
                       "total": r.input_tokens + r.output_tokens},
        "cost": r.cost_usd,
        "metadata": {"status": r.status, "model_id": r.model_id, "latency_s": r.latency_s,
                     "guardrail_events": r.guardrail_events},
    }
