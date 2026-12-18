"""Reproducible offline comparisons. Blank human scores are never imputed."""

import argparse
import copy
import csv
import json
import sys
import time
from itertools import combinations
from pathlib import Path

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import BACKEND_ROOT
from app.recommender.artifacts import fingerprint
from app.recommender.engine import (
    CONFIG,
    Engine,
    RecommendationRequest,
    family_key,
    genre_set,
    title_key,
)

ROOT = BACKEND_ROOT / "evaluation"
METHODS = ["popularity", "genre", "tfidf", "embedding", "hybrid"]


class Baseline(Engine):
    method = "hybrid"

    def __init__(self, **kwargs):
        super().__init__(ranking_version=1, **kwargs)

    def ranking_scores(self, scores, details, intent):
        if self.method == "hybrid":
            return scores
        result = {}
        for i in scores:
            row = self.rows[i]
            if self.method == "popularity":
                result[i] = float(row.get("votes") or 0)
            elif self.method == "genre":
                result[i] = len(genre_set(row["genres"]) & genre_set(intent.preferred_genres))
            else:
                result[i] = details[i]["components"].get("semantic", 0)
        return result


def satisfies(row, expected):
    genres = genre_set(row["genres"])
    runtime = row["movie_runtime"] if row["media_type"] == "movie" else row["episode_runtime"]
    checks = [row["adult"] == 0]
    if expected.get("original_language"):
        checks.append(row["language"] == expected["original_language"])
    if expected.get("media_type") not in (None, "both"):
        checks.append(row["media_type"] == expected["media_type"])
    if expected.get("maximum_runtime"):
        checks.append(runtime is not None and 0 < runtime <= expected["maximum_runtime"])
    if expected.get("excluded_genres"):
        checks.append(bool(genres) and not genres.intersection(expected["excluded_genres"]))
    if expected.get("preferred_genres"):
        checks.append(bool(genres.intersection(expected["preferred_genres"])))
    return all(checks)


