"""Separate what the viewer wants to see from how they want it to feel."""

import math
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

from app.recommender import v5
from app.recommender.lexical import tokens
from app.services.intent import EXPERIENCES, RULES, positive_text, terms

_TOPIC = re.compile(
    r"\b(?:about|cent(?:er|re)d on|featuring|set in|focusing on|documentary on|"
    r"(?:movie|film|series|story|show) (?:with|where)|want to see|show me)\s+"
)
_END = re.compile(
    r"[,.;!?]|\b(?:under|at most|less than|up to|tonight|please|but|instead|"
    r"before (?:bed|sleep|bedtime)|after (?:work|exams|school)|"
    r"with (?:my |the )?(?:friends|parents|family|kids|partner)|"
    r"(?:in )?(?:" + "|".join(RULES["languages"].values()) + r"))\b"
)
_FILLER = re.compile(
    r"\b(?:i|me|my|we|would|like|want|need|someone|something|the|a|an|to|"
    r"movie|film|series|show|story|please|tonight|that|is|just|some|watch|see|makes?|"
    r"go on|distract|help|might|calm|mild|low stress|easy|unwind|family story)\b"
)
_DESCRIPTORS = re.compile(
    r"\b(?:"
    + "|".join(
        pattern
        for group in ("genres", "emotions", "languages", "watching_with", "situations")
        for pattern in RULES[group].values()
    )
    + r"|quiet|gentle|peaceful|fast|short|warm|cheerful|silly|playful|reassuring|hopeful)\b"
)
_ENDING = re.compile(r"\b(?:happy|hopeful|uplifting|positive) ending\b")
_EXPERIENCE = re.compile(
    r"\b(?:slow down|switch off|decompress|relax|laugh|cry|cheer up|unwind|"
    r"with (?:my |the )?(?:friends|family|parents|kids|siblings|partner))\b.*"
)
_GENTLE_CONFLICT = re.compile(
    r"\b(?:sexual assault|rape|abuse|suicid\w*|tortur\w*|murder\w*|"
    r"school shooting|domestic violence|grief|bereavement|tearjerker|"
    r"loss of (?:a |their |his |her )?child)\b",
    re.I,
)


def subject(text):
    """Prefer explicit subject clauses. Preserve descriptors inside a topic like 'family'."""
    text = re.sub(r"\b(?:nervous|worried|anxious) about\b", " ", text)
    text = re.sub(
        r"\bwith (?:my |the )?(?:friends|family|parents|kids|siblings|partner)\b", " ", text
    )
    clauses = _TOPIC.split(text)
    if len(clauses) > 1:
        phrase = _END.split(clauses[-1], maxsplit=1)[0]
    else:
        # A request may have a subject before the format, e.g. "a time loop film".
        parts = re.split(r"\b(?:want|need|looking for|recommend|suggest|would like)\s+", text)
        if len(parts) == 1 and (
            v5.STRESS.search(text)
            or re.search(
                r"\b(?:i|i'm|feel|after|before|my|stressed|tired|sad|happy|lonely|bored|curious|"
                r"nostalgic|adventurous|romantic|surprise)\b",
                text,
            )
        ):
            return ""
        phrase = _END.split(_EXPERIENCE.sub(" ", parts[-1]), maxsplit=1)[0]
        phrase = re.sub(r"^\s*love\b", "", phrase)
        phrase = _DESCRIPTORS.sub(" ", phrase)
    phrase = _FILLER.sub(" ", phrase)
    phrase = " ".join(phrase.split()).strip(" -")
    if (
        not tokens(phrase)
        or not tokens(_DESCRIPTORS.sub(" ", phrase))
        or not any(c.isalpha() for c in phrase)
    ):
        return ""
    return phrase


