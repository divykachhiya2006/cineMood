from app.models.recommendations import RecommendationRequest
from app.recommender.v5 import resolve
from app.services.intent import parse_intent
from scripts.train_v5 import aggregate, train


def test_rating_support_and_direction():
    genres = {"movie:1": ["comedy"], "movie:2": ["horror"]}
    events = [(v, k, r) for v in range(3) for k, r in [("movie:1", 1), ("movie:2", -1)]]
    assert not train(aggregate(events[:-2], genres))["neighbors"]
    model = train(aggregate(events, genres))
    assert model["genres"]["comedy"] > 0 > model["genres"]["horror"]
    assert model["neighbors"]["movie:1"]["movie:2"] < 0


def test_desired_experience_overrides_stress():
    request = RecommendationRequest(query="I am overwhelmed but want to laugh")
    intent = parse_intent(request.to_intent_request())
    assert resolve(intent, request) == "humor"
    request = RecommendationRequest(query="I am stressed but want horror")
    intent = parse_intent(request.to_intent_request())
    assert resolve(intent, request) is None
    assert "horror" in intent.preferred_genres
