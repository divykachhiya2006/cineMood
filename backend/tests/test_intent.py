import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.intent import Controls, IntentRequest
from app.services import intent

CASES = [
    [
        "I want a happy movie",
        {"current_mood": None, "desired_emotions": ["feel-good"], "media_type": "movie"},
    ],
    [
        "I feel sad but want something uplifting",
        {"current_mood": "sad", "desired_emotions": ["feel-good"]},
    ],
    [
        "I want a serious emotional movie",
        {"desired_emotions": ["emotional"], "media_type": "movie"},
    ],
    ["A family movie for tonight", {"preferred_genres": ["family"], "media_type": "movie"}],
    [
        "I had a stressful day at college.",
        {"current_mood": "stressed", "situation": ["after a stressful day"]},
    ],
    ["I want something like Interstellar.", {"reference_titles": ["Interstellar"]}],
    [
        "Suggest a Hindi comedy to watch with my parents.",
        {"original_language": "hi", "preferred_genres": ["comedy"], "watching_with": "family"},
    ],
    [
        "I feel lonely and want something comforting.",
        {"current_mood": "lonely", "desired_emotions": ["comforting"]},
    ],
    [
        "Recommend a thriller under 100 minutes.",
        {"preferred_genres": ["thriller"], "maximum_runtime": 99},
    ],
    [
        "Something romantic but nothing sad.",
        {"desired_emotions": ["romantic"], "excluded_themes": ["sadness"]},
    ],
    [
        "I want a motivational movie before exams.",
        {
            "desired_emotions": ["motivational"],
            "media_type": "movie",
            "situation": ["before exams"],
        },
    ],
    ["I want an emotional movie that makes me cry.", {"desired_emotions": ["emotional"]}],
    [
        "No horror, no violence, just comedy.",
        {
            "excluded_genres": ["horror"],
            "excluded_themes": ["violence"],
            "preferred_genres": ["comedy"],
            "desired_emotions": ["funny"],
        },
    ],
    [
        "Suggest a short web series for the weekend.",
        {
            "media_type": "series",
            "situation": ["weekend entertainment"],
            "uncertainty": ["model_unavailable", "short_duration_unspecified"],
        },
    ],
    [
        "I am sad and want to laugh.",
        {"current_mood": "sad", "desired_emotions": ["funny", "feel-good"]},
    ],
    [
        "I am happy but want to watch a horror movie.",
        {
            "current_mood": "happy",
            "desired_emotions": ["suspenseful"],
            "preferred_genres": ["horror"],
        },
    ],
    [
        "Mood off hai, kuch funny dekhna hai.",
        {"current_mood": "sad", "desired_emotions": ["funny"]},
    ],
    [
        "Exam khatam hue, kuch relaxing suggest karo.",
        {"situation": ["after exams"], "desired_emotions": ["relaxing"]},
    ],
    ["I feel bored", {"current_mood": "bored", "desired_emotions": ["exciting"]}],
    ["sad", {"current_mood": "sad", "desired_emotions": ["comforting", "feel-good"]}],
    [
        "i don't want horror or action",
        {"excluded_genres": ["horror", "action"], "preferred_genres": []},
    ],
    ["skip gore and violence", {"excluded_themes": ["gore", "violence"]}],
    [
        "without horror but include mystery",
        {"preferred_genres": ["mystery"], "excluded_genres": ["horror"]},
    ],
    [
        "a romantic drama without gore",
        {"preferred_genres": ["romance", "drama"], "excluded_themes": ["gore"]},
    ],
    ["nothing sad", {"desired_emotions": [], "excluded_themes": ["sadness"]}],
    ["within 90 minutes", {"maximum_runtime": 90}],
    ["under 2 hours", {"maximum_runtime": 119}],
    ["at most 1 hour and 30 minutes", {"maximum_runtime": 90}],
    ["90 mins max", {"maximum_runtime": 90}],
    ["1.5 hours", {"maximum_runtime": 90}],
    ["over 90 minutes", {"maximum_runtime": None}],
    ["under 0 minutes", {"maximum_runtime": None}],
    ["short episodes", {"media_type": "series", "maximum_runtime": None}],
    ["a Tamil movie", {"original_language": "ta", "media_type": "movie"}],
    ["Gujarati series", {"original_language": "gu", "media_type": "series"}],
    ["Korean sci-fi", {"original_language": "ko", "preferred_genres": ["science fiction"]}],
    ["Hindi or English comedy", {"original_language": None}],
    ["movies or series", {"media_type": "both"}],
    ["with my partner", {"watching_with": "partner"}],
    [
        "with friends this weekend",
        {"watching_with": "friends", "situation": ["weekend entertainment"]},
    ],
    ["all by myself", {"watching_with": "alone"}],
    ["surprise me", {"surprise": True, "desired_emotions": []}],
    ["", {"uncertainty": ["vague_input"]}],
    [
        "similar to The Grand Budapest Hotel but no violence",
        {"reference_titles": ["The Grand Budapest Hotel"], "excluded_themes": ["violence"]},
    ],
    ["movies like Horror Story", {"preferred_genres": [], "reference_titles": ["Horror Story"]}],
    ["need motivation after a breakup", {"situation": ["need for motivation", "after a breakup"]}],
    ["doston ke saath comedy", {"watching_with": "friends"}],
    ["tension hai", {"current_mood": "stressed"}],
    ["Japanese animation", {"original_language": "ja", "preferred_genres": ["animation"]}],
    ["a documentary on gardening", {"preferred_genres": ["documentary"]}],
    ["I want to cry", {"current_mood": None, "desired_emotions": ["emotional"]}],
]