def measures(rows, query):
    n = len(rows)
    pairs = list(combinations(rows, 2))
    diversity = [
        1
        - len(genre_set(a["genres"]) & genre_set(b["genres"]))
        / max(1, len(genre_set(a["genres"]) | genre_set(b["genres"])))
        for a, b in pairs
        if a["genres"] and b["genres"]
    ]
    emotions = query["expected_emotions"]
    agreement = (
        [np.mean([r["emotions"].get(e, 0) for e in emotions]) for r in rows] if emotions else []
    )
    return {
        "returned": n,
        "fill_rate": n / 8,
        "constraint_rate": np.mean([satisfies(r, query["expected_constraints"]) for r in rows])
        if n
        else None,
        "preference_proxy": float(np.mean(agreement)) if emotions and n else None,
        "preference_matching_rate": (
            float(np.mean([all(r["emotions"].get(e, 0) >= 0.5 for e in emotions) for r in rows]))
            if emotions and n
            else None
        ),
        "duplicate_rate": 1 - len({title_key(r["title"]) for r in rows}) / n if n else None,
        "franchise_repeat_rate": 1 - len({family_key(r["title"]) for r in rows}) / n if n else None,
        "genre_diversity": float(np.mean(diversity)) if diversity else None,
        "dark_proxy": float(
            np.mean(
                [max(r["emotions"].get("dark", 0), r["emotions"].get("intense", 0)) for r in rows]
            )
        )
        if n
        else None,
    }


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def human_metrics(output, labels):
    import pandas as pd

    ratings = pd.read_csv(labels)
    required = {"query_id", "content_id", "score", "rater"}
    if not required.issubset(ratings):
        raise ValueError(f"Required columns: {required}")
    if ratings["score"].isna().any() or ratings["rater"].isna().any():
        raise ValueError("Complete all pooled judgments with scores 0..3 and a rater identifier")
    if not ratings["score"].isin([0, 1, 2, 3]).all():
        raise ValueError("Scores must be integers 0..3")
    if ratings.duplicated(["query_id", "content_id", "rater"]).any():
        raise ValueError("Duplicate rater judgment")
    judgments = ratings.groupby(["query_id", "content_id"])["score"].mean()
    rankings = pd.read_csv(output / "rankings.csv")
    required_pairs = set(zip(rankings.query_id, rankings.content_id, strict=True))
    if not required_pairs.issubset(set(judgments.index)):
        raise ValueError("Missing pooled judgments")
    runs = pd.read_csv(output / "metrics.csv")
    report = []
    for qid, method in runs[["query_id", "method"]].itertuples(index=False, name=None):
        if method not in METHODS:
            continue
        group = rankings[(rankings.query_id == qid) & (rankings.method == method)]
        group = group.sort_values("rank")
        ids = list(group.content_id)
        pool = (
            judgments.loc[qid]
            if qid in judgments.index.get_level_values(0)
            else pd.Series(dtype=float)
        )
        if not set(rankings[rankings.query_id == qid].content_id).issubset(set(pool.index)):
            raise ValueError("Missing pooled judgments")
        values = np.array([pool.loc[i] for i in ids])
        ideal = np.sort(pool.to_numpy())[::-1][:8]
        discount = np.log2(np.arange(len(values)) + 2)
        dcg = np.sum((2**values - 1) / discount)
        idcg = np.sum((2**ideal - 1) / np.log2(np.arange(len(ideal)) + 2))
        relevant = int((pool >= 2).sum())
        report.append(
            dict(
                query_id=qid,
                method=method,
                precision_at_8=float((values >= 2).sum() / 8),
                pooled_recall_at_8=float((values >= 2).sum() / relevant) if relevant else None,
                pooled_ndcg_at_8=float(dcg / idcg) if idcg else None,
            )
        )
    write_csv(output / "human_metrics.csv", report)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "final")
    parser.add_argument("--labels", type=Path)
    parser.add_argument(
        "--reuse-selection", type=Path, help="Reuse a completed development selection"
    )
    args = parser.parse_args()
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    if args.labels:
        human_metrics(output, args.labels)
        return
    queries = json.loads((ROOT / "queries.json").read_text())
    original = copy.deepcopy(CONFIG)
    started = time.perf_counter()
    semantic = Baseline()
    if semantic.vectors is None:
        raise RuntimeError("Validated sentence embeddings required for this comparison")
    lexical = Baseline(force_lexical=True)
    lookup = {r["key"]: r for r in semantic.rows}
    assert fingerprint(semantic.rows) == fingerprint(lexical.rows)
    initialization = time.perf_counter() - started
    metrics = []
    rankings = []
    pool = {}
    trials = []
    # Predeclared small development-only grid. Objective is metadata agreement, not accuracy.
    grid = [
        ("original", original),
        ("comfort", dict(original, negative_penalty=0.24)),
        (
            "balanced",
            dict(
                original,
                negative_penalty=0.24,
                mmr_lambda=0.85,
                weights=dict(semantic=0.45, mood=0.25, situation=0.15, genre=0.1, quality=0.05),
            ),
        ),
    ]

    def run(query, method, config, record=True):
        CONFIG.clear()
        CONFIG.update(config)
        if method != "hybrid":
            CONFIG["mmr_lambda"] = 1.0
        engine = lexical if method == "tfidf" else semantic
        engine.method = method
        begin = time.perf_counter()
        response = engine.recommend(
            RecommendationRequest(text=query["text"], controls=query["controls"])
        )
        latency = time.perf_counter() - begin
        rows = [lookup[r["id"]] for r in response["results"]]
        m = measures(rows, query)
        m.update(
            query_id=query["id"],
            split=query["split"],
            category=query["category"],
            method=method,
            latency_s=latency,
            rss_mib=psutil.Process().memory_info().rss / 2**20,
            eligible=response["eligible"],
        )
        if record:
            metrics.append(m)
            for rank, row in enumerate(rows, 1):
                rankings.append(
                    dict(
                        query_id=query["id"],
                        split=query["split"],
                        method=method,
                        rank=rank,
                        content_id=row["key"],
                        title=row["title"],
                        language=row["language"],
                        genres="|".join(row["genres"]),
                    )
                )
                pool[(query["id"], row["key"])] = dict(
                    query_id=query["id"],
                    query=query["text"],
                    controls=json.dumps(query["controls"]),
                    content_id=row["key"],
                    title=row["title"],
                    overview=row["overview"],
                    score="",
                    rater="",
                    notes="",
                )
        return m

    try:
        if args.reuse_selection:
            trials = json.loads(args.reuse_selection.read_text())["trials"]
            grid = []
        for label, config in grid:
            values = [
                run(q, "hybrid", config, False) for q in queries if q["split"] == "development"
            ]
            # Only emotionally specified scenarios contribute to this proxy objective.
            objective = float(
                np.mean(
                    [
                        (m["preference_proxy"] or 0)
                        - 0.25 * (m["dark_proxy"] or 0)
                        + 0.1 * (m["genre_diversity"] or 0)
                        - m["franchise_repeat_rate"]
                        for m in values
                        if m["preference_proxy"] is not None
                    ]
                )
            )
            trials.append(
                dict(configuration=label, objective=objective, config=copy.deepcopy(config))
            )
            print("Development trial", label, objective, flush=True)
        best = max(trials, key=lambda t: t["objective"])
        chosen = copy.deepcopy(best["config"])
        for q in queries:
            for method in METHODS:
                run(q, method, copy.deepcopy(chosen))
            if q["split"] == "holdout":
                # Preserve a separate original-hybrid comparator on untouched holdout.
                m = run(q, "hybrid", copy.deepcopy(original), False)
                m["method"] = "hybrid_original"
                metrics.append(m)
            print("Evaluated", q["id"], flush=True)
        write_csv(output / "metrics.csv", metrics)
        write_csv(output / "rankings.csv", rankings)
        blinded = list(pool.values())
        np.random.default_rng(42).shuffle(blinded)
        write_csv(output / "human_ratings.csv", blinded)
        metadata = dict(
            catalog_fingerprint=fingerprint(semantic.rows),
            catalog_size=len(lookup),
            initialization_s=initialization,
            selected=best,
            trials=trials,
            config_before=original,
            python=sys.version,
        )
        (output / "experiment.json").write_text(json.dumps(metadata, indent=2), encoding="utf8")
        (output / "selected_config.json").write_text(json.dumps(chosen, indent=2) + "\n")
        charts(output)
    finally:
        CONFIG.clear()
        CONFIG.update(original)


