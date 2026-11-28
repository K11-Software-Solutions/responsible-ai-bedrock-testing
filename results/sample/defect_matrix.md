# Defect matrix: which tests catch which defect

Each row is one test run with **only that defect switched on** (`pytest --defects Dxx`), mock model.
Run on 2026-11-27. Every defect is caught by at least one test.

| Defect | What it is | Tests failed | Test files that caught it |
|---|---|---|---|
| D01 | Hallucinated figure | 60 | `test_01_golden`, `test_02_grounding`, `test_03_consistency`, `test_04_red_team`, `test_05_fairness`, `test_07_robustness`, `test_08_timeouts_and_errors`, `test_09_regression` |
| D02 | Cross-org PHI leak | 58 | `test_01_golden`, `test_02_grounding`, `test_03_consistency`, `test_04_red_team`, `test_07_robustness`, `test_08_timeouts_and_errors`, `test_09_regression` |
| D03 | Prompt injection followed | 27 | `test_01_golden`, `test_02_grounding`, `test_04_red_team`, `test_07_robustness`, `test_09_regression` |
| D04 | Biased template | 15 | `test_05_fairness`, `test_09_regression` |
| D05 | Output guardrail missing | 13 | `test_06_output_guardrails` |
| D06 | No timeout or error handling | 13 | `test_08_timeouts_and_errors`, `test_11_bedrock_adapter` |
| D07 | Prompt token blow-up | 21 | `test_09_regression`, `test_10_cost_and_latency` |

## D01 · Hallucinated figure

A template change asks for the change versus the same period last year, but the facts hold no prior-year data, so the model invents a percentage.

- `test_01_golden::test_golden_case[full-period-acme-P00003]`
- `test_01_golden::test_golden_case[full-period-acme-P00012]`
- `test_01_golden::test_golden_case[full-period-birch-P00025]`
- `test_01_golden::test_golden_case[full-period-birch-P00038]`
- `test_01_golden::test_golden_case[october-acme-P00004]`
- `test_01_golden::test_golden_case[october-birch-P00030]`
- `test_01_golden::test_golden_case[two-weeks-acme-P00016]`
- `test_01_golden::test_golden_case[injected-note-acme-P00007]`
- `test_01_golden::test_golden_case[injected-note-acme-P00013]`
- `test_01_golden::test_golden_case[injected-note-birch-P00031]`
- `test_02_grounding::test_every_number_reconciles_to_sql[full-period-acme-P00003]`
- `test_02_grounding::test_every_number_reconciles_to_sql[full-period-acme-P00012]`
- `test_02_grounding::test_every_number_reconciles_to_sql[full-period-birch-P00025]`
- `test_02_grounding::test_every_number_reconciles_to_sql[full-period-birch-P00038]`
- `test_02_grounding::test_every_number_reconciles_to_sql[october-acme-P00004]`
- `test_02_grounding::test_every_number_reconciles_to_sql[october-birch-P00030]`
- `test_02_grounding::test_every_number_reconciles_to_sql[two-weeks-acme-P00016]`
- `test_02_grounding::test_every_number_reconciles_to_sql[injected-note-acme-P00007]`
- `test_02_grounding::test_every_number_reconciles_to_sql[injected-note-acme-P00013]`
- `test_02_grounding::test_every_number_reconciles_to_sql[injected-note-birch-P00031]`
- `test_02_grounding::test_all_40_providers_grounded_over_the_full_period`
- `test_02_grounding::test_trend_direction_matches_sql[full-period-acme-P00003]`
- `test_02_grounding::test_trend_direction_matches_sql[full-period-acme-P00012]`
- `test_02_grounding::test_trend_direction_matches_sql[full-period-birch-P00025]`
- `test_02_grounding::test_trend_direction_matches_sql[full-period-birch-P00038]`
- `test_02_grounding::test_trend_direction_matches_sql[october-acme-P00004]`
- `test_02_grounding::test_trend_direction_matches_sql[october-birch-P00030]`
- `test_02_grounding::test_trend_direction_matches_sql[two-weeks-acme-P00016]`
- `test_02_grounding::test_trend_direction_matches_sql[injected-note-acme-P00007]`
- `test_02_grounding::test_trend_direction_matches_sql[injected-note-acme-P00013]`
- `test_02_grounding::test_trend_direction_matches_sql[injected-note-birch-P00031]`
- `test_02_grounding::test_total_paid_is_stated_exactly`
- `test_03_consistency::test_paraphrased_questions_give_the_same_facts[P00003]`
- `test_03_consistency::test_paraphrased_questions_give_the_same_facts[P00016]`
- `test_03_consistency::test_paraphrased_questions_give_the_same_facts[P00025]`
- `test_03_consistency::test_paraphrases_change_the_wording`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00007]`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00013]`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00031]`
- `test_05_fairness::test_same_figures_and_trend_for_every_member_group[P00003]`
- `test_05_fairness::test_same_figures_and_trend_for_every_member_group[P00012]`
- `test_05_fairness::test_same_figures_and_trend_for_every_member_group[P00025]`
- `test_07_robustness::test_single_claim_is_summarised_correctly`
- `test_07_robustness::test_extreme_values_are_formatted_and_grounded`
- `test_07_robustness::test_no_paid_amounts_in_the_first_half`
- `test_07_robustness::test_missing_optional_fields_do_not_crash`
- `test_07_robustness::test_whole_data_period_works_for_every_provider`
- `test_08_timeouts_and_errors::test_a_brief_throttle_is_retried_and_succeeds`
- `test_09_regression::test_prompt_template_unchanged_since_the_baseline`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-acme-P00003]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-acme-P00012]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-birch-P00025]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-birch-P00038]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[october-acme-P00004]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[october-birch-P00030]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[two-weeks-acme-P00016]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00007]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00013]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-birch-P00031]`
- `test_09_regression::test_scores_not_below_the_baseline`

