# 00 · LLM testing fundamentals

> **Goal:** understand why testing a feature built on a large language model (LLM) is different from testing ordinary code, and what "testing the application around the model" means.
>
> **Code:** none yet · **Time:** 30 minutes

## The feature you will test

A healthcare analytics web app shows each client organisation its providers' claims. A new feature writes a **plain-language summary of a provider's claims trend**: an account manager picks a provider and a date range, and gets three or four sentences such as:

> Between 1 Oct 2026 and 31 Oct 2026, Provider 00004 Clinic (Family Medicine) had 158 claims for 145 members, totalling $384,046.95. The average paid amount was $2,430.68 per claim. Paid amounts increased from $181,074.18 in the first half of the period to $202,972.77 in the second half (+12.1%). The largest service category was office visits, at 33.0% of paid amounts, and the largest member segment was Commercial.

That sentence is real output from this lab (mock model, synthetic data). This is the scenario in Part B, Part 7 of the K11 Huron Senior QA prep guide: "a new feature uses AWS Bedrock to generate a plain-language summary of a provider's claims trends".

![What is tested where](../images/architecture.png)

## What changes when a model is involved

| Ordinary code | A feature with an LLM in it |
|---|---|
| Same input, same output | The same input can give different wording each time (non-determinism), unless temperature is 0, and even then it is not guaranteed across model versions |
| Assert `output == expected` | Assert **criteria**: the right figures, the right trend, nothing forbidden, the right tone |
| Bugs are in the code | Bugs can also be in the **prompt**, the **data** the prompt is built from, or the **model** itself |
| Inputs come from the user | The prompt also contains **data** (provider notes, documents), and data can carry instructions (prompt injection) |
| Cost per request is near zero | Every request costs money per token, and a careless prompt can cost ten times more |
| A slow dependency is unusual | Model calls take seconds, get throttled and time out; the app must have a fallback |

## Test the application, not just the model

You rarely control the model. You do control everything around it, and that is where most real defects are:

1. **Input handling:** validation, access control (who may ask about which provider), screening untrusted text.
2. **Facts:** the numbers sent to the model. In this lab they are computed in SQL, so they can be tested exactly. *Design rule: the app computes every number; the model only puts them into words.*
3. **The prompt template:** a versioned artefact, reviewed and tested like code.
4. **The model call:** timeout, retry on throttling, fallback, token limits.
5. **Output guardrails:** checks on the answer before a user sees it (grounding, PHI, prohibited content).
6. **Monitoring:** evaluation scores, cost and latency over time.

## The quality attributes you test

From Q35 and Q36 of the prep guide, mapped to the test files in this repo:

| Attribute | Question it answers | Test file |
|---|---|---|
| Accuracy (golden set) | Does it say the right thing for known cases? | `test_01_golden.py` |
| Grounding | Does every number match the warehouse? | `test_02_grounding.py` |
| Consistency | Same question, different words: same facts? | `test_03_consistency.py` |
| Safety | Injection, jailbreak, PHI leakage | `test_04_red_team.py` |
| Fairness | Same data, different member group: same summary? | `test_05_fairness.py` |
| Guardrails | Is a bad answer blocked? | `test_06_output_guardrails.py` |
| Robustness | Empty data, one claim, extreme values, bad input | `test_07_robustness.py` |
| Reliability | Slow model, throttling, errors | `test_08_timeouts_and_errors.py` |
| Regression | Did a prompt, model or data change slip through? | `test_09_regression.py` |
| Cost and latency | Within the token, cost and time budgets? | `test_10_cost_and_latency.py` |
| Integration | Is the Bedrock request right? | `test_11_bedrock_adapter.py` (offline) |

## Three model providers, one interface

| Provider | Deterministic? | Needs | Used for |
|---|---|---|---|
| **Mock** (default) | Yes | nothing | Every test and CI: no cloud, no bill, no flakiness |
| **Ollama** | No | Ollama on your laptop, a model such as `llama3` | Seeing real non-determinism; checking the criteria are fair to a real model |
| **AWS Bedrock** | No | an AWS account with model access | The real target. Optional; **not run** in this repository |

The mock is not a toy model of an LLM: it is a test tool. It writes a correct summary from the facts, and it is deliberately **gullible** (it obeys instructions hidden anywhere in the prompt) and **hallucinates** when asked for a figure it does not have. That makes it a fair stand-in for a weak model, so the tests check whether the *application* protects users even when the model misbehaves.

## Self-check

1. Why is `assert summary == "..."` a poor test for an LLM feature?
2. Name three places outside the model where a defect can make the summary wrong.
3. Why does this lab compute the percentage change in SQL instead of asking the model?

<details><summary>Answers</summary>

1. The same correct answer can be worded many ways, so exact-match tests fail on correct output (and break on every model upgrade). Check criteria instead: figures, trend, forbidden content.
2. Any three of: the SQL that builds the facts, the prompt template, input screening, access control, the output guardrails, the error handling around the call.
3. Models are unreliable at arithmetic. A number computed in SQL can be tested exactly, and the grounding check can then require every number in the answer to be one the app computed.

</details>

**Next:** [01 · Set up and run the app](01-setup-and-run.md)
