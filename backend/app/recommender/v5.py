"""Resolve the desired experience separately from the viewer's starting mood."""

import json
import re
from functools import lru_cache

from app.core.config import BACKEND_ROOT
from app.services.intent import positive_text

STRESS = re.compile(
    r"\b(?:burn(?:ed|t) out|frazzled|on edge|overworked|hectic|stressful|"
    r"mind is racing|head is buzzing|decompress|switch off|slow down|"
    r"under pressure|worn out|tension hai)\b"
)
LOW = re.compile(r"\b(?:heartbroken|homesick|low spirits|lonely|feeling low)\b")
HUMOR = re.compile(r"\b(?:laugh\w*|funny|comedy|sitcom|silly|jokes?|humou?r)\b")
CALM = re.compile(
    r"\b(?:sooth\w*|calm\w*|quiet|peaceful|relax\w*|unwind|cozy|gentle|mild|low stress|"
    r"easy watch|halka phulka)\b"
)
HEAVY = {
    "intense",
    "emotional",
    "dark",
    "suspenseful",
    "exciting",
    "adventurous",
    "mind-bending",
    "romantic",
}


def resolve(intent, request):
    if intent.surprise or intent.reference_titles or getattr(request, "similar_to", None):
        return None
    controls = request.to_intent_request().controls
    text = positive_text(request.effective_text().casefold())
    if "desired_emotions" in controls.model_fields_set:
        return None
    stress = (
        intent.current_mood == "stressed"
        or STRESS.search(text)
        or re.search(r"\b(?:anxious|stressed|overwhelmed|nervous)\b", text)
    )
    low = intent.current_mood in ("sad", "lonely") or LOW.search(text)
    if not (stress or low or CALM.search(text)):
        return None
    if not intent.current_mood:
        intent.current_mood = "stressed" if stress else "sad" if low else None
    # Explicit viewing goals take precedence over how a person feels now.
    if set(intent.preferred_genres) - {"family", "animation", "comedy"}:
        return None
    if re.search(
        r"\b(?:cry|tearjerker|emotional|dark|intense|suspenseful|scary|horror|inspiring|nostalgic)\b",
        text,
    ):
        return None
    if set(intent.desired_emotions) & HEAVY and not (CALM.search(text) or HUMOR.search(text)):
        return None
    if HUMOR.search(text):
        target = "humor"
        tones = ["funny"]
    elif stress or CALM.search(text):
        target = "calm"
        tones = ["relaxing", "comforting"]
    else:
        target = "hope"
        tones = ["comforting", "feel-good"]
    if re.search(
        r"\b(?:no|avoid|without|not|nothing)\s+(?:funny|calming|relaxing|comforting|feel.good)\b",
        request.effective_text(),
        re.I,
    ):
        return None
    intent.desired_emotions = tones
    intent.tone_preferences = tones
    intent.semantic_query = " ".join([text, PROTOTYPES[target]])
    return target


PROTOTYPES = {
    "calm": "A gentle story of everyday pleasures, friendship, "
    "small acts of kindness and a quiet life.",
    "humor": "Friends get into funny situations and share laughter in a light comedy.",
    "hope": "Supportive friends help someone overcome a setback and find a hopeful new beginning.",
}


@lru_cache(maxsize=6)
def prototype(encoder, target):
    return encoder.encode([PROTOTYPES[target]])[0]


def refine(scores, details, rows, vectors, encoder, target, config, request):
    if not scores:
        return
    similarity = vectors @ prototype(encoder, target)
    text = positive_text(request.effective_text().casefold())
    weight = config["tone_weight"]
    if text and target == "calm":
        # Retain the situation alongside the desired tone. Center the extra
        # signal on the eligible candidates so generic mood cues do not dominate.
        context = vectors @ encoder.encode([text])[0]
        relevant = sorted(float(context[i]) for i in scores)
        median = relevant[len(relevant) // 2]
        similarity = similarity + config["context_gain"] * (context - median)
    for i, base in scores.items():
        row = rows[i]
        tags = set(row["genres"])
        bonus = config["comedy_bonus"] if target == "humor" and "comedy" in tags else 0
        penalty = config["intensity_penalty"] if tags & {"action", "mystery"} else 0
        score = (1 - weight) * base + weight * float(similarity[i]) + bonus - penalty
        scores[i] = score
        details[i].update(viewing_goal=target, score=score)


def load_model():
    path = BACKEND_ROOT / "data" / "v5-model.json"
    try:
        model = json.loads(path.read_text(encoding="utf8"))
        if (
            model["version"] == 5
            and isinstance(model["genres"], dict)
            and isinstance(model["neighbors"], dict)
        ):
            return model
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {"genres": {}, "neighbors": {}}


def personalize(scores, details, rows, request, model, config):
    weights = model["genres"]
    neighbors = model["neighbors"]
    if not weights and not neighbors:
        return
    likes = set(request.liked_movie_ids) - set(request.disliked_movie_ids)
    history = {k: 1 for k in likes}
    history.update({k: -1 for k in request.disliked_movie_ids})
    collaborative = {}
    for seed, sign in history.items():
        for key, similarity in neighbors.get(seed, {}).items():
            collaborative[key] = collaborative.get(key, 0) + sign * similarity
    for i, base in scores.items():
        row = rows[i]
        genres = row["genres"]
        global_score = sum(weights.get(g, 0) for g in genres) / max(1, len(genres))
        cf = max(-1, min(1, collaborative.get(row["key"], 0)))
        change = config["global_weight"] * global_score + config["collaborative_weight"] * cf
        scores[i] = base + change
        details[i].update(global_preference=global_score, collaborative=cf, score=scores[i])
