"""Contrast gentle viewing goals with distressing plots in MiniLM space."""

import re
from functools import lru_cache

import numpy as np

from app.services.intent import positive_text

GOALS = {
    "happy": "Friends celebrate good news, enjoy playful mishaps and share a joyful victory.",
    "sad": "A caring friend helps someone regain confidence and find belonging and hope.",
    "stressed": "A peaceful daily routine, gentle humor and warm friendships in a quiet town.",
}
CONFLICT = re.compile(
    r"\b(?:suicid\w*|rape|murder\w*|assault|tortur\w*|kidnap\w*|terminal\w*|"
    r"cancer|abuse|massacre|grief|terroris\w*|brutal\w*|bereavement|serial killer|"
    r"assassinat\w*|tragic\w*|dying|death of|dies|killed|violent\w*)\b",
    re.I,
)
GENTLE = {"comforting", "feel-good", "heartwarming", "funny", "relaxing", "inspiring"}


def goal(intent, request):
    if intent.surprise or intent.reference_titles or getattr(request, "similar_to", None):
        return None
    if set(intent.preferred_genres) & {"horror", "action", "thriller", "war", "crime"}:
        return None
    tones = set(intent.desired_emotions)
    if tones - GENTLE or (not tones and not intent.preferred_genres):
        return None
    if intent.current_mood in GOALS:
        return intent.current_mood
    if not intent.current_mood:
        if "relaxing" in tones:
            return "stressed"
        if "comforting" in tones:
            return "sad"
        if "feel-good" in tones:
            return "happy"
    return None


@lru_cache(maxsize=6)
def direction(encoder, mood):
    positive, negative = encoder.encode(
        [GOALS[mood], "A frightening tragedy, violent revenge, despair, death and suffering."]
    )
    vector = positive - negative
    return vector / max(np.linalg.norm(vector), 1e-9)


def evidence(rows, vectors, encoder, mood, config):
    """Cache catalog projections per engine. Only query prototypes are encoded."""
    margins = vectors @ direction(encoder, mood)
    scores = np.full(len(rows), -1.0, dtype=np.float32)
    for i, row in enumerate(rows):
        genres = set(row["genres"])
        if genres & {"crime", "horror", "thriller", "war", "medical"}:
            continue
        if CONFLICT.search(" ".join([row["overview"], *row["keywords"]])):
            continue
        support = bool(genres & {"comedy", "family", "animation"})
        if not support and margins[i] < config["minimum_margin"]:
            continue
        if margins[i] < config["floor"]:
            continue
        score = (
            config["base"] + config["margin_weight"] * margins[i] + config["genre_bonus"] * support
        )
        if row["media_type"] == "movie" and 0 < (row["movie_runtime"] or 0) < 40:
            score -= config["short_penalty"]
        scores[i] = float(np.clip(score, 0, 1))
    return scores


def rerank(scores, details, signals, affinity, config):
    for i in list(scores):
        if affinity[i] < 0:
            del scores[i]
            continue
        base = scores[i]
        quality = signals.quality.get(i, base)
        blend = config["affinity_weight"]
        weight = config["quality_weight"]
        score = (1 - blend - weight) * base + blend * float(affinity[i]) + weight * quality
        scores[i] = score
        details[i].update(gentle_affinity=float(affinity[i]), score=score)


# Give the requested experience more influence than the viewer's starting mood.
HUMOR = re.compile(
    r"\b(?:comedy|comic|laugh\w*|hilarious|humou?r\w*|funny|jokes?|hilarity|antics|mishaps?)\b",
    re.I,
)
JOY = re.compile(
    r"\b(?:happ\w*|joy\w*|smil\w*|cheer\w*|fun|delight\w*|dreams?|celebrat\w*)\b", re.I
)


def focus(intent, mood, text):
    genres = set(intent.preferred_genres)
    if mood == "sad":
        return None
    if mood == "stressed" and intent.original_language and "comedy" in genres:
        return (
            "A comforting comedy about kindness, friendship and overcoming hardship together.",
            HUMOR,
        )
    if mood == "happy" and ("family" in genres or "heartwarming" in intent.desired_emotions):
        return None
    if "funny" in intent.desired_emotions or "comedy" in genres:
        return "A hilarious comedy full of jokes, laughter, comic misunderstandings and fun.", HUMOR
    if "family" in genres:
        return "A warm family story where children and parents share fun and laughter.", JOY
    if "animation" in genres:
        return "A playful animated cartoon with colorful characters and funny adventures.", HUMOR
    if mood == "stressed" and intent.watching_with == "partner":
        return "A light romantic comedy full of laughs about everyday life as a couple.", HUMOR
    if mood == "happy":
        if re.search(r"graduat|exams?", text, re.I):
            return (
                "A funny college comedy about friends celebrating the end of school "
                "and new beginnings.",
                HUMOR,
            )
        if re.search(r"promot|new job|celebrat", text, re.I):
            return (
                "A cheerful workplace comedy about success, ambition and dreams coming true.",
                HUMOR,
            )
        if intent.maximum_runtime:
            return "A short, funny comedy that makes people happy with jokes and laughter.", HUMOR
        if intent.excluded_genres:
            return (
                "Lighthearted entertainment with funny moments, hilarious jokes and laughter.",
                HUMOR,
            )
        return "A cheerful uplifting story about finding happiness, fun and laughter.", JOY
    return None


def contextualize(scores, details, rows, intent, mood, encoder, vectors, config, request):
    target = focus(intent, mood, positive_text(request.effective_text().casefold()))
    if not target or len(scores) < 9:
        return
    description, cue = target
    query = encoder.encode([description + " " + intent.semantic_query[:100]])[0]
    relevance = vectors @ query
    if (
        mood == "stressed"
        and intent.original_language
        and "comedy" in intent.preferred_genres
        and intent.media_type != "series"
    ):
        config = config | config["language_comedy"]
    weight = config["context_weight"]
    original = sorted(scores.values(), reverse=True)
    for i, base in scores.items():
        bonus = config["cue_bonus"] if cue.search(rows[i]["overview"]) else 0
        value = (1 - weight) * base + weight * float(relevance[i]) + bonus
        scores[i] = value
        details[i].update(context_score=float(relevance[i]), score=value)
    # Keep the original relevance window for narrow language and genre pools.
    ranked = sorted(scores.values(), reverse=True)
    spread = ranked[0] - ranked[7]
    if spread > config["context_window"] and original[0] - original[7] <= config["context_window"]:
        scale = config["context_window"] / spread
        for i, score in scores.items():
            scores[i] = ranked[0] + (score - ranked[0]) * scale
            details[i]["score"] = scores[i]
