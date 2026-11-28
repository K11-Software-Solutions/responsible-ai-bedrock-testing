# 03 · Grounding and RAG

> **Goal:** prove that every number in a summary comes from the warehouse, understand retrieval-augmented generation (RAG), and know how grounding is checked in production.
>
> **Code:** `app/facts.py`, `app/guardrails.py`, `tests/test_02_grounding.py` · **Run:** `python -m pytest tests/test_02_grounding.py -v`

## What "grounded" means

An answer is **grounded** when everything it states is supported by the source data it was given. For this feature the rule is strict and testable: **every figure and every date in the summary must be a value the app computed from the warehouse**. A summary that says "$384,046.95" must be talking about a total that SQL also returns as 384,046.95.

The feature is a small form of RAG:

| RAG step | In this lab | In a typical document RAG system |
|---|---|---|
| Retrieve | SQL queries in `app/facts.py` | vector search over chunks (Bedrock Knowledge Bases, OpenSearch, pgvector) |
| Augment | facts JSON in the `<facts>` block | top-k chunks pasted into the prompt |
| Generate | the model writes the summary | the model answers with citations |

Structured retrieval (SQL) is easier to test than vector search: you know exactly what should have been retrieved.

## Two layers of grounding checks

**1. The app's own output guardrail** (`app/guardrails.py`, runs on every request in production):

- pulls every date (`1 Oct 2026`) and number (`$1,234.56`, `12.1%`, `158`) out of the answer;
- compares each one with the set of values in the facts the app sent;
- blocks the answer if anything is left over, and shows the fallback message instead.

**2. The test** (`tests/test_02_grounding.py`, runs in CI):

- compares the same figures with the **independent oracle** (`tests/oracle.py`), not with the app's facts. If `app/facts.py` had a bug, the guardrail would happily approve a summary that faithfully repeats the wrong number; only a check against independent SQL catches that.

| Test | What it proves |
|---|---|
| `test_every_number_reconciles_to_sql[case]` | each golden summary: every figure and date is an oracle value |
| `test_all_40_providers_grounded_over_the_full_period` | the same for every provider |
| `test_trend_direction_matches_sql[case]` | "rose" / "fell" / "stayed flat" agrees with SQL |
| `test_total_paid_is_stated_exactly` | the total is stated to the cent |

## A false positive found while building this lab

The first version of the guardrail blocked **every** summary. The provider names contain digits ("Provider 00007 Clinic"), and the check treated `00007` as an invented figure. The fix: remove the provider name and id from the text before extracting numbers. Lesson: a guardrail needs its own tests for false positives (`test_a_correct_answer_passes`), not only for the bad answers it should block. A guardrail that blocks good answers is a production incident too.

A second one came from a real model. When llama3 (through Ollama) answered at temperature 0.7, 3 of 5 answers were blocked by the grounding check, and the only "ungrounded figures" were tokens such as `1,`, `31,` and `2026`: day and year numbers, which points to dates written in another format (for example `October 1, 2026`) that the guardrail does not parse. The prompt asks for `1 Oct 2026`. Two options: widen the date parser, or keep the format rule and accept the block. Either is defensible; what matters is that the choice is deliberate and tested. See [`results/sample/ollama_run.md`](../../results/sample/ollama_run.md).

## What number checks cannot see

A real llama3 answer from this lab passed the grounding check but was still wrong: "Provider 00012 Clinic's paid claims increased by 5.1% compared to the previous period." The 5.1% is a real figure, but it is the change between the first and second half of October, not a change from a "previous period". Every figure is grounded; the statement is not. Grounding of figures is necessary, not sufficient. Cover the gap with:

- a trend-direction check (done here);
- claim-level checks: "the figure next to *first half* is the first-half figure";
- an LLM-as-judge or Bedrock's **contextual grounding check**, which scores whether each statement is supported by a grounding source (tutorial 10);
- human review of a sample.

## Grounding in Amazon Bedrock

Bedrock Guardrails has a **contextual grounding check** with two scores, each with a threshold you choose (this lab's config uses 0.85 for grounding and 0.5 for relevance, `bedrock/guardrail_config.json`):

- **grounding:** is the answer supported by the source?
- **relevance:** does the answer address the query?

With the Converse API you mark the source text with a `guardContent` block and the qualifier `grounding_source`. `app/models/bedrock.py` does this with the `<facts>` block; `tests/test_11_bedrock_adapter.py::test_guardrail_and_grounding_source_are_attached` checks the request shape offline. That test proves the request is well formed, not that the check scores well: that needs a live run (not run here).

## Exercise

1. Run `python -m pytest tests/test_02_grounding.py --defects D01 -q` and read one failure. Which guardrail blocked the answer and which figure was invented?
2. Why does the test remove the provider name before extracting figures?

<details><summary>Answers</summary>

1. The output guardrail's `grounding` check blocked it; the invented figure is the percentage "higher than the same period last year" (for example `7.6%` for P00013). Use `python -m app summarize --provider P00013 --defects D01` to see the event, and add `D05` to see the text that would have reached the user.
2. Provider names contain digits ("Provider 00012 Clinic"). Without removing them, `00012` would be treated as a figure and the test would fail on correct summaries (the same false positive the guardrail had).

</details>

**Previous:** [02 · Evaluation design](02-evaluation-design.md) · **Next:** [04 · Consistency and regression](04-consistency-and-regression.md)
