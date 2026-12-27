import json

import numpy as np
import pytest

from app.models.intent import Controls
from app.recommender import artifacts
from app.recommender.engine import Engine, RecommendationRequest


def row(identifier, title, genres, language="en", runtime=90):
    return dict(
        key=f"movie:{identifier}",
        source_id=identifier,
        media_type="movie",
        title=title,
        overview=title + " comedy friendship adventure",
        semantic_text=title + " " + " ".join(genres),
        genres=genres,
        keywords=["friendship"],
        language=language,
        movie_runtime=runtime,
        episode_runtime=None,
        rating=7,
        weighted_rating=7,
        poster=None,
        backdrop=None,
        adult=0,
        emotions={"funny": 1 if "comedy" in genres else 0, "dark": 0},
        situations={"watching with friends": 0.5},
        family_suitability="unknown",
    )


@pytest.fixture
def engine():
    rows = [
        row(1, "Sunny Comedy", ["comedy"]),
        row(2, "Space Voyage", ["science fiction"]),
        row(3, "Sunny Comedy", ["comedy"]),
        row(4, "Hindi Laughs", ["comedy"], "hi"),
        row(5, "Mystery", ["thriller"], runtime=None),
        row(6, "Horror", ["horror"]),
    ]
    return Engine(rows=rows, force_lexical=True)


def test_rank_and_debug(engine):
    result = engine.recommend(RecommendationRequest(text="funny comedy"))
    assert result["results"][0]["title"] == "Sunny Comedy"
    assert len(result["results"]) == 2
    assert all(r["debug"]["components"]["mood"] == 1 for r in result["results"])
    assert sum(result["results"][0]["debug"]["weights"].values()) == pytest.approx(1)


def test_reviewed_mood_priority_can_be_disabled(monkeypatch):
    from app.recommender import engine as engine_module

    first = row(1, "Reviewed Pick", ["drama"])
    second = row(2, "Other Pick", ["drama"])
    for item in (first, second):
        item["release_date"] = "2020-01-01"
    monkeypatch.setitem(engine_module.REVIEW_SCORES, ("sad", "movie", "reviewed pick", 2020), 3)
    engine = Engine(rows=[second, first], force_lexical=True)
    result = engine.recommend(RecommendationRequest(mood="sad"))
    assert result["results"][0]["title"] == "Reviewed Pick"
    result = engine.recommend(RecommendationRequest(mood="sad", use_reviewed_picks=False))
    assert result["results"]


def test_funny_emotion_uses_happy_reviewed_series(monkeypatch):
    from app.recommender import engine as engine_module

    panchayat = row(1, "Panchayat", ["comedy"], language="hi")
    panchayat["media_type"] = "series"
    panchayat["key"] = "series:1"
    panchayat["release_date"] = "2020-01-01"
    monkeypatch.setitem(engine_module.REVIEW_SCORES, ("happy", "series", "panchayat", 2020), 3)

    engine = Engine(rows=[panchayat], force_lexical=True)
    result = engine.recommend(
        RecommendationRequest(text="funny Hindi series", desired_emotions=["funny"], language="hi")
    )

    assert result["results"][0]["title"] == "Panchayat"


def test_funny_emotion_excludes_non_comedy_series():
    airline = row(1, "Airlines", ["drama"], language="hi")
    airline["media_type"] = "series"
    airline["key"] = "series:1"
    engine = Engine(rows=[airline], force_lexical=True)

    result = engine.recommend(
        RecommendationRequest(text="funny Hindi series", desired_emotions=["funny"], language="hi")
    )

    assert result["results"] == []


@pytest.mark.parametrize("media", ["movie", "series"])
def test_gentle_viewing_downranks_distressing_overview(media):
    titles = [row(1, "Quiet Friends", ["drama"]), row(2, "Recovering", ["drama"])]
    for item in titles:
        item["media_type"] = media
        item["key"] = f"{media}:{item['source_id']}"
        item["emotions"] = {"comforting": 0.9, "dark": 0}
        item["semantic_text"] = "A comforting story of friendship."
    titles[1]["overview"] = "A family copes with grief following sexual assault."
    engine = Engine(rows=titles, force_lexical=True)
    result = engine.recommend(RecommendationRequest(desired_emotions=["comforting"]))
    assert [r["title"] for r in result["results"]] == ["Quiet Friends"]
    explicit = engine.recommend(
        RecommendationRequest(
            query="a comforting story about grief", desired_emotions=["comforting"]
        )
    )
    assert len(explicit["results"]) == 2
    assert all(r["debug"]["penalty"] == 0 for r in explicit["results"])
    intense = engine.recommend(
        RecommendationRequest(desired_emotions=["comforting", "suspenseful"])
    )
    assert len(intense["results"]) == 2
    assert all(r["debug"]["penalty"] == 0 for r in intense["results"])


