import asyncio
import json
import logging
import sqlite3
import time
from pathlib import Path

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api import recommendations as rec_api
from app.core.config import Settings
from app.main import create_app
from app.recommender import artifacts
from app.recommender.engine import Engine


def _create_test_catalog(db_path: Path, include_series: bool = False) -> None:
    schema = """
    CREATE TABLE titles(
        media_type TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        overview TEXT NOT NULL,
        genres TEXT NOT NULL,
        keywords TEXT NOT NULL,
        language TEXT NOT NULL,
        release_date TEXT NOT NULL,
        status TEXT NOT NULL,
        adult INTEGER NOT NULL,
        movie_runtime INTEGER,
        episode_runtime INTEGER,
        rating REAL,
        votes INTEGER,
        poster TEXT,
        backdrop TEXT,
        PRIMARY KEY(media_type, source_id)
    ) WITHOUT ROWID;
    CREATE TABLE features(
        media_type TEXT,
        source_id INTEGER,
        weighted_rating REAL,
        emotions TEXT NOT NULL,
        situations TEXT NOT NULL,
        semantic_text TEXT NOT NULL,
        family_suitability TEXT NOT NULL,
        PRIMARY KEY(media_type, source_id)
    ) WITHOUT ROWID;
    """
    rows = [
        (
            "movie",
            101,
            "Sunny Roadtrip",
            "Two old friends drive across coastal highways sharing laughs after a rough week.",
            ["comedy", "adventure"],
            ["friendship", "road trip"],
            "en",
            "2022-07-14",
            "released",
            0,
            96,
            None,
            7.6,
            1450,
            "/sunny101.jpg",
            "/sunny101bg.jpg",
            {"funny": 0.9, "feel-good": 0.8, "comforting": 0.6, "dark": 0.0, "intense": 0.1},
            {"watching with friends": 0.85, "after a stressful day": 0.7},
        ),
        (
            "movie",
            102,
            "Chai & Chaos",
            "A stressed college graduate in Mumbai starts a late-night comedy club with friends.",
            ["comedy", "drama"],
            ["stand-up", "friendship"],
            "hi",
            "2023-02-10",
            "released",
            0,
            108,
            None,
            7.9,
            820,
            "/chai102.jpg",
            None,
            {"funny": 0.95, "comforting": 0.5, "dark": 0.0, "intense": 0.1},
            {"watching with friends": 0.9, "after a stressful day": 0.65},
        ),
        (
            "movie",
            103,
            "Quiet Harbor",
            "A gentle fisherman restores an abandoned wooden boat in a quiet seaside town.",
            ["drama"],
            ["small town", "nature"],
            "en",
            "2019-11-01",
            "released",
            0,
            88,
            None,
            7.2,
            310,
            None,
            None,
            {"relaxing": 0.9, "comforting": 0.8, "funny": 0.0, "dark": 0.0, "intense": 0.0},
            {"after a stressful day": 0.85, "watching with friends": 0.1},
        ),
        (
            "movie",
            104,
            "Midnight Maze",
            (
                "A detective races through fog-drenched alleys to solve an impossible "
                "locked-room mystery."
            ),
            ["thriller", "mystery"],
            ["investigation", "mystery"],
            "ko",
            "2021-09-22",
            "released",
            0,
            115,
            None,
            8.1,
            2400,
            "/maze104.jpg",
            "/maze104bg.jpg",
            {"suspenseful": 0.9, "mind-bending": 0.7, "dark": 0.4, "intense": 0.7},
            {"late-night viewing": 0.8, "watching with friends": 0.2},
        ),
        (
            "movie",
            105,
            "Breezy Picnic",
            "Neighbors organize an improvised street festival full of music and playful mishaps.",
            ["comedy", "family"],
            ["celebration", "comedy"],
            "gu",
            "2020-04-03",
            "released",
            0,
            85,
            None,
            7.4,
            95,
            "/picnic105.jpg",
            "/picnic105bg.jpg",
            {"funny": 0.85, "feel-good": 0.85, "dark": 0.0, "intense": 0.0},
            {"watching with friends": 0.75, "watching with family": 0.85},
        ),
    ]
    if include_series:
        rows.append(
            (
                "series",
                201,
                "Corner Cafe",
                "Episodes follow four roommates running a cozy corner coffee shop.",
                ["comedy"],
                ["friendship", "cafe"],
                "en",
                "2022-01-10",
                "ended",
                0,
                None,
                28,
                8.3,
                500,
                "/cafe201.jpg",
                "/cafe201bg.jpg",
                {"funny": 0.9, "comforting": 0.8, "dark": 0.0, "intense": 0.0},
                {"watching with friends": 0.8, "after a stressful day": 0.75},
            )
        )

    db = sqlite3.connect(db_path)
    db.executescript(schema)
    for (
        media_type,
        source_id,
        title,
        overview,
        genres,
        keywords,
        language,
        release_date,
        status,
        adult,
        movie_runtime,
        episode_runtime,
        rating,
        votes,
        poster,
        backdrop,
        emotions,
        situations,
    ) in rows:
        db.execute(
            "INSERT INTO titles VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                media_type,
                source_id,
                title,
                overview,
                json.dumps(genres),
                json.dumps(keywords),
                language,
                release_date,
                status,
                adult,
                movie_runtime,
                episode_runtime,
                rating,
                votes,
                poster,
                backdrop,
            ),
        )
        semantic_text = f"{title}\n{overview}\n{', '.join(genres + keywords)}"
        db.execute(
            "INSERT INTO features VALUES(?,?,?,?,?,?,?)",
            (
                media_type,
                source_id,
                rating,
                json.dumps(emotions),
                json.dumps(situations),
                semantic_text,
                "unknown",
            ),
        )
    db.commit()
    db.close()


