"""Permanent movie exclusions for imports and older catalog snapshots."""

import json

MOVIE_IDS = {646302, 1222724, 1752936}
MOVIE_NAMES = {
    "before you go",
    "honest gay dating in india",
    "almost sanskari by neeti palta",
}


def excluded(media, source_id, title):
    return media == "movie" and (
        source_id in MOVIE_IDS or " ".join(title.casefold().split()) in MOVIE_NAMES
    )


def prune(db):
    """Remove related rows in the caller's transaction and reconcile the build count."""
    keys = [
        (media, source_id)
        for media, source_id, title in db.execute("SELECT media_type,source_id,title FROM titles")
        if excluded(media, source_id, title)
    ]
    if not keys:
        return 0
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for table in ("imdb_snapshot_metadata", "features", "titles"):
        if table in tables:
            db.executemany(f"DELETE FROM {table} WHERE media_type=? AND source_id=?", keys)
    manifest = json.loads(db.execute("SELECT value FROM build").fetchone()[0])
    manifest["sources"]["movies"]["selected"] -= len(keys)
    db.execute("UPDATE build SET value=?", (json.dumps(manifest),))
    return len(keys)
