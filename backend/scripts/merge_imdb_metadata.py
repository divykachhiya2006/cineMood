"""Attach attributed IMDb snapshot metadata without changing catalog identities."""

import argparse
import csv
import hashlib
import io
import json
import re
import sqlite3
import unicodedata
import zipfile
from pathlib import Path


def normalized(value):
    return re.sub(r"[^\w]+", " ", unicodedata.normalize("NFKC", value).casefold()).strip()


def merge(archive, database):
    with zipfile.ZipFile(archive) as package:
        payload = package.read("imdb_top_1000.csv")
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    digest = hashlib.sha256(payload).hexdigest()
    if not database.is_file():
        raise ValueError("Existing catalog required")
    backup = database.with_name(database.name + ".before-imdb.bak")
    with sqlite3.connect(database) as db:
        if not backup.exists():
            with sqlite3.connect(backup) as copy:
                db.backup(copy)
        matches = {}
        for media, identity, title, date in db.execute(
            "SELECT media_type,source_id,title,release_date FROM titles WHERE media_type='movie'"
        ):
            matches.setdefault((normalized(title), date[:4]), []).append((media, identity))
        db.execute("""CREATE TABLE IF NOT EXISTS imdb_snapshot_metadata (
            snapshot_sha256 TEXT NOT NULL, row_number INTEGER NOT NULL,
            media_type TEXT, source_id INTEGER, match_status TEXT NOT NULL,
            metadata_json TEXT NOT NULL, provenance TEXT NOT NULL,
            PRIMARY KEY(snapshot_sha256,row_number),
            FOREIGN KEY(media_type,source_id) REFERENCES titles(media_type,source_id)
        )""")
        counts = {"matched": 0, "unmatched": 0, "ambiguous": 0, "invalid_year": 0}
        pending = []
        for number, row in enumerate(rows, 1):
            year = row["Released_Year"].strip()
            candidates = matches.get((normalized(row["Series_Title"]), year), [])
            status = (
                "invalid_year"
                if not re.fullmatch(r"\d{4}", year)
                else (
                    "matched"
                    if len(candidates) == 1
                    else "ambiguous"
                    if candidates
                    else "unmatched"
                )
            )
            media, identity = candidates[0] if status == "matched" else (None, None)
            db.execute(
                "INSERT OR REPLACE INTO imdb_snapshot_metadata VALUES(?,?,?,?,?,?,?)",
                (
                    digest,
                    number,
                    media,
                    identity,
                    status,
                    json.dumps(row, ensure_ascii=False),
                    "User-provided archive.zip; Kaggle harshitshankhdhar/"
                    "imdb-dataset-of-top-1000-movies-and-tv-shows; "
                    "snapshot ratings; reuse license not verified",
                ),
            )
            counts[status] += 1
            if status != "matched":
                pending.append({"title": row["Series_Title"], "year": year, "status": status})
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        db.commit()
    report = {
        "rows": len(rows),
        "counts": counts,
        "pending": pending,
        "database": str(database),
        "backup": str(backup),
        "sha256": digest,
    }
    database.with_name("imdb-merge-report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "counts": counts, "backup": str(backup)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    merge(args.archive, args.database)
