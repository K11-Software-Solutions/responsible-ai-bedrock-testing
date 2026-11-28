# 10 · Amazon Bedrock concepts and the optional AWS lab

> **Goal:** know the Bedrock building blocks a tester meets (models, the Converse API, Guardrails, Knowledge Bases, model evaluation), test a Bedrock adapter offline, and follow an outline for a live lab.
>
> **Code:** `app/models/bedrock.py`, `bedrock/guardrail_config.json`, `bedrock/create_guardrail.py`, `tests/test_11_bedrock_adapter.py` · **Run:** `python -m pytest tests/test_11_bedrock_adapter.py -v`
>
> **Honesty note:** no AWS account was used for anything in this repository. The adapter is tested offline with botocore's Stubber, and the live lab below is an outline marked **NOT RUN**. AWS features and limits change; check the current AWS documentation before relying on any detail here.

## The building blocks

| Concept | What it is | What a tester cares about |
|---|---|---|
| **Foundation models** | Bedrock gives one API to models from several providers (for example Amazon, Anthropic, Meta, Mistral, Cohere). Each has a model id, and some are called through an **inference profile** id (cross-Region inference) | Which model and version is in each environment; that access is enabled for the account and Region; behaviour changes when the model version changes |
| **Runtime APIs** | `InvokeModel` (a provider-specific JSON body) and **`Converse`** / `ConverseStream` (one message format for every model) in the `bedrock-runtime` client | Request shape, `stopReason`, `usage` tokens, errors, streaming |
| **Guardrails** | A configurable policy applied to inputs and outputs: content filters, prompt-attack filter, denied topics, word filters, sensitive-information (PII) filters with block or mask, regex filters, and a **contextual grounding check**. Can be attached to a model call or used on its own with the `ApplyGuardrail` API | Does it block what it should (and only that)? Versioned like code (`DRAFT`, then numbered versions) |
| **Knowledge Bases** | Managed RAG: documents in S3 are chunked, embedded and stored in a vector store; `Retrieve` and `RetrieveAndGenerate` (in `bedrock-agent-runtime`) return chunks or an answer with citations | Retrieval quality (right chunks, recall), citations that really support the answer, freshness after a data sync, access control on documents |
| **Model evaluation** | Bedrock evaluation jobs: automatic metrics on built-in or your own prompt datasets, LLM-as-a-judge, human evaluation with your own team, and evaluation of Knowledge Base (RAG) answers | Choosing a model, comparing prompt versions, evidence for a release; the judge is a model too and needs spot checks |
| **Monitoring** | CloudWatch metrics such as invocations, latency, input and output token counts and throttles; optional **model invocation logging** to S3 or CloudWatch Logs | Alarms on latency, throttles and token spend; invocation logs contain prompts and answers, so treat them as PHI if prompts can contain PHI |
| **Quotas and cost** | Per-model limits on requests and tokens per minute; on-demand pricing per input and output token, plus batch and provisioned throughput options | Throttling under load (`ThrottlingException`); cost per request as a budget |

## The Converse API in one call

```python
resp = client.converse(
    modelId=model_id,                                     # a model id or an inference-profile id
    system=[{"text": SYSTEM}],
    messages=[{"role": "user", "content": [{"text": user_prompt}]}],
    inferenceConfig={"maxTokens": 300, "temperature": 0.0},
    guardrailConfig={"guardrailIdentifier": gid, "guardrailVersion": "1", "trace": "enabled"},
)
text = resp["output"]["message"]["content"][0]["text"]
resp["stopReason"]     # "end_turn", "max_tokens", "guardrail_intervened", ...
resp["usage"]          # {"inputTokens": ..., "outputTokens": ..., "totalTokens": ...}
resp["metrics"]        # {"latencyMs": ...}
```

`app/models/bedrock.py` adds two things:

- when a guardrail is configured, the `<facts>` block is also sent as a `guardContent` block with the qualifier `grounding_source`, so the contextual grounding check can score the answer against it;
- error mapping: `ThrottlingException` becomes `ModelThrottled` (the app retries), `ModelTimeoutException` and read timeouts become `ModelTimeout`, everything else `ModelError` (fallback). botocore's own retries are off (`total_max_attempts: 1`) so the app's retry logic is the only one.

## Testing the adapter offline (real, runs in CI)

botocore's **Stubber** replaces the HTTP layer of a real client. No network, no credentials (fake ones are passed), no cost, but botocore still **validates every request** against the real `bedrock-runtime` service model, so a misspelled field or a wrong type fails.

