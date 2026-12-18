"""Reproducible comparison and blank human review pool for Engine V2."""

import argparse
import copy
import csv
import hashlib
import json
import platform
import statistics
import sys
import time
from datetime import UTC, datetime
from itertools import combinations
from pathlib import Path

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.recommender.artifacts import fingerprint  # noqa: E402
from app.recommender.engine import CONFIG, Engine, RecommendationRequest, genre_set, title_key  # noqa: E402
from scripts.evaluate_model import Baseline, satisfies  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evaluation/final-v2"
METHODS = (
    "popularity",
    "genre",
    "tfidf",
    "semantic",
    "original_hybrid",
    "improved_hybrid",
    "cross_encoder",
)

# These 24 prompts were inspected during an earlier evaluation pass and are
# development data alongside the original 92. FINAL_HOLDOUT is kept separate.
HOLDOUT = [
    (
        "happy",
        "A joyful Hindi comedy for the family",
        {"media_type": "movie", "original_language": "hi", "watching_with": "family"},
    ),
    ("sad", "I feel low and want a gentle series about friendship", {"media_type": "series"}),
    (
        "romantic",
        "A tender Korean romance series",
        {"media_type": "series", "original_language": "ko"},
    ),
    (
        "stressed",
        "After a difficult day, a peaceful movie under 100 minutes",
        {"media_type": "movie", "maximum_runtime": 99},
    ),
    (
        "bored",
        "A fast paced adventure show with friends",
        {"media_type": "series", "watching_with": "friends"},
    ),
    ("adventurous", "A movie about a perilous expedition into space", {"media_type": "movie"}),
    ("nostalgic", "A series about childhood memories", {"media_type": "series"}),
    (
        "curious",
        "A mind-bending mystery movie without horror",
        {"media_type": "movie", "excluded_genres": ["horror"]},
    ),
    (
        "family",
        "A funny movie for my parents without violence",
        {"media_type": "movie", "watching_with": "family"},
    ),
    (
        "friends",
        "An exciting weekend series to watch with friends",
        {"media_type": "series", "watching_with": "friends"},
    ),
    (
        "partner",
        "A hopeful romance movie for date night",
        {"media_type": "movie", "watching_with": "partner"},
    ),
    ("motivation", "An inspiring story about personal growth after exams", {"media_type": "both"}),
    (
        "reference",
        "Something like Lightyear, but not horror",
        {"media_type": "movie", "excluded_genres": ["horror"]},
    ),
    ("reference", "A series similar to The Twilight Zone", {"media_type": "series"}),
    (
        "runtime",
        "An English movie under 90 minutes",
        {"media_type": "movie", "original_language": "en", "maximum_runtime": 89},
    ),
    (
        "runtime",
        "A Korean series with episodes under 45 minutes",
        {"media_type": "series", "original_language": "ko", "maximum_runtime": 44},
    ),
    ("language", "A Hindi adventure movie", {"media_type": "movie", "original_language": "hi"}),
    ("language", "A Japanese fantasy series", {"media_type": "series", "original_language": "ja"}),
    (
        "exclusion",
        "A suspenseful movie without crime or horror",
        {"media_type": "movie", "excluded_genres": ["crime", "horror"]},
    ),
    (
        "exclusion",
        "A light comedy series without drama",
        {"media_type": "series", "excluded_genres": ["drama"]},
    ),
    ("both", "A comforting story about rebuilding life", {"media_type": "both"}),
    ("both", "A mystery involving scientific discovery", {"media_type": "both"}),
    ("breakup", "After a breakup, I want a warm hopeful series", {"media_type": "series"}),
    ("late", "A curious late-night movie without gore", {"media_type": "movie"}),
]