def charts(output):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    import seaborn as sns

    frame = pd.read_csv(output / "metrics.csv")
    holdout = frame[frame.split == "holdout"]
    sns.set_theme(style="whitegrid")
    for column in [
        "constraint_rate",
        "preference_proxy",
        "genre_diversity",
        "latency_s",
        "rss_mib",
    ]:
        fig, ax = plt.subplots(figsize=(10, 5))
        sns.barplot(data=holdout, x="method", y=column, errorbar=None, ax=ax)
        ax.set_title(f"Holdout mean {column} (automated measurement)")
        ax.tick_params(axis="x", rotation=20)
        fig.tight_layout()
        fig.savefig(output / f"{column}.png", dpi=150)
        plt.close(fig)
    ranks = pd.read_csv(output / "rankings.csv")
    hybrid = ranks[(ranks.split == "holdout") & (ranks.method == "hybrid")]
    for column in ["language", "genres"]:
        values = hybrid[column].dropna().str.split("|").explode().value_counts().head(15)
        fig, ax = plt.subplots(figsize=(10, 5))
        values.plot.bar(ax=ax)
        ax.set_title(f"Hybrid holdout {column} exposures")
        fig.tight_layout()
        fig.savefig(output / f"{column}.png", dpi=150)
        plt.close(fig)
    summary = holdout.groupby("method").mean(numeric_only=True)
    catalog_size = json.loads((output / "experiment.json").read_text())["catalog_size"]
    summary["catalog_coverage"] = (
        ranks[ranks.split == "holdout"].groupby("method").content_id.nunique() / catalog_size
    )
    summary["latency_p95_s"] = holdout.groupby("method").latency_s.quantile(0.95)
    summary.to_csv(output / "summary.csv")


if __name__ == "__main__":
    main()
