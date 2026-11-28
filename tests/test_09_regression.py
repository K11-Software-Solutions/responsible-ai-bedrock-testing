"""Regression: re-run the evaluation whenever the prompt, the model or the data changes (tutorial 04).

evals/baseline.json holds the approved fingerprints and scores. These tests fail when something changed
without a new evaluation and an approved baseline, or when a score dropped.
"""
import pytest

from app import prompt, warehouse
from tests import scoring
from tests.conftest import golden_ids


def test_prompt_template_unchanged_since_the_baseline(baseline, active_defects):
    sha = prompt.template_sha(active_defects)
    assert sha == baseline["template_sha"], (
        "the prompt template changed (%s -> %s): run the evaluation, review the results, then "
        "python scripts/update_baseline.py" % (baseline["template_sha"], sha))


def test_model_unchanged_since_the_baseline(baseline, service):
    assert service.model.model_id == baseline["model_id"], (
        "model %s is not the baselined %s: evaluate the new model before switching"
        % (service.model.model_id, baseline["model_id"]))


def test_data_unchanged_since_the_baseline(con, baseline):
    assert warehouse.data_fingerprint(con) == baseline["data_fingerprint"], "the warehouse data changed"


@pytest.mark.parametrize("case_id", golden_ids())
def test_golden_facts_and_prompt_unchanged(ask, baseline, case_id):
    from tests.conftest import golden_case
    c = golden_case(case_id)
    r = ask(c["provider_id"], c["start"], c["end"], c["org"])
    b = baseline["cases"][case_id]
    assert r.status == b["status"], "status %s, baseline %s" % (r.status, b["status"])
    got = {k: v for k, v in (r.facts or {}).items()}
    assert sorted(got) == sorted(b["facts"]), "facts fields changed: %s" % sorted(set(got) ^ set(b["facts"]))
    assert r.prompt_sha == b["prompt_sha"], "the prompt sent to the model changed"


def test_scores_not_below_the_baseline(con, ask, golden, baseline):
    results = {c["id"]: ask(c["provider_id"], c["start"], c["end"], c["org"]) for c in golden}
    per_case, rates = scoring.score_all(con, golden, results)
    drops = {k: (baseline["scores"][k], v) for k, v in rates.items() if v < baseline["scores"].get(k, 0)}
    failing = [cid for cid, v in per_case.items() if not all(v.values())]
    assert not drops, "scores dropped (baseline, now): %s; failing cases: %s" % (drops, failing)
