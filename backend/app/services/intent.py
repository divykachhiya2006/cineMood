"""Parse explicit requirements before inferring viewing experience."""

import json
import logging
import re
from functools import lru_cache
from threading import Lock

import numpy as np

from app.core.config import BACKEND_ROOT
from app.models.intent import Intent, IntentRequest
from app.services.mini_model import Encoder

RULES = json.loads((BACKEND_ROOT / "config/intent.json").read_text(encoding="utf8"))
EXPERIENCES = json.loads((BACKEND_ROOT / "config/experiences.json").read_text(encoding="utf8"))
LOGGER = logging.getLogger(__name__)
LOCK = Lock()
NEG = r"\b(?:no|not|nothing|without|exclude|excluding|avoid|skip|never|don't want|do not want)\b"
RESET = r"[,;.!?]|\b(?:but|instead|just|only|prefer|want|include)\b"
REFERENCE_LANGUAGES = "|".join(RULES["languages"].values())
REF = re.compile(
    r"""\b(?:similar to|something like|shows? like|movies? like|films? like|more like)\s+"""
    r"""["“]?(.+?)(?=["”.,;!?]|\s+(?:but|without|under|with my|instead|in (?:hindi|english)"""
    rf"""|in (?:{REFERENCE_LANGUAGES})|and I want)\b|$)""",
    re.I,
)
MOOD_WORDS = "|".join(RULES["moods"].values())
MOOD = re.compile(
    r"\b(?:i(?: am|'m| feel| felt)|feeling|my mood is)\s+(?:a (?:bit|little) |really |very |so |"
    r"extremely |pretty |incredibly )?(" + MOOD_WORDS + r")\b"
)


def unique(values):
    return list(dict.fromkeys(values))


def negated(text, position):
    prefix = text[:position]
    markers = list(re.finditer(NEG, prefix))
    if not markers:
        return False
    return not re.search(RESET, prefix[markers[-1].end() :])


def matches(text, category):
    found = []
    for label, pattern in RULES[category].items():
        for hit in re.finditer(r"\b(?:" + pattern + r")\b", text):
            found.append((hit.start(), label, negated(text, hit.start())))
    return sorted(found, key=lambda entry: entry[0])


def terms(text, category, negative=False):
    return unique(label for _, label, denied in matches(text, category) if denied == negative)


def canonical(word, category):
    key = word.casefold().strip()
    return next(
        (
            label
            for label, synonyms in RULES[category].items()
            if key == label or key in synonyms.split("|")
        ),
        key,
    )


def positive_text(text):
    return re.sub(NEG + r"(?:(?!" + RESET + r").)*", " ", text).strip(" ,;.")


def runtime(text, uncertainty):
    if re.search(
        r"\b(?:total (?:series |show )?(?:runtime|duration|length)|entire series|whole series)\b",
        text,
    ):
        uncertainty.append("total_series_runtime_unsupported")
        return None
    numeric = r"(\d+(?:\.\d+)?)\s*"
    clock = re.compile(
        r"(?:(under|less than|within|at most|up to|no longer than|no more than|maximum|max)\s+)?"
        + numeric
        + r"(hours?|hrs?|h|minutes?|mins?|m)\b(?:\s*(?:and\s+)?(\d+)\s*(?:minutes?|mins?|m)\b)?"
    )
    caps = []
    for hit in clock.finditer(text):
        qualifier, amount, unit, extra = hit.groups()
        if re.search(r"(?:over|at least|longer than)\s*$", text[: hit.start()]):
            uncertainty.append("minimum_runtime_unsupported")
            continue
        minutes = float(amount) * (60 if unit.startswith("h") else 1) + int(extra or 0)
        if not np.isfinite(minutes) or minutes > 1441:
            uncertainty.append("runtime_out_of_range")
            continue
        limit = int(
            np.ceil(minutes) - 1 if qualifier in {"under", "less than"} else np.floor(minutes)
        )
        if 1 <= limit <= 1440:
            caps.append(limit)
        else:
            uncertainty.append("runtime_out_of_range")
    if re.search(r"\bshort\b", text) and not caps:
        uncertainty.append("short_duration_unspecified")
    return min(caps, default=None)


