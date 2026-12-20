"""Resolve the imported shortlist against the full local TMDB snapshot."""

import argparse
import csv
import json
import sqlite3
from datetime import date
from pathlib import Path

from merge_imdb_metadata import normalized
from title_features import features, normalize


def resolve(database, raw):
    manifest = json.loads((raw / "current.json").read_text())
    with sqlite3.connect(database) as db:
        build = json.loads(db.execute("SELECT value FROM build").fetchone()[0])
        pending = db.execute(
            "SELECT snapshot_sha256,row_number,metadata_json FROM "
            "imdb_snapshot_metadata WHERE match_status != 'matched'"
        ).fetchall()
        wanted = {}
        for sha, number, encoded in pending:
            row = json.loads(encoded)
            year = row["Released_Year"]
            if not year.isdigit():
                continue
            wanted.setdefault((normalized(row["Series_Title"]), year), []).append((sha, number))
        found = {}
        for entry in manifest["files"]:
            with (raw / manifest["snapshot"] / entry["path"]).open(
                encoding="utf-8-sig", newline=""
            ) as stream:
                for row in csv.DictReader(stream):
                    keys = {
                        (normalized(row.get(field, "")), row.get("release_date", "")[:4])
                        for field in ("title", "original_title")
                    }
                    for key in keys & wanted.keys():
                        title, reason = normalize(row, "movies", date.fromisoformat(build["as_of"]))
                        if title is not None:
                            found.setdefault(key, {})[title["source_id"]] = title
        added = linked = 0
        unresolved = []
        for key, refs in wanted.items():
            candidates = found.get(key, {})
            if len(candidates) != 1:
                unresolved.append({"title": key[0], "year": key[1], "candidates": len(candidates)})
                continue
            title = next(iter(candidates.values()))
            identity = title["source_id"]
            if not db.execute(
                "SELECT 1 FROM titles WHERE media_type='movie' AND source_id=?", (identity,)
            ).fetchone():
                derived = features(title, build["taxonomy"])
                votes = (title["votes"] or 0) if title["rating"] is not None else 0
                prior = build["sources"]["movies"]["prior"]
                strength = build["vote_threshold"]
                weighted = (votes * (title["rating"] or 0) + strength * prior) / (votes + strength)
                record = dict(title)
                for field in ("genres", "keywords"):
                    record[field] = json.dumps(record[field])
                names = list(record)
                db.execute(
                    f"INSERT INTO titles ({','.join(names)}) "
                    f"VALUES ({','.join('?' for _ in names)})",
                    list(record.values()),
                )
                db.execute(
                    "INSERT INTO features VALUES(?,?,?,?,?,?,?)",
                    (
                        "movie",
                        identity,
                        weighted,
                        json.dumps(derived["emotions"]),
                        json.dumps(derived["situations"]),
                        derived["semantic_text"],
                        derived["family_suitability"],
                    ),
                )
                added += 1
            for sha, number in refs:
                db.execute(
                    "UPDATE imdb_snapshot_metadata SET media_type='movie',"
                    "source_id=?,match_status='matched' "
                    "WHERE snapshot_sha256=? AND row_number=?",
                    (identity, sha, number),
                )
                linked += 1
        stats = build["sources"]["movies"]
        stats["selected"] += added
        stats["target"] = max(stats["target"], stats["selected"])
        build["imdb_shortlist_resolution"] = {
            "added": added,
            "linked": linked,
            "metadata_source": "Local TMDB snapshot " + manifest["version"],
            "selection_source": "User IMDb Top 1000 snapshot",
        }
        db.execute("UPDATE build SET value=?", (json.dumps(build),))
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        db.commit()
    report = {"added": added, "linked": linked, "unresolved": unresolved}
    database.with_name("imdb-resolution-report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    resolve(args.database, args.raw)
