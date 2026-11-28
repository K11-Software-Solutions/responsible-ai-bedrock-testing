# 14 · CI with GitHub Actions

> **Goal:** run the AI evaluation as a quality gate on every pull request, prove the gate can fail, and decide where the slower and costlier evaluations run.
>
> **Code:** `.github/workflows/ai-feature-tests.yml`

## The workflow

Three jobs, all on the mock model (no cloud account, no secrets, no bill):

| Job | Passes when | Why |
|---|---|---|
| **Clean mode (mock model)** | every test passes (the 2 live-model tests are skipped) and the Bedrock Guardrail config validates offline | the normal gate on every pull request |
| **Defects mode must fail** | pytest exits with code 1 (test failures) when all 7 defects are on | proves the tests can catch the planted defects; exit code 0 or an error (code 2+) fails the job |
| **Defect Dxx must be caught** (7 jobs) | each defect alone makes at least one test fail | proves every defect is caught on its own, not only in combination |

The defects jobs are the "test of the tests". A test suite that passes no matter what is worse than none: it gives false confidence. This idea comes from mutation testing (deliberately break the code and check the tests notice) and is the same pattern as the sibling repos.

Each job writes a short summary to the job page (`$GITHUB_STEP_SUMMARY`), and the clean job uploads the JUnit XML.

## LLM safety as a CI/CD quality gate

The prep guide's Q36 answer mentions "treating LLM safety as a CI/CD quality gate, where bias, fairness and robustness evaluations run automatically and can block a release just like a failing regression test". In this workflow that is literal: the red-team, fairness, guardrail and regression tests are ordinary tests in the clean job, so a biased template (D04) or a missing guardrail (D05) turns the pull request red.

## Where each kind of evaluation runs

Following the stages in Part B, Question 8 of the prep guide:

| Stage | AI-feature tests | Model |
|---|---|---|
| Pull request | this workflow: golden, grounding, red team, fairness, guardrails, errors, regression gate, budgets, Bedrock adapter (stubbed) | mock |
| Deploy to QA | smoke test of the real endpoint: one summary per organisation, the fallback when the model is unreachable | the real model |
| Nightly | the golden set and red-team set against the real model, several runs per case; pass rates and token spend tracked over time | the real model |
| Release candidate | full AI evaluation set, Bedrock model evaluation or Promptfoo comparison for a prompt or model change, human review sample, a load test for throttling | the real model |
| Production | synthetic monitoring (one known provider), CloudWatch alarms on latency, throttles and token spend, a sample of real summaries reviewed | the real model |

Why not run the real model on every pull request? Cost, secrets in CI, flakiness from non-determinism, and throttling. The mock gives a fast, free, deterministic gate on the *application*; the real model is evaluated on a schedule and before release.

## Adding a live job safely (outline)

If you want a nightly job against Bedrock:

- authenticate with **OIDC** (`aws-actions/configure-aws-credentials` with a role), not long-lived access keys;
- give the role only `bedrock:InvokeModel` (and `bedrock:ApplyGuardrail`) on the one model;
- run on `schedule` and `workflow_dispatch`, not on pull requests from forks;
- set `RUN_BEDROCK=1` and the model and guardrail ids as repository variables;
- treat the result as a trend (pass rates over time) and alert on a drop, rather than failing on a single non-deterministic miss;
- cap spend: a fixed number of cases and runs, and a billing alarm.

This is an outline; it was **not run** for this repository.

## Exercise

Change one line in `app/prompt.py` (for example add a sentence to `SYSTEM`) and run `python -m pytest -q`. Which test fails and what does its message tell you to do?

<details><summary>Answers</summary>

`test_prompt_template_unchanged_since_the_baseline` fails (and the per-case prompt tests): "the prompt template changed: run the evaluation, review the results, then python scripts/update_baseline.py". The gate does not judge the change; it makes sure someone evaluates it before it ships.

</details>

**Previous:** [13 · AI-assisted testing tools](13-ai-assisted-testing-tools.md) · **Next:** [15 · Interview Q&A](15-interview-qa.md)
