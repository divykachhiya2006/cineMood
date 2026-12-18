"""Read-only SQLite repository functions using Python's standard sqlite3 module."""

import json
import sqlite3
from collections import Counter
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.config import DEFAULT_IMAGE_BASE_URL
from app.services.images import build_image_asset
from app.services.languages import language_display_name

UI_MOODS = (
    ("happy", "Happy"),
    ("sad", "Sad"),
    ("romantic", "Romantic"),
    ("stressed", "Stressed"),
    ("bored", "Bored"),
    ("adventurous", "Adventurous"),
    ("nostalgic", "Nostalgic"),
    ("curious", "Curious"),
)

WATCHING_WITH_OPTIONS = (
    ("alone", "Alone"),
    ("friends", "Friends"),
    ("family", "Family"),
    ("partner", "Partner"),
)

RUNTIME_OPTIONS = (
    {"value": None, "label": "Any length"},
    {"value": 45, "label": "Under 45 min"},
    {"value": 90, "label": "Under 90 min"},
    {"value": 120, "label": "Up to 2 hours"},
    {"value": 150, "label": "Up to 2.5 hours"},
)

FEATURED_LANGUAGES = {
    "en",
    "hi",
    "gu",
    "ta",
    "te",
    "ml",
    "kn",
    "ko",
    "ja",
    "fr",
    "es",
    "it",
    "de",
    "zh",
    "ru",
    "pt",
    "cn",
    "ar",
}


def _connect_readonly(db_path: Path) -> sqlite3.Connection:
    if not db_path.is_file():
        raise FileNotFoundError(f"SQLite catalog not found at {db_path}")
    connection = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def extract_release_year(release_date: str | None) -> int | None:
    if release_date and len(release_date) >= 4 and release_date[:4].isdigit():
        return int(release_date[:4])
    return None


def check_catalog_readiness(db_path: Path) -> tuple[bool, dict[str, int], str | None]:
    """Check whether the SQLite catalog exists and contains indexed titles and features."""
    try:
        with closing(_connect_readonly(db_path)) as db:
            counts = {
                row["media_type"]: int(row["cnt"])
                for row in db.execute(
                    "SELECT media_type, COUNT(*) AS cnt FROM titles GROUP BY media_type"
                )
            }
            feature_count = int(db.execute("SELECT COUNT(*) FROM features").fetchone()[0])
    except (OSError, sqlite3.Error) as error:
        return False, {}, f"Catalog unavailable: {error}"

    total = sum(counts.values())
    if total == 0 or feature_count == 0:
        return False, counts, "Catalog contains no indexed titles"
    return True, counts, None


def get_content_by_id(
    db_path: Path,
    media_type: str,
    source_id: int,
    image_base_url: str | None = DEFAULT_IMAGE_BASE_URL,
) -> dict[str, Any] | None:
    """Fetch a single title and its derived features by composite primary key."""
    with closing(_connect_readonly(db_path)) as db:
        row = db.execute(
            """
            SELECT t.*, f.weighted_rating, f.emotions, f.situations, f.family_suitability
            FROM titles t
            LEFT JOIN features f USING(media_type, source_id)
            WHERE t.media_type = ? AND t.source_id = ?
            """,
            (media_type, source_id),
        ).fetchone()
    if row is None:
        return None
    record = dict(row)
    genres = (
        [
            value.replace("science-fiction", "science fiction")
            for value in json.loads(record["genres"])
        ]
        if record.get("genres")
        else []
    )
    keywords = json.loads(record["keywords"]) if record.get("keywords") else []
    emotions = json.loads(record["emotions"]) if record.get("emotions") else {}
    situations = json.loads(record["situations"]) if record.get("situations") else {}
    release_date = record.get("release_date")
    runtime = (
        record["movie_runtime"] if record["media_type"] == "movie" else record["episode_runtime"]
    )
    poster_path = record.get("poster")
    backdrop_path = record.get("backdrop")
    return {
        "id": f"{record['media_type']}:{record['source_id']}",
        "media_type": record["media_type"],
        "source_id": record["source_id"],
        "source_url": (
            f"https://www.tvmaze.com/shows/{record['source_id']}"
            if record["media_type"] == "series"
            else None
        ),
        "title": record["title"],
        "overview": record["overview"],
        "genres": genres,
        "keywords": keywords,
        "release_date": release_date,
        "release_year": extract_release_year(release_date),
        "status": record["status"],
        "rating": record["rating"],
        "vote_count": record.get("votes"),
        "weighted_rating": record.get("weighted_rating"),
        "runtime": runtime,
        "movie_runtime": record["movie_runtime"],
        "episode_runtime": record["episode_runtime"],
        "original_language": record["language"],
        "language_name": language_display_name(record["language"]),
        "poster_path": poster_path,
        "backdrop_path": backdrop_path,
        "poster": build_image_asset(poster_path, "poster", image_base_url),
        "backdrop": build_image_asset(backdrop_path, "backdrop", image_base_url),
        "family_suitability": record.get("family_suitability") or "unknown",
        "emotions": emotions,
        "situations": situations,
    }


def get_preference_options(db_path: Path) -> dict[str, Any]:
    """Reuse options only while the published SQLite snapshot is unchanged."""
    stamp = db_path.stat()
    return _preference_options(db_path, stamp.st_mtime_ns, stamp.st_size)


@lru_cache(maxsize=4)
def _preference_options(db_path: Path, modified_ns: int, size: int) -> dict[str, Any]:
    with closing(_connect_readonly(db_path)) as db:
        media_counts = {
            row["media_type"]: int(row["cnt"])
            for row in db.execute(
                "SELECT media_type, COUNT(*) AS cnt FROM titles GROUP BY media_type"
            )
        }
        language_rows = [
            (row["language"], int(row["cnt"]))
            for row in db.execute(
                "SELECT language, COUNT(*) AS cnt FROM titles GROUP BY language "
                "ORDER BY cnt DESC, language"
            )
        ]
        genre_counts: Counter[str] = Counter()
        for raw_genres, count in db.execute("SELECT genres, COUNT(*) FROM titles GROUP BY genres"):
            for genre in json.loads(raw_genres):
                genre_counts[genre.replace("science-fiction", "science fiction")] += count

    total_titles = sum(media_counts.values())
    if total_titles == 0:
        raise ValueError("Catalog contains no titles")

    movie_count = media_counts.get("movie", 0)
    series_count = media_counts.get("series", 0)
    media_types = [
        {"value": "both", "label": "Both", "count": total_titles},
        {"value": "movie", "label": "Movie", "count": movie_count},
        {"value": "series", "label": "Series", "count": series_count},
    ]

    min_lang_count = 15 if total_titles >= 100 else 1
    languages = [
        {"value": code, "label": language_display_name(code), "count": count}
        for code, count in language_rows
        if code not in {"xx", "und"} and (count >= min_lang_count or code in FEATURED_LANGUAGES)
    ]

    genres = [
        {
            "value": genre,
            "label": "Science fiction" if genre == "science fiction" else genre.capitalize(),
            "count": count,
        }
        for genre, count in sorted(genre_counts.items(), key=lambda pair: pair[0])
    ]

    return {
        "moods": [{"value": value, "label": label} for value, label in UI_MOODS],
        "media_types": media_types,
        "watching_with": [
            {"value": value, "label": label} for value, label in WATCHING_WITH_OPTIONS
        ],
        "languages": languages,
        "runtime_options": list(RUNTIME_OPTIONS),
        "genres": genres,
        "total_titles": total_titles,
    }
