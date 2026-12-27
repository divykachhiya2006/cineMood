"""Estimate contextual tone support from the existing catalog and prototypes."""

import json
import re
from dataclasses import dataclass

from app.core.config import BACKEND_ROOT

_RULES = json.loads((BACKEND_ROOT / "config/tone-evidence.json").read_text(encoding="utf8"))
TONE_CONTEXTS = {
    tone: tuple(re.compile(pattern, re.I) for pattern in rule["context"])
    for tone, rule in _RULES["tones"].items()
}
_EXTRA = json.loads((BACKEND_ROOT / "config/context-v3.json").read_text(encoding="utf8"))
V3_CONTEXTS = {
    tone: patterns + tuple(re.compile(p, re.I) for p in _EXTRA["tones"].get(tone, []))
    for tone, patterns in TONE_CONTEXTS.items()
}
_PRESENCE = {
    tone: re.compile("|".join(p.pattern for p in patterns), re.I)
    for tone, patterns in V3_CONTEXTS.items()
}


class ToneIndex:
    """Cache only possible synopsis hits per immutable row, never user decisions."""

    def __init__(self, size):
        self.states = {tone: bytearray(size) for tone in _PRESENCE}

    def possible(self, index, overview, tones):
        for tone in tones:
            states = self.states[tone]
            if not states[index]:
                states[index] = 2 if _PRESENCE[tone].search(overview) else 1
            if states[index] == 2:
                return True
        return False


_CONFLICTS = tuple(re.compile(pattern, re.I) for pattern in _RULES["gentle_conflict"])
_NEGATED = re.compile(r"\b(?:no|not|never|without)\s+(?:[\w-]+\s+){0,3}$", re.I)
_SELF_DESCRIPTION = re.compile(
    r"(?:uplifting|feel[- ]good|heartwarming|gentle|comforting|reassuring) "
    r"(?:story|tale|comedy|adventure|journey)",
    re.I,
)
GENTLE_TONES = {"relaxing", "comforting", "feel-good", "heartwarming"}
SOFT_TONES = GENTLE_TONES | {"nostalgic"}


@dataclass(frozen=True)
class ToneEvidence:
    tone: str
    score: float
    context: tuple[str, ...]
    genre: str | None
    prototype_similarity: float
    conflicts: tuple[str, ...]


def contextual_matches(text, patterns):
    matches = []
    for pattern in patterns:
        for match in pattern.finditer(text):
            if _NEGATED.search(text[max(0, match.start() - 36) : match.start()]):
                continue
            # Repeated wording is one signal even when two patterns overlap.
            if all(
                match.end() <= other.start() or match.start() >= other.end() for other in matches
            ):
                matches.append(match)
    unique = {match.group().casefold(): match.group() for match in matches}
    return tuple(unique.values())


def assess_tone(row, tones, prototypes, prefer_gentle, config, *, expanded=False):
    """Score the best supported requested tone. A synopsis cue anchors this score."""
    overview = row["overview"]
    genres = {genre.replace("science-fiction", "science fiction") for genre in row["genres"]}
    patterns = V3_CONTEXTS if expanded else TONE_CONTEXTS
    cues = {tone: contextual_matches(overview, patterns[tone]) for tone in tones}
    conflicts = ()
    if prefer_gentle and any(cues.values()):
        conflicts = contextual_matches(overview, _CONFLICTS) + tuple(
            keyword for keyword in row["keywords"] if contextual_matches(keyword, _CONFLICTS)
        )
        if not conflicts:
            conflicts = tuple(sorted(genres & {"horror", "crime", "war", "thriller", "medical"}))

    matches = []
    for tone in tones:
        context = cues[tone]
        plot_cues = tuple(cue for cue in context if not _SELF_DESCRIPTION.fullmatch(cue))
        genre = next((g for g in _RULES["tones"][tone]["genres"] if g in genres), None)
        prototype = prototypes.get(tone, 0.0)
        score = 0.0
        if context:
            score = (
                (config["synopsis"] if plot_cues else config["self_description"])
                + config["additional_context"] * (len(plot_cues) > 1)
                + config["genre_support"] * bool(genre)
                + config["prototype_support"] * prototype
            )
            if conflicts and tone in SOFT_TONES:
                score -= config["conflict_penalty"]
        matches.append(
            ToneEvidence(
                tone,
                round(max(0.0, min(score, 1.0)), 4),
                plot_cues or context[:1],
                genre,
                prototype,
                conflicts,
            )
        )
    return max(matches, key=lambda match: match.score)