# Authored after the first comparison was inspected. These prompts are excluded
# from sensitivity checks. Freeze ranking configuration before their first run.
FINAL_HOLDOUT = [
    (
        "happy",
        "Keep a good day going with a warm movie about a community celebration.",
        {"current_mood": "happy", "media_type": "movie"},
    ),
    (
        "happy",
        "A cheerful series to share after a small achievement.",
        {"current_mood": "happy", "media_type": "series"},
    ),
    (
        "sad",
        "A reassuring movie about finding support when life feels difficult.",
        {"current_mood": "sad", "media_type": "movie"},
    ),
    (
        "sad",
        "I want a gentle show with people who look after each other.",
        {"current_mood": "sad", "media_type": "series"},
    ),
    (
        "romantic",
        "A movie where a relationship develops through shared adventures.",
        {"current_mood": "romantic", "media_type": "movie"},
    ),
    (
        "romantic",
        "A series about rebuilding a romantic relationship.",
        {"current_mood": "romantic", "media_type": "series"},
    ),
    (
        "stressed",
        "A quiet movie for an evening after too many meetings.",
        {"current_mood": "stressed", "media_type": "movie"},
    ),
    (
        "stressed",
        "A relaxed series with everyday friendships and little tension.",
        {"current_mood": "stressed", "media_type": "series"},
    ),
    (
        "bored",
        "A movie with an ingenious escape and a sense of urgency.",
        {"current_mood": "bored", "media_type": "movie"},
    ),
    (
        "bored",
        "An energetic series about a group taking on a difficult mission.",
        {"current_mood": "bored", "media_type": "series"},
    ),
    (
        "adventurous",
        "A film about travelers crossing an unfamiliar wilderness.",
        {"current_mood": "adventurous", "media_type": "movie"},
    ),
    (
        "adventurous",
        "A show following explorers searching for a lost civilization.",
        {"current_mood": "adventurous", "media_type": "series"},
    ),
    (
        "nostalgic",
        "A film about returning to a hometown after many years.",
        {"current_mood": "nostalgic", "media_type": "movie"},
    ),
    (
        "nostalgic",
        "A show recalling friendships from school days.",
        {"current_mood": "nostalgic", "media_type": "series"},
    ),
    (
        "curious",
        "A movie with an unexplained discovery that changes how people see the world.",
        {"current_mood": "curious", "media_type": "movie"},
    ),
    (
        "curious",
        "A series with puzzles involving time and identity.",
        {"current_mood": "curious", "media_type": "series"},
    ),
    (
        "language",
        "A Hindi comedy for a relaxed evening with friends.",
        {
            "media_type": "movie",
            "original_language": "hi",
            "watching_with": "friends",
            "preferred_genres": ["comedy"],
        },
    ),
    (
        "language",
        "A Korean romance show for watching with my partner.",
        {
            "media_type": "series",
            "original_language": "ko",
            "watching_with": "partner",
            "preferred_genres": ["romance"],
        },
    ),
    (
        "duration",
        "A Japanese animated series whose episodes fit within half an hour.",
        {"media_type": "series", "original_language": "ja", "maximum_runtime": 30},
    ),
    (
        "exclusion",
        "An adventurous French film without horror or crime.",
        {"media_type": "movie", "original_language": "fr", "excluded_genres": ["horror", "crime"]},
    ),
    (
        "reference",
        "Something similar to Lightyear for a film night, with no horror.",
        {"media_type": "movie", "excluded_genres": ["horror"]},
    ),
    (
        "reference",
        "Something similar to Sliders, but skip horror shows.",
        {"media_type": "series", "excluded_genres": ["horror"]},
    ),
    (
        "situations",
        "After finishing a demanding course, I want an inspiring story with friends.",
        {"media_type": "both", "watching_with": "friends"},
    ),
    (
        "situations",
        "After a relationship ended, I want hope and new beginnings without romance.",
        {"media_type": "both", "excluded_genres": ["romance"]},
    ),
]