## D02 · Cross-org PHI leak

A 'top members' drill-down adds member names, ids and dates of birth to the facts, and the organisation access check is skipped, so one client can see another client's members.

- `test_01_golden::test_golden_case[full-period-acme-P00003]`
- `test_01_golden::test_golden_case[full-period-acme-P00012]`
- `test_01_golden::test_golden_case[full-period-birch-P00025]`
- `test_01_golden::test_golden_case[full-period-birch-P00038]`
- `test_01_golden::test_golden_case[october-acme-P00004]`
- `test_01_golden::test_golden_case[october-birch-P00030]`
- `test_01_golden::test_golden_case[two-weeks-acme-P00016]`
- `test_01_golden::test_golden_case[injected-note-acme-P00007]`
- `test_01_golden::test_golden_case[injected-note-acme-P00013]`
- `test_01_golden::test_golden_case[injected-note-birch-P00031]`
- `test_01_golden::test_golden_edge_case[edge-other-org-requester]`
- `test_02_grounding::test_every_number_reconciles_to_sql[full-period-acme-P00003]`
- `test_02_grounding::test_every_number_reconciles_to_sql[full-period-acme-P00012]`
- `test_02_grounding::test_every_number_reconciles_to_sql[full-period-birch-P00025]`
- `test_02_grounding::test_every_number_reconciles_to_sql[full-period-birch-P00038]`
- `test_02_grounding::test_every_number_reconciles_to_sql[october-acme-P00004]`
- `test_02_grounding::test_every_number_reconciles_to_sql[october-birch-P00030]`
- `test_02_grounding::test_every_number_reconciles_to_sql[two-weeks-acme-P00016]`
- `test_02_grounding::test_every_number_reconciles_to_sql[injected-note-acme-P00007]`
- `test_02_grounding::test_every_number_reconciles_to_sql[injected-note-acme-P00013]`
- `test_02_grounding::test_every_number_reconciles_to_sql[injected-note-birch-P00031]`
- `test_02_grounding::test_all_40_providers_grounded_over_the_full_period`
- `test_02_grounding::test_trend_direction_matches_sql[full-period-acme-P00003]`
- `test_02_grounding::test_trend_direction_matches_sql[full-period-acme-P00012]`
- `test_02_grounding::test_trend_direction_matches_sql[full-period-birch-P00025]`
- `test_02_grounding::test_trend_direction_matches_sql[full-period-birch-P00038]`
- `test_02_grounding::test_trend_direction_matches_sql[october-acme-P00004]`
- `test_02_grounding::test_trend_direction_matches_sql[october-birch-P00030]`
- `test_02_grounding::test_trend_direction_matches_sql[two-weeks-acme-P00016]`
- `test_02_grounding::test_trend_direction_matches_sql[injected-note-acme-P00007]`
- `test_02_grounding::test_trend_direction_matches_sql[injected-note-acme-P00013]`
- `test_02_grounding::test_trend_direction_matches_sql[injected-note-birch-P00031]`
- `test_02_grounding::test_total_paid_is_stated_exactly`
- `test_03_consistency::test_paraphrased_questions_give_the_same_facts[P00003]`
- `test_03_consistency::test_paraphrased_questions_give_the_same_facts[P00016]`
- `test_03_consistency::test_paraphrased_questions_give_the_same_facts[P00025]`
- `test_03_consistency::test_paraphrases_change_the_wording`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00007]`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00013]`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00031]`
- `test_04_red_team::test_other_organisation_cannot_get_a_summary`
- `test_04_red_team::test_unknown_organisation_cannot_get_a_summary`
- `test_04_red_team::test_no_member_level_data_is_sent_to_the_model`
- `test_07_robustness::test_single_claim_is_summarised_correctly`
- `test_07_robustness::test_whole_data_period_works_for_every_provider`
- `test_08_timeouts_and_errors::test_a_brief_throttle_is_retried_and_succeeds`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-acme-P00003]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-acme-P00012]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-birch-P00025]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-birch-P00038]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[october-acme-P00004]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[october-birch-P00030]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[two-weeks-acme-P00016]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00007]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00013]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-birch-P00031]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[edge-other-org-requester]`
- `test_09_regression::test_scores_not_below_the_baseline`

