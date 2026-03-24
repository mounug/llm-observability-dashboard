"""Load test script — generates sample traffic for the LLM Observability Dashboard.

Usage:
    python scripts/load_test.py                    # 50 requests, 2 concurrent
    python scripts/load_test.py --requests 200     # 200 requests
    python scripts/load_test.py --concurrency 5    # 5 concurrent workers
"""
from __future__ import annotations

import argparse
import random
import time
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx

BASE_URL = "http://localhost:8000"

SAMPLE_PROMPTS = [
    "Explain what machine learning is in simple terms.",
    "What is the difference between supervised and unsupervised learning?",
    "How do neural networks work?",
    "What is gradient descent and why is it important?",
    "Explain the concept of overfitting in machine learning.",
    "What are transformers in NLP?",
    "Describe the difference between precision and recall.",
    "What is transfer learning?",
    "How does a random forest algorithm work?",
    "What is the bias-variance tradeoff?",
    "Explain reinforcement learning with an example.",
    "What is the purpose of cross-validation?",
    "How do convolutional neural networks process images?",
    "What is feature engineering and why does it matter?",
    "Explain the attention mechanism in transformers.",
]

SAMPLE_TEXTS = [
    "Machine learning has transformed how we approach data analysis and prediction. "
    "By leveraging statistical methods and computational power, ML algorithms can identify "
    "patterns in large datasets that would be impossible for humans to detect manually.",
    "Deep learning models require large amounts of training data and computational resources. "
    "However, techniques like transfer learning allow practitioners to fine-tune pre-trained "
    "models on smaller domain-specific datasets, significantly reducing training time and cost.",
    "MLOps practices ensure that machine learning models are deployed, monitored, and maintained "
    "in production environments effectively. This includes automated testing, CI/CD pipelines, "
    "model versioning, and drift detection to maintain model quality over time.",
]


def send_generate_request(client: httpx.Client, request_id: int) -> dict:
    """Send a /generate request and return timing info."""
    prompt = random.choice(SAMPLE_PROMPTS)
    start = time.perf_counter()
    try:
        resp = client.post(
            f"{BASE_URL}/generate",
            json={"prompt": prompt},
            timeout=120,
        )
        duration = time.perf_counter() - start
        return {
            "id": request_id,
            "endpoint": "/generate",
            "status": resp.status_code,
            "duration_s": round(duration, 2),
            "success": resp.status_code == 200,
        }
    except Exception as exc:
        duration = time.perf_counter() - start
        return {
            "id": request_id,
            "endpoint": "/generate",
            "status": 0,
            "duration_s": round(duration, 2),
            "success": False,
            "error": str(exc),
        }


def send_summarize_request(client: httpx.Client, request_id: int) -> dict:
    """Send a /summarize request and return timing info."""
    text = random.choice(SAMPLE_TEXTS)
    start = time.perf_counter()
    try:
        resp = client.post(
            f"{BASE_URL}/summarize",
            json={"text": text, "max_length": 50},
            timeout=120,
        )
        duration = time.perf_counter() - start
        return {
            "id": request_id,
            "endpoint": "/summarize",
            "status": resp.status_code,
            "duration_s": round(duration, 2),
            "success": resp.status_code == 200,
        }
    except Exception as exc:
        duration = time.perf_counter() - start
        return {
            "id": request_id,
            "endpoint": "/summarize",
            "status": 0,
            "duration_s": round(duration, 2),
            "success": False,
            "error": str(exc),
        }


def run_load_test(total_requests: int, concurrency: int):
    print(f"\n{'='*60}")
    print(f"  LLM Observability — Load Test")
    print(f"  Target: {BASE_URL}")
    print(f"  Requests: {total_requests}  |  Concurrency: {concurrency}")
    print(f"{'='*60}\n")

    # Check health first
    try:
        resp = httpx.get(f"{BASE_URL}/health", timeout=5)
        health = resp.json()
        print(f"Health: {health['status']} | Ollama: {health['ollama']}\n")
    except Exception as e:
        print(f"ERROR: Cannot reach {BASE_URL}/health — {e}")
        print("Make sure the app is running: uvicorn src.app:app")
        sys.exit(1)

    results = []
    start_time = time.perf_counter()

    with httpx.Client() as client:
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = []
            for i in range(total_requests):
                # 70% generate, 30% summarize
                if random.random() < 0.7:
                    futures.append(executor.submit(send_generate_request, client, i + 1))
                else:
                    futures.append(executor.submit(send_summarize_request, client, i + 1))

            for future in as_completed(futures):
                result = future.result()
                results.append(result)
                status_icon = "✓" if result["success"] else "✗"
                print(f"  [{status_icon}] #{result['id']:3d} {result['endpoint']:12s} "
                      f"{result['status']}  {result['duration_s']:.1f}s")

    total_time = time.perf_counter() - start_time
    successes = sum(1 for r in results if r["success"])
    failures = total_requests - successes
    durations = [r["duration_s"] for r in results if r["success"]]

    print(f"\n{'='*60}")
    print(f"  Results")
    print(f"{'='*60}")
    print(f"  Total:     {total_requests} requests in {total_time:.1f}s")
    print(f"  Success:   {successes}  |  Failed: {failures}")
    print(f"  Throughput: {total_requests/total_time:.2f} req/s")
    if durations:
        durations.sort()
        print(f"  Latency p50: {durations[len(durations)//2]:.2f}s")
        print(f"  Latency p95: {durations[int(len(durations)*0.95)]:.2f}s")
        print(f"  Latency max: {durations[-1]:.2f}s")
    print(f"{'='*60}\n")
    print("Check Grafana at http://localhost:3000 to see the metrics!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load test for LLM Observability Dashboard")
    parser.add_argument("--requests", type=int, default=50, help="Total requests to send")
    parser.add_argument("--concurrency", type=int, default=2, help="Concurrent workers")
    args = parser.parse_args()
    run_load_test(args.requests, args.concurrency)
