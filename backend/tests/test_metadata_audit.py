import sqlite3

from scripts.audit_metadata import audit


def test_metadata_audit_counts_missing_fields_without_writing(tmp_path):
    database = tmp_path / "catalog.sqlite3"
    with sqlite3.connect(database) as db:
        db.execute(
            "CREATE TABLE titles (media_type TEXT, title TEXT, overview TEXT, "
            "genres TEXT, keywords TEXT, rating REAL, votes INTEGER, "
            "movie_runtime INTEGER, episode_runtime INTEGER)"
        )
        db.executemany(
            "INSERT INTO titles VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                ("movie", "Short", "Brief", "[]", "[]", None, 2, None, None),
                ("series", "Series", "A long overview " * 10, '["drama"]', "[]", 8, None, None, 42),
            ],
        )

    result = audit(database)
    assert result["movie"] == {
        "total": 1,
        "missing_or_short_overview": 1,
        "missing_genres": 1,
        "missing_keywords": 1,
        "missing_rating": 1,
        "fewer_than_100_votes": 1,
        "missing_runtime": 1,
    }
    assert result["series"]["missing_vote_count"] == 1
    assert result["series"]["missing_keywords"] == 1
    assert "missing_runtime" not in result["series"]
