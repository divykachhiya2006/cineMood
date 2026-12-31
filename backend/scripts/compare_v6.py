"""Compare local V5 and V6 on the same catalog, prompts, and pooled model judgments."""

import csv
import json
import re
from collections import Counter
from statistics import mean
from time import perf_counter

import numpy as np

from app.core.config import BACKEND_ROOT
from app.models.recommendations import RecommendationRequest
from app.recommender.artifacts import fingerprint
from app.recommender.engine import Engine, title_key
from app.recommender.reranker import CrossEncoder
from scripts.unseen import dcg

TOPICS = {
    "cooking": r"cook\w*|chef\w*|restaurant\w*|kitchen\w*|culinary|baking|baker\w*",
    "dogs": r"dogs?|pupp\w*|canine\w*",
    "baseball": r"baseball\w*|pitcher\w*|little league",
    "weddings": r"wedding\w*|bride\w*|groom\w*|married|marriage",
    "music": r"music\w*|band\w*|song\w*|singer\w*|singing|rock star",
    "football": r"football\w*|soccer\w*",
    "teachers": r"teach\w*|schools?|classroom\w*",
    "robots": r"robot\w*|androids?",
}


def cases():
    with (BACKEND_ROOT / "config/unseen100.csv").open(encoding="utf-8-sig") as file:
        prompts = list(csv.DictReader(file))
    if len(prompts) != 100 or len({p["query"] for p in prompts}) != 100:
        raise ValueError("Expected 100 unique benchmark prompts.")
    for topic, pattern in TOPICS.items():
        prompts.append(
            dict(
                group="topic",
                query="I'm stressed and want a funny movie about " + topic,
                media="movie",
                pattern=pattern,
            )
        )
    prompts.extend(
        [
            dict(
                group="filter",
                query="I want an action movie that is funny",
                media="movie",
                genre="action",
            ),
            dict(
                group="filter",
                query="I want a funny movie but no comedy",
                media="movie",
                excluded="comedy",
            ),
            dict(
                group="filter", query="A series without violence", media="series", theme="violence"
            ),
            dict(
                group="filter",
                query="Hindi comedy under 100 minutes",
                media="movie",
                genre="comedy",
                language="hi",
                minutes=99,
            ),
            dict(
                group="filter",
                query="Something like Interstellar",
                media="movie",
                reference="Interstellar",
            ),
        ]
    )
    for query, media, pattern in [
        ("A mystery about a missing child", "movie", r"child\w*|kidnap\w*|abduct\w*"),
        ("I want a documentary about volcanoes", "movie", r"volcan\w*|eruption\w*"),
        ("A romance set in Paris", "movie", r"paris\w*"),
        ("A funny series about doctors", "series", r"doctor\w*|hospital\w*|medic\w*"),
        ("Show me a series about lawyers", "series", r"law\w*|attorney\w*|court\w*"),
        ("I feel bored and want a heist movie", "movie", r"heist\w*|robb\w*|steal\w*"),
        ("I want a comforting film about cats", "movie", r"cats?|kittens?|feline\w*"),
        ("An adventure featuring pirates", "movie", r"pirat\w*|buccaneer\w*"),
        ("A drama about boxing", "movie", r"boxer\w*|boxing|prizefight\w*"),
        ("A series about astronauts", "series", r"astronaut\w*|space\w*|cosmonaut\w*"),
        ("I feel nostalgic and want a film about summer camp", "movie", r"camp\w*"),
        ("I want a thrilling story about sharks", "movie", r"shark\w*"),
    ]:
        prompts.append(dict(group="additional", query=query, media=media, pattern=pattern))
    return prompts


def valid(row, case):
    runtime = row["movie_runtime"] if row["media_type"] == "movie" else row["episode_runtime"]
    return (
        row["media_type"] == case["media"]
        and row["adult"] == 0
        and (not case.get("language") or row["language"] == case["language"])
        and (not case.get("minutes") or 0 < (runtime or 0) <= int(case["minutes"]))
        and (not case.get("genre") or case["genre"] in row["genres"])
        and (not case.get("excluded") or (row["genres"] and case["excluded"] not in row["genres"]))
        and row["title"] != case.get("reference")
        and (
            not case.get("theme")
            or (
                row["keywords"]
                and row["overview"]
                and not re.search(
                    r"\b(?:violence|violent|bloodshed)\b",
                    " ".join([row["overview"], *row["keywords"]]),
                    re.I,
                )
            )
        )
    )