@pytest.mark.parametrize("text,expected", CASES)
def test_offline_interpretation(text, expected, monkeypatch):
    monkeypatch.setattr(intent, "model_index", lambda: None)
    actual = intent.parse_intent(IntentRequest(text=text)).model_dump()
    assert {field: actual[field] for field in expected} == expected


def test_ui_overrides_conflicting_text():
    controls = Controls(
        current_mood="Happy",
        media_type="series",
        preferred_genres=["horror"],
        excluded_genres=["comedy"],
        original_language="Tamil",
        maximum_runtime=45,
        watching_with="alone",
    )
    result = intent.parse_intent(
        IntentRequest(
            text="I feel sad. Hindi comedy movie with friends under 100 minutes, no horror",
            controls=controls,
        )
    )
    assert (
        result.current_mood,
        result.media_type,
        result.original_language,
        result.maximum_runtime,
        result.watching_with,
    ) == ("happy", "series", "ta", 45, "alone")
    assert (result.preferred_genres, result.excluded_genres) == (["horror"], ["comedy"])
    assert result.desired_emotions == ["suspenseful"]


def test_api():
    with TestClient(app) as client:
        response = client.post("/api/v1/intent", json={"controls": {"current_mood": "Sad"}})
        assert response.status_code == 200
        assert "comforting" in response.json()["desired_emotions"]
        assert (
            client.post("/api/v1/intent", json={"controls": {"maximum_runtime": -1}}).status_code
            == 422
        )


def test_semantic_path_with_installed_model():
    from app.services.mini_model import DIRECTORY

    if not DIRECTORY.is_dir():
        pytest.skip("Run scripts/setup_nlp_model.py for the CPU integration test")
    request = IntentRequest(text="I'd love witty banter and ridiculous mishaps.")
    result = intent.parse_intent(request)
    assert result.mode == "embedding"
    assert "funny" in result.desired_emotions
    assert intent.model_index() is intent.model_index()


@pytest.mark.parametrize(
    ("prompt", "field", "expected"),
    [
        ("No horror, but a suspenseful thriller", "desired_emotions", ["suspenseful"]),
        ("No movies", "media_type", "series"),
        ("No more than 2 hours in Hindi", "original_language", "hi"),
        ("I don't feel sad. I want a comedy", "current_mood", None),
        (
            "I need something to help me wind down and quiet my thoughts",
            "desired_emotions",
            ["relaxing"],
        ),
    ],
)
def test_precedence_and_semantic_paraphrase(prompt, field, expected):
    from app.services.mini_model import DIRECTORY

    if "wind down" in prompt and not DIRECTORY.is_dir():
        pytest.skip("Install MiniLM for the semantic paraphrase check")
    assert getattr(intent.parse_intent(IntentRequest(text=prompt)), field) == expected


def test_topic_and_complementary_exclusions():
    result = intent.parse_intent(
        IntentRequest(
            text="a movie about space exploration without gore or horror",
            controls=Controls(excluded_genres=["action"], excluded_themes=["abuse"]),
        )
    )
    assert "space exploration" in result.semantic_query
    assert "gore" not in result.semantic_query
    assert set(result.excluded_themes) == {"gore", "abuse"}
    assert set(result.excluded_genres) == {"horror", "action"}


@pytest.mark.parametrize("language", ["Gujarati", "Tamil", "Korean", "Japanese"])
def test_reference_title_stops_before_language_constraint(language):
    parsed = intent.parse_intent(IntentRequest(text=f"Something like Lightyear in {language}"))
    assert parsed.reference_titles == ["Lightyear"]
    assert parsed.original_language is not None


@pytest.mark.parametrize(
    "text,expected",
    [
        ("I went through a breakup and want hope", "after a breakup"),
        ("I finished my final exam and want to relax", "after exams"),
    ],
)
def test_situation_variants(text, expected):
    assert expected in intent.parse_intent(IntentRequest(text=text)).situation


@pytest.mark.parametrize(
    "mood", ["happy", "sad", "romantic", "stressed", "bored", "adventurous", "nostalgic", "curious"]
)
def test_mood_queries_expand_to_experiences(mood):
    result = intent.parse_intent(IntentRequest(controls=Controls(current_mood=mood)))
    assert result.desired_emotions
    assert len(result.semantic_query.split()) > 5


def test_desired_experience_overrides_current_feeling():
    result = intent.parse_intent(
        IntentRequest(text="I feel sad but want an exciting adventure in space")
    )
    assert result.current_mood == "sad"
    assert "adventurous" in result.desired_emotions
    assert "comforting" not in result.desired_emotions
    assert "space" in result.semantic_query


@pytest.mark.parametrize(
    ("text", "label"),
    [
        ("I feel happy and want something uplifting", "feel-good"),
        ("I feel sad and want a comforting story", "comforting"),
        ("I want a romantic love story", "romantic"),
        ("I feel stressed and want to unwind", "relaxing"),
        ("I am bored and want something exciting", "exciting"),
        ("I want an adventurous journey", "adventurous"),
        ("I want a nostalgic childhood story", "nostalgic"),
        ("I feel curious and want a mind-bending story", "mind-bending"),
    ],
)
def test_natural_language_experience_queries(text, label):
    result = intent.parse_intent(IntentRequest(text=text))
    assert label in result.desired_emotions
    assert result.semantic_query


def test_total_series_duration_is_not_episode_runtime():
    result = intent.parse_intent(
        IntentRequest(text="A series with total duration under 90 minutes")
    )
    assert result.maximum_runtime is None
    assert "total_series_runtime_unsupported" in result.uncertainty