class _DeterministicEncoder:
    def encode(self, texts):
        vectors = []
        for text in texts:
            vec = np.zeros(384, dtype=np.float32)
            lower = text.casefold()
            vec[0] = 1.0 if ("funny" in lower or "comedy" in lower or "laugh" in lower) else 0.1
            vec[1] = 1.0 if ("mystery" in lower or "thriller" in lower) else 0.1
            vec[2] = 1.0 if ("relax" in lower or "harbor" in lower) else 0.1
            vec /= np.linalg.norm(vec)
            vectors.append(vec)
        return np.vstack(vectors)


def _create_fake_model_dir(model_dir: Path) -> None:
    model_dir.mkdir(parents=True, exist_ok=True)
    (model_dir / "model.onnx").write_bytes(b"placeholder")
    (model_dir / "tokenizer.json").write_text("{}", encoding="utf8")


def test_ready_states(tmp_path):
    db_path = tmp_path / "catalog.sqlite3"
    emb_dir = tmp_path / "embeddings"
    model_dir = tmp_path / "model"

    # 1. Missing catalog -> 503 unavailable
    missing_settings = Settings(
        _env_file=None,
        database_path=db_path,
        embeddings_path=emb_dir,
        model_path=model_dir,
    )
    with TestClient(create_app(missing_settings)) as client:
        resp = client.get("/api/v1/ready")
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "unavailable"
        assert body["ready"] is False
        assert body["catalog_available"] is False

    # 2. Catalog exists, model/embeddings missing -> 200 degraded (TF-IDF fallback)
    _create_test_catalog(db_path)
    with TestClient(create_app(missing_settings)) as client:
        resp = client.get("/api/v1/ready")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "degraded"
        assert body["ready"] is True
        assert body["catalog_available"] is True
        assert body["model_available"] is False
        assert body["recommendation_mode"] == "tfidf"
        assert body["total_titles"] == 5

    # 3. Catalog + model + compatible embeddings -> 200 ready (semantic)
    _create_fake_model_dir(model_dir)
    artifacts.build(database=db_path, folder=emb_dir, encoder=_DeterministicEncoder())
    with TestClient(create_app(missing_settings)) as client:
        resp = client.get("/api/v1/ready")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ready"
        assert body["ready"] is True
        assert body["catalog_available"] is True
        assert body["model_available"] is True
        assert body["embeddings_available"] is True
        assert body["recommendation_mode"] == "semantic"
        assert body["catalog_counts"] == {"movie": 5}


