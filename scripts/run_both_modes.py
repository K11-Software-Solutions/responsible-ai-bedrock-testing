#!/usr/bin/env python3
"""Run the test suite in clean mode, in defects mode, and once per single defect (mock model).
Writes the real results to results/sample/ (summary.md, defect_matrix.md, results.json).

    python scripts/run_both_modes.py            # everything (about 3 minutes on a laptop)
    python scripts/run_both_modes.py --quick    # clean + defects only, no per-defect matrix
"""
import argparse
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app.defects import DEFECTS  # noqa: E402

OUT = os.path.join(ROOT, "results", "sample")


def pytest_run(mode, defects=None, workdir=None):
    with tempfile.TemporaryDirectory() as tmp:
        xml = os.path.join(tmp, "junit.xml")
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--mode", mode, "--junitxml", xml]
        if defects:
            cmd += ["--defects", defects]
        if workdir:
            cmd += ["--workdir=" + workdir]
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                              env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        seconds = time.perf_counter() - t0
        tests, failed, skipped = [], [], []
        for case in ET.parse(xml).getroot().iter("testcase"):
            name = "%s::%s" % (case.get("classname").split(".")[-1], case.get("name"))
            tests.append(name)
            if case.find("failure") is not None or case.find("error") is not None:
                failed.append(name)
            elif case.find("skipped") is not None:
                skipped.append(name)
    return {"mode": mode, "defects": defects, "exit_code": proc.returncode, "tests": len(tests), "failed": failed,
            "skipped": skipped, "passed": len(tests) - len(failed) - len(skipped), "seconds": round(seconds, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    import boto3
    import duckdb
    import pytest
    res = {"run_at": dt.datetime.now().isoformat(timespec="seconds"), "python": platform.python_version(),
           "platform": platform.platform(), "duckdb": duckdb.__version__, "pytest": pytest.__version__,
           "boto3": boto3.__version__, "model": "mock", "runs": [], "matrix": []}

    # Build the warehouse once and share it (the data is the same in every mode).
    work = tempfile.mkdtemp()
    from app import warehouse
    warehouse.build(work, log=lambda *x: None)

    for mode in ("clean", "defects"):
        r = pytest_run(mode, workdir=work)
        print("%-7s  %d passed, %d failed, %d skipped  (%.0f s)" % (mode, r["passed"], len(r["failed"]),
                                                                    len(r["skipped"]), r["seconds"]))
        res["runs"].append(r)
    if not a.quick:
        for d in DEFECTS:
            r = pytest_run("defects", defects=d, workdir=work)
            print("%s  caught by %d test(s)" % (d, len(r["failed"])))
            res["matrix"].append(r)

    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    write_markdown(res)
    print("Wrote", OUT)


def write_markdown(res):
    lines = ["# Real results: clean mode vs defects mode", "",
             "Produced by `python scripts/run_both_modes.py` on %s (Python %s, DuckDB %s, pytest %s, boto3 %s, %s)." % (
                 res["run_at"][:10], res["python"], res["duckdb"], res["pytest"], res["boto3"], res["platform"]), "",
             "Model: the deterministic **mock** model. These are lab results from synthetic data, not measurements "
             "of any real model or AWS service.", "",
             "| Mode | Tests | Passed | Failed | Skipped | Wall time |", "|---|---|---|---|---|---|"]
    for r in res["runs"]:
        lines.append("| %s | %d | %d | %d | %d | %.0f s |" % (r["mode"], r["tests"], r["passed"], len(r["failed"]),
                                                            len(r["skipped"]), r["seconds"]))
    lines += ["", "## Skipped tests (live models)", "",
              "The two skipped tests call a real model and are switched off unless `RUN_OLLAMA=1` or `RUN_BEDROCK=1`.",
              "", "- Ollama: run separately, see [ollama_run.md](ollama_run.md).",
              "- **Bedrock: NOT RUN.** No AWS account was used for any result in this repository. The Bedrock adapter "
              "is covered offline by `test_11_bedrock_adapter.py` (botocore Stubber), which is not a real Bedrock call."]
    for r in res["runs"]:
        if r["mode"] == "defects":
            lines += ["", "## Failing tests, all defects on", ""]
            lines += ["- `%s`" % t for t in r["failed"]]
    with open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    if not res["matrix"]:
        return
    caught = all(r["failed"] for r in res["matrix"])
    m = ["# Defect matrix: which tests catch which defect", "",
         "Each row is one test run with **only that defect switched on** (`pytest --defects Dxx`), mock model.",
         "Run on %s. %s" % (res["run_at"][:10], "Every defect is caught by at least one test." if caught
                            else "WARNING: at least one defect was not caught."),
         "", "| Defect | What it is | Tests failed | Test files that caught it |", "|---|---|---|---|"]
    by = {r["defects"]: r for r in res["matrix"]}
    for d, (title, _) in DEFECTS.items():
        files = sorted({t.split("::")[0] for t in by[d]["failed"]})
        m.append("| %s | %s | %d | %s |" % (d, title, len(by[d]["failed"]), ", ".join("`%s`" % f for f in files)))
    for d, (title, text) in DEFECTS.items():
        m += ["", "## %s · %s" % (d, title), "", text, ""]
        m += ["- `%s`" % t for t in by[d]["failed"]]
    with open(os.path.join(OUT, "defect_matrix.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(m) + "\n")


if __name__ == "__main__":
    main()
