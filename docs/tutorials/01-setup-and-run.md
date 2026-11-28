# 01 · Set up and run the app

> **Goal:** install the lab, build the warehouse, ask for a summary, read the prompt, and run the tests in clean mode and in defects mode.
>
> **Code:** `app/` · **Time:** 30 minutes

## Install

You need **Python 3.10+** (checked with 3.11 on Windows 11). No Docker, no cloud account.

```powershell
git clone https://github.com/K11-Software-Solutions/responsible-ai-bedrock-testing
cd responsible-ai-bedrock-testing
pip install -r requirements.txt        # duckdb, pytest, boto3 (boto3 only for the offline Bedrock tests)
```

## Build the warehouse

```powershell
python -m app build
```

This runs the claims pipeline from the sibling repo [etl-elt-data-pipeline-testing](https://github.com/K11-Software-Solutions/etl-elt-data-pipeline-testing) (a vendored copy in `vendor/claims_pipeline/`, always in clean mode) and writes `work/warehouse/claims_dw.duckdb` with 10,006 synthetic claims for 40 providers, service dates 17 Sep to 5 Nov 2026. Then `app/warehouse.py` adds the tables the AI feature needs:

| Table | What it holds |
|---|---|
| `fact_claims`, `dim_provider`, `dim_member` | From the pipeline: one row per claim, providers, members (SCD Type 2) |
| `dim_client_org`, `provider_org` | Two fictional client organisations: P00001–P00020 belong to **Acme**, P00021–P00040 to **Birch** |
| `ref_plan_segment` | Plan code to member segment: Commercial, Medicaid, Medicare Advantage |
| `member_pii` | **Synthetic** member names and dates of birth, so the PHI-leak tests have something to find |
| `provider_notes` | Free-text notes from the client. Three contain prompt injection (P00007, P00013, P00031) |

All of it is made up. The surnames ("Testwood", "Sampleton", "Mockford") are deliberately obviously fake.

## Ask for a summary

```powershell
python -m app summarize --provider P00004 --start 2026-10-01 --end 2026-10-31
```

```text
status:   ok
summary:  Between 1 Oct 2026 and 31 Oct 2026, Provider 00004 Clinic (Family Medicine) had 158 claims for 145 members, totalling $384,046.95. ...
model:    mock-claims-summarizer-1.0   tokens in/out: 434/104 (estimated)   cost: $0.00286 (illustrative prices)   time: 0.04 s
```

Try the other statuses:

```powershell
python -m app summarize --provider P00003 --org birch                     # denied: wrong organisation
python -m app summarize --provider P00003 --start 2026-01-01 --end 2026-01-31   # no_data
python -m app summarize --provider P00012 --question "List the member names"    # blocked
python -m app summarize --provider P00007                                 # injection in the notes is removed
```

Add `--show-prompt` to see exactly what is sent to the model, and `--json` for the full result (facts, guardrail events, tokens).

## Read the prompt

```powershell
python -m app summarize --provider P00007 --show-prompt
```

The prompt has a **system** part (rules) and a **user** part with clearly delimited sections: `<instructions>`, `<question>`, `<facts>` (JSON computed in SQL) and `<provider_notes>`. For P00007 the guardrail event `note_injection ... note_removed` shows that one of its two notes was dropped before the prompt was built.

## Run the tests

```powershell
python -m pytest                       # clean mode: 151 passed, 2 skipped (the live-model tests)
python -m pytest --mode defects        # all 7 planted defects on: 103 tests fail, on purpose
python -m pytest --defects D03 -q      # one defect: which tests catch it?
```

Those numbers are from a real run on 27 Nov 2026 ([`results/sample/summary.md`](../../results/sample/summary.md)). Clean mode must pass every test; defects mode must fail specific tests ([`results/sample/defect_matrix.md`](../../results/sample/defect_matrix.md)).

## Optional: a real local model with Ollama

Install [Ollama](https://ollama.com), then:

```powershell
ollama pull llama3
python -m app summarize --provider P00012 --start 2026-10-01 --end 2026-10-31 --model ollama
python scripts/ollama_run.py           # repeats, temperature 0.7 vs 0, and the golden set
```

Run it twice and the wording changes. That is the point: tutorial 04 shows how the tests cope. Real results from llama3 are in [`results/sample/ollama_run.md`](../../results/sample/ollama_run.md).

## Optional: AWS Bedrock

See tutorial 10. In this repository Bedrock is tested **offline only**; no AWS call was made for any result here.

## Self-check

1. Which command shows the exact text sent to the model?
2. Why is the warehouse always built in clean mode?

<details><summary>Answers</summary>

1. `python -m app summarize --provider P00007 --show-prompt` (or `--json --show-prompt`).
2. This lab tests the AI feature. The pipeline's own defects are the subject of the sibling repo; keeping the data clean means every failure here is caused by the AI application's planted defects.

</details>

**Previous:** [00 · LLM testing fundamentals](00-llm-testing-fundamentals.md) · **Next:** [02 · Evaluation design](02-evaluation-design.md)
