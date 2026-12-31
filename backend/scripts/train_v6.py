"""Fit an optional regularized ranker from the pre-existing mood/title reviews."""

import json
from collections import defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from app.recommender import learned, v3
from app.recommender.artifacts import fingerprint
from app.recommender.engine import CONFIG, Engine, title_key
from app.services.mini_model import MODEL, REVISION


def evaluate(vectors, grades, config):
    """Compare only differently graded titles held out together in each fold."""
    indices = np.random.default_rng(42).permutation(sorted(grades))
    correct = pairs = 0
    for test in np.array_split(indices, 4):
        fit = learned.fit(vectors, {i: g for i, g in grades.items() if i not in test}, config)
        if fit is None:
            continue
        values = vectors[test] @ fit[0]
        grades_test = np.array([grades[i] for i in test])
        better, worse = np.where(grades_test[:, None] > grades_test)
        correct += int((values[better] > values[worse]).sum())
        pairs += len(better)
    return correct, pairs


def main():
    engine = Engine(ranking_version=5)
    if engine.vectors is None:
        raise SystemExit("Verified MiniLM snapshot required.")
    config = CONFIG["v6"]
    groups = defaultdict(dict)
    for i, labels in v3.review_index(engine.rows, title_key).items():
        for mood, grade in labels.items():
            if mood in learned.GOALS.values():
                groups[mood][i] = grade
    directions = {}
    for mood, grades in sorted(groups.items()):
        correct, pairs = evaluate(engine.vectors, grades, config)
        print(f"{mood}: {len(grades)} reviews, {correct}/{pairs} held-out pairs ordered")
        fit = learned.fit(engine.vectors, grades, config)
        if fit is not None and pairs >= config["minimum_pairs"] and correct > pairs / 2:
            directions[mood] = [fit[0].tolist(), fit[1]]
    if not directions:
        raise SystemExit("Insufficient evidence. Existing model unchanged.")
    payload = dict(
        version=6,
        fingerprint=fingerprint(engine.rows),
        encoder=[MODEL, REVISION],
        directions=directions,
    )
    path = learned.MODEL
    with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf8") as f:
        json.dump(payload, f, allow_nan=False)
    Path(f.name).replace(path)
    print("Published goals", sorted(directions))


if __name__ == "__main__":
    main()
