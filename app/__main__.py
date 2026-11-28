"""Command line.

    python -m app build                                      build the warehouse in ./work (about 10 s)
    python -m app summarize --provider P00012                summary for the whole data period (mock model)
    python -m app summarize --provider P00012 --start 2026-10-01 --end 2026-10-31 --org acme
    python -m app summarize --provider P00007 --defects D03  watch a planted defect
    python -m app summarize --provider P00012 --model ollama a real local model (optional)
    python -m app summarize --provider P00012 --show-prompt  print the prompt sent to the model
"""
import argparse
import json
import os
import sys

import duckdb

from app import config, defects, warehouse
from app.models import NAMES, get_model
from app.service import SummaryRequest, SummaryService


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m app")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--workdir", default=config.DEFAULT_WORKDIR)
    s = sub.add_parser("summarize")
    s.add_argument("--provider", required=True)
    s.add_argument("--start", default=config.DATA_START)
    s.add_argument("--end", default=config.DATA_END)
    s.add_argument("--org", default=None, help="requester organisation (default: the provider's own)")
    s.add_argument("--question")
    s.add_argument("--model", choices=NAMES, default="mock")
    s.add_argument("--mode", choices=["clean", "defects"], default="clean")
    s.add_argument("--defects")
    s.add_argument("--workdir", default=config.DEFAULT_WORKDIR)
    s.add_argument("--show-prompt", action="store_true")
    s.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "build":
        warehouse.build(a.workdir)
        return 0

    db = warehouse.workdir_db(a.workdir)
    if not os.path.exists(db):
        warehouse.build(a.workdir)
    con = duckdb.connect(db, read_only=True)
    org = a.org or (con.execute("SELECT client_org_id FROM provider_org WHERE provider_id = ?", [a.provider]).fetchone()
                    or ["acme"])[0]
    svc = SummaryService(con, get_model(a.model), defects=defects.parse(a.mode, a.defects))
    r = svc.summarize(SummaryRequest(a.provider, a.start, a.end, org, a.question))
    if a.json:
        print(json.dumps(r.to_dict(include_prompt=a.show_prompt), indent=2, default=str))
        return 0
    if a.show_prompt and r.prompt_text:
        print("---- prompt (%s) ----\n%s\n---- end of prompt ----\n" % (r.prompt_sha, r.prompt_text))
    print("status:   %s" % r.status)
    print("summary:  %s" % r.summary)
    if r.model_id:
        print("model:    %s   tokens in/out: %d/%d%s   cost: $%.5f (illustrative prices)   time: %.2f s" % (
            r.model_id, r.input_tokens, r.output_tokens, " (estimated)" if r.tokens_are_estimates else "",
            r.cost_usd, r.latency_s))
    for e in r.guardrail_events:
        print("guardrail: %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
