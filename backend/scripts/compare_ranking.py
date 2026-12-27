"""Replay held-out editorial grades through the full recommendation engine."""

import json
from collections import defaultdict
from math import log2
from statistics import mean
from unittest.mock import patch

import numpy as np

from app.core.config import Settings
from app.database.catalog_repo import UI_MOODS
from app.models.recommendations import RecommendationRequest
from app.recommender import v3
from app.recommender.engine import get_engine_for_settings, title_key
from app.recommender.v3 import review_index


def evaluate(engine):
    labels = review_index(engine.rows, title_key)
    metrics = defaultdict(list)
    for mood, _ in UI_MOODS:
        grades = {
            engine.rows[i]["key"]: v[mood]
            for i, v in labels.items()
            if mood in v and engine.rows[i]["media_type"] == "movie"
        }
        groups = [[k for k, v in grades.items() if (v >= 2 / 3) == high] for high in (True, False)]
        if min(map(len, groups)) < 2:
            continue
        for fold in range(2):
            pool = [k for group in groups for k in group[fold::2]]
            history = [group[1 - fold :: 2][:20] for group in groups]
            request = RecommendationRequest(
                mood=mood,
                media_type="movie",
                available_ids=pool,
                liked_movie_ids=history[0],
                disliked_movie_ids=history[1],
                use_reviewed_picks=False,
            )
            picks = engine.recommend(request)["results"]
            actual = [grades[item["id"]] for item in picks[:8]]
            ideal = sorted((grades[k] for k in pool), reverse=True)[:8]

            def dcg(values):
                return sum((2 ** (3 * v) - 1) / log2(i + 2) for i, v in enumerate(values))

            metrics[mood].append(
                [dcg(actual) / dcg(ideal), sum(v >= 2 / 3 for v in actual) / 8, len(actual)]
            )
    metrics["overall"] = [row for rows in metrics.values() for row in rows]
    return {
        k: [round(mean(col), 4) for col in zip(*rows, strict=True)] for k, rows in metrics.items()
    }


def previous_scores(positive, negative, vectors, config, signals):
    center, lengths = signals.geometry

    def centroid(ids):
        if not ids:
            return np.zeros(vectors.shape[1])
        normalized = (vectors[ids] - center) / lengths[ids, None]
        return normalized.sum(axis=0) / (len(ids) + config["prior_count"])

    profile = centroid(positive) - config["negative_weight"] * centroid(negative)
    return np.clip((vectors @ profile - center @ profile) / lengths, -1, 1)


if __name__ == "__main__":
    engine = get_engine_for_settings(Settings())
    engine.ranking_version = 3  # Replay the original v3 feedback experiment.
    if engine.vectors is None:
        raise SystemExit("Local embeddings required")
    print("NDCG@8, Precision@8, mean picks")
    # The benchmark uses canonical mood controls, so no slang or mixed prompts.
    with (
        patch.object(v3, "feedback_scores", previous_scores),
    ):
        print("Before", json.dumps(evaluate(engine)))
    print("After", json.dumps(evaluate(engine)))
