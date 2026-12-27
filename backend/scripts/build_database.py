"""Rebuild the catalog beside its destination and publish after validation."""

import json
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

from catalog import ROOT
from preprocess_dataset import OUT
from validate_catalog import DB, validate

sys.path.insert(0, str(ROOT))
from app.catalog_exclusions import prune  # noqa: E402

SCHEMA = """
CREATE TABLE titles(media_type TEXT NOT NULL CHECK(media_type IN ('movie','series')),
 source_id INTEGER NOT NULL CHECK(source_id>0),title TEXT NOT NULL,overview TEXT NOT NULL,
 genres TEXT NOT NULL,keywords TEXT NOT NULL,language TEXT NOT NULL,release_date TEXT NOT NULL,
 status TEXT NOT NULL,adult INTEGER NOT NULL CHECK(adult=0),movie_runtime INTEGER,
 episode_runtime INTEGER,
 rating REAL CHECK(rating BETWEEN 0 AND 10),votes INTEGER CHECK(votes>=0),poster TEXT,backdrop TEXT,
 PRIMARY KEY(media_type,source_id),CHECK(movie_runtime IS NULL OR
 (media_type='movie' AND movie_runtime BETWEEN 1 AND 1440)),CHECK(episode_runtime IS NULL OR
 (media_type='series' AND episode_runtime BETWEEN 1 AND 360))) WITHOUT ROWID;
CREATE INDEX title_language ON titles(media_type,language);
CREATE INDEX title_date ON titles(media_type,release_date);
CREATE TABLE features(media_type TEXT,source_id INTEGER,weighted_rating REAL,emotions TEXT NOT NULL,
 situations TEXT NOT NULL,semantic_text TEXT NOT NULL,family_suitability TEXT NOT NULL,
 PRIMARY KEY(media_type,source_id),FOREIGN KEY(media_type,source_id) REFERENCES titles)
 WITHOUT ROWID;
CREATE INDEX features_rating ON features(media_type,weighted_rating);
CREATE TABLE build(value TEXT NOT NULL);
"""


def report(db, manifest):
    lines = [
        "# CineMood catalog quality",
        "",
        f"Release cutoff {manifest['as_of']}. Seed {manifest['seed']}. "
        f"Bayesian prior strength {manifest['vote_threshold']} votes.",
        "",
    ]
    for kind, stats in manifest["sources"].items():
        lines.extend(
            [
                f"## {kind.title()}",
                "",
                f"{stats['selected']:,} selected for a target of {stats['target']:,}.",
                "",
            ]
        )
        if stats["availability"] == "unavailable":
            lines.extend(["No validated snapshot was available.", ""])
            continue
        lines.extend(
            [
                f"Version {stats['version']}. {stats['input_rows']:,} raw rows, "
                f"{stats['unique_eligible']:,} distinct eligible IDs and {stats['duplicates']:,} "
                f"repeated eligible IDs. Prior mean {stats['prior']}.",
                "",
                "| Cleaning outcome | Rows |",
                "|---|---:|",
            ]
        )
        lines.extend(f"| {key} | {n:,} |" for key, n in sorted(stats["outcomes"].items()))
        media = "movie" if kind == "movies" else "series"
        lines.extend(["", "| Language | Selected |", "|---|---:|"])
        lines.extend(
            f"| {lang} | {n:,} |"
            for lang, n in db.execute(
                "SELECT language,count(*) FROM titles WHERE media_type=? "
                "GROUP BY language ORDER BY count(*) DESC,language",
                (media,),
            )
        )
        n = db.execute(
            "SELECT count(*) FROM titles WHERE media_type=? AND coalesce(votes,0)<10", (media,)
        ).fetchone()[0]
        lines.extend(
            ["", f"{n:,} selected titles have fewer than ten known votes or lack a vote count.", ""]
        )
        coverage = db.execute(
            """SELECT count(DISTINCT substr(release_date,1,3)),
               count(rating), count(poster), count(backdrop)
               FROM titles WHERE media_type=?""",
            (media,),
        ).fetchone()
        lines.extend(
            [
                f"Selected titles span {coverage[0]} release decades. "
                f"{coverage[1]:,} carry a source rating, {coverage[2]:,} have poster paths, "
                f"and {coverage[3]:,} have backdrop paths.",
                "",
                "| Heuristic attribute | Titles with positive evidence |",
                "|---|---:|",
            ]
        )
        for name, count in db.execute(
            """SELECT e.key, sum(e.value > 0) FROM features f, json_each(f.emotions) e
               WHERE f.media_type=? GROUP BY e.key ORDER BY e.key""",
            (media,),
        ):
            lines.append(f"| {name} | {count:,} |")
        lines.append("")
    return "\n".join(lines)


def build(source=OUT, destination=DB, report_path=ROOT.parent / "docs/data-quality.md"):
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        staging = Path(temp) / "catalog.sqlite3"
        with closing(sqlite3.connect(staging)) as db, source.open(encoding="utf8") as stream:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript(SCHEMA)
            manifest = None
            for line in stream:
                record = json.loads(line)
                if manifest is not None:
                    raise ValueError("Records after manifest")
                if "manifest" in record:
                    manifest = record["manifest"]
                    db.execute("INSERT INTO build VALUES(?)", (json.dumps(manifest),))
                    continue
                title = record["source"]
                for name in ("genres", "keywords"):
                    title[name] = json.dumps(title[name], ensure_ascii=False)
                db.execute(
                    """INSERT INTO titles VALUES(:media_type,:source_id,:title,:overview,:genres,
                    :keywords,:language,:release_date,:status,:adult,:movie_runtime,:episode_runtime,
                    :rating,:votes,:poster,:backdrop)""",
                    title,
                )
                f = record["derived"]
                db.execute(
                    "INSERT INTO features VALUES(?,?,?,?,?,?,?)",
                    (
                        title["media_type"],
                        title["source_id"],
                        f["weighted_rating"],
                        json.dumps(f["emotions"]),
                        json.dumps(f["situations"]),
                        f["semantic_text"],
                        f["family_suitability"],
                    ),
                )
            if manifest is None:
                raise ValueError("Incomplete artifact")
            manifest["sources"]["movies"]["selected"] -= prune(db)
            db.commit()
            summary = report(db, manifest)
        counts = validate(staging)
        staging.replace(destination)
        report_path.write_text(summary, encoding="utf8")
        return counts


if __name__ == "__main__":
    print(build())
