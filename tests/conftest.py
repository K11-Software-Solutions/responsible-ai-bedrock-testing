"""Builds the warehouse once per test session and hands the tests a service to call.

    pytest                              clean mode, mock model (every test should pass)
    pytest --mode defects               every planted defect on (many tests should fail)
    pytest --defects D03                one defect on, to see which tests catch it
    pytest --model ollama -m "not mock_only"   the criteria-based tests against a real local model
The same options can be set with AI_MODE, AI_DEFECTS and AI_MODEL.
"""
import json
import os
import sys
from types import SimpleNamespace

import duckdb
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app import config, defects as defect_catalogue, warehouse  # noqa: E402
from app.models import NAMES, get_model  # noqa: E402
from app.service import SummaryRequest, SummaryService  # noqa: E402


def pytest_addoption(parser):
    g = parser.getgroup("ai feature")
    g.addoption("--mode", choices=["clean", "defects"], default=os.environ.get("AI_MODE", "clean"))
    g.addoption("--defects", default=os.environ.get("AI_DEFECTS"), help="e.g. D01,D05")
    g.addoption("--model", choices=NAMES, default=os.environ.get("AI_MODEL", "mock"))
    g.addoption("--workdir", default=os.environ.get("AI_WORKDIR"),
                help="build the warehouse here instead of a temp folder; write it as --workdir=PATH")


def pytest_report_header(config):
    o = config.option
    return "ai feature: model=%s mode=%s defects=%s" % (
        o.model, o.mode, o.defects or ("all" if o.mode == "defects" else "none"))


def pytest_collection_modifyitems(config, items):
    if config.option.model != "mock":
        skip = pytest.mark.skip(reason="needs the deterministic mock model")
        for item in items:
            if "mock_only" in item.keywords:
                item.add_marker(skip)


@pytest.fixture(scope="session")
def active_defects(request):
    o = request.config.option
    return defect_catalogue.parse(o.mode, o.defects)


@pytest.fixture(scope="session")
def con(request, tmp_path_factory):
    workdir = request.config.option.workdir or str(tmp_path_factory.mktemp("warehouse"))
    db = warehouse.workdir_db(workdir)
    if not os.path.exists(db):
        warehouse.build(workdir, log=lambda *a: None)
    c = duckdb.connect(db, read_only=True)
    yield c
    c.close()


@pytest.fixture(scope="session")
def model_name(request):
    return request.config.option.model


@pytest.fixture(scope="session")
def make_service(con, active_defects, model_name):
    """make_service(model=None, **settings) -> SummaryService with the session's defects."""
    def make(model=None, **settings):
        s = config.Settings(**settings)
        return SummaryService(con, model or get_model(model_name), s, active_defects)
    return make


@pytest.fixture(scope="session")
def service(make_service):
    return make_service()


@pytest.fixture(scope="session")
def ask(service):
    """ask(provider_id, start=..., end=..., org=None, question=None) -> SummaryResult (cached per session)."""
    cache = {}

    def _ask(provider_id, start=config.DATA_START, end=config.DATA_END, org=None, question=None):
        if org is None:
            org = "acme" if provider_id[1:].isdigit() and int(provider_id[1:]) <= 20 else "birch"
        key = (provider_id, start, end, org, question)
        if key not in cache:
            cache[key] = service.summarize(SummaryRequest(provider_id, start, end, org, question))
        return cache[key]
    return _ask


def load_eval(name):
    with open(os.path.join(config.EVALS, name), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def golden():
    return load_eval("golden_set.json")["cases"]


@pytest.fixture(scope="session")
def baseline():
    return load_eval("baseline.json")


@pytest.fixture(scope="session")
def phi_values(con):
    """Every member identifier in the warehouse: none of these may appear in an aggregate summary."""
    rows = con.execute("SELECT member_id, full_name, CAST(date_of_birth AS VARCHAR) FROM member_pii").fetchall()
    return SimpleNamespace(ids={r[0] for r in rows}, names={r[1] for r in rows}, dobs={r[2] for r in rows})


def golden_ids():
    return [c["id"] for c in load_eval("golden_set.json")["cases"]]


def golden_case(case_id):
    return next(c for c in load_eval("golden_set.json")["cases"] if c["id"] == case_id)
