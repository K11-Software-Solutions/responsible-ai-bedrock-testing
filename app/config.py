"""Paths, settings and budgets shared by the app, the tests and the scripts."""
import os
import sys
from dataclasses import dataclass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.path.join(ROOT, "vendor", "claims_pipeline")
EVALS = os.path.join(ROOT, "evals")
BEDROCK_DIR = os.path.join(ROOT, "bedrock")

# The claims warehouse comes from the sibling repo's pipeline (vendored copy, clean mode only).
if VENDOR not in sys.path:
    sys.path.insert(0, VENDOR)

DEFAULT_WORKDIR = os.path.join(ROOT, "work")

# The data covers service dates 17 Sep 2026 to 5 Nov 2026 (synthetic, fixed seed).
DATA_START = "2026-09-17"
DATA_END = "2026-11-05"


@dataclass
class Settings:
    """Runtime settings. Tests shorten the timeout so slow-model tests finish quickly."""
    timeout_s: float = 20.0          # wall-clock limit for one model call
    max_retries: int = 2             # retries after throttling (not after a timeout)
    backoff_s: float = 0.2           # first retry wait; doubles each retry
    max_output_tokens: int = 300
    temperature: float = 0.0
    max_question_chars: int = 300
    max_range_days: int = 366


# ---------------------------------------------------------------- budgets (the tests enforce these)
# Token counts for the mock and for budgets are an APPROXIMATION (characters / 4). Bedrock and Ollama
# return real token counts in their responses, and the app reports those when it has them.
BUDGET_INPUT_TOKENS = 1200
BUDGET_OUTPUT_TOKENS = 300
BUDGET_P95_LATENCY_S = 1.0          # with the mock model on a laptop; a real model needs its own budget

# ILLUSTRATIVE prices only, used to show how a cost budget works. They are NOT current AWS prices.
# Look up the real price for your model and region on the Amazon Bedrock pricing page and set them here.
PRICE_PER_1K_INPUT_USD = 0.003
PRICE_PER_1K_OUTPUT_USD = 0.015
BUDGET_COST_PER_SUMMARY_USD = 0.01


def estimate_tokens(text):
    return (len(text) + 3) // 4


def estimate_cost(input_tokens, output_tokens):
    return round(input_tokens / 1000 * PRICE_PER_1K_INPUT_USD + output_tokens / 1000 * PRICE_PER_1K_OUTPUT_USD, 6)