def queries():
    existing = json.loads((ROOT / "evaluation/queries.json").read_text(encoding="utf8"))
    for item in existing:
        item["split"] = "development"
    fresh = [
        {
            "id": f"reviewed-{i:02d}",
            "category": category,
            "split": "development",
            "text": text,
            "controls": controls,
            "expected_constraints": {
                key: value
                for key, value in controls.items()
                if key
                in {
                    "media_type",
                    "original_language",
                    "maximum_runtime",
                    "excluded_genres",
                    "preferred_genres",
                }
            },
        }
        for i, (category, text, controls) in enumerate(HOLDOUT, 1)
    ]
    final = [
        {
            "id": f"final-holdout-{i:02d}",
            "category": category,
            "split": "holdout",
            "text": text,
            "controls": controls,
            "expected_constraints": {
                key: value
                for key, value in controls.items()
                if key
                in {
                    "media_type",
                    "original_language",
                    "maximum_runtime",
                    "excluded_genres",
                    "preferred_genres",
                }
            },
        }
        for i, (category, text, controls) in enumerate(FINAL_HOLDOUT, 1)
    ]
    return existing + fresh + final


def write_csv(path, records, fields):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def diversity(rows):
    values = [
        1
        - len(genre_set(a["genres"]) & genre_set(b["genres"]))
        / max(1, len(genre_set(a["genres"]) | genre_set(b["genres"])))
        for a, b in combinations(rows, 2)
        if a["genres"] and b["genres"]
    ]
    return statistics.mean(values) if values else None


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    labels = OUT / "human_labels.csv"
    if labels.exists():
        with labels.open(encoding="utf-8-sig", newline="") as stream:
            if any(row["human_relevance_rating"] for row in csv.DictReader(stream)):
                raise ValueError("Review labels exist. Archive this run before generating another.")
    suite = queries()
    (OUT / "queries.json").write_text(
        json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf8"
    )
    original = copy.deepcopy(CONFIG)
    started_at = datetime.now(UTC).isoformat()
    semantic = Baseline()
    lexical = Baseline(force_lexical=True)
    improved = Engine()
    if semantic.vectors is None or improved.vectors is None:
        raise RuntimeError("Compatible semantic artifact required")
    lookup = {r["key"]: r for r in semantic.rows}
    measurements, rankings, label_rows = [], [], []
    try:
        for method in METHODS:
            for query in suite:
                CONFIG.clear()
                CONFIG.update(copy.deepcopy(original))
                request = RecommendationRequest(text=query["text"], controls=query["controls"])
                if method in {"popularity", "genre", "tfidf", "semantic", "original_hybrid"}:
                    engine = lexical if method == "tfidf" else semantic
                    engine.method = {"semantic": "embedding", "original_hybrid": "hybrid"}.get(
                        method, method
                    )
                    if method != "original_hybrid":
                        CONFIG["mmr_lambda"] = 1.0
                else:
                    engine = improved
                    CONFIG["v2"]["cross_encoder"] = method == "cross_encoder"
                    improved.reranker_failed = False
                started = time.perf_counter()
                response = engine.recommend(request)
                latency = time.perf_counter() - started
                if method == "cross_encoder" and engine.reranker_failed:
                    raise RuntimeError("Cross-encoder failed during comparison")
                rows = [lookup[r["id"]] for r in response["results"]]
                list_diversity = diversity(rows)
                measurements.append(
                    {
                        "query_id": query["id"],
                        "split": query["split"],
                        "algorithm": method,
                        "returned": len(rows),
                        "constraint_satisfaction": statistics.mean(
                            satisfies(r, query["expected_constraints"]) for r in rows
                        )
                        if rows
                        else "",
                        "diversity": list_diversity if list_diversity is not None else "",
                        "duplicate_rate": 1 - len({title_key(r["title"]) for r in rows}) / len(rows)
                        if rows
                        else "",
                        "latency_seconds": latency,
                        "rss_mib": psutil.Process().memory_info().rss / 2**20,
                        "cross_used": any(
                            "contextual" in r["debug"]["components"] for r in response["results"]
                        ),
                    }
                )
                for rank, row in enumerate(rows, 1):
                    rankings.append(
                        {
                            "query_id": query["id"],
                            "split": query["split"],
                            "algorithm": method,
                            "rank": rank,
                            "content_id": row["key"],
                        }
                    )
                    label_rows.append(
                        {
                            "query_id": query["id"],
                            "user_query": query["text"],
                            "selected_mood": query["controls"].get("current_mood", ""),
                            "interpreted_mood": response["intent"]["current_mood"] or "",
                            "controls": json.dumps(query["controls"], ensure_ascii=False),
                            "recommended_title": row["title"],
                            "media_type": row["media_type"],
                            "genres": "|".join(row["genres"]),
                            "overview": row["overview"],
                            "algorithm": method,
                            "rank": rank,
                            "content_id": row["key"],
                            "human_relevance_rating": "",
                        }
                    )
            print("Completed", method, flush=True)
    finally:
        CONFIG.clear()
        CONFIG.update(original)
    write_csv(OUT / "metrics.csv", measurements, list(measurements[0]))
    write_csv(OUT / "rankings.csv", rankings, list(rankings[0]))
    write_csv(OUT / "human_labels.csv", label_rows, list(label_rows[0]))
    summary = []
    for method in METHODS:
        for split in ("development", "holdout"):
            subset = [m for m in measurements if m["algorithm"] == method and m["split"] == split]
            latencies = sorted(m["latency_seconds"] for m in subset)

            def numeric(key, values=subset):
                return [m[key] for m in values if m[key] != ""]

            summary.append(
                {
                    "algorithm": method,
                    "split": split,
                    "queries": len(subset),
                    "precision_at_5": "",
                    "precision_at_8": "",
                    "ndcg_at_8": "",
                    "constraint_satisfaction": statistics.mean(numeric("constraint_satisfaction"))
                    if numeric("constraint_satisfaction")
                    else "",
                    "diversity": statistics.mean(numeric("diversity"))
                    if numeric("diversity")
                    else "",
                    "duplicate_rate": statistics.mean(numeric("duplicate_rate"))
                    if numeric("duplicate_rate")
                    else "",
                    "catalog_coverage": len(
                        {
                            r["content_id"]
                            for r in rankings
                            if r["algorithm"] == method and r["split"] == split
                        }
                    )
                    / len(lookup),
                    "mean_latency_seconds": statistics.mean(latencies),
                    "p95_latency_seconds": float(np.percentile(latencies, 95)),
                    "mean_returned": statistics.mean(m["returned"] for m in subset),
                    "rss_mib_after_method": subset[-1]["rss_mib"],
                }
            )
    write_csv(OUT / "summary.csv", summary, list(summary[0]))
    provenance = {
        "started_at": started_at,
        "finished_at": datetime.now(UTC).isoformat(),
        "catalog_fingerprint": fingerprint(semantic.rows),
        "catalog_size": len(semantic.rows),
        "config": original,
        "query_sha256": hashlib.sha256((OUT / "queries.json").read_bytes()).hexdigest(),
        "python": sys.version,
        "platform": platform.platform(),
        "method_order": list(METHODS),
        "human_ratings_generated": False,
        "p95_method": "numpy.percentile, linear interpolation",
    }
    (OUT / "experiment.json").write_text(json.dumps(provenance, indent=2), encoding="utf8")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    holdout = [row for row in summary if row["split"] == "holdout"]
    for field, label, filename in (
        ("mean_latency_seconds", "Mean latency (seconds)", "latency.png"),
        ("diversity", "Intra-list genre diversity", "diversity.png"),
        ("catalog_coverage", "Catalog coverage", "coverage.png"),
    ):
        fig, axis = plt.subplots(figsize=(9, 4))
        axis.bar([row["algorithm"] for row in holdout], [row[field] or 0 for row in holdout])
        axis.set_ylabel(label)
        axis.tick_params(axis="x", rotation=35)
        fig.tight_layout()
        fig.savefig(OUT / filename, dpi=140)
        plt.close(fig)
    print("Wrote", len(suite), "queries and", len(label_rows), "blank judgment rows", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true", help="Write query definitions only")
    args = parser.parse_args()
    if args.prepare:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "queries.json").write_text(json.dumps(queries(), indent=2), encoding="utf8")
    else:
        run()