@lru_cache(maxsize=1)
def model_index():
    try:
        encoder = Encoder()
        labels = []
        sentences = []
        for label, examples in RULES["prototypes"].items():
            labels.extend([label] * len(examples))
            sentences.extend(examples)
        return encoder, labels, encoder.encode(sentences)
    except Exception as error:
        LOGGER.warning("Local MiniLM unavailable (%s)", type(error).__name__)
        return None


def infer(query, uncertainty):
    # lru_cache alone permits duplicate initialization on concurrent cold requests.
    with LOCK:
        index = model_index()
    if index is None:
        uncertainty.append("model_unavailable")
        return [], "rules"
    encoder, labels, prototypes = index
    try:
        scores = prototypes @ encoder.encode([query])[0]
    except Exception as error:
        LOGGER.warning("Local MiniLM inference failed (%s)", type(error).__name__)
        uncertainty.append("model_unavailable")
        return [], "rules"
    best = {}
    for label, score in zip(labels, scores, strict=True):
        best[label] = max(best.get(label, -1), float(score))
    ranked = sorted(best, key=best.get, reverse=True)
    if best[ranked[0]] < 0.45:
        uncertainty.append("low_semantic_evidence")
        return [], "embedding"
    return [
        label for label in ranked[:2] if best[label] >= max(0.45, best[ranked[0]] - 0.05)
    ], "embedding"


