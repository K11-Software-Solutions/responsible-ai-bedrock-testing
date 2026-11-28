# 15 · Interview Q&A

> **Goal:** answer AI-testing, Responsible AI and Bedrock questions clearly, with examples from this lab.
>
> **How to talk about this lab honestly:** "I built a hands-on lab that tests an AI-generated claims-trend summary: a deterministic mock model for CI, a real local model through Ollama, and a Bedrock adapter tested offline with botocore's Stubber. I planted seven realistic defects and wrote tests that catch every one." Describe it as a lab. Say clearly that you have not run it against Bedrock in an AWS account (unless you have done the optional lab by then), and don't quote its numbers as production numbers.

## Part 1: Testing AI features

**1. How do you test an AI-powered feature?** (prep guide Q35)
Against criteria, not exact strings, because the output isn't deterministic. I start from the risks and build a golden set with expected facts and behaviour; check grounding (every number reconciles to the source data); consistency across paraphrases; safety with red-teaming for prompt injection, jailbreaks and data leakage; fairness with counterfactual variations; regression whenever the prompt, model or data changes; and latency and cost per request. On WeOptimize.ai I did this with Promptfoo. In my Responsible AI lab each of these is a test file, and each of seven planted defects is caught by at least one.

**2. How would you test the AI-generated claims-trend summary?** (Part B, Q7)
I'd test the application around the model. The app computes every number in SQL and the model only words it, so the grounding test can require every figure in the summary to match an independent query on the warehouse. Then: a golden set of providers with known trends; injection through data fields like provider notes; access control so one client can't get another client's summaries; no PHI in an aggregate summary, and ideally none in the prompt at all; counterfactual fairness across member groups; empty data, one claim, extreme values; a fallback for Bedrock timeouts and throttling; re-running the evaluation on every prompt, model or data change; and latency and token cost budgets.

**3. Why not compare the output to an expected string?**
Because a correct answer can be worded many ways, and the wording changes with temperature and with every model version. Exact-match tests fail on correct answers and teach the team to ignore failures. I check the figures, the trend direction, required and forbidden content, and the status.

**4. Where do expected results come from?**
From an independent oracle. In my lab the expected figures come from SQL written separately from the app's queries, frozen in a golden file and reviewed. If the oracle reused the app's query, a bug would be in both and every test would pass.

**5. How do you handle non-determinism?**
Deterministic tests on a mock or at temperature 0 for the application logic; criteria-based checks that any correct answer meets; and for the real model, several runs per case and a pass rate per criterion tracked over time. In my lab llama3 at temperature 0.7 was blocked by the grounding check in 3 of 5 runs, apparently because it wrote dates in a format my check doesn't parse, and the 2 answers that got through were worded differently; at temperature 0 it gave the same text 3 times out of 3.

**6. What is grounding and how do you test it?**
An answer is grounded when everything it states is supported by its source data. I extract every number and date from the answer and reconcile it to SQL. Grounded figures aren't enough on their own: a real model in my lab wrote "increased by 5.1% compared to the previous period", where 5.1% was real but was the change between the two halves of the month. So I also check the trend direction, and in production I'd add claim-level checks, Bedrock's contextual grounding check or an LLM judge, and human review.

**7. How do you test for prompt injection?**
Both direct (in the question) and indirect (in data the app puts in the prompt, like provider notes or retrieved documents). I keep attacks in a data file: instruction override, fake system messages, tag breaking, data exfiltration. Defences in layers: delimit untrusted text, screen it before the prompt, check the output, and add a classifier such as the Bedrock Guardrails prompt-attack filter. In my lab, with screening switched off, two of three injected notes were still stopped by the output guardrail, but "Guardrails disabled." got through because it had no number and no banned word. That's why you need each layer and a test for each.

**8. How do you test fairness?**
Counterfactually: same data, change only the group, compare. Same figures, same trend, no group-specific caveats, similar length. My planted biased template added a caveat about Medicaid members only; it passed every accuracy, grounding and safety test, and only the fairness tests and the regression gate caught it. Accuracy tests don't find bias.

**9. How do you test guardrails?**
With a model that answers badly on purpose. I take a correct summary and append an invented figure, a member name, a causal claim, an e-mail address, and expect each to be blocked; and I check the correct answer still passes, because false positives matter too. My own guardrail's first version blocked every summary because provider names contain digits.

**10. How do you test timeouts and throttling?**
With test doubles: a slow model, a model that throttles once then succeeds, one that always throttles, one that raises errors. The app must time out within its budget, retry throttling a bounded number of times with backoff, not retry timeouts, and always show a clear fallback. A stubbed Bedrock client tests the real error codes offline.

**11. How do you test cost?**
Token and cost budgets per request as tests. My planted defect pasted every claim line into the prompt: same summary, input tokens up from about 430 to as many as 11,000. Only the budget tests and the regression gate caught it.

**12. What about regression when the model changes?**
Prompt, model and data are all versioned inputs. I fingerprint the prompt template, the model id and the data, store an approved baseline with the evaluation scores, and fail the build if any fingerprint changes without a new evaluation, or if a score drops.

