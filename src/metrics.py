from __future__ import annotations

from prometheus_client import Counter, Histogram, Gauge, Info

# ── Request Metrics ─────────────────────────────────────────────────

LLM_REQUEST_DURATION = Histogram(
    "llm_request_duration_seconds",
    "Time spent processing LLM requests",
    labelnames=["model", "endpoint", "status"],
    buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0),
)

LLM_REQUESTS_TOTAL = Counter(
    "llm_requests_total",
    "Total number of LLM requests",
    labelnames=["model", "endpoint", "status"],
)

LLM_REQUEST_ERRORS = Counter(
    "llm_request_errors_total",
    "Total number of LLM request errors",
    labelnames=["model", "endpoint", "error_type"],
)

# ── Token Metrics ───────────────────────────────────────────────────

LLM_INPUT_TOKENS = Counter(
    "llm_input_tokens_total",
    "Total input (prompt) tokens consumed",
    labelnames=["model", "endpoint"],
)

LLM_OUTPUT_TOKENS = Counter(
    "llm_output_tokens_total",
    "Total output (completion) tokens generated",
    labelnames=["model", "endpoint"],
)

LLM_TOKENS_PER_REQUEST = Histogram(
    "llm_tokens_per_request",
    "Tokens per request (input + output)",
    labelnames=["model", "endpoint"],
    buckets=(10, 50, 100, 250, 500, 1000, 2000, 5000),
)

# ── Quality Metrics ─────────────────────────────────────────────────

LLM_RESPONSE_QUALITY = Gauge(
    "llm_response_quality_score",
    "Quality score of the last LLM response (0-1)",
    labelnames=["model", "endpoint"],
)

LLM_RESPONSE_LENGTH = Histogram(
    "llm_response_length_chars",
    "Character length of LLM responses",
    labelnames=["model"],
    buckets=(50, 100, 250, 500, 1000, 2500, 5000),
)

# ── System Metrics ──────────────────────────────────────────────────

LLM_MODEL_LOAD_TIME = Gauge(
    "llm_model_load_time_seconds",
    "Time to load/initialize the model",
    labelnames=["model"],
)

LLM_ACTIVE_REQUESTS = Gauge(
    "llm_active_requests",
    "Number of currently in-flight LLM requests",
    labelnames=["model"],
)

LLM_MODEL_INFO = Info(
    "llm_model",
    "Information about the LLM model in use",
)

# ── Token Budget ────────────────────────────────────────────────────

LLM_TOKEN_BUDGET_REMAINING = Gauge(
    "llm_token_budget_remaining",
    "Remaining tokens in the hourly budget",
    labelnames=["model"],
)
