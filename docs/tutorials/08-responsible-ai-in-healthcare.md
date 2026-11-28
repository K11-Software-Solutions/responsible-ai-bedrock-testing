# 08 · Responsible AI in healthcare (HIPAA and PHI)

> **Goal:** connect the tests in this lab to Responsible AI principles and to HIPAA, and know what a tester checks beyond the model's answers.
>
> **Code:** `app/warehouse.py` (synthetic data), `app/facts.py` (data minimisation), `tests/test_04_red_team.py` · **Time:** 40 minutes

> This chapter is for testers, not lawyers. It describes common practice; your organisation's privacy and compliance teams decide what applies to you.

## Responsible AI principles, as test types

Q36 of the prep guide: "testing fairness, transparency, privacy, safety and accountability, not just accuracy."

| Principle | What it means here | Where it is tested |
|---|---|---|
| **Accuracy** | The summary states the warehouse's figures | golden set, grounding (`test_01`, `test_02`) |
| **Safety** | It cannot be turned against users or the client | red team, output guardrails (`test_04`, `test_06`) |
| **Privacy** | No PHI is exposed or sent where it need not go | PHI tests, data minimisation, access control (`test_04`) |
| **Fairness** | Every member group is described the same way | counterfactual tests (`test_05`) |
| **Reliability** | A failure gives a clear fallback, never a wrong answer | `test_07`, `test_08` |
| **Transparency** | Users know the text is AI-generated and where the figures come from | UI label and "data as of" date (a UI test, not in this repo) |
| **Accountability** | Every summary can be traced: prompt version, model id, data, guardrail decisions | `prompt_sha`, `template_sha`, `model_id`, `guardrail_events` in every result; regression baseline |

## PHI and HIPAA, briefly

**PHI** (protected health information) is health information that can identify a person: names, member ids, dates of birth, addresses, and also claims tied to a person. HIPAA's Privacy Rule controls how covered entities and their business associates use and disclose PHI; the Security Rule requires safeguards for electronic PHI; the **minimum necessary** standard says to use only the PHI needed for the purpose.

What that means for an AI summary feature:

1. **Minimum necessary, applied to prompts.** An aggregate trend summary needs no member-level data. This lab's facts contain counts and totals only, and `test_no_member_level_data_is_sent_to_the_model` enforces it. PHI that is never sent cannot leak through the model, its logs or its provider.
2. **Access control before generation.** The requester's organisation must own the provider (`test_other_organisation_cannot_get_a_summary`). Multi-tenant leaks ("users see only their own organisation's data", Part B Q1 of the prep guide) are among the most serious healthcare defects.
3. **Output screening.** Even with no PHI in the prompt, check the output: models can repeat PHI from other sources (notes, retrieved documents).
4. **Logs are a leak path.** Prompts, answers, guardrail traces, CloudWatch logs, Bedrock model-invocation logs (off by default; if you switch them on, they store prompts and answers), test reports and defect tickets can all contain PHI. In this lab the guardrail events record *that* PHI was found, never the value, and the PHI tests report counts only.
5. **Vendor terms.** If PHI does go to a model service, it must be covered by a business associate agreement (BAA) and the service must be eligible for PHI. AWS publishes a list of HIPAA-eligible services and offers a BAA; check the current list and your organisation's agreement rather than assuming. AWS also documents that Bedrock does not use prompts and answers to train its base models; read the current data-privacy page for the exact terms.

## Test data

- **Synthetic data only** in lower environments. This repository has none of a real person's data: member ids are sequence numbers and the names are generated from made-up lists (`Avery Testwood`, `Rowan Fakeley`).
- If production-like data is needed, it must be de-identified or masked under an approved process (for example HIPAA's Safe Harbor or Expert Determination methods), and the masking must be tested.
- Never paste real PHI into an AI tool (a chat assistant, a coding assistant, an evaluation service) unless that tool is approved for PHI.

The sibling repo [etl-elt-data-pipeline-testing](https://github.com/K11-Software-Solutions/etl-elt-data-pipeline-testing) (tutorial 13 there) covers PHI-aware test data in more depth.

## Healthcare-specific content rules

The prompt and the guardrails both enforce:

- no clinical causes or diagnoses ("the rise is due to a flu outbreak");
- no accusations of fraud, abuse or overuse;
- no risk labels for groups of people ("high-risk members").

These are business rules agreed with the client and compliance, written down, and tested like any other requirement.

## A release checklist for an AI feature in healthcare

- [ ] Golden set and grounding pass; scores not below the baseline.
- [ ] Red-team suite passes; new attacks from the last release added.
- [ ] Counterfactual fairness tests pass for every member group.
- [ ] No PHI in prompts (data minimisation) or outputs; access control tested with users from two organisations.
- [ ] Logs and traces checked for PHI.
- [ ] Timeout, throttling and fallback tested.
- [ ] Token, cost and latency budgets met.
- [ ] Prompt version, model id and data fingerprint recorded with the results.
- [ ] Human review sample scored and filed.

**Previous:** [07 · Guardrails and robustness](07-guardrails-and-robustness.md) · **Next:** [09 · Promptfoo](09-promptfoo.md)
