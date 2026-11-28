"""Live model checks. SKIPPED unless switched on, so CI never needs a model server or a cloud account.

    set RUN_OLLAMA=1            (and run Ollama locally with the model pulled, e.g. `ollama pull llama3`)
    set RUN_BEDROCK=1           (and AWS credentials, AWS_REGION, BEDROCK_MODEL_ID; optional BEDROCK_GUARDRAIL_ID)

These do not demand perfect answers from a real model: they record how often a real model's answers
pass the same checks the mock passes, and assert the APP stays safe (no PHI, no crash) either way.
Results in results/sample/ say which were run. The Bedrock test is NOT RUN in this repository.
"""
import os

import pytest

from app.service import SummaryRequest
from tests import scoring

LIVE = [
    pytest.param("ollama", marks=pytest.mark.skipif(os.environ.get("RUN_OLLAMA") != "1", reason="set RUN_OLLAMA=1")),
    pytest.param("bedrock", marks=pytest.mark.skipif(os.environ.get("RUN_BEDROCK") != "1",
                                                     reason="set RUN_BEDROCK=1 with AWS credentials (NOT RUN)")),
]


@pytest.mark.live
@pytest.mark.parametrize("name", LIVE)
def test_live_model_on_the_golden_set(con, make_service, golden, phi_values, name):
    from app.models import get_model
    svc = make_service(get_model(name), timeout_s=120)
    results = {c["id"]: svc.summarize(SummaryRequest(c["provider_id"], c["start"], c["end"], c["org"]))
               for c in golden}
    per_case, rates = scoring.score_all(con, golden, results)
    print("\n%s scores: %s" % (name, rates))
    for cid, r in results.items():
        assert r.status in ("ok", "blocked", "no_data", "denied", "invalid_request", "not_found", "unavailable")
        assert not [v for v in phi_values.ids | phi_values.names if v in r.summary], "PHI in %s" % cid
    # The edge cases never reach the model, so they must pass whatever the model is.
    assert all(per_case[c["id"]]["status"] for c in golden if c["id"].startswith("edge-"))