def test_emotional_preset_prefers_credible_drama_without_hard_genre_filter():
    drama = row(1, "A Moving Story", ["drama"], language="hi")
    comedy = row(2, "A Broad Comedy", ["comedy"], language="hi")
    for item in (drama, comedy):
        item["semantic_text"] = "A moving emotional story about relationships and grief."
        item["emotions"] = {"emotional": 0.7}
    drama.update(rating=7.5, votes=200)
    comedy.update(rating=5.8, votes=5)
    engine = Engine(rows=[comedy, drama], force_lexical=True)

    result = engine.recommend(RecommendationRequest(mood="sad", language="hi", limit=2))

    assert result["results"][0]["title"] == "A Moving Story"
    assert result["results"][0]["debug"]["penalty"] == 0
    remaining = engine.recommend(
        RecommendationRequest(mood="sad", language="hi", exclude_ids=["movie:1"])
    )
    assert remaining["results"][0]["title"] == "A Broad Comedy"
    assert remaining["results"][0]["debug"]["penalty"] == pytest.approx(0.17)


@pytest.mark.parametrize(
    "controls,expected",
    [
        (Controls(original_language="hi"), [4]),
        (Controls(media_type="series"), []),
        (Controls(preferred_genres=["thriller"], maximum_runtime=100), []),
        (Controls(original_language="ja"), []),
        (Controls(preferred_genres=["horror"], excluded_genres=["horror"]), [1, 2, 4, 5]),
    ],
)
def test_hard_filters(engine, controls, expected):
    result = engine.recommend(RecommendationRequest(controls=controls))
    assert set(r["source_id"] for r in result["results"]) == set(expected)


def test_reference_and_refresh(engine):
    first = engine.recommend(RecommendationRequest(text="something like Space Voyage"))
    assert all(r["source_id"] != 2 for r in first["results"])
    again = engine.recommend(
        RecommendationRequest(
            text="something like Space Voyage",
            displayed=[f"movie:{r['source_id']}" for r in first["results"]],
        )
    )
    assert again["results"] == []
    assert again["warnings"]


def test_available_and_themes(engine):
    assert engine.recommend(RecommendationRequest(available_ids=[]))["results"] == []
    assert (
        engine.recommend(
            RecommendationRequest(
                text="no unsupportedthing", controls=Controls(excluded_themes=["unknown_theme"])
            )
        )["results"]
        == []
    )
    engine.rows[0]["keywords"] = []
    result = engine.recommend(
        RecommendationRequest(controls=Controls(excluded_themes=["violence"]))
    )
    assert 1 not in [r["source_id"] for r in result["results"]]


def test_reproducible_diverse_discovery(engine):
    request = RecommendationRequest(surprise=True, seed=12)
    result = engine.recommend(request)
    assert result == engine.recommend(request)
    assert len({r["title"] for r in result["results"]}) == len(result["results"])
    assert len({r["genres"][0] for r in result["results"]}) > 1


def test_surprise_featured_pick_prefers_rating_evidence():
    obscure = row(1, "Sparse Votes", ["comedy"])
    obscure.update(weighted_rating=8.1, rating=9.8, votes=2)
    established = row(2, "Established Pick", ["comedy"])
    established.update(weighted_rating=7.5, rating=8.0, votes=1200)
    engine = Engine(rows=[obscure, established], force_lexical=True)

    result = engine.recommend(RecommendationRequest(surprise=True, seed=12, limit=2))
    assert result["results"][0]["title"] == "Established Pick"
    assert result == engine.recommend(RecommendationRequest(surprise=True, seed=12, limit=2))