def replay(engine, case, catalog):
    start = perf_counter()
    result = engine.recommend(RecommendationRequest(query=case["query"], media_type=case["media"]))
    elapsed = perf_counter() - start
    if result["mode"] != "semantic":
        raise RuntimeError("Comparison requires verified semantic artifacts.")
    picks = [catalog[r["id"]] for r in result["results"]]
    if len(set(title_key(r["title"]) for r in picks)) != len(picks):
        raise ValueError("Duplicate title")
    matches = 0
    if case.get("pattern"):
        pattern = re.compile(r"\b(?:" + case["pattern"] + r")\b", re.I)
        matches = sum(
            bool(pattern.search(" ".join([r["title"], r["overview"], *r["keywords"]])))
            for r in picks
        )
    return dict(
        ids=[r["key"] for r in picks],
        titles=[r["title"] for r in picks],
        valid=[bool(valid(r, case)) for r in picks],
        hits=matches,
        comedy=sum("comedy" in r["genres"] for r in picks),
        subject=result["intent"]["subject"],
        seconds=round(elapsed, 4),
    )


def judge_pair(judge, query, catalog, pair):
    ids = sorted(set(pair["v5"]["ids"] + pair["v6"]["ids"]))
    if not ids:
        return
    values = judge.score(query, [catalog[k]["overview"][:500] for k in ids])
    grades = {k: (1 + int((values < v).sum())) / len(ids) for k, v in zip(ids, values, strict=True)}
    ideal = dcg(sorted(grades.values(), reverse=True)[:8])
    for result in pair.values():
        gains = [
            grades[k] if ok else 0 for k, ok in zip(result["ids"], result["valid"], strict=True)
        ]
        result["proxy"] = round(dcg(gains) / ideal, 5)


def summarize(group):
    summary = {}
    for v in ["v5", "v6"]:
        batches = [r[v] for r in group]
        ids = [i for b in batches for i in b["ids"]]
        judged = [b["proxy"] for b in batches if "proxy" in b]
        summary[v] = dict(
            slots=len(ids),
            distinct=len(set(ids)),
            full=sum(len(b["ids"]) == 8 for b in batches),
            violations=sum(b["valid"].count(False) for b in batches),
            hits=sum(b["hits"] for b in batches),
            comedy=sum(b["comedy"] for b in batches),
            first_picks=len({b["ids"][0] for b in batches if b["ids"]}),
            proxy=round(mean(judged), 4) if judged else None,
            median_seconds=round(float(np.median([b["seconds"] for b in batches])), 3),
        )
    return summary


def main():
    output = BACKEND_ROOT / "data"
    engines = {f"v{v}": Engine(ranking_version=v) for v in (5, 6)}
    catalog = {r["key"]: r for r in engines["v5"].rows}
    stamp = fingerprint(engines["v5"].rows)
    if stamp != fingerprint(engines["v6"].rows):
        raise RuntimeError("Catalog changed during initialization")
    judge = CrossEncoder()
    prompts = cases()
    results = []
    for i, case in enumerate(prompts):
        order = ["v5", "v6"] if i % 2 == 0 else ["v6", "v5"]
        pair = {v: replay(engines[v], case, catalog) for v in order}
        judge_pair(judge, case["query"], catalog, pair)
        results.append(dict(group=case["group"], query=case["query"], **pair))
        if (i + 1) % 10 == 0:
            print(i + 1, flush=True)
    summary = {
        "catalog": stamp,
        "titles": len(catalog),
        "learned_goals": sorted(engines["v6"].directions),
    }
    groups = {
        "benchmark": results[:100],
        "topics": results[100:108],
        "filters": results[108:113],
        "additional": results[113:],
    }
    for name in Counter(r["group"] for r in results[:100]):
        groups[name] = [r for r in results if r["group"] == name]
    for key, group in groups.items():
        summary[key] = summarize(group)
    changes = [
        np.sign(r["v6"]["proxy"] - r["v5"]["proxy"]) for r in results[:100] if "proxy" in r["v5"]
    ]
    summary["benchmark_changes"] = dict(
        wins=changes.count(1), ties=changes.count(0), losses=changes.count(-1)
    )
    print(json.dumps(summary, indent=2))
    (output / "v6-comparison.json").write_text(
        json.dumps(dict(summary=summary, results=results), indent=2, ensure_ascii=False),
        encoding="utf8",
    )
    with (output / "v6-comparison.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["group", "query", "subject", "V5 proxy", "V6 proxy", "V5 titles", "V6 titles"]
        )
        for row in results:
            writer.writerow(
                [
                    row["group"],
                    row["query"],
                    row["v6"]["subject"],
                    *(row[v].get("proxy") for v in ("v5", "v6")),
                    *(" | ".join(row[v]["titles"]) for v in ("v5", "v6")),
                ]
            )


if __name__ == "__main__":
    main()
