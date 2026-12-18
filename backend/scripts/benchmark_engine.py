"""Measure local CPU latency and memory on the actual catalog."""

import json
import platform
import sys
import time
import tracemalloc
from datetime import UTC, datetime
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import BACKEND_ROOT  # noqa: E402
from app.recommender.artifacts import fingerprint  # noqa: E402
from app.recommender.engine import Engine, RecommendationRequest  # noqa: E402

QUERIES = [
    "I am sad and want to laugh",
    "Hindi comedy under 120 minutes",
    "Something like Interstellar",
    "Something romantic but nothing sad",
    "Surprise me",
    "A thriller for the weekend",
]


def benchmark():
    results = {
        "generated_at": datetime.now(UTC).isoformat(),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "logical_cpus": psutil.cpu_count(),
            "physical_cpus": psutil.cpu_count(logical=False),
        },
    }
    for fallback in [False, True]:
        tracemalloc.start()
        start = time.perf_counter()
        engine = Engine(force_lexical=fallback)
        loading = time.perf_counter() - start
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        timings = []
        for query in QUERIES:
            start = time.perf_counter()
            cpu_start = time.process_time()
            response = engine.recommend(RecommendationRequest(text=query))
            timings.append(
                {
                    "query": query,
                    "seconds": time.perf_counter() - start,
                    "cpu_seconds": time.process_time() - cpu_start,
                    "returned": len(response["results"]),
                    "mode": response["mode"],
                    "eligible": response["eligible"],
                    "identifiers": [
                        f"{r['media_type']}:{r['source_id']}" for r in response["results"]
                    ],
                }
            )
        mode = "semantic" if engine.vectors is not None else "tfidf"
        label = "tfidf" if fallback else "automatic_" + mode
        results[label] = {
            "load_seconds": loading,
            "queries": timings,
            "catalog_size": len(engine.rows),
            "dataset_fingerprint": fingerprint(engine.rows),
            "load_python_peak_bytes": peak,
            "process_rss_bytes": psutil.Process().memory_info().rss,
        }
        del engine
    output = BACKEND_ROOT.parent / "docs/recommendation-benchmark.json"
    output.write_text(json.dumps(results, indent=2))
    print("Wrote docs/recommendation-benchmark.json")


if __name__ == "__main__":
    benchmark()
