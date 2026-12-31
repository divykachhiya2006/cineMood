import json

import numpy as np
import pytest
from fastapi.testclient import TestClient
from test_recommender import row

from app.main import create_app
from app.models.recommendations import RecommendationRequest
from app.recommender import learned, v6
from app.recommender.engine import CONFIG, Engine
from app.services.intent import parse_intent
from app.services.mini_model import MODEL, REVISION


def interpret(query, **controls):
    request = RecommendationRequest(query=query, **controls)
    intent = parse_intent(request.to_intent_request())
    v6.resolve(intent, request)
    return intent


def test_aspects_and_controls():
    q = (
        "I'm stressed after exams and want a funny Hindi movie about college friendships "
        "under 120 minutes without horror"
    )
    result = interpret(q)
    assert result.subject == "college friendships"
    assert result.current_mood == "stressed"
    assert result.desired_emotions == ["funny"]
    assert result.original_language == "hi"
    assert result.maximum_runtime == 119
    assert result.excluded_genres == ["horror"]
    assert result.situation == ["after exams"]
    assert interpret(q, desired_emotions=["emotional"]).desired_emotions == ["emotional"]


def test_opposing_mood_and_goal():
    result = interpret("I feel stressed and sad but need a happy ending")
    assert "emotional" not in result.desired_emotions
    assert "feel-good" in result.desired_emotions
    assert not result.subject
    assert interpret("I am sad and want to cry").desired_emotions == ["emotional"]
    assert interpret("I want a happy ending", desired_emotions=["intense"]).desired_emotions == [
        "intense"
    ]


@pytest.mark.parametrize(
    ("query", "topic"),
    [
        ("I want a time loop movie without horror", "time loop"),
        ("I am sad and want an emotional film that makes me cry", ""),
        ("I am stressed and want to laugh with friends", ""),
        ("I want a funny movie about robots but no horror", "robots"),
        ("I feel adventurous and want a journey through space", "journey through space"),
        ("Something like Interstellar", ""),
        ("Surprise me with a comedy about school", ""),
        ("A series about dogs with my family", "dogs"),
        ("I'm on edge and need an easy watch before sleep", ""),
        ("I want a movie about long distance love", "long distance love"),
    ],
)
def test_separate_subject(query, topic):
    assert interpret(query).subject == topic


def test_intent_endpoint_uses_active_interpreter():
    with TestClient(create_app()) as client:
        result = client.post("/api/v1/intent", json={"text": "I need a comedy about baseball"})
        assert result.status_code == 200
        assert result.json()["subject"] == "baseball"


def test_genre_support_preserves_hard_filters():
    rows = [
        row(1, "Action Fun", ["action", "comedy"]),
        row(2, "Funny", ["comedy"]),
        row(3, "Fright", ["action", "comedy", "horror"]),
        row(4, "Other", ["action", "comedy"], "hi"),
        row(5, "Long", ["action", "comedy"], runtime=145),
    ]
    for item in rows:
        item["overview"] = "A day at the office."
    request = RecommendationRequest(
        query="I want an action movie that is funny",
        excluded_genres=["horror"],
        language="en",
        max_runtime=100,
    )
    engine = Engine(rows=rows, force_lexical=True, ranking_version=6)
    response = engine.recommend(request)
    assert [pick["id"] for pick in response["results"]] == ["movie:1"]
    for update in (
        {"disliked_movie_ids": ["movie:1"]},
        {"available_ids": []},
        {"displayed": ["movie:1"]},
    ):
        assert not engine.recommend(request.model_copy(update=update))["results"]
    assert Engine(rows=rows, force_lexical=True, ranking_version=5).recommend(request)["results"]


def test_no_theme_metadata_still_blocks_exclusion():
    item = row(1, "Family Fun", ["comedy"])
    item["keywords"] = []
    response = Engine(rows=[item], force_lexical=True, ranking_version=6).recommend(
        RecommendationRequest(query="A comedy about friends without violence")
    )
    assert response["filtered"] == {"unknown theme metadata": 1}
    assert not response["results"]


def test_soft_backup_does_not_bypass_gentle_conflicts():
    item = row(1, "Loss", ["drama"])
    item.update(overview="A parent mourns a child after a murder.", emotions={"comforting": 1})
    assert v6.tone_backup(item, ["comforting"], {}, CONFIG["v6"]) == 0


class QueryEncoder:
    def __init__(self, failure=""):
        self.failure = failure

    def encode(self, texts):
        if self.failure and any(self.failure in t for t in texts):
            raise RuntimeError("offline encoder failure")
        return np.array(
            [[1, 0] if t.startswith("A story about") else [0, 1] for t in texts], dtype=np.float32
        )


@pytest.mark.parametrize("failure", ["", "A story about", "documentary"])
def test_hybrid_retrieval_and_encoder_failures(failure):
    rows = [row(1, "The Robot", ["documentary"]), row(2, "Gardens", ["documentary"])]
    engine = Engine(rows=rows, force_lexical=True, ranking_version=6)
    engine.vectors = np.eye(2, dtype=np.float32)
    engine.encoder = QueryEncoder(failure)
    engine.lexical = None
    request = RecommendationRequest(query="documentary about robots")
    response = engine.recommend(request)
    assert response["mode"] == ("tfidf" if failure == "documentary" else "semantic")
    first = next(item for item in response["results"] if item["id"] == "movie:1")
    assert first["debug"]["subject_lexical"] > 0
    assert first["debug"]["subject_semantic"] == (0 if failure else 1)
    assert any("encoder failed" in w for w in response["warnings"]) == bool(failure)
    assert engine.recommend(request) == response


def test_window_is_bounded():
    config = CONFIG["v6"]
    assert v6.relevance_window([1, 0.95], [0, 1], 2, False, 0.12, config) == 0.12
    assert v6.relevance_window([1, 0.8], [0, 1], 2, False, 0.12, config) == pytest.approx(0.2)
    assert v6.relevance_window([1, 0.3], [0, 1], 2, True, 0.12, config) == config["subject_drop"]


def test_offline_ranker_and_stale_model(tmp_path):
    vectors = np.array([[1, 0], [0, 1]], dtype=np.float32)
    config = CONFIG["v6"] | {"minimum_pairs": 1}
    assert learned.fit(vectors, {0: 1, 1: 1}, config) is None
    weights, offset = learned.fit(vectors, {0: 1, 1: 0}, config)
    path = tmp_path / "ranker.json"
    path.write_text(
        json.dumps(
            dict(
                version=6,
                fingerprint="abc",
                encoder=[MODEL, REVISION],
                directions={"curious": [weights.tolist(), offset]},
            )
        )
    )
    assert not learned.load("stale", 2, path)
    assert not learned.load("abc", 3, path)
    directions = learned.load("abc", 2, path)
    scores = {0: 0.5, 1: 0.5}
    details = {0: {}, 1: {}}
    intent = interpret("I am curious")
    learned.adjust(scores, details, vectors, intent, directions, 0.04)
    assert 0.54 >= scores[0] > 0.5 > scores[1] >= 0.46
    path.write_text("{")
    assert not learned.load("abc", 2, path)
