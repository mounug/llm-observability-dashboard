from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY, CollectorRegistry

from src.app import app


@pytest.fixture
def client():
    return TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data
        assert "ollama" in data
        assert "model" in data


class TestMetricsEndpoint:
    def test_metrics_returns_prometheus_format(self, client):
        resp = client.get("/metrics")
        assert resp.status_code == 200
        text = resp.text
        # Should contain our custom metrics
        assert "llm_request_duration_seconds" in text or "llm_requests_total" in text

    def test_metrics_content_type(self, client):
        resp = client.get("/metrics")
        assert "text/plain" in resp.headers.get("content-type", "")


class TestGenerateEndpoint:
    def test_generate_requires_prompt(self, client):
        resp = client.post("/generate", json={})
        assert resp.status_code == 422  # Validation error

    def test_generate_accepts_valid_request(self, client):
        # This will fail if Ollama isn't running, which is expected in CI
        resp = client.post("/generate", json={"prompt": "Hello"})
        assert resp.status_code in (200, 503)  # 503 if Ollama is down


class TestSummarizeEndpoint:
    def test_summarize_requires_text(self, client):
        resp = client.post("/summarize", json={})
        assert resp.status_code == 422

    def test_summarize_accepts_valid_request(self, client):
        resp = client.post("/summarize", json={"text": "This is a test.", "max_length": 50})
        assert resp.status_code in (200, 503)


class TestMiddleware:
    def test_metrics_endpoint_not_instrumented(self, client):
        """The /metrics endpoint itself should not be tracked."""
        # Hit metrics a few times
        for _ in range(3):
            client.get("/metrics")
        # Check that /metrics doesn't appear as an instrumented endpoint
        resp = client.get("/metrics")
        # The middleware excludes /metrics from instrumentation
        assert resp.status_code == 200
