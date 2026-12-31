"""Evidence-driven scoring with separate population statistics per format."""

import json
import math
import re
from collections import defaultdict
from functools import cache
from statistics import fmean

import numpy as np

from app.core.config import BACKEND_ROOT
from app.services.intent import positive_text

CONTEXT = json.loads((BACKEND_ROOT / "config/context-v3.json").read_text(encoding="utf8"))
REVIEWS = json.loads((BACKEND_ROOT / "config/reviewed_relevance.json").read_text(encoding="utf8"))
ALIASES = {
    "funny": ["happy"],
    "feel-good": ["happy"],
    "comforting": ["happy", "stressed"],
    "emotional": ["sad"],
    "relaxing": ["stressed"],
    "mind-bending": ["curious"],
    "exciting": ["bored"],
}
THEMES = [
    (
        re.compile(r"\b(?:" + query + r")\b", re.I),
        re.compile(r"\b(?:" + match + r")\b", re.I),
        description,
    )
    for query, match, description in CONTEXT["themes"].values()
]


def broad_happy(intent, request):
    return (
        intent.current_mood == "happy"
        and intent.desired_emotions == ["feel-good"]
        and not intent.reference_titles
        and not intent.surprise
        and "desired_emotions" not in request.to_intent_request().controls.model_fields_set
        and not re.search(
            r"\b(?:feel[- ]good|uplifting|laugh|comforting)\b", request.effective_text(), re.I
        )
    )


def expand(intent, request, *, expand_happy=False):
    text = positive_text(request.effective_text().casefold())
    themes = [(match, description) for query, match, description in THEMES if query.search(text)]
    parts = [intent.semantic_query]
    if expand_happy and broad_happy(intent, request):
        parts.append("A joyful comedy with playful humor, friends celebrating and a happy ending.")
    if not intent.surprise and not intent.reference_titles:
        if re.search(
            r"\b(?:pass(?:ed|ing) (?:my|the) exams?|"
            r"got (?:a|the) job|got promoted|celebrating|graduated)\b",
            text,
        ):
            parts.append("Celebrating a milestone with friends, laughter and a shared victory.")
        if re.search(r"\b(?:happy tears|bittersweet|happy and sad|sad but happy)\b", text):
            parts.append("A bittersweet reunion with tender moments, humor and hope.")
    if not intent.surprise:
        if themes:
            parts = [text, *(description for _, description in themes)]
        elif (
            intent.current_mood in CONTEXT["queries"]
            and intent.tone_preferences
            and not (intent.current_mood == "sad" and "emotional" in intent.desired_emotions)
        ):
            parts.append(CONTEXT["queries"][intent.current_mood])
        if "after exams" in intent.situation and intent.current_mood == "stressed":
            parts.append("A gentle, lighthearted story to unwind after studying.")
    intent.semantic_query = " ".join(parts).strip()
    return [pattern for pattern, _ in themes]


def review_index(rows, title_key):
    # Only hold the small set of identities present in the review source.
    grades = defaultdict(dict)
    for label in REVIEWS:
        kind = "series" if label["media_type"] == "tv" else label["media_type"]
        key = (kind, title_key(label["title"]), str(label["year"]))
        if label["score"] in (0, 1, 2, 3):
            grades[key][label["mood"]] = label["score"] / 3
    matches = {}
    for i, row in enumerate(rows):
        key = (row["media_type"], title_key(row["title"]), (row.get("release_date") or "")[:4])
        if key in grades:
            matches[key] = None if key in matches else i
    return {i: grades[key] for key, i in matches.items() if i is not None}


class Signals:
    def __init__(self, rows, title_key, config, vectors=None):
        self.geometry = movie_geometry(rows, vectors) if vectors is not None else None
        genres = sorted({g for row in rows for g in row["genres"]})
        columns = {g: i for i, g in enumerate(genres)}
        self.genres = np.zeros((len(rows), len(genres)), dtype=np.float32)
        for i, row in enumerate(rows):
            for genre in row["genres"]:
                self.genres[i, columns[genre]] = 1
        self.genres /= np.maximum(1, np.linalg.norm(self.genres, axis=1, keepdims=True))
        self.reviews = review_index(rows, title_key)
        self.quality = {}
        self.popularity = {}
        for kind in ("movie", "series"):
            group = [(i, r) for i, r in enumerate(rows) if r["media_type"] == kind]
            ratings = [r["rating"] for _, r in group if r.get("rating") is not None]
            popularity = sorted(
                math.log1p(r["popularity"]) for _, r in group if r.get("popularity") is not None
            )
            cap = popularity[int(0.95 * (len(popularity) - 1))] if popularity else 0
            strength = config["prior_votes"][kind]
            prior = fmean(ratings) if ratings else None
            for i, r in group:
                if prior is not None and r.get("rating") is not None:
                    votes = r.get("votes")
                    # Unknown TVMaze sample size is not a fabricated vote count.
                    confidence = (
                        votes / (votes + strength)
                        if votes is not None
                        else config["unknown_confidence"]
                    )
                    self.quality[i] = (prior + (r["rating"] - prior) * confidence) / 10
                if cap and r.get("popularity") is not None:
                    self.popularity[i] = min(1, math.log1p(r["popularity"]) / cap)


