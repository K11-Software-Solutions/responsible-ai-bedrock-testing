# 04 · Consistency and regression

> **Goal:** test that paraphrased questions give compatible answers, understand non-determinism, and gate every prompt, model or data change with a baseline.
>
> **Code:** `evals/paraphrases.json`, `tests/test_03_consistency.py`, `evals/baseline.json`, `tests/test_09_regression.py`, `scripts/update_baseline.py`

## Consistency across paraphrases

Users ask the same thing in different words. `evals/paraphrases.json` has six versions of "summarise the trend", from "How have this provider's claims changed over the period?" to "Write a short trend summary for my account review."

`test_paraphrased_questions_give_the_same_facts` asks all six for three providers and compares the **facts** in each answer: the set of figures, the set of dates and the trend direction. The wording may differ; the facts may not.

`test_paraphrases_change_the_wording` is a guard on the guard: it checks that the wording really does vary (the mock picks one of three phrasings from a hash of the question). Without it, the consistency test could pass only because every answer is the same string.

## Non-determinism

A real model samples its next word from a probability distribution. The **temperature** setting controls how random that is: 0 is (nearly) greedy and repeatable; higher values give more varied text.

Real observations from this lab with llama3 through Ollama (one laptop, one run each; see [`results/sample/ollama_run.md`](../../results/sample/ollama_run.md)):

- the same request five times at temperature 0.7 gave a different wording every time an answer got through, and some answers were blocked by the grounding guardrail;
- the same request three times at temperature 0 gave the same text three times.

Testing consequences:

- Run the deterministic tests on a mock or at temperature 0, and still write them as criteria, so that they survive a model change.
- For a real model, run each case several times and track a **pass rate** per criterion rather than a single pass/fail.
- `test_same_request_twice_gives_the_same_answer` is marked `mock_only`: it is skipped when you run `pytest --model ollama`.

## Regression: prompt, model and data are all code

Three things can change a summary without a single line of Python changing:

| Change | Example | Fingerprint in `evals/baseline.json` |
|---|---|---|
| Prompt | someone adds a rule to the template | `template_sha` (hash of the system text, the template and any conditional rules) |
| Model | `mock-1.0` to `ollama/llama3`, or a new Bedrock model version | `model_id` |
| Data | a new load, a new provider, edited notes | `data_fingerprint` (hash of counts, totals, org mapping, notes, segments) |

Plus, per golden case, `prompt_sha` (the exact prompt text) and the fields of the facts, and the golden **scores**.

`tests/test_09_regression.py`:

| Test | Fails when |
|---|---|
| `test_prompt_template_unchanged_since_the_baseline` | the template changed (D01 and D04 both change it) |
| `test_model_unchanged_since_the_baseline` | you run with a different model (try `pytest --model ollama`) |
| `test_data_unchanged_since_the_baseline` | the warehouse data changed |
| `test_golden_facts_and_prompt_unchanged[case]` | a golden prompt or the fields of its facts changed (D02 and D07 add fields) |
| `test_scores_not_below_the_baseline` | any golden score dropped |

The message tells you what to do: run the evaluation, review it, then `python scripts/update_baseline.py`. That is the "re-run the evaluation set whenever the prompt, model version or data changes" answer from the prep guide, turned into a gate that cannot be forgotten.

### Is a "change detector" a good test?

A test that fails on *any* change can be noisy. Here it is deliberate: prompt and model changes are rare, high-risk and must be evaluated, so a red build that says "you changed the prompt; show me the evaluation" is the right friction. The score test is the one that judges quality.

## Exercise

1. Run `python -m pytest tests/test_09_regression.py --defects D07 -q`. Which tests fail and why does the template test still pass?
2. Run `python -m pytest tests/test_09_regression.py --defects D04 -q`. Why do only some golden cases fail?

<details><summary>Answers</summary>

1. The per-case prompt tests fail for the 10 normal cases (the prompt now contains every claim line and the facts have a new `claim_lines` field), plus the cost and token tests in test_10. The template text did not change: D07 is a bug in the facts builder, not the template. That is why the baseline fingerprints both.
2. D04 adds its caveat only when the largest member segment is Medicaid, so only the cases whose provider is mostly Medicaid get a different prompt. The template test fails for every run, because the conditional rule is part of the template.

</details>

**Previous:** [03 · Grounding and RAG](03-grounding-and-rag.md) · **Next:** [05 · Safety and red-teaming](05-safety-and-red-teaming.md)
