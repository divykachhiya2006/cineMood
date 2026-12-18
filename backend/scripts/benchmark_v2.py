"""Compare recommendation versions on authored scenarios using local CPU."""

import json
import sys
import time
from itertools import combinations
from pathlib import Path

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.recommender.engine import CONFIG, Engine, RecommendationRequest, genre_set  # noqa: E402
from scripts.evaluate_model import satisfies  # noqa: E402


def main():
    root = Path(__file__).resolve().parents[1]
    queries = json.loads((root / "evaluation/queries.json").read_text(encoding="utf8"))
    # One development query per category provides a bounded CPU comparison.
    chosen = {}
    for query in queries:
        if query["split"] == "development":
            chosen.setdefault(query["category"], query)
    engine = Engine()
    lookup = {r["key"]: r for r in engine.rows}
    config = CONFIG["v2"]
    original = config.copy()
    results = {}
    try:
        for name, version, cross, count in [
            ("existing", 1, False, 30),
            ("semantic_hybrid", 2, False, 30),
            ("cross_20", 2, True, 20),
            ("cross_30", 2, True, 30),
            ("cross_50", 2, True, 50),
        ]:
            engine.ranking_version = version
            config.update(cross_encoder=cross, rerank_candidates=count)
            engine.reranker_failed = False
            values = []
            for query in chosen.values():
                request = RecommendationRequest(text=query["text"], controls=query["controls"])
                start = time.perf_counter()
                response = engine.recommend(request)
                elapsed = time.perf_counter() - start
                rows = [lookup[r["id"]] for r in response["results"]]
                emotions = query["expected_emotions"]
                pairs = [
                    1
                    - len(genre_set(a["genres"]) & genre_set(b["genres"]))
                    / max(1, len(genre_set(a["genres"]) | genre_set(b["genres"])))
                    for a, b in combinations(rows, 2)
                    if a["genres"] and b["genres"]
                ]
                values.append(
                    {
                        "latency": elapsed,
                        "constraint": np.mean(
                            [satisfies(r, query["expected_constraints"]) for r in rows]
                        )
                        if rows
                        else None,
                        "emotion_proxy": np.mean(
                            [np.mean([r["emotions"].get(e, 0) for e in emotions]) for r in rows]
                        )
                        if rows and emotions
                        else None,
                        "diversity": np.mean(pairs) if pairs else None,
                        "returned": len(rows),
                        "cross_used": any(
                            "contextual" in r["debug"]["components"] for r in response["results"]
                        ),
                    }
                )
            latencies = [v["latency"] for v in values]
            results[name] = {
                "queries": len(values),
                "mean_seconds": float(np.mean(latencies)),
                "p95_seconds": float(np.percentile(latencies, 95)),
                "rss_mib": psutil.Process().memory_info().rss / 2**20,
                "cross_requests": sum(v["cross_used"] for v in values),
                **{
                    k: float(np.mean([v[k] for v in values if v[k] is not None]))
                    if any(v[k] is not None for v in values)
                    else None
                    for k in ("constraint", "emotion_proxy", "diversity", "returned")
                },
            }
            print(name, results[name], flush=True)
    finally:
        config.update(original)
    output = root / "evaluation/v2-benchmark.json"
    output.write_text(json.dumps(results, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
