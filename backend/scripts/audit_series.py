"""Inspect local TVMaze source and the processed series catalog."""

import csv
import hashlib
import json
import sqlite3
import statistics
from collections import Counter
from contextlib import closing

from catalog import RAW, ROOT, active


def main():
    folder = RAW / "series"
    manifest = active(folder)
    with (folder / manifest["snapshot"] / manifest["files"][0]["path"]).open(
        encoding="utf8", newline=""
    ) as stream:
        raw = list(csv.DictReader(stream))
    with closing(sqlite3.connect(ROOT / "data/cinemood.sqlite3")) as db:
        db.row_factory = sqlite3.Row
        rows = [dict(r) for r in db.execute("SELECT * FROM titles WHERE media_type='series'")]
        print("SQLite integrity", db.execute("PRAGMA integrity_check").fetchone()[0])
    selected = {str(r["source_id"]) for r in rows}
    print("Source", manifest["source"], "rows", len(raw), "selected", len(rows))
    print("Source ratings present", sum(bool(r["vote_average"]) for r in raw))
    print("Source vote counts present", sum(bool(r["vote_count"]) for r in raw))
    print("Source fields", list(raw[0]) if raw else [])
    print("Source omitted IDs", len({r["id"] for r in raw} - selected))
    for field in ("language", "status"):
        print(field, Counter(r[field] for r in rows).most_common(20))
    print("Genres", Counter(g for r in rows for g in json.loads(r["genres"])).most_common(30))
    print("Missing genres", sum(not json.loads(r["genres"]) for r in rows))
    print("Overview length median", statistics.median(len(r["overview"]) for r in rows))
    print("Raw languages", Counter(r["original_language"] for r in raw).most_common(25))
    print("Season and episode counts", "not present in source snapshot")
    for field in ("overview", "episode_runtime", "rating", "votes", "poster", "keywords"):
        print("Missing", field, sum(not r[field] or r[field] == "[]" for r in rows))
    ratings = [r["rating"] for r in rows if r["rating"] is not None]
    print("Ratings", len(ratings), "range", (min(ratings), max(ratings)) if ratings else None)
    pointer = ROOT / "data/embeddings/current.json"
    manifest_path = pointer.parent / json.loads(pointer.read_text())["snapshot"] / "manifest.json"
    embedding_manifest = json.loads(manifest_path.read_text())
    hashes = dict(
        zip(embedding_manifest["identifiers"], embedding_manifest["content_hashes"], strict=True)
    )
    with closing(sqlite3.connect(ROOT / "data/cinemood.sqlite3")) as db:
        changes = Counter()
        for media, source_id, text in db.execute(
            "SELECT media_type,source_id,semantic_text FROM features"
        ):
            key = f"{media}:{source_id}"
            if hashes.get(key) != hashlib.sha256(text.encode()).hexdigest():
                changes[media] += 1
    print("Changed embedding texts", dict(changes))


if __name__ == "__main__":
    main()