def resolve(intent, request):
    if intent.surprise or intent.reference_titles:
        return None
    text = positive_text(request.effective_text().casefold().replace("’", "'"))
    for phrase, replacement in RULES["hinglish"].items():
        text = re.sub(r"\b" + re.escape(phrase) + r"\b", replacement, text)
    intent.subject = subject(_ENDING.sub(" ", text))
    if "desired_emotions" in request.to_intent_request().controls.model_fields_set:
        return None
    # "I feel stressed and sad but need a happy ending" describes a goal, not a sad film.
    goal = re.split(r"\b(?:want|need|looking for|would like|but|prefer)\b", text)[-1]
    if _ENDING.search(goal):
        intent.desired_emotions = ["feel-good", "comforting"]
        intent.tone_preferences = intent.desired_emotions
        intent.semantic_query = " ".join([goal, v5.PROTOTYPES["hope"]])
        return "hope"
    if goal != text and intent.current_mood:
        explicit = terms(goal, "emotions")
        if explicit and "emotional" in intent.desired_emotions and "emotional" not in explicit:
            intent.desired_emotions = explicit
            intent.tone_preferences = explicit
            intent.semantic_query = " ".join(
                [goal, *(EXPERIENCES["categories"][t][0] for t in explicit)]
            )
    return v5.resolve(intent, request)


@dataclass
class SubjectScores:
    dense: np.ndarray | None
    sparse: np.ndarray

    def blend(self, scores, details, config, rows, intent):
        dense_weight = config["subject_dense"] if self.dense is not None else 0
        sparse_weight = config["subject_sparse"] if any(self.sparse[i] for i in scores) else 0
        # Reserve more room for exact matches when the encoder is unavailable.
        if self.dense is None:
            sparse_weight += config["subject_dense"] if sparse_weight else 0
        funny = "funny" in intent.desired_emotions and "comedy" not in intent.excluded_genres
        for i in scores:
            dense = float(self.dense[i]) if self.dense is not None else 0
            sparse = float(self.sparse[i])
            match = dense_weight * dense + sparse_weight * sparse
            base = scores[i]
            penalty = 0
            if funny and "comedy" not in rows[i]["genres"] and not rows[i]["emotions"].get("funny"):
                penalty = config["humor_mismatch"]
            scores[i] = (1 - dense_weight - sparse_weight) * base + match - penalty
            details[i].update(
                subject_semantic=dense,
                subject_lexical=sparse,
                subject_contribution=match,
                humor_penalty=penalty,
                score=scores[i],
            )


def retrieve(subject, rows, dense, config):
    """Score the requested phrase with a bounded-memory BM25 pass over catalog text."""
    words = tokens(subject)
    variants = [
        w[:-1]
        for w in words
        if len(w) > 3 and w.endswith("s") and not w.endswith(("us", "ss", "is"))
    ]
    query = list(dict.fromkeys(words + variants))
    query_set = set(query)
    n = max(1, len(rows))
    frequency = Counter()
    total_length = 0
    for row in rows:
        bag = Counter(tokens(row["semantic_text"]))
        total_length += sum(bag.values())
        frequency.update(term for term in query_set if bag.get(term, 0))
    idf = {
        term: math.log1p((n - frequency[term] + 0.5) / (frequency[term] + 0.5)) for term in query
    }
    average = max(1.0, total_length / n)
    totals = np.zeros(n, dtype=np.float32)
    for i, row in enumerate(rows):
        bag = Counter(tokens(row["semantic_text"]))
        length_scale = 0.25 + 0.75 * sum(bag.values()) / average
        for term in query:
            tf = bag.get(term, 0)
            if tf:
                totals[i] += idf[term] * tf * 2.2 / (tf + 1.2 * length_scale)
    maximum = sum(idf.values()) * 2.2 / 1.2
    sparse = np.clip(totals / max(maximum, 1e-8), 0, 1)
    return SubjectScores(dense, sparse)


def tone_backup(row, tones, similarities, config):
    """Require independent catalog or prototype support when no phrase rule matches."""
    if set(row["genres"]) & {"crime", "horror", "thriller", "war", "medical"}:
        return 0
    if _GENTLE_CONFLICT.search(" ".join([row["overview"], *row["keywords"]])):
        return 0
    evidence = max((row["emotions"].get(t, 0) for t in tones), default=0)
    similarity = max((float(similarities[t]) for t in tones if t in similarities), default=0)
    if evidence <= 0 and similarity < config["tone_similarity"]:
        return 0
    return config["tone_support"] * min(1.0, evidence + similarity)


def relevance_window(scores, pool, limit, has_subject, default, config):
    """Widen only as far as the requested distinct shortlist, with an absolute cap."""
    if len(pool) < 2:
        return default
    spread = scores[pool[0]] - scores[pool[min(limit, len(pool)) - 1]]
    cap = config["subject_drop"] if has_subject else config["maximum_drop"]
    return max(default, min(cap, spread + 1e-8))
