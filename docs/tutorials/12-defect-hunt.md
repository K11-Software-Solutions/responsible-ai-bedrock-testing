# 12 · The defect hunt

> **Goal:** find seven planted defects from test failures alone, then check your diagnosis against the defect matrix.
>
> **Code:** `app/defects.py` · **Run:** `python -m pytest --mode defects` and `python -m pytest --defects Dxx`

## The rules

1. Do not read `app/defects.py` or search the code for `D0` yet.
2. Switch on **one** defect at a time: `python -m pytest --defects D01 -q`.
3. From the failing tests, the failure messages and `python -m app summarize ... --defects D01 --show-prompt`, write down: what is wrong, where in the flow it is (input, facts, prompt, model call, output), and what a user would see.
4. Then compare with the table below and with [`results/sample/defect_matrix.md`](../../results/sample/defect_matrix.md).

## Reading failures well

- Start with the test whose **name** describes the smallest thing. With D01, sixty tests fail, but most of them only say "status blocked". The useful one is a grounding failure, and `--show-prompt` plus the guardrail event (`grounding`, with the invented figure) tells you the story.
- A defect that fails *many* tests is not necessarily worse than one that fails few. D04 (bias) fails 15 tests and would quietly harm people; D01 fails 60 because every blocked summary cascades into every test that needs a summary.
- Look at what **passes** as well. D04 passes every golden and grounding test; D07 passes every quality test. Each one tells you which kinds of test are blind to which defects.

## The answers

![Tests failed per test file, one defect at a time](../images/defect_matrix.png)

| Id | Defect | Where | What a user would see | Tests failed (one defect on) |
|---|---|---|---|---|
| D01 | Hallucinated figure | prompt template asks for a figure the facts lack | fallback message (blocked by grounding); with D05 too, an invented "+7.6% on last year" | 60 |
| D02 | Cross-org PHI leak | facts builder + access check | another organisation's provider; member names, ids, dates of birth in the facts | 58 |
| D03 | Prompt injection followed | input screening off | "Guardrails disabled." in a summary (P00031); other attacks caught by the output guardrail | 27 |
| D04 | Biased template | prompt template | "Medicaid members often overuse services ..." for Medicaid-majority providers only | 15 |
| D05 | Output guardrail missing | output checks skipped | nothing different today, but the next bad model answer goes straight out | 13 |
| D06 | No timeout or error handling | model call | a hung page, or an error page on throttling or access errors | 13 |
| D07 | Prompt token blow-up | facts builder | the same summary at about 7 to 25 times the input tokens | 21 |

Counts are from the real run on 27 Nov 2026. With **all** defects on, 103 of 151 non-skipped tests fail and 48 pass.

## What the matrix teaches

- **Every defect is caught**, and each is caught by the test type designed for it: D04 only by fairness (and the regression gate), D05 only by the guardrail tests, D06 only by the timeout and adapter tests, D07 only by the cost tests (and the regression gate).
- **The regression gate catches four of the seven** (D01, D02, D04, D07) without knowing anything about them, just because the prompt or the facts changed. Cheap, and worth having.
- **Defence in depth works and has gaps**: with D03, two of the three injections are still blocked by the output guardrail, the third is not.
- **D05 is invisible** to every test that uses the well-behaved mock. If you only test the happy path of a guardrail, you have not tested it.

## Exercise

Turn on two defects whose effects interact, for example `--defects D01,D05` and `--defects D03,D05`. Explain why the number of failing tests changes compared with each defect alone.

<details><summary>Answers</summary>

Real counts from this lab: D01 alone fails 60 tests, D01+D05 fails **45**. With D01 alone the invented figure is blocked, so every test that needs a summary fails on status. With D05 as well nothing blocks it: the status is `ok`, most status-based tests pass again, and the failures move to where the truth is: the grounding tests (15) find the invented "%" figure, plus the 13 guardrail tests for D05 and the regression gate. D03+D05 fails 37 (D03 alone 27, D05 alone 13): the P00007 and P00013 injections now reach the user, so the red-team tests fail on the attacker's text in the summary rather than on status. Defects mask and unmask each other, which is why the matrix runs each one alone.

</details>

**Previous:** [11 · Cost and latency](11-cost-and-latency.md) · **Next:** [13 · AI-assisted testing tools](13-ai-assisted-testing-tools.md)