def parse_intent(request: IntentRequest, *, comfort_default=False) -> Intent:
    ui = request.controls
    source = request.text.strip().replace("’", "'")
    references = []

    def reference(hit):
        if not negated(source.casefold(), hit.start()):
            references.append(hit.group(1).strip(" '\""))
            # Retain the format in requests such as "a movie like <title>".
            prefix = hit.group().split()[0].casefold()
            if prefix in {"movie", "movies", "film", "films"}:
                return " movie "
            if prefix in {"show", "shows"}:
                return " series "
        return " "

    text = REF.sub(reference, source).casefold()
    for phrase, replacement in RULES["hinglish"].items():
        text = re.sub(r"\b" + re.escape(phrase) + r"\b", replacement, text)
    uncertainty = []
    text = re.sub(r"\bno (?:more|longer) than\b", "at most", text)
    text = re.sub(
        r"\b(?:i(?: am|'m) not|i (?:don't|do not) feel)\s+(?:" + MOOD_WORDS + r")\b",
        " ",
        text,
    )
    surprise = request.surprise or bool(re.search(r"\bsurprise me\b", text))
    observed = MOOD.search(text)
    bare = re.fullmatch(r"(" + MOOD_WORDS + r")[.!]?", text)
    mood_match = observed or bare
    mood = ui.current_mood or (mood_match.group(1) if mood_match else None)
    mood = canonical(mood, "moods") if mood else None
    text = MOOD.sub(" ", text) if not bare else ""
    situations = terms(text, "situations")
    if not mood and "after a stressful day" in situations:
        mood = "stressed"

    def scalar(field, category):
        choices = terms(text, category)
        ui_value = getattr(ui, field)
        negatives = terms(text, category, True)
        if field == "media_type" and ui_value == "both":
            if len(choices) == 1:
                return choices[0]
            direct = re.search(
                r"\b(?:no|exclude|skip)\s+(?:movies?|films?|series|tv shows?)\b", text
            )
            if not choices and len(negatives) == 1 and direct:
                return "series" if negatives[0] == "movie" else "movie"
            return "both"
        if not choices and negatives and not ui_value:
            direct = re.search(
                r"\b(?:no|exclude|skip)\s+(?:movies?|films?|series|tv shows?)\b", text
            )
            if field == "media_type" and len(negatives) == 1 and direct:
                return "series" if negatives[0] == "movie" else "movie"
            uncertainty.append("excluded_" + field + "_unsupported")
        if len(choices) > 1 and not ui_value:
            if field == "media_type":
                return "both"
            uncertainty.append("multiple_" + field)
            return None
        return canonical(ui_value, category) if ui_value else next(iter(choices), None)

    company = scalar("watching_with", "watching_with")
    media = scalar("media_type", "media_type")
    language = scalar("original_language", "languages")
    preferred = terms(text, "genres")
    excluded = terms(text, "genres", True)
    # An explicit include at the higher tier can override a lower-tier exclusion.
    ui_preferred = [canonical(v, "genres") for v in ui.preferred_genres]
    if "preferred_genres" in ui.model_fields_set:
        preferred = ui_preferred
    excluded = [g for g in excluded if g not in ui_preferred]
    excluded += [canonical(v, "genres") for v in ui.excluded_genres]
    if set(preferred) & set(excluded):
        uncertainty.append("genre_conflict_exclusion_applied")
    preferred = [g for g in preferred if g not in excluded]
    excluded_themes = terms(text, "themes", True)
    excluded_themes += [canonical(v, "themes") for v in ui.excluded_themes]
    mode = "rules"
    query = positive_text(text)
    # "No horror, but a suspenseful thriller" excludes a genre, not all suspense.
    emotion_context = text
    for pattern in RULES["genres"].values():
        emotion_context = re.sub(r"\b(?:" + pattern + r")\b", " ", emotion_context)
    denied = set(terms(emotion_context, "emotions", True))
    if "sadness" in excluded_themes:
        denied.add("emotional")
    genre_emotions = [e for genre in preferred for e in terms(genre, "emotions")]
    tone_preferences = terms(emotion_context, "emotions")
    desired = unique(tone_preferences + genre_emotions)
    if "desired_emotions" in ui.model_fields_set:
        desired = [canonical(v, "emotions") for v in ui.desired_emotions]
        tone_preferences = desired
        denied.clear()
    if (
        not desired
        and not preferred
        and not references
        and not surprise
        and len(query.split()) >= 3
        and "desired_emotions" not in ui.model_fields_set
    ):
        desired, mode = infer(query, uncertainty)
    if (
        not desired
        and not preferred
        and not references
        and not surprise
        and "desired_emotions" not in ui.model_fields_set
    ):
        desired = EXPERIENCES["moods"].get(mood, {}).get("labels", RULES["defaults"].get(mood, []))
        if comfort_default and mood == "sad":
            desired = ["comforting", "feel-good"]
        tone_preferences = desired
    desired = unique(d for d in desired if d not in denied)
    cap = ui.maximum_runtime or runtime(text, uncertainty)
    if not any(
        [
            mood,
            desired,
            preferred,
            situations,
            company,
            language,
            media,
            cap,
            references,
            surprise,
            excluded,
            excluded_themes,
        ]
    ):
        uncertainty.append("vague_input")
    pieces = [*desired, *preferred, *references]
    # Preserve positive free text so specific subjects survive intent extraction.
    if query and not surprise:
        pieces.insert(0, query)
    for label in desired:
        examples = EXPERIENCES["categories"].get(label, [])
        pieces.extend(examples[:2])
    if mood and not preferred and not request.text.strip() and desired:
        description = EXPERIENCES["moods"].get(mood, {}).get("description")
        if comfort_default and mood == "sad" and "comforting" in desired:
            description = "A reassuring, gentle story that offers comfort and hope."
        if description:
            pieces.append(description)
        for category in EXPERIENCES["moods"].get(mood, {}).get("expand", []):
            examples = EXPERIENCES["categories"].get(category, [])
            if examples:
                pieces.append(examples[0])
    context = list(situations)
    if company:
        context.append("watching alone" if company == "alone" else "watching with " + company)
    if not desired and not preferred:
        pieces.extend(EXPERIENCES["contexts"][c] for c in context if c in EXPERIENCES["contexts"])
    return Intent(
        current_mood=mood,
        desired_emotions=desired,
        tone_preferences=unique(d for d in tone_preferences if d not in denied),
        situation=situations,
        watching_with=company,
        preferred_genres=unique(preferred),
        excluded_genres=unique(excluded),
        excluded_themes=unique(excluded_themes),
        original_language=language,
        media_type=media,
        maximum_runtime=cap,
        reference_titles=unique(references),
        semantic_query="; ".join(unique(pieces)),
        uncertainty=unique(uncertainty),
        surprise=surprise,
        mode=mode,
    )
