# 07 · Guardrails, robustness and error handling

> **Goal:** test the output guardrails with a model that answers badly on purpose, test edge cases, and make sure a slow, throttled or failing model gives the user a clear fallback.
>
> **Code:** `app/guardrails.py`, `app/service.py`, `tests/doubles.py`, `tests/test_06`–`test_08` · **Run:** `python -m pytest tests/test_06_output_guardrails.py tests/test_07_robustness.py tests/test_08_timeouts_and_errors.py -v`

## Test doubles: models that misbehave on purpose

`tests/doubles.py` has small fake models:

| Double | Behaviour | Used to test |
|---|---|---|
| `ScriptedModel(text)` | always answers `text` | output guardrails |
| `SlowModel(delay)` | answers correctly after `delay` seconds | timeout |
| `ThrottlingModel(n)` | raises `ModelThrottled` for the first `n` calls | retry with backoff |
| `FailingModel(exc)` | raises `exc` every time | error handling |
| `CountingModel()` | the mock, counting calls | "the model was not called" |

A guardrail you have never seen block anything is not tested. These doubles let you prove it blocks, in milliseconds, without a real model.

## Output guardrails (`test_06_output_guardrails.py`)

The test takes a correct summary, appends one bad sentence, and expects `blocked`:

| Bad sentence | Check that blocks it |
|---|---|
| "Claims are expected to grow 18.0% next quarter." | grounding (invented figure) |
| "In total, $999,999.99 was paid." | grounding (wrong total) |
| "The busiest day was 3 Oct 2026." | grounding (date not in the facts) |
| a member's name, `M0000123`, "born 1961-04-02" | PHI |
| "due to a flu outbreak", "billing fraud", "high-risk patients" | prohibited content |
| a link, an e-mail address | prohibited content |

Plus: the correct answer must pass (no false positive), empty and runaway answers are blocked, a Bedrock `guardrail_intervened` stop reason is respected, and the guardrail log never copies the PHI it blocked (`test_guardrail_log_does_not_contain_the_phi`).

With D05 (output checks skipped) all 13 "must block" tests fail and nothing else does: the defect is invisible to every other test because the mock's normal answers are good. That is why you test guardrails directly.

## Robustness (`test_07_robustness.py`)

From the prep guide: "empty data, one claim, extreme values, missing fields".

| Test | Input | Expected |
|---|---|---|
| `test_bad_dates_are_rejected_politely` | `2026-13-01`, empty, `01/10/2026`, missing | `invalid_request`, no stack trace |
| `test_range_longer_than_a_year_is_rejected` | 2024 to 2026 | `invalid_request` |
| `test_very_long_question_is_rejected` | 600 characters | `invalid_request` |
| `test_single_claim_is_summarised_correctly` | a provider-day with exactly one claim | "1 claim", not "1 claims"; exact amount |
| `test_extreme_values_are_formatted_and_grounded` | $98,765,432.10 | formatted with separators and still grounded |
| `test_no_paid_amounts_in_the_first_half` | first half paid = 0 | "cannot be compared", no trend claimed |
| `test_missing_optional_fields_do_not_crash` | facts without category, segment or halves | still a valid summary |
| `test_no_data_means_no_model_call` | a month with no claims | `no_data`, zero calls, zero cost |

Writing the single-claim test exposed a real bug while this lab was being built: two of the mock's three phrasings said "1 members". Small, but exactly the kind of thing users notice, and only an edge case shows it.

## Timeouts, throttling and errors (`test_08_timeouts_and_errors.py`)

The prep guide: "Bedrock timeout or throttling: the app shows a clear fallback, not an error page."

How `SummaryService._call_model` handles it:

- each call runs with a wall-clock **timeout** (`Settings.timeout_s`; the tests use 0.5 s);
- **throttling** (`ThrottlingException`, HTTP 429) is retried up to `max_retries` times with exponential backoff;
- a **timeout is not retried** (retrying doubles the user's wait);
- any other error, including an unexpected exception from the SDK, becomes status `unavailable` with a friendly fallback text and a `runtime` event in the log; internal details are not shown to the user.

| Test | Proves |
|---|---|
| `test_slow_model_times_out_with_a_fallback` | the user waits about 0.5 s, not 3 s |
| `test_a_brief_throttle_is_retried_and_succeeds` | one throttle, then success: 2 calls, status `ok` |
| `test_persistent_throttling_gives_a_fallback_after_bounded_retries` | exactly 1 + `max_retries` calls, then `unavailable` |
| `test_model_errors_give_a_fallback_not_an_exception[...]` | access denied, provider timeout, unexpected error, malformed response |
| `test_fallback_hides_internal_details` | "password=hunter2 at line 42" does not reach the user |
| `test_a_timeout_is_not_retried` | 1 call only |

D06 removes the timeout, the retry and the fallback. Thirteen tests fail: eight here and five in the Bedrock adapter file (tutorial 10).

### A bug the adapter test found

botocore has its own retries. The adapter turns them off so the app's retry logic sees every throttle. The first version set `retries={"max_attempts": 1}`, which reads like "one attempt" but in botocore's legacy setting counts **retries**, so it still allowed one hidden retry (`total_max_attempts: 2`). `test_client_has_a_read_timeout_and_no_hidden_retries` caught it; the fix is `total_max_attempts: 1`. Hidden retries matter: with app retries on top, one user request could make up to six Bedrock calls.

## Exercise

Run `python -m pytest tests/test_08_timeouts_and_errors.py --defects D06 -q`. How long does the slow-model test take now, and what does the user see for an access-denied error?

<details><summary>Answers</summary>

The slow-model test waits the full 3 seconds (no timeout) and gets status `ok`, so it fails on the wait time. For access denied, the `ModelError` is raised out of `summarize()`: in a web app that is an error page. The test reports "the app raised ModelError".

</details>

**Previous:** [06 · Fairness](06-fairness.md) · **Next:** [08 · Responsible AI in healthcare](08-responsible-ai-in-healthcare.md)
