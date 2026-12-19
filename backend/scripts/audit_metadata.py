"""Report missing and weak catalog fields without modifying the SQLite release."""

import argparse
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

from app.recommender.artifacts import DATABASE


def audit(database: Path) -> dict:
    if not database.is_file():
        raise FileNotFoundError(f"Catalog not found: {database}")
    report = defaultdict(lambda: defaultdict(int))
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for (
            media,
            title,
            overview,
            genres,
            keywords,
            rating,
            votes,
            movie_runtime,
            episode_runtime,
        ) in db.execute(
            "SELECT media_type, title, overview, genres, keywords, rating, votes, "
            "movie_runtime, episode_runtime FROM titles"
        ):
            counts = report[media]
            counts["total"] += 1
            if not overview or len(overview.split()) < 20:
                counts["missing_or_short_overview"] += 1
            if not genres or not json.loads(genres):
                counts["missing_genres"] += 1
            if not keywords or not json.loads(keywords):
                counts["missing_keywords"] += 1
            if rating is None:
                counts["missing_rating"] += 1
            if media == "movie" and (votes is None or votes < 100):
                counts["fewer_than_100_votes"] += 1
            if media == "series" and votes is None:
                counts["missing_vote_count"] += 1
            runtime = movie_runtime if media == "movie" else episode_runtime
            if runtime is None or runtime <= 0:
                counts["missing_runtime"] += 1
            if not title:
                counts["missing_title"] += 1
    return {media: dict(counts) for media, counts in sorted(report.items())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    args = parser.parse_args()
    print(json.dumps(audit(args.database), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