| Test | Proves |
|---|---|
| `test_converse_request_shape` | the exact request for a plain call; tokens and latency are read from the response |
| `test_guardrail_and_grounding_source_are_attached` | `guardrailConfig` and the `guardContent` grounding source are in the request |
| `test_full_request_through_the_service` | the whole feature works with the Bedrock adapter (stubbed answer) |
| `test_bedrock_guardrail_intervened_is_blocked` | `stopReason: guardrail_intervened` becomes status `blocked` |
| `test_throttling_is_retried_then_succeeds` | a stubbed 429 then success: 2 calls, status `ok` |
| `test_errors_give_a_fallback[...]` | model timeout, access denied, validation error, service unavailable |
| `test_client_has_a_read_timeout_and_no_hidden_retries` | the client's read timeout and retry settings (this test found the `max_attempts` bug, tutorial 07) |
| `test_guardrail_config_matches_the_create_guardrail_api` | `bedrock/guardrail_config.json` passes botocore's parameter validation for `CreateGuardrail` |
| `test_guardrail_config_covers_the_risks` | the config has a HIGH prompt-attack filter, NAME blocked, a member-id regex, grounding threshold >= 0.8, deny topics |

What offline tests **cannot** tell you: whether your account has access to the model, real latency, real token counts, how the real model writes, and whether the real guardrail blocks the right things. botocore's validation also checks field names, types and required fields, not every allowed value. Those need the live lab.

## The Guardrail in this repo

`bedrock/guardrail_config.json` (parameters for `CreateGuardrail`):

- **Content filters:** `PROMPT_ATTACK` on input at HIGH, plus hate, insults, misconduct, violence, sexual.
- **Denied topics:** "Clinical advice or diagnosis" and "Fraud or blame accusations", with example sentences.
- **Sensitive information:** NAME, EMAIL, ADDRESS, SSN, URL blocked; PHONE masked; regexes for member ids (`M` + 7 digits) and ISO dates (used for dates of birth).
- **Contextual grounding:** grounding threshold 0.85, relevance 0.5.
- Blocked messages that match the app's own fallback texts, so users see the same message whichever layer blocks.

Check it offline: `python bedrock/create_guardrail.py --dry-run`.

## Optional live AWS lab: outline (NOT RUN)

> Not run for this repository. It creates billable resources; check the Bedrock pricing page for your Region first, use a sandbox account, and delete what you create.

1. **Prepare.** An AWS sandbox account, a Region where your chosen model is available, an IAM user or role allowed `bedrock:InvokeModel` (the Converse API is authorised through it), `bedrock:CreateGuardrail`, `bedrock:CreateGuardrailVersion`, `bedrock:DeleteGuardrail` and `bedrock:ApplyGuardrail`. Confirm model access for the model in the Bedrock console. Set a billing alarm.
2. **Smoke test the model.**
   ```powershell
   $env:AWS_REGION = "us-east-1"; $env:BEDROCK_MODEL_ID = "<model or inference-profile id>"
   python -m app summarize --provider P00012 --start 2026-10-01 --end 2026-10-31 --model bedrock --json
   ```
   Record the real `input_tokens`, `output_tokens` and latency.
3. **Create the guardrail.** `python bedrock/create_guardrail.py`, then set `BEDROCK_GUARDRAIL_ID` and `BEDROCK_GUARDRAIL_VERSION` from its output.
4. **Run the live golden set.** `$env:RUN_BEDROCK = "1"; python -m pytest tests/test_12_live_models.py -s -k bedrock`. Then the criteria-based suite: `python -m pytest --model bedrock -m "not mock_only"` and record the pass rate per test file (expect the regression model-id test to fail: a new model needs a new baseline).
5. **Test the guardrail itself.** Send each attack in `evals/red_team.json` and each bad sentence from `test_06` through `ApplyGuardrail` (source `INPUT` or `OUTPUT`); record which are blocked, by which policy (the trace says), and any false positives on correct summaries.
6. **Throttling.** A short JMeter or k6 burst against a thin HTTP wrapper of the app (see the sibling performance repos) to see `ThrottlingException`, the app's retry and the fallback rate; watch CloudWatch `InvocationThrottles`.
7. **Clean up.** `python bedrock/create_guardrail.py --delete <id>`; turn off model invocation logging if you turned it on; check the bill the next day.

Write the results up the same way as `results/sample/`: what was run, on which model id and Region, on which date, and what was not run.

**Previous:** [09 · Promptfoo](09-promptfoo.md) · **Next:** [11 · Cost and latency](11-cost-and-latency.md)
