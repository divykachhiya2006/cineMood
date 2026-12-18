"""Development-only sensitivity checks. No relevance winner without labels."""

import copy
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.recommender.engine import CONFIG, Engine, RecommendationRequest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main():
    queries = json.loads((ROOT / "evaluation/final-v2/queries.json").read_text())
    development = [q for q in queries if q["split"] == "development"][::7]
    engine = Engine()
    original = copy.deepcopy(CONFIG)
    variants = [
        ("current", {}),
        ("mood_035", {"mood": 0.35, "semantic": 0.15}),
        ("semantic_025", {"mood": 0.25, "semantic": 0.25}),
        ("quality_010", {"quality": 0.10, "mood": 0.25}),
        ("cross_contextual_020", {"cross_encoder": True, "contextual": 0.20, "mood": 0.40}),
        ("cross_contextual_040", {"cross_encoder": True, "contextual": 0.40, "mood": 0.20}),
        ("pool_100", {"retrieval_candidates": 100}),
        ("pool_200", {"retrieval_candidates": 200}),
        ("threshold_018", {"minimum_semantic": 0.18}),
        ("threshold_006", {"minimum_semantic": 0.06}),
        ("mmr_085", {"mmr_lambda": 0.85}),
    ]
    results = []
    try:
        for name, changes in variants:
            CONFIG.clear()
            CONFIG.update(copy.deepcopy(original))
            for key, value in changes.items():
                if key in CONFIG["v2"]["weights"]:
                    CONFIG["v2"]["weights"][key] = value
                    CONFIG["v2"]["series_weights"][key] = value
                elif key == "mmr_lambda":
                    CONFIG[key] = value
                else:
                    CONFIG["v2"][key] = value
            elapsed = []
            returned = []
            for query in development:
                start = time.perf_counter()
                response = engine.recommend(
                    RecommendationRequest(text=query["text"], controls=query["controls"])
                )
                if CONFIG["v2"]["cross_encoder"] and engine.reranker_failed:
                    raise RuntimeError("Cross-encoder failed during sensitivity trial")
                elapsed.append(time.perf_counter() - start)
                returned.append(len(response["results"]))
            results.append(
                {
                    "variant": name,
                    "development_queries": len(development),
                    "mean_latency_seconds": sum(elapsed) / len(elapsed),
                    "mean_returned": sum(returned) / len(returned),
                    "human_precision_at_8": "",
                    "human_ndcg_at_8": "",
                    "configuration": json.dumps(CONFIG, sort_keys=True),
                    "query_ids": "|".join(q["id"] for q in development),
                }
            )
            print("Checked", name, flush=True)
    finally:
        CONFIG.clear()
        CONFIG.update(original)
    with (ROOT / "evaluation/final-v2/sensitivity.csv").open(
        "w", newline="", encoding="utf8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main()
