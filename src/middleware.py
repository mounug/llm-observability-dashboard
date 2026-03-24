from __future__ import annotations

import time
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.metrics import (
    LLM_REQUEST_DURATION,
    LLM_REQUESTS_TOTAL,
    LLM_REQUEST_ERRORS,
    LLM_ACTIVE_REQUESTS,
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Auto-instruments FastAPI request metrics for Prometheus.

    Captures latency, status code, and error counts per endpoint.
    Excludes /metrics and /health from instrumentation.
    """

    EXCLUDED_PATHS = {"/metrics", "/health", "/favicon.ico", "/docs", "/openapi.json"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in self.EXCLUDED_PATHS:
            return await call_next(request)

        endpoint = request.url.path
        model = request.query_params.get("model", "default")

        LLM_ACTIVE_REQUESTS.labels(model=model).inc()
        start = time.perf_counter()

        try:
            response = await call_next(request)
            duration = time.perf_counter() - start
            status = str(response.status_code)

            LLM_REQUEST_DURATION.labels(
                model=model, endpoint=endpoint, status=status
            ).observe(duration)

            LLM_REQUESTS_TOTAL.labels(
                model=model, endpoint=endpoint, status=status
            ).inc()

            if response.status_code >= 400:
                error_type = "client_error" if response.status_code < 500 else "server_error"
                LLM_REQUEST_ERRORS.labels(
                    model=model, endpoint=endpoint, error_type=error_type
                ).inc()

            return response

        except Exception as exc:
            duration = time.perf_counter() - start
            LLM_REQUEST_DURATION.labels(
                model=model, endpoint=endpoint, status="500"
            ).observe(duration)
            LLM_REQUESTS_TOTAL.labels(
                model=model, endpoint=endpoint, status="500"
            ).inc()
            LLM_REQUEST_ERRORS.labels(
                model=model, endpoint=endpoint, error_type="exception"
            ).inc()
            raise

        finally:
            LLM_ACTIVE_REQUESTS.labels(model=model).dec()