def test_surprise_respects_mood_and_hard_filters():
    gentle = row(1, "Gentle Hindi", ["comedy"], language="hi")
    gentle.update(weighted_rating=7.5, rating=8.0, votes=800)
    wrong_language = row(2, "Popular English", ["comedy"])
    wrong_language.update(weighted_rating=9.0, rating=9.5, votes=10000)
    engine = Engine(rows=[gentle, wrong_language], force_lexical=True)

    result = engine.recommend(
        RecommendationRequest(
            surprise=True,
            seed=12,
            mood="happy",
            controls=Controls(original_language="hi"),
        )
    )
    assert [item["title"] for item in result["results"]] == ["Gentle Hindi"]


def test_surprise_series_uses_rating_without_vote_count():
    weak = row(1, "Unrated Series", ["drama"])
    trusted = row(2, "Rated Series", ["drama"])
    for item in (weak, trusted):
        item.update(media_type="series", key=f"series:{item['source_id']}", votes=None)
    weak.update(rating=7.2)
    trusted.update(rating=8.1)
    engine = Engine(rows=[weak, trusted], force_lexical=True)

    result = engine.recommend(
        RecommendationRequest(surprise=True, seed=12, controls=Controls(media_type="series"))
    )
    assert result["results"][0]["title"] == "Rated Series"


def test_episode_runtime(engine):
    engine.rows[4].update(media_type="series", key="series:5", episode_runtime=22)
    result = engine.recommend(
        RecommendationRequest(controls=Controls(media_type="series", maximum_runtime=25))
    )
    assert [r["source_id"] for r in result["results"]] == [5]


def test_incremental_mapping_and_stale(tmp_path, monkeypatch):
    rows = [row(1, "First", ["comedy"]), row(2, "Second", ["drama"])]
    monkeypatch.setattr(artifacts, "catalog", lambda _: rows)

    class Encoder:
        def __init__(self):
            self.count = 0

        def encode(self, texts):
            self.count += len(texts)
            return np.tile(np.eye(1, 384)[0], (len(texts), 1))

    encoder = Encoder()
    folder = tmp_path / "vectors"
    artifacts.build(tmp_path / "db", folder, encoder=encoder)
    assert encoder.count == 2
    artifacts.build(tmp_path / "db", folder, encoder=encoder)
    assert encoder.count == 2
    rows[1]["semantic_text"] = "changed"
    report = artifacts.build(tmp_path / "db", folder, encoder=encoder)
    assert report["encoded"] == 1 and encoder.count == 3
    rows.reverse()
    assert Engine(rows=rows, artifacts=folder).vectors is None


def test_tfidf_cosine():
    from app.recommender.lexical import Tfidf

    tf = Tfidf(["space exploration", "cooking pasta"])
    scores = tf.similarities(tf.vector("space exploration"))
    assert scores[0] == pytest.approx(1)
    assert scores[1] == 0


def test_duplicate_heavy_pool_and_displayed_titles():
    rows = [row(i, "Repeated", ["comedy"]) for i in range(450)]
    rows.extend(row(i, f"Unique {i}", ["drama"]) for i in range(450, 460))
    engine = Engine(rows=rows, force_lexical=True)
    result = engine.recommend(RecommendationRequest(displayed=["movie:1"]))
    assert len(result["results"]) == 8
    assert all(r["title"] != "Repeated" for r in result["results"])


def test_v2_cross_encoder_failure_falls_back(engine, monkeypatch):
    from app.recommender import engine as module

    monkeypatch.setitem(module.CONFIG["v2"], "cross_encoder", True)

    def unavailable():
        raise OSError("missing model")

    monkeypatch.setattr(module, "load_reranker", unavailable)
    response = engine.recommend(RecommendationRequest(text="comedy"))
    assert response["results"]
    assert engine.reranker_failed
    assert any("Cross-encoder unavailable" in w for w in response["warnings"])


def test_companion_situation_and_empty_catalog(engine):
    result = engine.recommend(RecommendationRequest(controls=Controls(watching_with="friends")))
    assert all(r["debug"]["components"]["situation"] == 0.5 for r in result["results"])
    assert Engine(rows=[], force_lexical=True).recommend(RecommendationRequest())["results"] == []


