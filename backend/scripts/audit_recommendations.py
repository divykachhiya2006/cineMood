"""Inspect top recommendations and catalog quality for the ML audit."""

import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.recommender.artifacts import DATABASE, catalog, fingerprint, read_artifact  # noqa: E402, I001
from app.recommender.engine import Engine, RecommendationRequest  # noqa: E402


MOODS = ["happy", "sad", "romantic", "stressed", "bored", "adventurous", "nostalgic", "curious"]


def inspect_catalog() -> dict:
    rows = catalog(DATABASE)
    by_media = Counter(row["media_type"] for row in rows)
    stats = {"rows": len(rows), "media": dict(by_media), "fingerprint": fingerprint(rows)}
    for media in ("movie", "series"):
        subset = [row for row in rows if row["media_type"] == media]
        stats[media] = {
            "missing_overview": sum(not row["overview"] for row in subset),
            "missing_keywords": sum(not row["keywords"] for row in subset),
            "missing_genres": sum(not row["genres"] for row in subset),
            "missing_rating": sum(row["rating"] is None for row in subset),
            "missing_weighted_rating": sum(row["weighted_rating"] is None for row in subset),
            "duplicate_source_ids": len(subset) - len({row["source_id"] for row in subset}),
            "emotion_means": {
                emotion: round(
                    sum(row["emotions"].get(emotion, 0) for row in subset) / max(1, len(subset)), 4
                )
                for emotion in (
                    "adventurous",
                    "exciting",
                    "feel-good",
                    "comforting",
                    "romantic",
                    "nostalgic",
                    "curious",
                )
            },
            "genres": Counter(genre for row in subset for genre in row["genres"]).most_common(12),
        }
    with sqlite3.connect(DATABASE) as db:
        stats["sqlite_counts"] = dict(
            db.execute("SELECT media_type, COUNT(*) FROM titles GROUP BY media_type").fetchall()
        )
    manifest, vectors = read_artifact()
    stats["artifact"] = {
        "shape": list(vectors.shape),
        "dtype": str(vectors.dtype),
        "norm_min": float(__import__("numpy").linalg.norm(vectors, axis=1).min()),
        "norm_max": float(__import__("numpy").linalg.norm(vectors, axis=1).max()),
        "model": manifest["model"],
        "model_version": manifest["model_version"],
        "feature_schema": manifest["feature_schema"],
        "dataset_fingerprint_matches": manifest["dataset_fingerprint"] == stats["fingerprint"],
        "identifier_count": len(manifest["identifiers"]),
        "identifier_duplicates": len(manifest["identifiers"]) - len(set(manifest["identifiers"])),
        "movie_series_collisions": len(
            {key.split(":", 1)[1] for key in manifest["identifiers"] if key.startswith("movie:")}
            & {key.split(":", 1)[1] for key in manifest["identifiers"] if key.startswith("series:")}
        ),
    }
    return stats


def inspect_recommendations() -> list[dict]:
    engine = Engine()
    output = []
    for mood in MOODS:
        for media in ("movie", "series", "both"):
            # The public contract caps a response at eight titles.
            response = engine.recommend(RecommendationRequest(mood=mood, media_type=media, limit=8))
            output.append(
                {
                    "mood": mood,
                    "media": media,
                    "intent": response["intent"],
                    "mode": response["mode"],
                    "eligible": response["eligible"],
                    "results": [
                        f"{item['title']} [{','.join(item['genres'][:3])}] "
                        f"semantic={item['debug']['components'].get('semantic', 0):.3f} "
                        f"mood={item['debug']['components'].get('mood', 0):.3f} "
                        f"situation={item['debug']['components'].get('situation', 0):.3f} "
                        f"genre={item['debug']['components'].get('genre', 0):.3f} "
                        f"quality={item['debug']['components'].get('quality', 0):.3f} "
                        f"final={item['debug']['score']:.3f}"
                        for item in response["results"]
                    ],
                }
            )
    return output


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(
        json.dumps(
            {"catalog": inspect_catalog(), "recommendations": inspect_recommendations()},
            ensure_ascii=False,
            indent=2,
        )
    )
