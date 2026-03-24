from __future__ import annotations

import time
import logging
from typing import Optional

import httpx

from src.metrics import (
    LLM_INPUT_TOKENS,
    LLM_OUTPUT_TOKENS,
    LLM_TOKENS_PER_REQUEST,
    LLM_RESPONSE_LENGTH,
    LLM_MODEL_LOAD_TIME,
    LLM_REQUEST_ERRORS,
)

logger = logging.getLogger(__name__)


class InstrumentedOllamaClient:
    """Ollama client with built-in Prometheus metric instrumentation.

    Every call automatically records latency, token counts, and errors.
    """

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3", timeout: int = 120):
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self._check_model_availability()

    def _check_model_availability(self):
        """Probe Ollama and record model load time."""
        start = time.perf_counter()
        try:
            resp = httpx.get(f"{self.base_url}/api/tags", timeout=10)
            resp.raise_for_status()
            load_time = time.perf_counter() - start
            LLM_MODEL_LOAD_TIME.labels(model=self.model).set(load_time)
            models = [m["name"] for m in resp.json().get("models", [])]
            logger.info("Ollama available. Models: %s", models)
        except Exception as exc:
            logger.warning("Ollama not reachable: %s", exc)

    def generate(self, prompt: str, endpoint: str = "/generate", model_override: Optional[str] = None) -> dict:
        """Generate text and record all metrics.

        Returns dict with: response, model, input_tokens, output_tokens, latency_ms.
        """
        model = model_override or self.model

        try:
            resp = httpx.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.7},
                },
                timeout=self.timeout,
            )
            resp.raise_for_status()
            data = resp.json()
        except httpx.ConnectError:
            LLM_REQUEST_ERRORS.labels(model=model, endpoint=endpoint, error_type="connection").inc()
            raise ConnectionError(f"Ollama not running at {self.base_url}")
        except httpx.HTTPStatusError as exc:
            LLM_REQUEST_ERRORS.labels(model=model, endpoint=endpoint, error_type="http").inc()
            raise

        response_text = data.get("response", "")
        input_tokens = data.get("prompt_eval_count", len(prompt.split()))
        output_tokens = data.get("eval_count", len(response_text.split()))
        total_tokens = input_tokens + output_tokens

        # Record metrics
        LLM_INPUT_TOKENS.labels(model=model, endpoint=endpoint).inc(input_tokens)
        LLM_OUTPUT_TOKENS.labels(model=model, endpoint=endpoint).inc(output_tokens)
        LLM_TOKENS_PER_REQUEST.labels(model=model, endpoint=endpoint).observe(total_tokens)
        LLM_RESPONSE_LENGTH.labels(model=model).observe(len(response_text))

        return {
            "response": response_text,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "latency_ms": data.get("total_duration", 0) / 1_000_000,  # ns → ms
        }

    def is_available(self) -> bool:
        try:
            resp = httpx.get(f"{self.base_url}/api/tags", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False
