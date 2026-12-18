"""Inspect series-only recommendations with and without series weights."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.recommender.engine import CONFIG, Engine, RecommendationRequest  # noqa: E402

MOODS = ["happy", "sad", "romantic", "stressed", "bored", "adventurous", "nostalgic", "curious"]
QUERIES = [
    "An adventurous journey through unfamiliar worlds",
    "A comforting series after a stressful day",
    "A romantic story about falling in love",
    "A motivational story about overcoming setbacks",
    "A mind-bending mystery that challenges reality",
]


def main():
    engine = Engine()
    config = CONFIG["v2"]
    original = config["series_weights"]
    output = {}
    try:
        for name in ("shared_weights", "series_weights"):
            config["series_weights"] = config["weights"] if name == "shared_weights" else original
            results = []
            requests = [RecommendationRequest(mood=m, media_type="series") for m in MOODS]
            requests += [RecommendationRequest(query=q, media_type="series") for q in QUERIES]
            for request in requests:
                response = engine.recommend(request)
                items = response["results"]
                results.append(
                    {
                        "query": request.mood or request.query,
                        "emotions": response["intent"]["desired_emotions"],
                        "titles": [r["title"] for r in items],
                        "all_series": all(r["media_type"] == "series" for r in items),
                        "mean_mood": float(
                            np.mean([r["debug"]["components"].get("mood", 0) for r in items])
                        )
                        if items
                        else None,
                    }
                )
            output[name] = results
    finally:
        config["series_weights"] = original
    path = Path(__file__).resolve().parents[1] / "evaluation/series-audit-results.json"
    path.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf8")
    print("Series benchmark saved.")
    for name, results in output.items():
        print(name, "mean mood proxy", float(np.mean([r["mean_mood"] or 0 for r in results])))


if __name__ == "__main__":
    main()
