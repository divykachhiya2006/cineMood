"""Compare pooled top-eight lists using a separate local passage relevance model."""

import argparse
import csv
from collections import Counter
from math import log2
from pathlib import Path
from statistics import mean

from app.core.config import Settings
from app.recommender.engine import get_engine_for_settings
from app.recommender.reranker import CrossEncoder

QUERIES = {
    "happy": "Which stories are fun, upbeat and make people smile?",
    "sad": "Which stories give someone feeling low comfort and encouragement?",
    "stressed": "Which stories help someone relax through light humor and everyday pleasures?",
    "romantic": "Which stories are about falling in love?",
    "bored": "What is a thrilling story with fast action and suspense?",
    "adventurous": "Which stories involve a daring journey or quest?",
    "curious": "Which stories explore mysteries or unusual ideas?",
    "nostalgic": "Which stories evoke childhood memories and the past?",
}


def read(version):
    with open(f"data/top8-v{version}.csv", encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 800:
        raise ValueError("Run both benchmark versions first")
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--baseline", action="store_true", help="Recreate the original v3 vs v4 report"
    )
    original = parser.parse_args().baseline
    before, after = read(3), read(4)
    current = [] if original else read(41)
    catalog = {r["key"]: r for r in get_engine_for_settings(Settings()).rows}
    judge = CrossEncoder(Path(Settings().model_path).parent / "ms-marco-minilm-l6")
    for mood, query in QUERIES.items():
        pool = sorted({r["id"] for r in before + after + current if r["mood"] == mood and r["id"]})
        logits = judge.score(query, [catalog[k]["overview"][:550] for k in pool])
        ranks = {
            key: (1 + sum(logits < value)) / len(pool)
            for key, value in zip(pool, logits, strict=True)
        }
        for row in before + after + current:
            if row["mood"] == mood:
                row["percentile"] = round(float(ranks.get(row["id"], 0)), 5)
    # Preserve the original regression cohort before adding new titles to the pool.
    if not original:
        with open("data/review-100.csv", encoding="utf-8-sig") as source:
            baseline = {r["query"]: r for r in csv.DictReader(source)}
    summary = []
    for start in range(0, 800, 8):
        a, b = before[start : start + 8], after[start : start + 8]
        c = current[start : start + 8]
        versions = [("v3", a), ("v4", b)]
        if not original:
            versions.append(("v41", c))
        assert all(picks[0]["query"] == a[0]["query"] for _, picks in versions)
        pool = {r["id"]: r["percentile"] for r in a + b + c if r["id"]}
        ideal = dcg(sorted(pool.values(), reverse=True)[:8])
        item = {k: a[0][k] for k in ("case", "mood", "query")}
        for prefix, picks in versions:
            item[prefix + "_titles"] = " | ".join(r["title"] for r in picks if r["id"])
            item[prefix + "_count"] = sum(bool(r["id"]) for r in picks)
            item[prefix + "_hits"] = sum(int(r["support"] or 0) for r in picks)
            item[prefix + "_flags"] = sum(int(r["risk"] or 0) for r in picks)
            item[prefix + "_model_ndcg"] = (
                round(dcg([r["percentile"] for r in picks]) / ideal, 4) if ideal else 0
            )
        if not original:
            old = baseline[item["query"]]
            item["original_decline"] = float(old["v4_model_ndcg"]) < float(old["v3_model_ndcg"])
            item["change"] = round(item["v41_model_ndcg"] - item["v4_model_ndcg"], 4)
        summary.append(item)
    for rows in (before, after) if original else (after, current):
        counts = Counter(r["id"] for r in rows if r["mood"] == "happy" and r["id"])
        print("Happy unique and maximum appearances", len(counts), max(counts.values(), default=0))
    for mood in [*QUERIES, "overall"]:
        group = [r for r in summary if mood == "overall" or r["mood"] == mood]
        print(mood, [round(mean(r[k] for r in group), 4) for k in summary[0] if k.endswith("ndcg")])
    outputs = [("review-v41", summary), ("positions-v41", current)]
    if original:
        outputs = [("review", summary), ("before", before), ("after", after)]
    for name, rows in outputs:
        with open(f"data/{name}-100.csv", "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def dcg(values):
    return sum(value / log2(rank + 2) for rank, value in enumerate(values))


if __name__ == "__main__":
    main()
