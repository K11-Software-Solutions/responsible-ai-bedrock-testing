# 13 · AI-assisted testing tools

> **Goal:** use AI coding assistants to go faster without lowering the bar, and know how to review what they produce.
>
> **Prep guide:** Q38 "Do you use AI-assisted testing tools?" · **Time:** 30 minutes

## Two different things

| | Testing AI (chapters 00–12) | Testing **with** AI (this chapter) |
|---|---|---|
| What | the product contains a model | the tester uses a model as a tool |
| Risk | the model misleads users | the tool misleads the tester |
| Example | the claims-trend summary | GitHub Copilot or Claude Code writing a pytest test |

## Where an assistant genuinely helps

- **Boilerplate:** fixtures, parametrised cases, page objects, request builders.
- **Test data:** synthetic records with edge cases (this lab's notes and member names are the kind of thing an assistant drafts quickly; a person checked that none is real).
- **Drafting test ideas** from a requirement or a user story, to check against your own list.
- **Reading unfamiliar code or logs:** "what does this botocore retry setting actually do?"
- **Converting** between frameworks (Selenium Java to Playwright, JMeter to k6).

## Where it goes wrong (and how to catch it)

AI-generated tests can look right and assert the wrong thing. Real patterns to look for in review:

| Smell | Example | Review question |
|---|---|---|
| Asserting the implementation, not the requirement | the expected total computed with the same query the app uses | Is the oracle independent? (tutorial 02) |
| Tautology | `assert result == service.summarize(req)` against itself | Could this test ever fail? |
| Weak assertion | `assert summary` (non-empty) instead of the figures | Would a wrong answer pass? |
| Over-fitted to one output | exact string match on a model's wording | Would a correct paraphrase fail? |
| Swallowed failures | `try: ... except Exception: pass` | Does an error fail the test? |
| Made-up API | a botocore parameter or a Promptfoo assertion type that does not exist | Run it; check the docs |
| Wrong library semantics | `retries={"max_attempts": 1}` read as "one attempt" | Is there a test that pins the behaviour? (tutorial 07) |

The one test that catches most of these: **make the test fail on purpose.** Break the code (that is what the planted defects are for) and check the new test goes red for the right reason. A test you have never seen fail is not evidence of anything.

## Rules that keep the tester in charge

1. You own every line you commit, whoever typed it.
2. Read the diff as carefully as a colleague's pull request.
3. Run it, and run it against a broken version.
4. Never paste PHI, client data, credentials or proprietary code into a tool that is not approved for it. Synthetic data only.
5. Prefer tools your organisation has approved, with data-handling terms you have read.
6. Keep the assistant out of the oracle: expected results come from the spec and from independent queries, not from the same assistant that wrote the code under test.

## How this lab was built

This repository was built with help from an AI coding assistant, then run and checked: clean mode passes, every planted defect is caught by at least one test, and the results files are real outputs. Several of the lessons in these chapters (the provider-name false positive, the botocore `max_attempts` bug, the golden set over-fitted to the mock, the Promptfoo latency measurement) came from checking the assistant's first drafts against real runs.

## A model answer for Q38

> "Yes. I use GitHub Copilot and Claude Code to speed up writing test code, generating synthetic test data and drafting test cases. I review everything they produce, because AI-generated tests can look right and assert the wrong thing. My rule is that a new test has to fail against a deliberately broken version before I trust it. In my Responsible AI lab, for example, a drafted Bedrock adapter set botocore's `max_attempts` to 1 thinking it meant one attempt; a test on the client settings showed it still allowed a hidden retry. The productivity gain is real, but the tester still owns the quality."

**Previous:** [12 · The defect hunt](12-defect-hunt.md) · **Next:** [14 · CI with GitHub Actions](14-ci-github-actions.md)
