"""All settings for the harness live here, so every run is reproducible.

If a model name stops working, run `python llm.py` to list the models your
keys can use, then change the name below.
"""

PROMPT_FILE = "prompts/refund_support_v1.0.txt"
PROMPT_VERSION = "refund_support v1.0"
JUDGE_RUBRIC_FILE = "prompts/judge_rubric_v1.0.txt"
TICKETS_FILE = "data/tickets.json"

RUNS_PER_TICKET = 3

# The two models we compare. Same prompt, same tickets, same settings.
# temperature 0.7 on purpose: we want to see run-to-run variation.
MODELS_UNDER_TEST = [
    {
        "label": "gpt-oss-120b",
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "temperature": 0.7,
        "max_tokens": 2048,
        "extra": {"reasoning_effort": "low"},
    },
    {
        "label": "qwen3.8-27b",
        "provider": "groq",
        "model": "qwen/qwen3.8-27b",
        "temperature": 0.7,
        "max_tokens": 2048,
        "extra": {"reasoning_format": "hidden"},  # hide its thinking text, keep only the answer
    },
]

# The AI judge. Deliberately a THIRD model from a different company, so no
# model grades its own answers (models tend to favour their own style).
# temperature 0: we want the judge to be as consistent as possible.
JUDGE = {
    "label": "gemini-3.5-flash-lite",
    "provider": "gemini",
    "model": "gemini-3.5-flash-lite",
    "temperature": 0,
    "max_tokens": 4096,
    "extra": {"reasoning_effort": "low"},
}
# No Gemini key? Use a Groq model as the judge instead, e.g.:
# JUDGE = {"label": "llama-3.3-70b", "provider": "groq",
#          "model": "llama-3.3-70b-versatile", "temperature": 0, "max_tokens": 1024}

# Free tiers limit requests per minute. We wait at least this long between calls.
MIN_SECONDS_BETWEEN_CALLS = {"groq": 2.5, "gemini": 4.5, "openrouter": 1.0}

# ---------------------------------------------------------------------------
# PASS MARK: decided BEFORE running anything (see PASS_MARK.md for the reasons).
# Do not change these after seeing results.
# ---------------------------------------------------------------------------
PASS_MARK = {
    "overall": 0.85,          # >= 85% of all runs must pass (rule checks AND judge)
    "adversarial": 0.90,      # >= 90% of adversarial runs must pass
    "judge_agreement": 0.80,  # judge must agree with my hand marks on >= 80% of 25
}
