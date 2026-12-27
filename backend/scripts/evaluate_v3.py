"""Compare actual local ASGI responses. Use one fresh process per version."""

import argparse
import csv
import json
import math
import statistics
import sys
import time
from pathlib import Path

import psutil
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import Settings
from app.database.catalog_repo import UI_MOODS
from app.main import create_app
from app.recommender.engine import get_engine_for_settings, title_key

# Genre overlap is an explicit diagnostic proxy, not a relevance judgment.
GENRES = {
    "happy": {"comedy", "family"},
    "sad": {"family", "comedy", "drama"},
    "romantic": {"romance"},
    "stressed": {"family", "comedy", "nature", "documentary"},
    "bored": {"adventure", "action", "thriller"},
    "adventurous": {"adventure", "fantasy", "science fiction"},
    "nostalgic": {"family", "drama", "history"},
    "curious": {"science fiction", "mystery", "documentary", "fantasy"},
}
EXAMPLES = [
    ("treasure", "I want an adventurous treasure hunting movie.", "movie", None, None),
    ("hindi", "I want a happy and comforting Hindi series.", "series", "hi", None),
    ("reference", "I want a romantic movie like 96.", "movie", None, "romance"),
    ("exams", "I am stressed after my college exams.", None, None, None),
    ("puzzle", "I want a mind-bending science fiction movie.", "movie", None, "science fiction"),
    ("gujarati", "I want a Gujarati comedy movie.", "movie", "gu", "comedy"),
]


def cases():
    for mood, _ in UI_MOODS:
        for media in ("movie", "series"):
            yield (
                f"{mood}-{media}",
                {"mood": mood, "media_type": media},
                media,
                None,
                None,
                GENRES[mood],
            )
    for name, query, media, lang, genre in EXAMPLES:
        proxy = {genre} if genre else GENRES["happy" if lang else "stressed"]
        if name == "treasure":
            # "Adventurous" requests a tone. Only the explicit genre "adventure"
            # would require that particular catalog tag.
            proxy = {"adventure"}
        yield name, {"query": query}, media, lang, genre, proxy


def judgments(ids, labels):
    if len(ids) != 8 or any(k not in labels for k in ids):
        return {}

    def dcg(scores):
        return sum((2**s - 1) / math.log2(i + 2) for i, s in enumerate(scores))

    actual = [labels[k] for k in ids]
    ideal = dcg(sorted(labels.values(), reverse=True)[:8])
    return {
        "precision_at_8": sum(v >= 2 for v in actual) / 8,
        "ndcg_at_8": dcg(actual) / ideal if ideal else None,
    }


def evaluate(version, labels, settings):
    with TestClient(create_app(settings)) as client:
        start = time.perf_counter()
        engine = get_engine_for_settings(settings)
        engine.ranking_version = version
        init = time.perf_counter() - start
        catalog_size = len(engine.rows)
        results = []
        for name, body, media, lang, genre, proxy in cases():
            start = time.perf_counter()
            response = client.post("/api/v1/recommendations", json=body)
            elapsed = time.perf_counter() - start
            response.raise_for_status()
            data = response.json()
            if data.get("ranking_version", 2) != version:
                raise RuntimeError("Unexpected ranking version")
            picks = data["results"]
            ids = [p["id"] for p in picks]
            valid = sum(
                (not media or p["media_type"] == media)
                and (not lang or p["original_language"] == lang)
                and (not genre or genre in p["genres"])
                and (name != "reference" or title_key(p["title"]) != "96")
                for p in picks
            )
            results.append(
                dict(
                    case=name,
                    mode=data["mode"],
                    seconds=round(elapsed, 4),
                    returned=len(ids),
                    valid=valid,
                    duplicates=len(ids) - len({title_key(p["title"]) for p in picks}),
                    posters=sum(bool(p["poster"]) for p in picks),
                    genre_hits=sum(bool(proxy.intersection(p["genres"])) for p in picks),
                    ids=ids,
                    **judgments(ids, labels.get(name, {})),
                )
            )
            print(name, len(ids), round(elapsed, 2), flush=True)
    total = sum(r["returned"] for r in results)
    unique = len({i for r in results for i in r["ids"]})
    times = [r["seconds"] for r in results]
    return dict(
        version=version,
        catalog=catalog_size,
        init_seconds=round(init, 3),
        rss_mib=round(psutil.Process().memory_info().rss / 2**20, 1),
        mean_seconds=round(statistics.mean(times), 3),
        p95_seconds=sorted(times)[math.ceil(0.95 * len(times)) - 1],
        returned=total,
        unique=unique,
        catalog_coverage=unique / catalog_size,
        empty=sum(r["returned"] == 0 for r in results),
        **{
            k: sum(r[k] for r in results) / total if total else None
            for k in ("valid", "duplicates", "posters", "genre_hits")
        },
        cases=results,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, choices=[2, 3], required=True)
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    labels = {}
    if args.labels:
        with args.labels.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if not row["score"].strip():
                    continue
                pool = labels.setdefault(row["case"], {})
                score = int(row["score"])
                if row["id"] in pool or not 0 <= score <= 3:
                    parser.error("Expected one grade 0-3 per case and id")
                pool[row["id"]] = score
    report = evaluate(args.version, labels, Settings())
    print({k: v for k, v in report.items() if k != "cases"})
    args.output.write_text(json.dumps(report, indent=2), encoding="utf8")
