"""Grounded presentation helpers: personalized headings, reasons, and warnings."""

from app.models.intent import Intent
from app.models.recommendations import ParsedPreferences
from app.services.languages import language_display_name

_MOOD_HEADINGS = {
    "happy": "Something bright to match your good mood.",
    "sad": "Stories that meet you in an emotional mood.",
    "romantic": "Stories to fall in love with tonight.",
    "stressed": "Stories to help you unwind.",
    "lonely": "Warm company for a quiet evening.",
    "bored": "Something gripping to shake things up.",
    "adventurous": "Ready for a little adventure?",
    "nostalgic": "Warm stories for a trip down memory lane.",
    "curious": "Intriguing picks to spark your curiosity.",
    "tired": "Easy, low-pressure viewing to wind down.",
}

_TONE_HEADINGS = {
    "funny": "A little laughter for your evening.",
    "relaxing": "Stories to help you unwind.",
    "comforting": "Something comforting to settle into.",
    "inspiring": "Something inspiring for your next chapter.",
    "motivational": "A little motivation for your next step.",
    "adventurous": "Ready for a little adventure?",
    "suspenseful": "Ready for a little suspense?",
    "feel-good": "Stories to lift your spirits.",
    "mind-bending": "Something to keep you guessing.",
    "emotional": "Stories that tug at your heart.",
}

_UNCERTAINTY_MESSAGES = {
    "model_unavailable": (
        "Semantic mood model unavailable; using keyword rules and TF-IDF matching."
    ),
    "low_semantic_evidence": (
        "Your prompt had limited mood cues; ranking leans on available filters and catalog quality."
    ),
    "vague_input": "Add a mood, situation, or preference for more tailored picks.",
    "short_duration_unspecified": (
        "Mentioned short duration without a minute limit; choose a runtime option "
        "to filter strictly."
    ),
    "minimum_runtime_unsupported": (
        "Minimum duration filters are not enforced; only maximum runtime caps apply."
    ),
    "genre_conflict_exclusion_applied": (
        "A genre appeared in both include and exclude filters; exclusion took priority."
    ),
    "multiple_original_language": (
        "Multiple languages were mentioned; showing all matching languages unless one is selected."
    ),
    "multiple_watching_with": (
        "Multiple viewing companions were mentioned; company preference was left open."
    ),
    "excluded_original_language_unsupported": (
        "Negative language exclusions are not filtered; pick a preferred language instead."
    ),
    "excluded_watching_with_unsupported": "Negative companion exclusions are not supported.",
    "runtime_out_of_range": (
        "Requested runtime was outside the supported 1–1440 minute catalog range."
    ),
    "total_series_runtime_unsupported": (
        "Total series duration is unavailable. Series runtime limits apply per episode."
    ),
}


def build_heading(intent: Intent) -> str:
    """Create an honest, deterministic heading from parsed user intent."""
    if intent.surprise:
        if intent.current_mood and intent.current_mood in _MOOD_HEADINGS:
            return f"A fresh surprise mix for a {intent.current_mood} mood."
        return "A fresh surprise mix from the catalog."

    if intent.current_mood == "stressed" and "funny" in intent.desired_emotions:
        return "Lighthearted laughs to shake off a stressful day."
    if intent.current_mood == "sad" and "funny" in intent.desired_emotions:
        return "Something funny to brighten a heavy day."
    if intent.reference_titles and not intent.current_mood:
        title = intent.reference_titles[0]
        return f"Picks inspired by {title}."
    # The requested tone can differ from how the viewer feels right now.
    if intent.desired_emotions:
        tone = intent.desired_emotions[0]
        if tone in _TONE_HEADINGS:
            return _TONE_HEADINGS[tone]
        if tone in _MOOD_HEADINGS:
            return _MOOD_HEADINGS[tone]
        return f"Something {tone} for your evening."
    if not intent.preferred_genres and intent.current_mood in _MOOD_HEADINGS:
        return _MOOD_HEADINGS[intent.current_mood]
    if intent.preferred_genres == ["adventure"]:
        return _TONE_HEADINGS["adventurous"]
    if intent.preferred_genres or intent.original_language or intent.watching_with:
        parts = []
        if intent.original_language:
            parts.append(language_display_name(intent.original_language))
        if intent.preferred_genres:
            parts.append(", ".join(intent.preferred_genres[:2]))
        noun = "series" if intent.media_type == "series" else "picks"
        lead = " ".join(parts) if parts else "Tailored"
        lead = lead[0].upper() + lead[1:]
        if intent.watching_with:
            companion = (
                "solo viewing"
                if intent.watching_with == "alone"
                else f"watching with {intent.watching_with}"
            )
            return f"{lead} {noun} for {companion}."
        return f"{lead} {noun} for tonight."
    return "Picks tailored to your evening."