def test_preferences_options_from_sqlite(tmp_path):
    db_path = tmp_path / "catalog.sqlite3"
    settings = Settings(_env_file=None, database_path=db_path)
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/preferences/options").status_code == 503

    _create_test_catalog(db_path, include_series=True)
    with TestClient(create_app(settings)) as client:
        resp = client.get("/api/v1/preferences/options")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_titles"] == 6
        assert {m["value"]: m["count"] for m in data["media_types"]} == {
            "both": 6,
            "movie": 5,
            "series": 1,
        }
        lang_map = {item["value"]: item["label"] for item in data["languages"]}
        assert lang_map["en"] == "English"
        assert lang_map["hi"] == "Hindi"
        assert set(lang_map) == {"en", "hi"}
        runtime_labels = {option["value"]: option["label"] for option in data["runtime_options"]}
        assert runtime_labels[45] == "Up to 45 min"
        genre_values = {g["value"] for g in data["genres"]}
        assert {"comedy", "adventure", "drama", "thriller", "mystery", "family"} <= genre_values


def test_content_detail_endpoint(tmp_path):
    db_path = tmp_path / "catalog.sqlite3"
    settings = Settings(_env_file=None, database_path=db_path)
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/content/movie/101").status_code == 503

    _create_test_catalog(db_path, include_series=True)
    with TestClient(create_app(settings)) as client:
        # Movie with poster & backdrop
        resp = client.get("/api/v1/content/movie/101")
        assert resp.status_code == 200
        item = resp.json()
        assert item["id"] == "movie:101"
        assert item["title"] == "Sunny Roadtrip"
        assert item["release_year"] == 2022
        assert item["vote_count"] == 1450
        assert item["runtime"] == 96
        assert item["language_name"] == "English"
        assert item["poster"]["url"] == "https://image.tmdb.org/t/p/w500/sunny101.jpg"
        assert "w342" in item["poster"]["sizes"]
        assert item["backdrop"]["url"] == "https://image.tmdb.org/t/p/w1280/sunny101bg.jpg"
        assert item["family_suitability"] == "unknown"

        # Movie with missing images
        missing_img = client.get("/api/v1/content/movie/103")
        assert missing_img.status_code == 200
        assert missing_img.json()["poster"] is None
        assert missing_img.json()["backdrop"] is None

        # Series with episode runtime
        series_resp = client.get("/api/v1/content/series/201")
        assert series_resp.status_code == 200
        assert series_resp.json()["runtime"] == 28
        assert series_resp.json()["episode_runtime"] == 28

        # Missing record & invalid params
        assert client.get("/api/v1/content/movie/999999").status_code == 404
        assert client.get("/api/v1/content/anime/101").status_code == 422
        assert client.get("/api/v1/content/movie/0").status_code == 422