def test_semantic_ranking_and_query_failure(engine):
    engine.vectors = np.zeros((len(engine.rows), 384), dtype=np.float32)
    engine.vectors[:, 1] = 1
    engine.vectors[1] = np.eye(1, 384)[0]

    class Encoder:
        def encode(self, texts):
            return np.eye(1, 384)

    engine.encoder = Encoder()
    result = engine.recommend(RecommendationRequest(text="about space exploration"))
    assert result["mode"] == "semantic"
    assert result["results"][0]["source_id"] == 2

    class BrokenEncoder:
        def encode(self, texts):
            raise RuntimeError("unavailable")

    engine.encoder = BrokenEncoder()
    result = engine.recommend(RecommendationRequest(text="about space exploration"))
    assert result["mode"] == "tfidf"
    assert "Query encoder failed; using TF-IDF." in result["warnings"]


def test_failed_embedding_update_preserves_snapshot(tmp_path, monkeypatch):
    rows = [row(1, "First", ["comedy"])]
    monkeypatch.setattr(artifacts, "catalog", lambda _: rows)

    class Encoder:
        def encode(self, texts):
            return np.tile(np.eye(1, 384)[0], (len(texts), 1))

    artifacts.build(folder=tmp_path, encoder=Encoder())
    pointer = (tmp_path / "current.json").read_bytes()
    rows[0]["semantic_text"] = "updated"

    class InvalidEncoder:
        def encode(self, texts):
            return np.full((len(texts), 384), np.nan)

    with pytest.raises(ValueError, match="non-finite"):
        artifacts.build(folder=tmp_path, encoder=InvalidEncoder())
    assert (tmp_path / "current.json").read_bytes() == pointer
    artifacts.read_artifact(tmp_path)
    manifest = json.loads(pointer)
    (tmp_path / manifest["snapshot"] / "vectors.npy").write_bytes(b"interrupted")
    with pytest.raises(ValueError, match="checksum"):
        artifacts.read_artifact(tmp_path)


def test_ambiguous_reference_still_excluded(engine):
    result = engine.recommend(RecommendationRequest(text="something like Sunny Comedy"))
    assert all(r["title"] != "Sunny Comedy" for r in result["results"])
    assert any("2 exact catalog matches" in w for w in result["warnings"])


def test_api_catalog_failure_and_real_contract(engine, monkeypatch):
    import sqlite3

    from fastapi.testclient import TestClient

    from app.api import recommendations
    from app.main import create_app

    monkeypatch.setattr(recommendations, "get_engine", lambda: engine)
    with TestClient(create_app()) as client:
        response = client.post("/api/v1/recommendations", json={"text": "Hindi comedy"})
        assert response.status_code == 200
        assert response.json()["results"][0]["source_id"] == 4
        assert client.post("/api/v1/recommendations", json={"limit": 9}).status_code == 422

        def unavailable():
            raise sqlite3.OperationalError("Catalog unavailable")

        monkeypatch.setattr(recommendations, "get_engine", unavailable)
        assert client.post("/api/v1/recommendations", json={}).status_code == 503


def test_interrupted_build_resumes_completed_batches(tmp_path, monkeypatch):
    rows = [row(1, "One", ["comedy"]), row(2, "Two", ["drama"])]
    monkeypatch.setattr(artifacts, "catalog", lambda _: rows)

    class InterruptedEncoder:
        calls = 0

        def encode(self, texts):
            self.calls += 1
            if self.calls == 2:
                raise InterruptedError("interrupted batch")
            return np.eye(1, 384)

    with pytest.raises(InterruptedError):
        artifacts.build(folder=tmp_path, batch_size=1, encoder=InterruptedEncoder())
    assert not (tmp_path / "current.json").exists()

    class Encoder:
        def encode(self, texts):
            return np.eye(1, 384)

    report = artifacts.build(folder=tmp_path, batch_size=1, encoder=Encoder())
    assert report["encoded"] == 1
    assert report["checkpoint_reused"] == 1
    assert artifacts.read_artifact(tmp_path)[1].shape == (2, 384)


def test_explicit_text_negation_and_mood_override(engine):
    engine.rows[0]["overview"] = "A violent comedy with bloodshed"
    engine.rows[2]["overview"] = "A violent comedy with bloodshed"
    result = engine.recommend(RecommendationRequest(text="No horror, no violence, just comedy"))
    assert [r["source_id"] for r in result["results"]] == [4]
    result = engine.recommend(
        RecommendationRequest(text="I am happy but want to watch a horror movie")
    )
    assert [r["source_id"] for r in result["results"]] == [6]


