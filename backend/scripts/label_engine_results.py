"""Label pooled recommendations locally and calculate metrics when complete."""

import argparse
import csv
import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "evaluation/final-v2"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def save(path, rows):
    stage = path.with_suffix(".tmp")
    with stage.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    stage.replace(path)


def label(path, split="development"):
    rows = read(path)
    allowed = None
    if split != "all":
        suite = json.loads((ROOT / "queries.json").read_text(encoding="utf8"))
        allowed = {query["id"] for query in suite if query["split"] == split}
    groups = defaultdict(list)
    for row in rows:
        if allowed is not None and row["query_id"] not in allowed:
            continue
        groups[row["query_id"], row["content_id"]].append(row)
    pending = [group for group in groups.values() if not group[0]["human_relevance_rating"]]
    random.Random(42).shuffle(pending)
    print(len(pending), "unique query and title pairs need review.")
    for group in pending:
        item = group[0]
        print("\n", item["query_id"], item["user_query"])
        print(
            "Selected mood", item["selected_mood"] or "none", "Controls", item.get("controls", "{}")
        )
        print(item["recommended_title"], item["media_type"], item["genres"])
        print(item["overview"])
        answer = input("Relevance 0, 1, 2, 3 or q to save and quit: ").strip().lower()
        if answer == "q":
            break
        if answer not in {"0", "1", "2", "3"}:
            print("Skipped.")
            continue
        for row in group:
            row["human_relevance_rating"] = answer
        save(path, rows)


def calculate_metrics(rows, runs):
    """Only compare methods after a query's whole pooled set is judged."""
    judged = defaultdict(set)
    pools = defaultdict(set)
    for row in rows:
        pools[row["query_id"]].add(row["content_id"])
        if row["human_relevance_rating"]:
            if row["human_relevance_rating"] not in {"0", "1", "2", "3"}:
                raise ValueError("Ratings must be 0, 1, 2 or 3")
            judged[row["query_id"], row["content_id"]].add(row["human_relevance_rating"])
    if any(len(values) > 1 for values in judged.values()):
        raise ValueError("Conflicting ratings for the same query and title")
    groups = defaultdict(list)
    for row in rows:
        groups[row["query_id"], row["algorithm"]].append(row)
    report = []
    for run in runs:
        query_id, algorithm = run["query_id"], run["algorithm"]
        pool = pools[query_id]
        if not pool or any(not judged[query_id, content_id] for content_id in pool):
            continue
        group = groups[query_id, algorithm]
        group.sort(key=lambda row: int(row["rank"]))
        if len(group) != int(run["returned"]):
            raise ValueError("Judgment rows do not match the saved ranking length")
        ratings = [int(next(iter(judged[query_id, row["content_id"]]))) for row in group]
        all_query = {
            content_id: int(next(iter(judged[query_id, content_id]))) for content_id in pool
        }
        # A pooled ideal is valid only after every pooled title is judged.
        ndcg = ""
        if pool == set(all_query):

            def gains(values):
                return sum((2**score - 1) / math.log2(i + 2) for i, score in enumerate(values[:8]))

            ideal = gains(sorted(all_query.values(), reverse=True))
            ndcg = gains(ratings) / ideal if ideal else ""
        report.append(
            {
                "query_id": query_id,
                "algorithm": algorithm,
                "split": run["split"],
                "precision_at_5": sum(score >= 2 for score in ratings[:5]) / 5,
                "precision_at_8": sum(score >= 2 for score in ratings[:8]) / 8,
                "ndcg_at_8": ndcg,
            }
        )
    return report


def evaluate(path):
    report = calculate_metrics(read(path), read(ROOT / "metrics.csv"))
    if report:
        save(ROOT / "human_metrics.csv", report)
        groups = defaultdict(list)
        for row in report:
            groups[row["algorithm"], row["split"]].append(row)
        summary = []
        for (algorithm, split), records in groups.items():
            ndcg = [row["ndcg_at_8"] for row in records if row["ndcg_at_8"] != ""]
            summary.append(
                {
                    "algorithm": algorithm,
                    "split": split,
                    "judged_queries": len(records),
                    "precision_at_5": statistics.mean(row["precision_at_5"] for row in records),
                    "precision_at_8": statistics.mean(row["precision_at_8"] for row in records),
                    "ndcg_at_8": statistics.mean(ndcg) if ndcg else "",
                    "ndcg_queries": len(ndcg),
                }
            )
        save(ROOT / "human_summary.csv", summary)
    print("Scored", len(report), "fully judged method/query lists.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("label", "evaluate"))
    parser.add_argument("--csv", type=Path, default=ROOT / "human_labels.csv")
    parser.add_argument(
        "--split",
        choices=("development", "holdout", "all"),
        default="development",
        help="Label development first; use all for the separate manual review CSV",
    )
    args = parser.parse_args()
    if args.action == "label":
        label(args.csv, args.split)
    else:
        evaluate(args.csv)