def test_recommendations_prompt_contract_fallback_and_exclusions(tmp_path):
    db_path = tmp_path / "catalog.sqlite3"
    _create_test_catalog(db_path, include_series=True)
    # Missing embeddings & model dir forces TF-IDF fallback cleanly
    settings = Settings(
        _env_file=None,
        database_path=db_path,
        embeddings_path=tmp_path / "no_emb",
        model_path=tmp_path / "no_model",
    )
    with TestClient(create_app(settings)) as client:
        payload = {
            "query": "I had a stressful day and want something funny",
            "mood": "stressed",
            "watching_with": "friends",
            "media_type": "both",
            "language": None,
            "max_runtime": None,
            "excluded_genres": [],
            "exclude_ids": [],
            "limit": 8,
            "surprise": False,
        }
        resp = client.post("/api/v1/recommendations", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert body["mode"] == "tfidf"
        assert body["heading"]
        assert body["parsed_preferences"]["mood"] == "stressed"
        assert body["parsed_preferences"]["watching_with"] == "friends"
        assert "funny" in body["parsed_preferences"]["desired_emotions"]
        # Relevance gating may return fewer than the six catalog titles.
        assert 0 < len(body["results"]) <= 6
        first = body["results"][0]
        assert first["id"].startswith(("movie:", "series:"))
        assert first["vote_count"] is not None
        assert first["release_year"] is not None
        assert first["language_name"]
        assert first["reason"]

        # Request different picks avoiding previous IDs
        shown = [r["id"] for r in body["results"][:3]]
        second = client.post(
            "/api/v1/recommendations",
            json={**payload, "exclude_ids": shown},
        )
        assert second.status_code == 200
        returned_ids = {r["id"] for r in second.json()["results"]}
        assert returned_ids.isdisjoint(set(shown))


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"exclude_ids": ["101"]},
        {"exclude_ids": ["book:101"]},
        {"exclude_ids": ["movie:0"]},
        {"mood": "not_a_mood"},
        {"watching_with": "aliens"},
        {"media_type": "podcast"},
        {"language": "bad!!"},
        {"max_runtime": 0},
        {"max_runtime": True},
        {"limit": 9},
        {"limit": 0},
        {"query": "bad\x00control"},
        {"query": "   ", "mood": None, "media_type": "both", "surprise": False},
        {"query": "???", "mood": None, "surprise": False},
        {"unknown_field": "nope"},
    ],
)
def test_recommendations_safe_input_validation(tmp_path, bad_payload):
    db_path = tmp_path / "catalog.sqlite3"
    _create_test_catalog(db_path)
    settings = Settings(
        _env_file=None,
        database_path=db_path,
        embeddings_path=tmp_path / "no_emb",
        model_path=tmp_path / "no_model",
    )
    with TestClient(create_app(settings)) as client:
        resp = client.post("/api/v1/recommendations", json=bad_payload)
        assert resp.status_code == 422


def test_privacy_safe_mood_logging(tmp_path, caplog):
    db_path = tmp_path / "catalog.sqlite3"
    _create_test_catalog(db_path)
    secret_mood = "I feel deeply heartbroken after my secret breakup"

    # Default: do NOT log personal mood text
    settings_default = Settings(
        _env_file=None,
        environment="development",
        database_path=db_path,
        embeddings_path=tmp_path / "no_emb",
        model_path=tmp_path / "no_model",
        log_mood_queries=False,
    )
    with caplog.at_level(logging.DEBUG, logger="app.api.recommendations"):
        with TestClient(create_app(settings_default)) as client:
            resp = client.post("/api/v1/recommendations", json={"query": secret_mood})
            assert resp.status_code == 200
    assert secret_mood not in caplog.text

    # Production ignores log_mood_queries=True
    caplog.clear()
    settings_prod = Settings(
        _env_file=None,
        environment="production",
        database_path=db_path,
        embeddings_path=tmp_path / "no_emb",
        model_path=tmp_path / "no_model",
        log_mood_queries=True,
    )
    with caplog.at_level(logging.DEBUG, logger="app.api.recommendations"):
        with TestClient(create_app(settings_prod)) as client:
            resp = client.post("/api/v1/recommendations", json={"query": secret_mood})
            assert resp.status_code == 503
    assert secret_mood not in caplog.text

    # Local debugging enabled in development logs at DEBUG
    caplog.clear()
    settings_debug = Settings(
        _env_file=None,
        environment="development",
        database_path=db_path,
        embeddings_path=tmp_path / "no_emb",
        model_path=tmp_path / "no_model",
        log_mood_queries=True,
    )
    with caplog.at_level(logging.DEBUG, logger="app.api.recommendations"):
        with TestClient(create_app(settings_debug)) as client:
            resp = client.post("/api/v1/recommendations", json={"query": secret_mood})
            assert resp.status_code == 200
    assert secret_mood in caplog.text


