"""Clean in chunks, select in SQLite, export a versioned JSON Lines artifact."""

import argparse
import hashlib
import json
import math
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path

import pandas as pd
from catalog import RAW, ROOT, SOURCES, active
from title_features import LANGUAGES, features, normalize

OUT = ROOT / "data/processed/catalog.jsonl"
RULES = ROOT / "config/emotions.json"


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--movies", type=int, default=20000)
    p.add_argument("--series", type=int, default=5000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--vote-threshold", type=float, default=25.0)
    p.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    return p


def ingest(db, kind, folder, manifest, args):
    counts = Counter()
    for entry in manifest["files"]:
        for frame in pd.read_csv(
            folder / manifest["snapshot"] / entry["path"],
            chunksize=5000,
            dtype=str,
            keep_default_na=False,
        ):
            frame.columns = frame.columns.str.strip().str.lower()
            if not {"id", "adult", "status", "overview"} <= set(frame.columns):
                raise ValueError(f"{kind} source lacks required eligibility fields")
            batch = []
            for row in frame.to_dict("records"):
                data, reason = normalize(row, kind, args.as_of)
                counts[reason] += 1
                if data is None:
                    continue
                key = data["source_id"]
                noise = (
                    int.from_bytes(
                        hashlib.blake2b(
                            f"{args.seed}/{kind}/{key}".encode(), digest_size=6
                        ).digest(),
                        "big",
                    )
                    / 2**48
                )
                completeness = sum(
                    bool(data[k]) for k in ("genres", "keywords", "poster", "backdrop")
                )
                quality = (
                    completeness
                    + bool(data["episode_runtime"] or data["movie_runtime"])
                    + min(len(data["overview"]) / 250, 1)
                ) / 6
                lang = data["language"]
                group = lang if lang in LANGUAGES.values() else "other"
                batch.append(
                    (
                        key,
                        json.dumps(data, ensure_ascii=False),
                        quality,
                        noise,
                        group,
                        next(iter(data["genres"]), "unknown"),
                        int(data["release_date"][:4]) // 10,
                        data["rating"],
                        data["votes"] or 0,
                    )
                )
            db.executemany(
                """INSERT INTO candidates VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id)
                DO UPDATE SET payload=excluded.payload, quality=excluded.quality,
                bucket=excluded.bucket,genre=excluded.genre,decade=excluded.decade,
                rating=excluded.rating,votes=excluded.votes
                WHERE (excluded.quality,excluded.votes)>(quality,votes)""",
                batch,
            )
        print(f"Cleaned {entry['path']}", flush=True)
    return counts


def prepare(args, raw=RAW, out=OUT):
    if (
        min(args.movies, args.series) < 0
        or not math.isfinite(args.vote_threshold)
        or args.vote_threshold <= 0
    ):
        raise ValueError("Targets must be nonnegative and vote threshold finite and positive")
    taxonomy = json.loads(RULES.read_text())
    out.parent.mkdir(parents=True, exist_ok=True)
    settings = {
        "as_of": args.as_of.isoformat(),
        "seed": args.seed,
        "vote_threshold": args.vote_threshold,
        "taxonomy": taxonomy,
        "taxonomy_sha256": hashlib.sha256(RULES.read_bytes()).hexdigest(),
        "sources": {},
    }
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        path = Path(tmp)
        records = path / "catalog"
        with (
            records.open("w", encoding="utf8") as stream,
            closing(sqlite3.connect(path / "stage")) as db,
        ):
            for kind in SOURCES:
                folder = raw / kind
                target = getattr(args, kind)
                stats = {"target": target, "selected": 0, "source": SOURCES[kind]}
                settings["sources"][kind] = stats
                if not (folder / "current.json").exists():
                    stats["availability"] = "unavailable"
                    continue
                manifest = active(folder)
                stats["source"] = manifest.get("source", SOURCES[kind])
                stats["license"] = manifest.get("license", "unknown")
                stats["source_url"] = manifest.get("source_url")
                db.execute("""CREATE TABLE candidates(id INTEGER PRIMARY KEY,payload TEXT,
                    quality REAL,noise REAL,bucket TEXT,genre TEXT,decade INTEGER,
                    rating REAL,votes INTEGER)""")
                counts = ingest(db, kind, folder, manifest, args)
                distinct, prior = db.execute(
                    "SELECT COUNT(*),AVG(rating) FROM candidates"
                ).fetchone()
                stats.update(
                    availability="available",
                    version=manifest["version"],
                    files=manifest["files"],
                    input_rows=sum(counts.values()),
                    outcomes=dict(counts),
                    unique_eligible=distinct,
                    duplicates=counts["eligible"] - distinct,
                    prior=prior,
                )
                # The inner windows spread priority across primary genre and decade strata.
                query = """WITH scored AS (SELECT *,(:m*:prior+votes*coalesce(rating,:prior))/
                        (:m+votes) AS wr FROM candidates),
                    ranked AS (SELECT *,0.50*quality+0.22*coalesce(wr/10,0.5)+
                        0.08*(CASE WHEN rating IS NULL THEN 0 ELSE votes/(votes+:m) END)
                        +0.2*noise AS score
                        FROM scored),
                    strata AS (SELECT *,row_number() OVER(PARTITION BY bucket,genre,decade
                        ORDER BY score DESC,id) AS pos FROM ranked),
                    languages AS (SELECT *,row_number() OVER(PARTITION BY bucket ORDER BY
                        (score+0.12/(1+pos/10.0)) DESC,id) AS langrank FROM strata)
                    SELECT payload,wr FROM languages ORDER BY (langrank<=:reserve) DESC,
                        (score+0.12/(1+pos/10.0)) DESC,id LIMIT :target"""
                for payload, wr in db.execute(
                    query,
                    dict(m=args.vote_threshold, prior=prior, reserve=target // 50, target=target),
                ):
                    source = json.loads(payload)
                    derived = features(source, taxonomy)
                    derived["weighted_rating"] = wr
                    stream.write(
                        json.dumps({"source": source, "derived": derived}, ensure_ascii=False)
                        + "\n"
                    )
                    stats["selected"] += 1
                db.execute("DROP TABLE candidates")
                db.commit()
        if not any(s["selected"] for s in settings["sources"].values()):
            raise ValueError("No eligible titles selected")
        # Trailer belongs to this exact artifact, including on an interrupted rebuild.
        with records.open("a", encoding="utf8") as stream:
            stream.write(json.dumps({"manifest": settings}) + "\n")
        records.replace(out)
    return settings


if __name__ == "__main__":
    prepare(parser().parse_args())
