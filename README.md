# LLM Observability Dashboard

Production-grade observability stack for LLM applications. Monitors latency, token usage, error rates, and model health using **Prometheus + Grafana** with pre-built dashboards and alerting rules.

## Architecture

```
FastAPI App (instrumented)  →  Prometheus (scrape + store)  →  Grafana (visualize + alert)
     ↓
 Ollama (Llama3)
```

### What Gets Monitored

| Metric | Type | Description |
|---|---|---|
| `llm_request_duration_seconds` | Histogram | Latency per model/endpoint (p50, p90, p95, p99) |
| `llm_requests_total` | Counter | Total requests by model, endpoint, status |
| `llm_request_errors_total` | Counter | Error count by type (client, server, connection) |
| `llm_input_tokens_total` | Counter | Prompt token consumption |
| `llm_output_tokens_total` | Counter | Completion token consumption |
| `llm_tokens_per_request` | Histogram | Token distribution per request |
| `llm_response_length_chars` | Histogram | Response character length |
| `llm_active_requests` | Gauge | In-flight concurrent requests |
| `llm_model_load_time_seconds` | Gauge | Model initialization latency |

### Alerting Rules

| Alert | Condition | Severity |
|---|---|---|
| HighLatencyP95 | p95 > 5s for 2m | Warning |
| HighErrorRate | Error rate > 5% for 2m | Critical |
| TokenBudgetExceeded | >50K tokens/hour | Warning |
| OllamaUnreachable | Target down for 1m | Critical |
| HighActiveRequests | >10 concurrent for 1m | Warning |

## Tech Stack

- **API:** FastAPI with auto-instrumented Prometheus middleware
- **LLM:** Ollama (Llama3) — local, no API keys
- **Metrics:** prometheus-client (Python) + Prometheus server
- **Dashboards:** Grafana with 3 pre-provisioned dashboards
- **Infrastructure:** Docker Compose

## Quick Start

### Prerequisites

- Docker & Docker Compose
- [Ollama](https://ollama.ai/) running locally with Llama3: `ollama pull llama3`

### Launch the Stack

```bash
git clone https://github.com/mounug/llm-observability-dashboard.git
cd llm-observability-dashboard
docker-compose up --build
```

This starts:
- **FastAPI app** on http://localhost:8000
- **Prometheus** on http://localhost:9090
- **Grafana** on http://localhost:3000 (admin / observability)

### Run the Load Test

Generate sample traffic to populate the dashboards:

```bash
pip install httpx
python scripts/load_test.py --requests 50 --concurrency 2
```

### Explore Dashboards

Open Grafana at http://localhost:3000 and find 3 dashboards:

1. **LLM Overview** — Request rate, latency percentiles (p50/p95/p99), error rate, active requests
2. **Token Usage** — Input/output token consumption, per-request distribution, hourly budget tracking
3. **Model Health** — Response time trends, error patterns, success rate, model load time

### API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/generate` | POST | Text generation (instrumented) |
| `/summarize` | POST | Text summarization (instrumented) |
| `/health` | GET | Health check with Ollama status |
| `/metrics` | GET | Prometheus scrape endpoint |

### Run Without Docker

```bash
pip install -r requirements.txt
uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload
```

Metrics are available at http://localhost:8000/metrics in Prometheus exposition format.

### Run Tests

```bash
pytest tests/ -v
```

## Project Structure

```
src/
├── app.py          # FastAPI application with instrumented endpoints
├── metrics.py      # Prometheus metric definitions (histograms, counters, gauges)
├── middleware.py    # Auto-instrumentation middleware for all requests
└── llm_client.py   # Ollama client with built-in metric recording

grafana/
├── dashboards/     # 3 pre-built Grafana dashboards (JSON)
└── provisioning/   # Auto-provisioning config for datasources + dashboards

config/
├── prometheus.yml      # Prometheus scrape configuration
└── alerting_rules.yml  # 5 production alerting rules
```

## Author

**Mounika Gupta** — [GitHub](https://github.com/mounug)