def test_inference_does_not_block_event_loop(tmp_path, monkeypatch):
    db_path = tmp_path / "catalog.sqlite3"
    _create_test_catalog(db_path)
    base_engine = Engine(database=db_path, force_lexical=True)

    class SlowEngine:
        def recommend(self, request):
            time.sleep(0.35)
            return base_engine.recommend(request)

    monkeypatch.setattr(rec_api, "get_engine", lambda: SlowEngine())
    app = create_app(Settings(_env_file=None, database_path=db_path))

    async def run_concurrent():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            rec_task = asyncio.create_task(
                client.post("/api/v1/recommendations", json={"query": "funny comedy"})
            )
            await asyncio.sleep(0.05)
            t0 = time.perf_counter()
            health_resp = await client.get("/api/v1/health")
            health_elapsed = time.perf_counter() - t0
            rec_resp = await rec_task
            return health_resp, health_elapsed, rec_resp

    health_resp, health_elapsed, rec_resp = asyncio.run(run_concurrent())
    assert health_resp.status_code == 200
    assert rec_resp.status_code == 200
    assert health_elapsed < 0.25


def test_production_searches_share_one_scoring_slot(tmp_path, monkeypatch):
    db_path = tmp_path / "catalog.sqlite3"
    _create_test_catalog(db_path)
    engine = Engine(database=db_path, force_lexical=True)
    active = 0
    peak = 0

    class SlowEngine:
        vectors = object()

        def recommend(self, request):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                time.sleep(0.05)
                return {**engine.recommend(request), "mode": "semantic"}
            finally:
                active -= 1

    monkeypatch.setattr(rec_api, "get_engine", SlowEngine)
    app = create_app(Settings(_env_file=None, database_path=db_path, environment="production"))

    async def search():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await asyncio.gather(
                client.post("/api/v1/recommendations", json={"query": "funny comedy"}),
                client.post("/api/v1/recommendations", json={"query": "adventure"}),
            )

    responses = asyncio.run(search())
    assert [response.status_code for response in responses] == [200, 200]
    assert peak == 1


def test_real_catalog_semantic_and_fallback_integration():
    settings = Settings()
    real_db = settings.database_path
    real_emb = settings.embeddings_path / "current.json"
    if not real_db.is_file() or not real_emb.is_file():
        pytest.skip("Real SQLite catalog or embeddings artifact not present")

    with TestClient(create_app()) as client:
        ready = client.get("/api/v1/ready")
        assert ready.status_code == 200
        assert ready.json()["catalog_available"] is True
        assert ready.json()["recommendation_mode"] == "semantic"

        opts = client.get("/api/v1/preferences/options")
        assert opts.status_code == 200
        counts = ready.json()["catalog_counts"]
        assert opts.json()["total_titles"] == sum(counts.values())
        assert {item["value"]: item["count"] for item in opts.json()["media_types"]} == {
            "both": sum(counts.values()),
            "movie": counts.get("movie", 0),
            "series": counts.get("series", 0),
        }

        rec = client.post(
            "/api/v1/recommendations",
            json={
                "query": "I had a stressful day and want something funny",
                "mood": "stressed",
                "watching_with": "friends",
                "media_type": "both",
                "language": None,
                "max_runtime": None,
                "excluded_genres": [],
                "exclude_ids": [],
                "limit": 8,
                "surprise": False,
            },
        )
        assert rec.status_code == 200
        body = rec.json()
        assert body["mode"] == "semantic"
        assert len(body["results"]) == 8
        first = body["results"][0]

        detail = client.get(f"/api/v1/content/{first['media_type']}/{first['source_id']}")
        assert detail.status_code == 200
        assert detail.json()["id"] == first["id"]

        if counts.get("series", 0):
            series = client.post(
                "/api/v1/recommendations",
                json={"query": "adventurous science fiction", "media_type": "series"},
            )
            assert series.status_code == 200
            assert series.json()["mode"] == "semantic"
            assert series.json()["results"]
            assert all(item["id"].startswith("series:") for item in series.json()["results"])
            assert all(
                item["source_url"] == f"https://www.tvmaze.com/shows/{item['source_id']}"
                for item in series.json()["results"]
            )
