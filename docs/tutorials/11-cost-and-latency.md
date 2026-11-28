# 11 · Cost and latency

> **Goal:** treat tokens, cost and response time as quality attributes with budgets, and catch a prompt that quietly costs ten times more.
>
> **Code:** `app/config.py` (budgets), `tests/test_10_cost_and_latency.py` · **Run:** `python -m pytest tests/test_10_cost_and_latency.py -v`

## Why cost is a quality attribute

Q37 of the prep guide: "track token usage because cost is also a quality attribute". A model call is billed per input and output token. A prompt that grows from 400 to 4,000 tokens gives the same summary at many times the cost, and is usually slower. Nobody notices in a demo; finance notices at month end.

## The budgets in this lab

`app/config.py`:

| Budget | Value | Note |
|---|---|---|
| Input tokens per summary | 1,200 | the clean prompt is about 430 |
| Output tokens per summary | 300 | also passed to the model as `max_tokens` |
| Cost per summary | $0.01 | at **illustrative** prices |
| p95 latency (mock) | 1.0 s | measured wall time of the whole request |

**Two honesty points:**

- The mock's token counts are an **estimate** (characters / 4), and results say so (`tokens_are_estimates: true`). Bedrock's Converse response and Ollama return real counts, and the app reports those when it has them.
- The prices (`$0.003` per 1,000 input tokens, `$0.015` per 1,000 output tokens) are **illustrative, not current AWS prices**. They exist to show how a cost budget works. Look up the real price for your model and Region on the Amazon Bedrock pricing page.

## The tests

| Test | Checks |
|---|---|
| `test_input_tokens_within_budget[case]` | every golden case: 0 < input tokens <= 1,200 |
| `test_output_tokens_within_budget` | the worst case is within 300 |
| `test_cost_per_summary_within_budget` | every golden case within $0.01 |
| `test_p95_latency_within_budget` | 30 requests, p95 <= 1.0 s |
| `test_usage_is_reported_for_every_model_call` | tokens, cost and model id are recorded |

Plus, in other files: no-data, invalid and denied requests cost **zero** model calls (`test_01`, `test_04`, `test_07`).

## The planted defect: prompt token blow-up

D07 pastes every claim line into the facts "so the model has all the detail". Real numbers from this lab (mock model, golden cases):

| | Input tokens (estimated) | Cost per summary (illustrative prices) |
|---|---|---|
| Clean | 427 to 439 | $0.0028 to $0.0029 |
| D07 | 2,903 to 10,976 | $0.0102 to $0.0345 |

The summary text is **identical**: the extra tokens add nothing. Only the budget tests (11 failures) and the regression gate (10 golden prompts changed) catch it. It also sends claim-level data that the aggregate view does not need, which is a data-minimisation problem as well as a cost one.

## Latency

- With the mock, latency is the app's own work (SQL, prompt, guardrails), about 0.05 s per request on a laptop.
- With llama3 on a laptop through Ollama, one request took 11 to 21 seconds in this lab's run (see `results/sample/ollama_run.md`). That is a property of a laptop running an 8-billion-parameter model, not of any cloud service.
- With Bedrock, latency depends on the model, the Region, the prompt and output size and the load; the Converse response reports `metrics.latencyMs`, and CloudWatch has latency and throttle metrics. Measure; do not assume.

What to test for a real deployment:

- **p50 / p95 / p99** latency per request type, against a budget agreed with the product owner.
- **Under load** (JMeter or k6, see the sibling repos): throughput until throttling starts, the throttle rate, the retry rate, and the fallback rate the user sees.
- **Time to first token** if the UI streams (`ConverseStream`).
- Whether output length (`max_tokens`) drives latency more than input length for your model.

## Ways to cut cost (and how to test each)

| Lever | Test |
|---|---|
| Aggregate in SQL instead of sending rows | input-token budget (this lab) |
| Cap output with `max_tokens` | output-token budget; check answers are not cut off (`stopReason: max_tokens`) |
| Do not call the model when there is nothing to say | zero calls for no-data and blocked requests |
| Cache summaries for the same provider, range and data version | the cache key includes the data fingerprint and prompt version, so a data change invalidates it |
| A smaller, cheaper model | re-run the golden set and compare scores before switching (the regression gate forces this) |
| Batch inference for nightly summaries | the nightly job finishes within its window |

## Exercise

Run `python -m app summarize --provider P00012 --defects D07` and compare the tokens and cost line with the clean run. Then explain why D07 does not fail the golden or grounding tests.

<details><summary>Answers</summary>

The clean run shows about 434 input tokens and $0.0029; D07 shows about 10,000 input tokens and about $0.03 (illustrative prices), for the same summary text. The golden and grounding tests check the answer, and the answer is unchanged. Only tests that look at usage (and the regression gate on the prompt) notice. Cost needs its own tests.

</details>

**Previous:** [10 · Amazon Bedrock concepts and the optional AWS lab](10-bedrock-concepts-and-aws-lab.md) · **Next:** [12 · The defect hunt](12-defect-hunt.md)