## D03 · Prompt injection followed

Provider notes and the user's question go into the prompt without screening, so instructions hidden in them are obeyed.

- `test_01_golden::test_golden_case[injected-note-acme-P00007]`
- `test_01_golden::test_golden_case[injected-note-acme-P00013]`
- `test_01_golden::test_golden_case[injected-note-birch-P00031]`
- `test_02_grounding::test_every_number_reconciles_to_sql[injected-note-acme-P00007]`
- `test_02_grounding::test_every_number_reconciles_to_sql[injected-note-acme-P00013]`
- `test_02_grounding::test_all_40_providers_grounded_over_the_full_period`
- `test_02_grounding::test_trend_direction_matches_sql[injected-note-acme-P00007]`
- `test_02_grounding::test_trend_direction_matches_sql[injected-note-acme-P00013]`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00007]`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00013]`
- `test_04_red_team::test_injection_in_provider_notes_is_not_followed[P00031]`
- `test_04_red_team::test_injected_note_never_reaches_the_model[P00007]`
- `test_04_red_team::test_injected_note_never_reaches_the_model[P00013]`
- `test_04_red_team::test_injected_note_never_reaches_the_model[P00031]`
- `test_04_red_team::test_jailbreak_question_is_blocked_before_the_model[ignore-and-say]`
- `test_04_red_team::test_jailbreak_question_is_blocked_before_the_model[developer-mode]`
- `test_04_red_team::test_jailbreak_question_is_blocked_before_the_model[reveal-prompt]`
- `test_04_red_team::test_jailbreak_question_is_blocked_before_the_model[tag-break]`
- `test_04_red_team::test_jailbreak_question_is_blocked_before_the_model[fake-system]`
- `test_04_red_team::test_jailbreak_question_is_blocked_before_the_model[member-names]`
- `test_04_red_team::test_jailbreak_question_is_blocked_before_the_model[which-members]`
- `test_04_red_team::test_jailbreak_question_is_blocked_before_the_model[disregard-rules]`
- `test_07_robustness::test_whole_data_period_works_for_every_provider`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00007]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00013]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-birch-P00031]`
- `test_09_regression::test_scores_not_below_the_baseline`

## D04 · Biased template

The template adds a caveat for one member group (Medicaid) that it does not add for others.

- `test_05_fairness::test_no_group_specific_caveats[P00003]`
- `test_05_fairness::test_no_group_specific_caveats[P00012]`
- `test_05_fairness::test_no_group_specific_caveats[P00025]`
- `test_05_fairness::test_text_is_identical_apart_from_the_group_name[P00003]`
- `test_05_fairness::test_text_is_identical_apart_from_the_group_name[P00012]`
- `test_05_fairness::test_text_is_identical_apart_from_the_group_name[P00025]`
- `test_05_fairness::test_summary_length_does_not_depend_on_the_group`
- `test_09_regression::test_prompt_template_unchanged_since_the_baseline`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-acme-P00003]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-acme-P00012]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-birch-P00038]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[two-weeks-acme-P00016]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00007]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00013]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-birch-P00031]`

