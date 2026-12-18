"""Download a versioned TVMaze show-index snapshot for offline series ingestion."""

import argparse
import csv
import json
import tempfile
import time
import uuid
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
from catalog import RAW, active, digest, validate
from title_features import normalize

SOURCE = "https://api.tvmaze.com/shows?page={page}"
LICENSE = "CC BY-SA 4.0"
FIELDS = (
    "id",
    "name",
    "adult",
    "status",
    "first_air_date",
    "overview",
    "genres",
    "original_language",
    "episode_runtime",
    "vote_average",
    "vote_count",
    "poster_path",
    "backdrop_path",
    "keywords",
)
SHOW_TYPES = {"Scripted", "Animation", "Documentary", "Reality"}
STATUSES = {"Running": "Returning Series", "Ended": "Ended"}


def convert(show):
    """Map public TVMaze fields; missing vote counts remain unknown."""
    if show.get("type") not in SHOW_TYPES:
        return None
    status = STATUSES.get(show.get("status"))
    if not status:
        return None
    picture = show.get("image") or {}
    return {
        "id": show.get("id"),
        "name": show.get("name") or "",
        # TVMaze has no adult flag. This means only that it did not identify one;
        # family/age suitability remains unknown in the catalog.
        "adult": "False",
        "status": status,
        "first_air_date": show.get("premiered") or "",
        "overview": show.get("summary") or "",
        "genres": json.dumps(
            [
                str(genre).replace("Science-Fiction", "Science Fiction")
                for genre in show.get("genres") or []
            ]
        ),
        "original_language": show.get("language") or "",
        "episode_runtime": show.get("averageRuntime") or show.get("runtime") or "",
        "vote_average": (show.get("rating") or {}).get("average") or "",
        "vote_count": "",
        "poster_path": picture.get("medium") or "",
        "backdrop_path": "",
        "keywords": "",
    }


def acquire(
    raw=RAW,
    refresh=False,
    minimum_eligible=6500,
    max_pages=160,
    cutoff=None,
    client=None,
    pause=0.55,
):
    """Publish only a validated snapshot, leaving the previous pointer intact on failure."""
    folder = Path(raw) / "series"
    folder.mkdir(parents=True, exist_ok=True)
    if minimum_eligible < 1 or max_pages < 1:
        raise ValueError("minimum_eligible and max_pages must be positive")
    if not refresh:
        try:
            previous = active(folder)
            if (
                previous.get("source") == "TVMaze public show index"
                and previous.get("eligible_at_download", 0) >= minimum_eligible
            ):
                return previous
        except (OSError, ValueError, KeyError):
            pass
    cutoff = cutoff or date.today()
    owns_client = client is None
    if owns_client:
        client = httpx.Client(
            timeout=30, headers={"User-Agent": "CineMood/0.1 (offline series catalog)"}
        )
    try:
        with tempfile.TemporaryDirectory(dir=folder) as temporary:
            stage = Path(temporary)
            csv_path = stage / "series.csv"
            eligible = total = pages = 0
            with csv_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS)
                writer.writeheader()
                for page in range(max_pages):
                    for attempt in range(5):
                        response = client.get(SOURCE.format(page=page))
                        if response.status_code not in {429, 500, 502, 503, 504}:
                            break
                        time.sleep(min(30, 2**attempt))
                    if response.status_code == 404:
                        break
                    response.raise_for_status()
                    shows = response.json()
                    if not isinstance(shows, list):
                        raise ValueError("TVMaze show index did not return a list")
                    pages += 1
                    for show in shows:
                        row = convert(show)
                        if row is None:
                            continue
                        writer.writerow(row)
                        total += 1
                        if normalize(row, "series", cutoff)[0] is not None:
                            eligible += 1
                    print(
                        f"TVMaze page {page}: {eligible} eligible of {total} candidate shows",
                        flush=True,
                    )
                    if eligible >= minimum_eligible:
                        break
                    if pause:
                        time.sleep(pause)
            if eligible < minimum_eligible:
                raise ValueError(f"Only {eligible} eligible series after {pages} pages")
            rows = validate(csv_path, "series")
            snapshot = f"tvmaze-{cutoff.isoformat()}-{uuid.uuid4().hex}"
            manifest = {
                "source": "TVMaze public show index",
                "source_url": "https://www.tvmaze.com/api",
                "version": cutoff.isoformat(),
                "snapshot": snapshot,
                "downloaded_at": datetime.now(UTC).isoformat(),
                "license": LICENSE,
                "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                "pages": pages,
                "eligible_at_download": eligible,
                "files": [
                    {
                        "path": "series.csv",
                        "bytes": csv_path.stat().st_size,
                        "rows": rows,
                        "sha256": digest(csv_path),
                    }
                ],
            }
            destination = folder / snapshot
            destination.mkdir()
            csv_path.replace(destination / "series.csv")
            pointer = stage / "current.json"
            pointer.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            pointer.replace(folder / "current.json")
            return manifest
    finally:
        if owns_client:
            client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--minimum-eligible", type=int, default=6500)
    parser.add_argument("--max-pages", type=int, default=160)
    args = parser.parse_args()
    print(
        acquire(
            refresh=args.refresh, minimum_eligible=args.minimum_eligible, max_pages=args.max_pages
        )
    )
