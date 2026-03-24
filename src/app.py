from __future__ import annotations

import logging
import time
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from src.llm_client import InstrumentedOllamaClient
from src.middleware import PrometheusMiddleware
from src.metrics import LLM_RESPONSE_QUALITY, LLM_MODEL_INFO

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Load config
config_path = Path(__file__).resolve().parent.parent / "config" / "settings.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)

# Initialize app
app = FastAPI(
    title="LLM Observability Demo",
    description="Instrumented LLM API with Prometheus metrics for observability",
    version="1.0.0",
)
app.add_middleware(PrometheusMiddleware)

# Initialize LLM client
llm = InstrumentedOllamaClient(
    base_url=config["ollama"]["base_url"],
    model=config["ollama"]["model"],
    timeout=config["ollama"]["timeout"],
)

LLM_MODEL_INFO.info({"model": config["ollama"]["model"], "backend": "ollama"})


# ── Request/Response Models ─────────────────────────────────────────

class GenerateRequest(BaseModel):
    prompt: str
    model: str | None = None
    temperature: float = 0.7

class GenerateResponse(BaseModel):
    response: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: float

class SummarizeRequest(BaseModel):
    text: str
    max_length: int = 200
    model: str | None = None

class SummarizeResponse(BaseModel):
    summary: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


# ── Endpoints ───────────────────────────────────────────────────────

@app.get("/health")
def health_check():
    """Health check endpoint."""
    ollama_ok = llm.is_available()
    return {
        "status": "healthy" if ollama_ok else "degraded",
        "ollama": "connected" if ollama_ok else "unreachable",
        "model": config["ollama"]["model"],
    }


@app.post("/generate", response_model=GenerateResponse)
def generate(req: GenerateRequest):
    """Generate text from a prompt. Fully instrumented with Prometheus metrics."""
    try:
        result = llm.generate(
            prompt=req.prompt,
            endpoint="/generate",
            model_override=req.model,
        )
        return GenerateResponse(**result)
    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error("Generation failed: %s", e)
        raise HTTPException(status_code=500, detail="LLM generation failed")


@app.post("/summarize", response_model=SummarizeResponse)
def summarize(req: SummarizeRequest):
    """Summarize text. Instrumented with token and latency metrics."""
    prompt = (
        f"Summarize the following text in {req.max_length} words or fewer. "
        f"Be concise and capture the key points.\n\n"
        f"Text: {req.text}\n\nSummary:"
    )
    try:
        result = llm.generate(
            prompt=prompt,
            endpoint="/summarize",
            model_override=req.model,
        )
        return SummarizeResponse(
            summary=result["response"],
            model=result["model"],
            input_tokens=result["input_tokens"],
            output_tokens=result["output_tokens"],
            latency_ms=result["latency_ms"],
        )
    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error("Summarization failed: %s", e)
        raise HTTPException(status_code=500, detail="Summarization failed")


@app.get("/metrics")
def metrics():
    """Prometheus scrape endpoint — exposes all collected metrics."""
    return PlainTextResponse(
        content=generate_latest().decode("utf-8"),
        media_type=CONTENT_TYPE_LATEST,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.app:app",
        host=config["server"]["host"],
        port=config["server"]["port"],
        reload=True,
    )
