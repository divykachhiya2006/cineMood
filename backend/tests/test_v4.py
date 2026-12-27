import numpy as np
import pytest
from test_recommender import row

from app.models.recommendations import RecommendationRequest
from app.recommender.engine import Engine


class Encoder:
    def encode(self, texts):
        return np.array(
            [[0, 1] if "frightening tragedy" in t else [1, 0] for t in texts], dtype=np.float32
        )


@pytest.mark.parametrize("mood", ["happy", "sad", "stressed"])
def test_gentle_projection_respects_conflicts_and_feedback(mood):
    rows = [row(i, str(i), ["comedy"]) for i in range(1, 5)]
    rows[0]["overview"] = "Friends start a bakery."
    rows[1]["overview"] = "A murder changes everything."
    rows[2]["language"] = "hi"
    engine = Engine(rows=rows, force_lexical=True, ranking_version=4)
    engine.encoder = Encoder()
    engine.vectors = np.array([[1, 0], [1, 0], [1, 0], [0, 1]], dtype=np.float32)
    request = RecommendationRequest(mood=mood, language="en", media_type="movie")
    response = engine.recommend(request)
    assert response["ranking_version"] == 4
    assert [p["id"] for p in response["results"]] == ["movie:1"]
    assert not engine.recommend(request.model_copy(update={"disliked_movie_ids": ["movie:1"]}))[
        "results"
    ]
    assert engine.recommend(request) == response


def test_context_ranking_distinguishes_school_and_work():
    from app.recommender.v4 import focus
    from app.services.intent import parse_intent

    def target(text):
        request = RecommendationRequest(query=text, mood="happy")
        return focus(parse_intent(request.to_intent_request()), "happy", text)[0]

    assert "college" in target("I graduated today")
    assert "workplace" in target("I got promoted today")


def test_romantic_mood_requires_plot_evidence():
    rows = [row(1, "A meeting", ["romance"]), row(2, "A warehouse", ["drama"])]
    rows[0]["overview"] = "Childhood sweethearts reunite and fall in love."
    rows[1]["overview"] = "A worker counts boxes in a warehouse."
    engine = Engine(rows=rows, force_lexical=True, ranking_version=4)
    result = engine.recommend(RecommendationRequest(mood="romantic", media_type="movie"))
    assert all(p["id"] != "movie:2" for p in result["results"])
