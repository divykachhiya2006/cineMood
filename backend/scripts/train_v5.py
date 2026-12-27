"""Offline one-step pairwise logistic ranking and signed item similarities."""

import argparse
import json
import sqlite3
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.core.config import Settings
from app.recommender.engine import CONFIG, get_engine_for_settings


def aggregate(events, genres):
    sessions = defaultdict(dict)
    for viewer, key, rating in events:
        if key in genres:
            sessions[viewer][key] = rating
    pairs = defaultdict(list)
    gradients = defaultdict(float)
    count = 0
    for history in sessions.values():
        for a, b in combinations(sorted(history), 2):
            pairs[a, b].append(history[a] * history[b])
        positives = [k for k in history if history[k] == 1]
        negatives = [k for k in history if history[k] == -1]
        if positives and negatives:
            count += 1
            for group, sign in ((positives, 1), (negatives, -1)):
                for key in group:
                    for genre in set(genres[key]):
                        gradients[genre] += sign / len(group)
    return dict(
        viewers=count,
        gradient={g: v / max(1, count) for g, v in gradients.items()},
        pairs=[
            [a, b, len(v), sum(v)]
            for (a, b), v in pairs.items()
            if len(v) >= CONFIG["v5"]["min_support"]
        ],
    )


def train(data):
    config = CONFIG["v5"]
    n = data["viewers"]
    # At zero weights the negative gradient is half the mean feature difference.
    shrink = n / (n + config["prior"])
    weights = {
        g: 0.5 * float(x) * shrink
        for g, x in data["gradient"].items()
        if n >= config["min_support"] and abs(float(x)) <= 1
    }
    neighbors = defaultdict(dict)
    for a, b, support, agreement in data["pairs"]:
        if support >= config["min_support"] and a != b and abs(agreement) <= support:
            neighbors[a][b] = neighbors[b][a] = agreement / (support + config["prior"])
    return dict(version=5, genres=weights, neighbors=neighbors)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--aggregates", type=Path)
    parser.add_argument("--genres", type=Path, help="First SQL result as JSON")
    parser.add_argument("--pairs", type=Path, help="Second SQL result as JSON")
    args = parser.parse_args()
    if args.genres or args.pairs:
        if not (args.genres and args.pairs) or args.aggregates:
            parser.error("Provide both SQL result files or a single aggregates file")
        features = json.loads(args.genres.read_text(encoding="utf-8-sig"))
        pairs = json.loads(args.pairs.read_text(encoding="utf-8-sig"))
        data = dict(
            viewers=int(features[0]["viewers"]) if features else 0,
            gradient={r["genre"]: float(r["gradient"]) for r in features},
            pairs=[
                [r["first"], r["second"], int(r["support"]), int(r["agreement"])] for r in pairs
            ],
        )
    elif args.aggregates:
        data = json.loads(args.aggregates.read_text(encoding="utf8"))
    else:
        settings = Settings()
        engine = get_engine_for_settings(settings)
        genres = {r["key"]: r["genres"] for r in engine.rows}
        with sqlite3.connect(settings.feedback_db.as_uri() + "?mode=ro", uri=True) as db:
            data = aggregate(
                db.execute("SELECT viewer,item,rating FROM choices WHERE rating IN (-1,1)"), genres
            )
    model = train(data)
    print(
        "Paired sessions",
        data["viewers"],
        "weighted genres",
        len(model["genres"]),
        "connected items",
        len(model["neighbors"]),
    )
    if not model["genres"] and not model["neighbors"]:
        raise SystemExit("Insufficient support. Kept existing model.")
    with NamedTemporaryFile(dir="data", delete=False, mode="w", encoding="utf8") as tmp:
        json.dump(model, tmp, allow_nan=False)
    Path(tmp.name).replace("data/v5-model.json")


if __name__ == "__main__":
    main()