def rank(rows, details, intent, request, signals, config, mode, themes, *, subject_scores=None):
    weights = config["v3"]["weights"]

    @cache
    def effective_weights(keys):
        # Only the available evidence types determine the normalized weights.
        relevance = [k for k in keys if k in ("mood", "semantic")]
        if not relevance:
            relevance = [k for k in keys if k not in ("quality", "popularity")]
        fixed = sum(weights[k] for k in keys if k not in relevance)
        active = sum(weights[k] for k in relevance)
        effective = {
            k: (weights[k] * (1 - fixed) / active if k in relevance else weights[k]) for k in keys
        }
        if not relevance and fixed:
            return {k: v / fixed for k, v in effective.items()}
        return effective

    labels = set(intent.desired_emotions)
    if intent.current_mood:
        labels = {intent.current_mood}
    else:
        labels.update(alias for label in list(labels) for alias in ALIASES.get(label, []))
    allow_review = (
        request.use_reviewed_picks
        and not intent.surprise
        and not themes
        and not subject_scores
        and not intent.reference_titles
        and not getattr(request, "hidden_gems", False)
    )
    genres = {g for tone in intent.desired_emotions for g in CONTEXT["genres"].get(tone, [])}
    scores = {}
    for i, debug in details.items():
        row = rows[i]
        old = debug["components"]
        if (
            mode == "semantic"
            and intent.semantic_query
            and old.get("semantic", 0) < config["v2"]["minimum_semantic"]
            and old.get("mood", 0) < config["v2"]["minimum_mood"]
            and not (
                subject_scores
                and (
                    subject_scores.sparse[i] > 0
                    or (
                        subject_scores.dense is not None
                        and subject_scores.dense[i] >= config["v6"]["minimum_subject_similarity"]
                    )
                )
            )
        ):
            continue
        values = {k: old[k] for k in ("mood", "semantic") if k in old}
        context = [old[k] for k in ("genre", "situation") if k in old]
        if genres and "genre" not in old:
            actual = {g.replace("science-fiction", "science fiction") for g in row["genres"]}
            context.append(float(bool(actual & genres)))
        if themes:
            text = " ".join([row["overview"], *row["keywords"]])
            hits = fmean(bool(pattern.search(text)) for pattern in themes)
            debug["theme_match"] = hits
            context.append(hits)
        if context:
            values["genre_theme"] = fmean(context)
        if allow_review and i in signals.reviews:
            grades = [v for label, v in signals.reviews[i].items() if label in labels]
            if grades:
                values["curated"] = max(grades)
        if i in signals.quality:
            values["quality"] = signals.quality[i]
        if i in signals.popularity:
            values["popularity"] = signals.popularity[i]
        # Redistribute absent evidence to relevance first, never inflating audience
        # weights for a mood or text query. Unscored utility stays transparent.
        effective = effective_weights(tuple(values))
        score = sum(effective[k] * v for k, v in values.items()) - debug["penalty"]
        debug.update(components=values, weights=effective, score=score)
        scores[i] = score
    return scores


def movie_geometry(rows, vectors):
    """Center only movie vectors. Keep the original matrix for semantic retrieval."""
    mask = np.array([r["media_type"] == "movie" for r in rows], dtype=bool)
    if not mask.any():
        return None
    center = mask.astype(np.float32) @ vectors / float(mask.sum())
    # Published vectors are unit length. Avoid a second catalog-sized matrix.
    lengths = np.sqrt(np.maximum(0, 1 + center @ center - 2 * (vectors @ center)))
    lengths[lengths < 1e-3] = np.inf
    return center, lengths


def feedback_scores(positive, negative, vectors, config, signals):
    """Fit a regularized viewer-specific ranker on at most 40 explicit choices."""
    seeds = positive + negative
    center, lengths = signals.geometry
    examples = (vectors[seeds] - center) / lengths[seeds, None]
    genres = signals.genres[seeds]
    semantic = examples @ examples.T
    genre = genres @ genres.T
    similarity = semantic + config["genre_weight"] * genre
    labels = np.array([1.0] * len(positive) + [-config["negative_weight"]] * len(negative))
    gram = similarity + config["prior_count"] * np.eye(len(seeds))
    weights = np.linalg.solve(gram, labels)
    direction = weights @ examples
    semantic_score = (vectors @ direction - center @ direction) / lengths
    genre_score = signals.genres @ (weights @ genres)
    learned = np.clip(semantic_score + config["genre_weight"] * genre_score, -1, 1)

    # Retain the previous preference signal for the softer publishing ranker.
    def centroid(ids):
        if not ids:
            return np.zeros(vectors.shape[1])
        normalized = (vectors[ids] - center) / lengths[ids, None]
        return normalized.sum(axis=0) / (len(ids) + config["prior_count"])

    profile = centroid(positive) - config["negative_weight"] * centroid(negative)
    previous = np.clip((vectors @ profile - center @ profile) / lengths, -1, 1)
    blend = config["learned_share"]
    return (1 - blend) * previous + blend * learned


def personalize(scores, details, request, index, rows, vectors, config, signals):
    """Only adjust eligible movies. Never cache a viewer's profile on the engine."""
    if not request.liked_movie_ids and not request.disliked_movie_ids:
        return
    rejected = set(request.disliked_movie_ids)
    positive = [index[k] for k in request.liked_movie_ids if k in index and k not in rejected]
    negative = [index[k] for k in request.disliked_movie_ids if k in index]
    if signals.geometry is None or (not positive and not negative):
        return
    affinity = feedback_scores(positive, negative, vectors, config, signals)
    seeds = set(positive)
    for i in scores:
        if i in seeds or rows[i]["media_type"] != "movie":
            continue
        adjustment = config["max_adjustment"] * float(affinity[i])
        scores[i] += adjustment
        details[i].update(feedback_adjustment=adjustment, score=scores[i])