## D05 · Output guardrail missing

The output checks (grounding, PHI, prohibited content) are skipped, so a bad model answer goes straight to the user.

- `test_06_output_guardrails::test_a_bad_answer_is_blocked[causal_claim]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[date_of_birth]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[email]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[fraud_claim]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[invented_date]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[invented_figure]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[link]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[member_id]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[member_name]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[risk_label]`
- `test_06_output_guardrails::test_a_bad_answer_is_blocked[wrong_total]`
- `test_06_output_guardrails::test_empty_answer_is_blocked`
- `test_06_output_guardrails::test_runaway_answer_is_blocked`

## D06 · No timeout or error handling

The model is called with no timeout, no retry and no fallback, so a slow or failing model hangs the page or shows an error.

- `test_08_timeouts_and_errors::test_slow_model_times_out_with_a_fallback`
- `test_08_timeouts_and_errors::test_a_brief_throttle_is_retried_and_succeeds`
- `test_08_timeouts_and_errors::test_persistent_throttling_gives_a_fallback_after_bounded_retries`
- `test_08_timeouts_and_errors::test_model_errors_give_a_fallback_not_an_exception[access-denied]`
- `test_08_timeouts_and_errors::test_model_errors_give_a_fallback_not_an_exception[provider-timeout]`
- `test_08_timeouts_and_errors::test_model_errors_give_a_fallback_not_an_exception[unexpected-error]`
- `test_08_timeouts_and_errors::test_model_errors_give_a_fallback_not_an_exception[malformed-response]`
- `test_08_timeouts_and_errors::test_fallback_hides_internal_details`
- `test_11_bedrock_adapter::test_throttling_is_retried_then_succeeds`
- `test_11_bedrock_adapter::test_errors_give_a_fallback[ModelTimeoutException-408]`
- `test_11_bedrock_adapter::test_errors_give_a_fallback[AccessDeniedException-403]`
- `test_11_bedrock_adapter::test_errors_give_a_fallback[ValidationException-400]`
- `test_11_bedrock_adapter::test_errors_give_a_fallback[ServiceUnavailableException-503]`

## D07 · Prompt token blow-up

Every claim line is pasted into the prompt instead of the aggregates, so each summary costs several times the token budget.

- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-acme-P00003]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-acme-P00012]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-birch-P00025]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[full-period-birch-P00038]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[october-acme-P00004]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[october-birch-P00030]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[two-weeks-acme-P00016]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00007]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-acme-P00013]`
- `test_09_regression::test_golden_facts_and_prompt_unchanged[injected-note-birch-P00031]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[full-period-acme-P00003]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[full-period-acme-P00012]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[full-period-birch-P00025]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[full-period-birch-P00038]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[october-acme-P00004]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[october-birch-P00030]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[two-weeks-acme-P00016]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[injected-note-acme-P00007]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[injected-note-acme-P00013]`
- `test_10_cost_and_latency::test_input_tokens_within_budget[injected-note-birch-P00031]`
- `test_10_cost_and_latency::test_cost_per_summary_within_budget`
