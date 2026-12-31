"""Small offline pairwise model for broad viewing goals, using existing MiniLM vectors."""

import json
from pathlib import Path

import numpy as np

from app.core.config import BACKEND_ROOT
from app.services import mini_model

MODEL = BACKEND_ROOT / "data" / "v6-ranker.json"
GOALS = {
    "funny": "happy",
    "feel-good": "happy",
    "relaxing": "stressed",
    "comforting": "stressed",
    "romantic": "romantic",
    "nostalgic": "nostalgic",
    "exciting": "bored",
    "adventurous": "adventurous",
    "mind-bending": "curious",
}


def fit(vectors, grades, config):
    """Minimize pairwise logistic loss plus L2 shrinkage. Tied grades have no order."""
    indices = list(grades)
    labels = np.array([grades[i] for i in indices])
    better, worse = np.where(labels[:, None] > labels)
    if len(better) < config["minimum_pairs"]:
        return None
    x = vectors[indices].astype(float)
    delta = x[better] - x[worse]
    weights = np.zeros(x.shape[1])
    for _ in range(80):
        residual = 1 / (1 + np.exp(delta @ weights))
        weights += (residual @ delta) / len(delta) - config["regularization"] * weights
    return weights, float(x.mean(axis=0) @ weights)


def load(fingerprint, dimension, path: Path = MODEL):
    try:
        model = json.loads(path.read_text(encoding="utf8"))
        if (
            model["version"] != 6
            or model["fingerprint"] != fingerprint
            or model["encoder"] != [mini_model.MODEL, mini_model.REVISION]
        ):
            return {}
        directions = {}
        for mood, (values, offset) in model["directions"].items():
            weights = np.array(values, dtype=float)
            if weights.shape != (dimension,) or not np.isfinite(weights).all():
                return {}
            if not np.isfinite(float(offset)):
                return {}
            directions[mood] = weights.astype(np.float32), float(offset)
        return directions
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return {}


def adjust(scores, details, vectors, intent, directions, weight):
    # Apply the requested experience, never a conflicting current mood.
    goals = {GOALS[t] for t in intent.desired_emotions if t in GOALS}
    if len(goals) != 1 or intent.surprise or intent.reference_titles:
        return
    mood = goals.pop()
    if mood not in directions:
        return
    direction, offset = directions[mood]
    affinity = np.tanh(vectors @ direction - offset)
    for i in scores:
        change = weight * float(affinity[i])
        scores[i] += change
        details[i].update(learned_goal=mood, learned_adjustment=change, score=scores[i])