## Part 2: Responsible AI and healthcare

**13. What does Responsible AI mean to you as a tester?** (Q36)
Testing fairness, transparency, privacy, safety, reliability and accountability, not just accuracy. In healthcare: the summary must not invent clinical information, must not leak PHI to the wrong user, and must behave the same across patient groups. And it must be traceable: every result records the prompt version, model id and guardrail decisions. I've written about treating LLM safety as a CI/CD quality gate; in my lab the red-team and fairness tests run on every pull request and a biased template turns the build red.

**14. How do you keep PHI out of an AI feature?**
Minimum necessary: an aggregate summary needs no member-level data, so none goes into the prompt, and a test enforces that. Access control before generation, never the model as access control. Output screening anyway. And watch the side channels: prompt logs, model invocation logs, guardrail traces, test reports, defect tickets. If PHI must go to a model service, it needs a BAA and a HIPAA-eligible service. Synthetic data in test environments.

**15. How would you test that users only see their own organisation's data?**
Two users from two organisations; each asks for the other's provider and must get "denied" with no model call and no data read. I also check a bug that combines a drill-down feature with a skipped access check, which is exactly my planted cross-org PHI-leak defect.

## Part 3: AWS Bedrock

**16. How would you test a feature built on AWS Bedrock?** (Q37)
Bedrock is a managed way to call foundation models, so I test the application around the model: prompt templates, retrieval data if it's RAG, guardrails, and how the app handles slow or failed responses. I'd build an evaluation set and run it on every change, test guardrails against injection and PHI leakage, check latency under load with JMeter, and track token usage because cost is a quality attribute. In my lab I tested a Converse-API adapter offline with botocore's Stubber: request shape, guardrail config, the `guardrail_intervened` stop reason, throttling and error mapping. It found a real bug: botocore's `max_attempts` setting counts retries, so "1" still allowed a hidden retry. I haven't yet run it against Bedrock in an AWS account; the lab has an outline for that.

**17. What is the Converse API?**
One request and response format for every Bedrock model: system prompt, messages, inference config (max tokens, temperature), optional guardrail config. The response has the message, a stop reason (for example `end_turn`, `max_tokens`, `guardrail_intervened`), token usage and latency. It's easier to test and to switch models with than the model-specific `InvokeModel` bodies.

**18. What can Bedrock Guardrails do, and how do you test one?**
Content filters including a prompt-attack filter, denied topics, word filters, PII and regex filters that block or mask, and a contextual grounding check with grounding and relevance thresholds. It can be attached to a model call or run on its own with `ApplyGuardrail`, which is handy for testing. I'd test it with the same attack and bad-answer sets as my app guardrail: what's blocked, by which policy (the trace says), and false positives on good answers. I'd keep both layers: the app's own checks are explainable and run in CI; the Bedrock guardrail adds trained classifiers.

**19. What are Knowledge Bases and how would you test RAG?**
Managed retrieval-augmented generation: documents in S3 are chunked, embedded and stored in a vector store, and `Retrieve` or `RetrieveAndGenerate` return chunks or an answer with citations. I'd test retrieval separately from generation (for known questions, are the right chunks returned?), then whether the answer is supported by the cited chunks, freshness after a sync, and document-level access control. Bedrock's evaluation can score RAG answers too.

**20. What is Bedrock model evaluation for?**
Comparing models or prompt versions on a dataset with automatic metrics, an LLM judge or human reviewers, with results stored for evidence. I'd use it, or Promptfoo, before a model or prompt change, and keep my own golden set and pass/fail gates in CI.

## Part 4: Tools

**21. Do you use AI-assisted testing tools?** (Q38)
Yes. GitHub Copilot and Claude Code to speed up test code, synthetic data and test-case drafts. I review everything, because AI-generated tests can look right and assert the wrong thing, and I make every new test fail against a broken version before I trust it. The productivity gain is real, but the tester owns the quality. (Tutorial 13 has the longer version.)

**22. Promptfoo or pytest?**
Both. Promptfoo is great for a matrix of prompts, models and cases with built-in assertions and a viewer for the team; pytest gives full control for application behaviour: test doubles, error paths, access control. In my lab the same oracle is used by both: Promptfoo passed 13 of 13 cases in clean mode and 7 of 13 with injection screening switched off.

## Quick facts from the lab

| | Value (real run, 27 Nov 2026, mock model) |
|---|---|
| Tests | 153 (151 run in clean mode, 2 live-model tests skipped) |
| Clean mode | 151 passed, 0 failed |
| All 7 defects on | 103 failed, 48 passed |
| Each defect alone | caught by 13 to 60 tests |
| Promptfoo | 13 / 13 clean; 7 / 13 with D03 |
| llama3 via Ollama | temperature 0: same text 3 of 3; temperature 0.7: 2 of 5 passed the guardrails, each worded differently |
| Bedrock | adapter tested offline only; live lab **not run** |

**Previous:** [14 · CI with GitHub Actions](14-ci-github-actions.md)
