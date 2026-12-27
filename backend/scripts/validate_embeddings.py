"""Check SQLite, entire vector mapping offline."""

import argparse
import hashlib
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import Settings
from app.recommender.artifacts import catalog, compatible, fingerprint, read_artifact


def validate(settings, check_vectors=True):
    path = settings.database_path
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (
            db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
            or db.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise ValueError("SQLite integrity or foreign key failure")
        counts = dict(db.execute("SELECT media_type,count(*) FROM titles GROUP BY media_type"))
    rows = catalog(path)
    if not rows or len(rows) != sum(counts.values()):
        raise ValueError("Missing catalog features")
    digest = fingerprint(rows)
    if check_vectors:
        manifest, _ = read_artifact(settings.embeddings_path)
        if (
            not compatible(manifest)
            or digest != manifest["dataset_fingerprint"]
            or (
                [r["key"] for r in rows] != manifest["identifiers"]
                or [hashlib.sha256(r["semantic_text"].encode()).hexdigest() for r in rows]
                != manifest["content_hashes"]
            )
        ):
            raise ValueError("Embedding catalog, model or mapping mismatch")
    return {
        "catalog": counts,
        "fingerprint": digest,
        "vectors_checked": check_vectors,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-only", action="store_true")
    args = parser.parse_args()
    print(validate(Settings(), not args.catalog_only))
