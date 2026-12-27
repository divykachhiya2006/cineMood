"""Paired holdout diagnostic on pre-existing editorial movie grades."""

from itertools import product
from statistics import mean

from app.core.config import Settings
from app.database.catalog_repo import UI_MOODS
from app.models.recommendations import RecommendationRequest
from app.recommender.engine import CONFIG, get_engine_for_settings, title_key
from app.recommender.v3 import Signals, feedback_scores, review_index


def main():
    engine = get_engine_for_settings(Settings())
    if engine.vectors is None:
        raise SystemExit("Matching local embeddings required")
    labels = review_index(engine.rows, title_key)
    config = CONFIG["v3"]["feedback"]
    signals = Signals(engine.rows, title_key, CONFIG["v3"], engine.vectors)
    outcomes = []
    for mood, _ in UI_MOODS:
        grades = {
            i: v[mood]
            for i, v in labels.items()
            if mood in v and engine.rows[i]["media_type"] == "movie"
        }
        positives = [i for i, v in grades.items() if v >= 2 / 3]
        negatives = [i for i, v in grades.items() if v < 2 / 3]
        if not positives or not negatives or len(grades) < 3:
            print(mood, "insufficient grade coverage")
            continue
        # Compare the preference signal against a tie, without allowing
        # either held-out ID to influence the profile or using review boosts.
        pairs = []
        for good, bad in product(positives, negatives):
            affinity = feedback_scores(
                [i for i in positives if i != good],
                [i for i in negatives if i != bad],
                engine.vectors,
                config,
                signals,
            )
            margin = affinity[good] - affinity[bad]
            pairs.append(1 if margin > 0 else 0 if margin < 0 else 0.5)
        print(mood, len(pairs), round(mean(pairs), 3))
        outcomes.extend(pairs)
    if outcomes:
        print("Pair-weighted agreement", len(outcomes), round(mean(outcomes), 3))

    for query in (
        "I want an adventurous treasure hunting movie.",
        "I want a Gujarati comedy movie.",
    ):
        response = engine.recommend(RecommendationRequest(query=query))
        results = response["results"]
        print(query, response["mode"], len(results), [r["title"] for r in results[:3]])
        if results:
            history = [r["id"] for r in results]
            refresh = engine.recommend(
                RecommendationRequest(
                    query=query,
                    displayed=history,
                    liked_movie_ids=history[:1],
                    disliked_movie_ids=history[-1:],
                )
            )
            assert not set(history).intersection(r["id"] for r in refresh["results"])
            print(
                "Refresh",
                len(refresh["results"]),
                "adjusted",
                sum("feedback_adjustment" in r["debug"] for r in refresh["results"]),
            )


if __name__ == "__main__":
    main()