def format_warnings(raw_warnings: list[str]) -> list[str]:
    """Convert machine uncertainty codes into readable warnings while keeping existing messages."""
    formatted: list[str] = []
    for warning in raw_warnings:
        formatted.append(_UNCERTAINTY_MESSAGES.get(warning, warning))
    return list(dict.fromkeys(formatted))


def build_parsed_preferences(intent: Intent) -> ParsedPreferences:
    """Map internal Intent into the public parsed_preferences contract."""
    return ParsedPreferences(
        subject=intent.subject,
        mood=intent.current_mood,
        desired_emotions=list(intent.desired_emotions),
        situation=list(intent.situation),
        watching_with=intent.watching_with,
        media_type=intent.media_type,
        language=intent.original_language,
        language_name=language_display_name(intent.original_language)
        if intent.original_language
        else None,
        max_runtime=intent.maximum_runtime,
        preferred_genres=list(intent.preferred_genres),
        excluded_genres=list(intent.excluded_genres),
        excluded_themes=list(intent.excluded_themes),
        reference_titles=list(intent.reference_titles),
        semantic_query=intent.semantic_query,
        surprise=intent.surprise,
        intent_mode=intent.mode,
        uncertainty=list(intent.uncertainty),
    )


def build_reason(
    *,
    row: dict,
    intent: Intent,
    components: dict[str, float],
    matched_situations: list[str],
    has_semantic_query: bool,
    reference_titles: list[str],
) -> str:
    """Build a grounded, human-readable recommendation reason without fabricating claims."""
    claims: list[str] = []

    matched_genres = sorted(
        {value.replace("science-fiction", "science fiction") for value in row["genres"]}
        & set(intent.preferred_genres)
    )
    if matched_genres:
        claims.append("Matches your " + ", ".join(matched_genres) + " genre preference")

    if intent.original_language:
        claims.append(f"Original {language_display_name(row['language'])} audio")

    matched_emotions = [e for e in intent.desired_emotions if row["emotions"].get(e, 0) > 0]
    if matched_emotions:
        claims.append("Catalog tags suggest " + ", ".join(matched_emotions) + " themes")

    matched_sit = [s for s in matched_situations if row["situations"].get(s, 0) > 0]
    if matched_sit:
        claims.append("Heuristic tags align with " + ", ".join(matched_sit[:2]))

    duration = row["movie_runtime"] if row["media_type"] == "movie" else row["episode_runtime"]
    if intent.maximum_runtime and duration is not None:
        unit = "per episode" if row["media_type"] == "series" else "for the movie"
        claims.append(f"Fits your {intent.maximum_runtime}-minute limit ({duration} min {unit})")

    if reference_titles and components.get("semantic", 0) >= 0.25:
        claims.append(f"Text similarity to {reference_titles[0]}")
    elif has_semantic_query and components.get("semantic", 0) >= 0.3 and not matched_emotions:
        claims.append("Catalog overview aligns closely with your description")

    if not claims:
        if intent.surprise:
            claims.append("Selected for catalog rating quality and diverse variety")
        elif has_semantic_query:
            claims.append("Selected for catalog text similarity and rating quality")
        else:
            claims.append("Selected for catalog rating quality and diversity")

    return "; ".join(claims) + "."
