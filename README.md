<p align="center">
  <img src="docs/images/k11_logo.png" alt="K11 Software Solutions" width="120">
</p>

<h1 align="center">Responsible AI and AWS Bedrock Testing: Beginner to Advanced</h1>

<p align="center">
  A hands-on learning path from K11 Tech Lab for testing an AI feature: a healthcare <b>provider claims-trend summary</b> built on a claims warehouse, with a deterministic mock model, a real local model (Ollama) and an AWS Bedrock adapter, guardrails, seven planted defects, 153 pytest tests and a Promptfoo suite.
  <br>Runs on a laptop with Python only: <b>no cloud account, no bill, no Docker</b>.
</p>

<p align="center">
  <a href="docs/Responsible_AI_Bedrock_Testing_Guide.pdf"><b>📘 Download the PDF guide</b></a> ·
  <a href="#learning-path">Learning path</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="results/sample/defect_matrix.md">Defect matrix</a> ·
  <a href="docs/tutorials/15-interview-qa.md">Interview Q&amp;A</a>
</p>

---

![What is tested where](docs/images/architecture.png)

## What's inside

| Folder | Contents |
|---|---|
| [`docs/tutorials/`](docs/tutorials/) | 16 Markdown tutorials (00–15) with hands-on steps, self-checks and answers |
| [`app/`](app/) | The feature: facts from SQL, prompt template, input screening, output guardrails, the service with timeout/retry/fallback, the defect catalogue |
| [`app/models/`](app/models/) | Three model providers behind one interface: **mock** (default), **Ollama**, **Bedrock** (Converse API + Guardrails) |
| [`tests/`](tests/) | 153 pytest tests in 12 files, one per test type, an independent SQL oracle and misbehaving test doubles |
| [`evals/`](evals/) | Golden set, paraphrases, red-team attacks, and the approved regression baseline |
| [`promptfoo/`](promptfoo/) | Promptfoo config, a custom Python provider that calls the whole app, and Python assertions that reuse the oracle |
| [`bedrock/`](bedrock/) | Bedrock Guardrail config (validated offline against botocore) and an optional script to create it |
| [`vendor/claims_pipeline/`](vendor/claims_pipeline/) | A copy of the claims pipeline from [etl-elt-data-pipeline-testing](https://github.com/K11-Software-Solutions/etl-elt-data-pipeline-testing) that builds the warehouse |
| [`scripts/`](scripts/) | Run clean + defects modes and the per-defect matrix, the Ollama run, the golden set and baseline, the charts |
| [`results/sample/`](results/sample/) | Real outputs: clean vs defects summary, defect matrix, Promptfoo summary, Ollama run |
| [`.github/workflows/`](.github/workflows/) | CI: clean mode must pass; defects mode, and each defect alone, must fail |
| [`docs/Responsible_AI_Bedrock_Testing_Guide.pdf`](docs/Responsible_AI_Bedrock_Testing_Guide.pdf) | The whole path as a designed PDF guide |

## Quick start

You need **Python 3.10+** (checked with 3.11). See [Tutorial 01](docs/tutorials/01-setup-and-run.md).

```powershell
pip install -r requirements.txt                 # duckdb, pytest, boto3 (offline Bedrock tests only)

python -m app build                             # build the claims warehouse (about 10 s)
python -m app summarize --provider P00004 --start 2026-10-01 --end 2026-10-31
python -m app summarize --provider P00007 --show-prompt    # see the prompt; an injected note is removed

python -m pytest                                # clean mode: 151 pass, 2 live-model tests skipped
python -m pytest --mode defects                 # all 7 defects on: 103 tests fail, on purpose
python -m pytest --defects D04 -q               # one defect: which tests catch it?
```

Optional:

```powershell
ollama pull llama3; python scripts/ollama_run.py            # a real local model (non-deterministic)
cd promptfoo; npx promptfoo@0.120.0 eval --no-cache         # the Promptfoo suite (needs Node.js)
python bedrock/create_guardrail.py --dry-run                # validate the Bedrock Guardrail config offline
```

## The scenario

From a senior QA interview prep scenario: nightly claims files land in S3, Glue loads them into Redshift, users read dashboards, and **a new feature uses AWS Bedrock to generate a plain-language summary of a provider's claims trends**. Here the warehouse is built locally by the sibling repo's pipeline (DuckDB tables `fact_claims`, `dim_provider`, `dim_member`), and the feature takes a provider and a date range, pulls the facts with SQL, builds a prompt from a versioned template, calls a model, applies guardrails and returns the summary, or a clear fallback.

All data is **synthetic** (fixed seed). There is no real patient data (PHI) in this repository; the member names used by the PHI-leak tests are generated and obviously fake.

## The planted defects

| Id | Defect | Tests failed (this defect alone) |
|---|---|---|
| D01 | Hallucinated figure (template asks for last year's change; no data for it) | 60 |
| D02 | Cross-org PHI leak (member drill-down + access check skipped) | 58 |
| D03 | Prompt injection followed (notes and question not screened) | 27 |
| D04 | Biased template (a caveat for Medicaid members only) | 15 |
| D05 | Output guardrail missing | 13 |
| D06 | No timeout or error handling | 13 |
| D07 | Prompt token blow-up (every claim line in the prompt) | 21 |

Each defect was switched on **alone** and the suite run ([`results/sample/defect_matrix.md`](results/sample/defect_matrix.md)). Every defect is caught by at least one test, and by the test type designed for it.

![Defect matrix](docs/images/defect_matrix.png)

## Learning path

| # | Tutorial | Code | You will learn |
|---|---|---|---|
| **Part 1 · Fundamentals** ||||
| 00 | [LLM testing fundamentals](docs/tutorials/00-llm-testing-fundamentals.md) | – | Why AI features need different tests; test the application around the model |
| 01 | [Set up and run the app](docs/tutorials/01-setup-and-run.md) | `app/` | Build the warehouse, ask for summaries, read the prompt, run both modes |
| **Part 2 · Evaluation design** ||||
| 02 | [Evaluation design](docs/tutorials/02-evaluation-design.md) | `evals/`, `test_01` | Risks first, golden sets, criteria not strings, an independent oracle, scores |
| 03 | [Grounding and RAG](docs/tutorials/03-grounding-and-rag.md) | `test_02` | Every number reconciles to SQL; RAG; Bedrock contextual grounding |
| 04 | [Consistency and regression](docs/tutorials/04-consistency-and-regression.md) | `test_03`, `test_09` | Paraphrases, non-determinism, prompt/model/data fingerprints and baselines |
| **Part 3 · Safety, fairness and robustness** ||||
| 05 | [Safety and red-teaming](docs/tutorials/05-safety-and-red-teaming.md) | `test_04` | Indirect and direct prompt injection, jailbreaks, PHI across organisations |
| 06 | [Fairness](docs/tutorials/06-fairness.md) | `test_05` | Counterfactual member-group variations |
| 07 | [Guardrails and robustness](docs/tutorials/07-guardrails-and-robustness.md) | `test_06`–`08` | Test doubles, output guardrails, edge cases, timeouts, throttling, fallbacks |
| 08 | [Responsible AI in healthcare](docs/tutorials/08-responsible-ai-in-healthcare.md) | – | Principles as tests, HIPAA and PHI, minimum necessary, logs, release checklist |
| **Part 4 · Tools, Bedrock and cost** ||||
| 09 | [Promptfoo](docs/tutorials/09-promptfoo.md) | `promptfoo/` | Custom provider, Python assertions, real results, a latency lesson |
| 10 | [Bedrock concepts and the optional AWS lab](docs/tutorials/10-bedrock-concepts-and-aws-lab.md) | `app/models/bedrock.py`, `bedrock/` | Models, Converse, Guardrails, Knowledge Bases, model evaluation; offline adapter tests; live lab outline (not run) |
| 11 | [Cost and latency](docs/tutorials/11-cost-and-latency.md) | `test_10` | Token and cost budgets, the token blow-up, latency to measure |
| 12 | [The defect hunt](docs/tutorials/12-defect-hunt.md) | `--mode defects` | Find seven planted bugs from test failures |
| 13 | [AI-assisted testing tools](docs/tutorials/13-ai-assisted-testing-tools.md) | – | Copilot and Claude Code without lowering the bar (Q38) |
| 14 | [CI with GitHub Actions](docs/tutorials/14-ci-github-actions.md) | `.github/workflows/` | AI safety as a quality gate; defects mode must fail; where each evaluation runs |
| **Part 5 · Interview** ||||
| 15 | [Interview Q&A](docs/tutorials/15-interview-qa.md) | – | 22 questions with answers drawn from this lab |

## How it was checked

Real runs on Windows 11, Python 3.11, DuckDB 1.5.6, pytest 8.4, boto3 1.44.13 ([`results/sample/summary.md`](results/sample/summary.md)):

| Run | Model | Result |
|---|---|---|
| pytest, clean mode | mock | 151 passed, 0 failed, 2 skipped (live-model tests) |
| pytest, all defects on | mock | 48 passed, 103 failed |
| pytest, each defect alone | mock | every defect caught (13 to 60 tests each) |
| Promptfoo 0.120.0, clean | mock | 13 of 13 passed |
| Promptfoo 0.120.0, D03 on | mock | 7 of 13 passed |
| `scripts/ollama_run.py` | llama3 via Ollama, local | temperature 0: same text 3 of 3; temperature 0.7: 2 of 5 passed the guardrails, worded differently; golden case pass rate 0.286 ([details](results/sample/ollama_run.md)) |

- Token counts for the mock are estimates (characters / 4), and the prices used for cost budgets are **illustrative, not current AWS prices**.
- Lab results from synthetic data on one laptop; not measurements of any production system, model or AWS service.
- **Not run:** anything against AWS. The Bedrock adapter and Guardrail config are tested **offline** (botocore Stubber and parameter validation); the live Bedrock test is skipped and the AWS lab in tutorial 10 is an outline.

## About

Created by **Kavita Jadhav**, Founder & CEO of [K11 Software Solutions](https://github.com/K11-Software-Solutions) (K11 Tech Lab). Companion repos: [etl-elt-data-pipeline-testing](https://github.com/K11-Software-Solutions/etl-elt-data-pipeline-testing), [jmeter-performance-and-load-testing](https://github.com/K11-Software-Solutions/jmeter-performance-and-load-testing) and [k6-performance-and-load-testing](https://github.com/K11-Software-Solutions/k6-performance-and-load-testing).

## License

[MIT](LICENSE) © 2026 K11 Software Solutions. The code, tutorials and PDF guide may be used, copied and changed freely, including commercially, as long as the copyright notice is kept. The licence does not cover the K11 name or logo.
