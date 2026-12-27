"""Frozen blind replay. Score each actual prompt against its candidate plots."""

import csv
import sys
from math import log2
from pathlib import Path
from statistics import mean

from app.core.config import Settings
from app.models.recommendations import RecommendationRequest
from app.recommender.engine import get_engine_for_settings, title_key
from app.recommender.reranker import CrossEncoder


def replay(engine, cases, version):
    assert len(cases) == len({c["query"] for c in cases}) == 100
    assert engine.ranking_version == version
    rows = {r["key"]: r for r in engine.rows}
    results = []
    for i, c in enumerate(cases, 1):
        response = engine.recommend(
            RecommendationRequest(query=c["query"], media_type=c["media"], limit=8, seed=42)
        )
        assert response["mode"] == "semantic"
        picks = response["results"]
        assert len(picks) == len({title_key(r["title"]) for r in picks}) <= 8
        for rank in range(8):
            item = dict(case=i, **c, rank=rank + 1, id="", title="", valid="")
            if rank < len(picks):
                row = rows[picks[rank]["id"]]
                valid = (
                    row["media_type"] == c["media"]
                    and (not c["language"] or row["language"] == c["language"])
                    and c["excluded"] not in row["genres"]
                    and (not c["minutes"] or 0 < (row["movie_runtime"] or 0) <= int(c["minutes"]))
                )
                item.update(id=row["key"], title=row["title"], valid=int(valid))
            results.append(item)
        if i % 20 == 0:
            print(version, i, flush=True)
    save(f"unseen-v{version}", results)


def save(name, results):
    output = Path("data", name + ".csv")
    output.parent.mkdir(exist_ok=True)
    tmp = output.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    tmp.replace(output)


def dcg(values):
    return sum(v / log2(i + 2) for i, v in enumerate(values))


def compare(engine, cases):
    judge = CrossEncoder(Path(Settings().model_path).parent / "ms-marco-minilm-l6")
    rows = {r["key"]: r for r in engine.rows}
    versions = {}
    for v in (4, 5):
        with open(f"data/unseen-v{v}.csv", encoding="utf-8-sig") as f:
            versions[v] = list(csv.DictReader(f))
        assert len(versions[v]) == 800
    results = []
    for n, c in enumerate(cases):
        batches = {v: r[n * 8 : n * 8 + 8] for v, r in versions.items()}
        assert all(x["query"] == c["query"] for b in batches.values() for x in b)
        ids = sorted({x["id"] for b in batches.values() for x in b if x["id"]})
        values = judge.score(c["query"], [rows[k]["overview"][:500] for k in ids]) if ids else []
        grades = {
            k: float(1 + sum(values < v)) / len(ids) for k, v in zip(ids, values, strict=True)
        }
        ideal = dcg(sorted(grades.values(), reverse=True)[:8])
        item = dict(case=n + 1, group=c["group"], query=c["query"])
        for v, batch in batches.items():
            gains = [grades.get(r["id"], 0) if r["valid"] == "1" else 0 for r in batch]
            item[f"v{v}"] = round(dcg(gains) / ideal, 5) if ideal else 0
            item[f"count{v}"] = sum(bool(x["id"]) for x in batch)
            item[f"errors{v}"] = sum(x["valid"] == "0" for x in batch)
            item[f"titles{v}"] = " | ".join(r["title"] for r in batch if r["id"])
        results.append(item)
    save("unseen-comparison", results)
    for g in [*dict.fromkeys(r["group"] for r in results), "overall"]:
        group = [r for r in results if g == "overall" or r["group"] == g]
        print(
            g,
            [
                (
                    round(mean(x[f"v{v}"] for x in group), 4),
                    sum(x[f"count{v}"] for x in group),
                    sum(x[f"errors{v}"] for x in group),
                )
                for v in (4, 5)
            ],
        )


if __name__ == "__main__":
    with open("config/unseen100.csv") as f:
        cases = list(csv.DictReader(f))
    engine = get_engine_for_settings(Settings())
    if sys.argv[1] == "compare":
        compare(engine, cases)
    else:
        version = int(sys.argv[1])
        if version not in (4, 5):
            raise SystemExit("Choose 4, 5 or compare")
        engine.ranking_version = version
        if version == 4:
            engine.viewer_model = None
        replay(engine, cases, version)
