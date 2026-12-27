import pytest
from test_recommender import row

from app.models.recommendations import RecommendationRequest
from app.recommender import v3
from app.recommender.engine import CONFIG, Engine
from app.services.intent import parse_intent
from scripts.evaluate_v3 import judgments


def test_v3_adventure_topic_and_hard_exclusions():
    expedition = row(11, "The Pass", ["adventure"])
    expedition["overview"] = "Two strangers embark on a long journey across a mountain range."
    treasure = {
        **expedition,
        "source_id": 12,
        "key": "movie:12",
        "title": "Secret Cove",
        "overview": "Two friends embark on a quest for hidden treasure using a pirate map.",
    }
    popular = {
        **expedition,
        "source_id": 13,
        "key": "movie:13",
        "title": "Thunder",
        "popularity": 10000,
        "rating": 10,
        "votes": 5000,
    }
    engine = Engine(rows=[expedition, treasure, popular], force_lexical=True, ranking_version=3)
    query = "I want an adventurous treasure hunting movie."
    results = engine.recommend(RecommendationRequest(query=query))
    assert results["ranking_version"] == 3
    assert results["results"][0]["id"] == "movie:12"
    assert results["results"][0]["debug"]["theme_match"] == 1
    empty = engine.recommend(RecommendationRequest(query=query, excluded_genres=["adventure"]))
    assert not empty["results"]
    assert empty["filtered"]["excluded genres"] == 3


def test_v3_curated_grade_is_bounded_and_not_a_filter_override(monkeypatch):
    a = row(1, "The Climb", ["adventure"])
    a.update(
        release_date="2020-03-01",
        overview="The friends embark on a long journey through unfamiliar mountains.",
        votes=8,
        popularity=4,
    )
    monkeypatch.setattr(
        v3,
        "REVIEWS",
        [dict(mood="adventurous", media_type="movie", title=a["title"], year=2020, score=3)],
    )
    engine = Engine(rows=[a], force_lexical=True, ranking_version=3)
    response = engine.recommend(RecommendationRequest(mood="adventurous"))
    debug = response["results"][0]["debug"]
    assert debug["components"]["curated"] == 1
    assert debug["weights"] == pytest.approx(CONFIG["v3"]["weights"])
    assert not engine.recommend(RecommendationRequest(mood="adventurous", language="gu"))["results"]
    off = engine.recommend(RecommendationRequest(mood="adventurous", use_reviewed_picks=False))
    assert "curated" not in off["results"][0]["debug"]["components"]


def test_context_and_independent_media_priors():
    intent = parse_intent(
        RecommendationRequest(query="I am stressed after my college exams.").to_intent_request()
    )
    assert intent.current_mood == "stressed" and "after exams" in intent.situation
    movie = row(1, "One", ["drama"])
    show = {**movie, "media_type": "series", "rating": 3}
    movie.update(rating=8)
    signals = v3.Signals([movie, show], str, CONFIG["v3"])
    assert signals.quality == pytest.approx({0: 0.8, 1: 0.3})


def test_ranking_metrics_require_a_judged_top_eight():
    ids = [str(i) for i in range(8)]
    grades = dict.fromkeys(ids, 3)
    assert judgments(ids, grades) == {"ndcg_at_8": 1, "precision_at_8": 1}
    assert judgments(ids, {}) == {}
    assert judgments(ids[:7], grades) == {}


def test_movie_feedback_is_personal_and_cannot_override_filters():
    import numpy as np

    rows = [row(i, str(i), ["drama"]) for i in range(1, 6)]
    rows[4]["language"] = "hi"
    engine = Engine(rows=rows, force_lexical=True, ranking_version=3)
    engine.vectors = np.array([[1, 0], [0, 1], [0, 1], [1, 0], [1, 0]], dtype=np.float32)
    request = RecommendationRequest(
        media_type="movie", language="en", displayed=["movie:1", "movie:2"]
    )
    before = engine.recommend(request)
    assert before["results"][0]["id"] == "movie:3"
    adapted = engine.recommend(
        RecommendationRequest(
            **request.model_dump(exclude_unset=True),
            liked_movie_ids=["movie:1", "movie:1"],
            disliked_movie_ids=["movie:2"],
        )
    )
    assert [item["id"] for item in adapted["results"]] == ["movie:4", "movie:3"]
    assert adapted["results"][0]["debug"]["feedback_adjustment"] > 0
    assert adapted["results"][1]["debug"]["feedback_adjustment"] < 0
    assert engine.recommend(request) == before
    blocked = engine.recommend(
        RecommendationRequest(
            available_ids=["movie:1"], liked_movie_ids=["movie:1"], disliked_movie_ids=["movie:1"]
        )
    )
    assert not blocked["results"]
    with pytest.raises(ValueError):
        RecommendationRequest(liked_movie_ids=["series:1"])
