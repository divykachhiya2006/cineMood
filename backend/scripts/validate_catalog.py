"""Check the published catalog or a staged rebuild before promotion."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from catalog import ROOT

DB = ROOT / "data/cinemood.sqlite3"


def validate(path=DB):
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        manifest = json.loads(db.execute("SELECT value FROM build").fetchone()[0])
        taxonomy = manifest["taxonomy"]
        if (
            db.execute("PRAGMA integrity_check").fetchone() != ("ok",)
            or db.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise ValueError("SQLite integrity failure")
        counts = dict(db.execute("SELECT media_type,count(*) FROM titles GROUP BY media_type"))
        for kind, media in [("movies", "movie"), ("series", "series")]:
            stats = manifest["sources"][kind]
            if counts.get(media, 0) != stats["selected"] or stats["selected"] > stats["target"]:
                raise ValueError("Catalog counts differ from preparation manifest")
        sql = """SELECT t.media_type,t.rating,t.votes,t.release_date,f.weighted_rating,
            f.emotions,f.situations,f.semantic_text,f.family_suitability FROM titles t
            LEFT JOIN features f USING(media_type,source_id)"""
        for media, rating, votes, release, wr, emotions, situations, text, family in db.execute(
            sql
        ):
            prior = manifest["sources"]["movies" if media == "movie" else "series"]["prior"]
            weight = (votes or 0) if rating is not None else 0
            m = manifest["vote_threshold"]
            expected = (
                None if prior is None else (weight * (rating or 0) + m * prior) / (weight + m)
            )
            if (
                (expected is None) != (wr is None)
                or expected is not None
                and abs(expected - wr) > 1e-8
                or not text
                or family != "unknown"
                or release > manifest["as_of"]
            ):
                raise ValueError("Invalid title features or release date")
            for name, encoded in [("emotions", emotions), ("situations", situations)]:
                scores = json.loads(encoded)
                if scores.keys() != taxonomy[name].keys() or not all(
                    0 <= v <= 1 for v in scores.values()
                ):
                    raise ValueError("Invalid heuristic vector")
        return counts


if __name__ == "__main__":
    print(validate())
