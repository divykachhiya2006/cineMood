"""Incremental offline embedding publication using configured deployment paths."""

import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import Settings
from app.recommender.artifacts import build, catalog, compatible, read_artifact
from scripts.validate_embeddings import validate


def update(settings, dry_run, batch_size, threads):
    validate(settings, False)
    if dry_run:
        previous = {}
        try:
            old, _ = read_artifact(settings.embeddings_path)
            if compatible(old):
                previous = dict(zip(old["identifiers"], old["content_hashes"], strict=True))
        except (OSError, ValueError, KeyError):
            pass
        rows = catalog(settings.database_path)
        reuse = sum(
            previous.get(r["key"]) == hashlib.sha256(r["semantic_text"].encode()).hexdigest()
            for r in rows
        )
        return {"reusable": reuse, "new_or_changed": len(rows) - reuse}
    manifest = build(
        settings.database_path,
        settings.embeddings_path,
        batch_size,
        threads=threads,
        model_path=settings.model_path,
    )
    return {
        **validate(settings),
        **{k: manifest[k] for k in ("encoded", "reused", "checkpoint_reused")},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    print(update(Settings(), args.dry_run, args.batch_size, args.threads))
