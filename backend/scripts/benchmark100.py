"""Replay fixed prompts and audit all eight requested positions."""

import argparse
import csv
import re
from pathlib import Path

from app.core.config import Settings
from app.models.recommendations import RecommendationRequest
from app.recommender.engine import get_engine_for_settings, title_key

SUPPORT = {
    "happy": "comedy|family|animation|music",
    "sad": "comedy|family|animation|music",
    "stressed": "comedy|family|animation|music|nature",
    "adventurous": "adventure|fantasy|science fiction",
    "romantic": "romance",
    "bored": "action|adventure|thriller|mystery|crime",
    "curious": "mystery|science fiction|documentary|fantasy",
    "nostalgic": "family|history|drama|animation",
}
RISK = re.compile(
    r"\b(murder|suicide|rape|kidnap|torture|serial killer|"
    r"terminal illness|assassinat|massacre|brutal|terrorist)",
    re.I,
)


def audit(case, row):
    genres = {g.lower().replace("science-fiction", "science fiction") for g in row["genres"]}
    runtime = row["movie_runtime"] if case["media"] == "movie" else row["episode_runtime"]
    valid = (
        row["media_type"] == case["media"]
        and (not case["language"] or row["language"] == case["language"])
        and (not case["minutes"] or 0 < (runtime or 0) <= int(case["minutes"]))
        and (not case["genre"] or case["genre"] in genres)
        and case["exclude"] not in genres
    )
    mood = case["mood"]
    risk = mood in {"happy", "sad", "stressed"} and bool(
        genres & {"horror", "crime", "thriller", "war"} or RISK.search(row["overview"])
    )
    match = bool(genres.intersection(SUPPORT[mood].split("|")))
    return dict(
        valid=int(valid),
        risk=int(risk),
        support=int(valid and match and not risk),
        genres="|".join(sorted(genres)),
        language=row["language"],
        minutes=runtime,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version", type=int, choices=[3, 4, 41])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with open("config/benchmark100.csv", encoding="utf8") as source:
        cases = list(csv.DictReader(source))
    assert len(cases) == len({c["query"] for c in cases}) == 100
    engine = get_engine_for_settings(Settings())
    engine.ranking_version = 4 if args.version == 41 else args.version
    if args.version == 4:
        from app.recommender.engine import CONFIG

        CONFIG["v4"]["contextual"] = False
    catalog = {r["key"]: r for r in engine.rows}
    output = args.output or Path(f"data/top8-v{args.version}.csv")
    output.parent.mkdir(exist_ok=True)
    with output.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=(
                "case mood query rank id title valid risk support genres language minutes"
            ).split(),
        )
        writer.writeheader()
        for n, case in enumerate(cases, 1):
            request = RecommendationRequest(
                query=case["query"], media_type=case["media"], limit=8, seed=42
            )
            response = engine.recommend(request)
            assert (
                response["mode"] == "semantic"
                and response["ranking_version"] == engine.ranking_version
            )
            picks = response["results"]
            assert len({title_key(p["title"]) for p in picks}) == len(picks) <= 8
            for rank in range(8):
                entry = dict(case=n, mood=case["mood"], query=case["query"], rank=rank + 1)
                if rank < len(picks):
                    row = catalog[picks[rank]["id"]]
                    entry.update(id=row["key"], title=row["title"], **audit(case, row))
                writer.writerow(entry)
            if n % 10 == 0:
                stream.flush()
                print(output, n, flush=True)


if __name__ == "__main__":
    main()