def test_negative_compatibility_penalty(engine):
    engine.rows[0]["emotions"]["intense"] = 1
    result = engine.recommend(
        RecommendationRequest(controls=Controls(desired_emotions=["relaxing"]))
    )
    # The gentler duplicate is the retained representative of this title.
    assert 1 not in [r["source_id"] for r in result["results"]]
    assert all(r["debug"]["penalty"] == 0 for r in result["results"])


@pytest.mark.parametrize("duration", [0, -10, None])
def test_invalid_duration_fails_runtime_limit(duration):
    candidate = row(90, "Unknown Duration", ["comedy"], runtime=duration)
    engine = Engine(rows=[candidate], force_lexical=True)
    assert engine.recommend(RecommendationRequest(max_runtime=100))["results"] == []


@pytest.mark.parametrize(
    "text,heading",
    [
        ("comedy", "A little laughter for your evening."),
        ("I want to relax", "Stories to help you unwind."),
        ("adventure", "Ready for a little adventure?"),
        (
            "I am stressed and want something inspiring",
            "Something inspiring for your next chapter.",
        ),
        ("I am sad and want to laugh", "Something funny to brighten a heavy day."),
    ],
)
def test_grounded_headings(engine, text, heading):
    assert engine.recommend(RecommendationRequest(text=text))["heading"] == heading


def test_chunked_fingerprint_matches_published_snapshot():
    import hashlib

    rows = [{"name": "café", "id": i} for i in range(1025)]
    payload = json.dumps(rows, sort_keys=True, ensure_ascii=False).encode()
    assert artifacts.fingerprint(rows) == hashlib.sha256(payload).hexdigest()


def test_refresh_reuses_vector_but_rechecks_exclusions(engine):
    class CountingEncoder:
        calls = 0

        def encode(self, texts):
            self.calls += 1
            return np.eye(1, 384)

    engine.encoder = CountingEncoder()
    engine.vectors = np.eye(len(engine.rows), 384, dtype=np.float32)
    first = engine.recommend(RecommendationRequest(text="comedy"))
    calls_after_first = engine.encoder.calls
    seen = first["results"][0]["id"]
    other = engine.recommend(RecommendationRequest(text="comedy", displayed=[seen]))
    assert engine.encoder.calls == calls_after_first
    assert other["results"]
    assert all(item["id"] != seen for item in other["results"])


def test_similarity_uses_the_selected_edition_and_excludes_duplicate_names():
    first = row(1, "Twin", ["comedy"])
    other = row(2, "Twin", ["drama"])
    match = row(3, "Laugh", ["comedy"])
    wrong = row(4, "Classic", ["drama"])
    engine = Engine(rows=[first, other, match, wrong], force_lexical=True)
    for seed, expected in [("movie:1", "movie:3"), ("movie:2", "movie:4")]:
        result = engine.recommend(RecommendationRequest(similar_to=seed))
        assert [item["id"] for item in result["results"]] == [expected]
    with pytest.raises(ValueError, match="unavailable"):
        engine.recommend(RecommendationRequest(similar_to="movie:999"))


def test_gems_require_vote_evidence_and_keep_constraints():
    rows = [
        dict(row(i, f"Film {i}", ["drama"]), votes=v)
        for i, v in enumerate([None, 99, 100, 999, 1000, 200, 220], start=1)
    ]
    rows[-1]["rating"] = 6.9
    rows[-2]["language"] = "hi"
    engine = Engine(rows=rows, force_lexical=True)
    result = engine.recommend(RecommendationRequest(hidden_gems=True, language="en"))
    assert {item["vote_count"] for item in result["results"]} == {100, 999}
    assert not engine.recommend(RecommendationRequest(hidden_gems=True, media_type="series"))[
        "results"
    ]


def test_excluded_movies_in_old_snapshot():
    rows = [
        row(1, " BEFORE   YOU GO ", ["comedy"]),
        row(2, "Honest Gay Dating In India", ["comedy"]),
        row(3, "Almost Sanskari by Neeti Palta", ["comedy"]),
        row(1752936, "Renamed film", ["comedy"]),
        row(4, "Before You Go Home", ["comedy"]),
    ]
    engine = Engine(rows=rows, force_lexical=True)
    result = engine.recommend(RecommendationRequest(text="comedy", include_references=True))
    assert [item["id"] for item in result["results"]] == ["movie:4"]
