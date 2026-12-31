import json
import re
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
)

from app.core.config import BACKEND_ROOT
from app.models.images import ImageAsset
from app.models.intent import Controls, IntentRequest, Tags, Token
from app.services.languages import normalize_language_input

_INTENT_RULES = json.loads((BACKEND_ROOT / "config/intent.json").read_text(encoding="utf8"))
_MOOD_CANONICAL: dict[str, str] = {}
for _label, _synonyms in _INTENT_RULES["moods"].items():
    _MOOD_CANONICAL[_label] = _label
    for _syn in _synonyms.split("|"):
        _MOOD_CANONICAL[_syn.casefold().strip()] = _label

_COMPOUND_ID_RE = re.compile(r"^(movie|series):([1-9][0-9]*)$")
_GENRE_TOKEN_RE = re.compile(r"^[a-zA-Z][a-zA-Z\s&-]{0,40}$")
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MAX_SOURCE_ID = 2**53 - 1


def _validate_compound_id(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Content identifier must be a string")
    cleaned = value.strip()
    match = _COMPOUND_ID_RE.fullmatch(cleaned)
    if not match:
        raise ValueError("Content identifier must use '<movie|series>:<positive_id>' format")
    source_id = int(match.group(2))
    if source_id < 1 or source_id > _MAX_SOURCE_ID:
        raise ValueError("Content identifier source_id is out of range")
    return cleaned


def _reject_bool_int(value: Any) -> Any:
    if isinstance(value, bool):
        raise ValueError("Value must be an integer, not a boolean")
    return value


def _lowercase_str(value: Any) -> Any:
    return value.casefold().strip() if isinstance(value, str) else value


CompoundId = Annotated[str, AfterValidator(_validate_compound_id)]
StrictInt = Annotated[int, BeforeValidator(_reject_bool_int)]
LowerLiteralStr = BeforeValidator(_lowercase_str)


class RecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    query: str | None = Field(default=None, max_length=2000)
    mood: Token | None = None
    desired_emotions: Tags | None = None
    watching_with: Annotated[
        Literal["alone", "family", "friends", "partner"] | None, LowerLiteralStr
    ] = None
    media_type: Annotated[Literal["movie", "series", "both"] | None, LowerLiteralStr] = None
    language: Token | None = None
    max_runtime: StrictInt | None = Field(default=None, ge=1, le=1440)
    preferred_genres: Tags | None = None
    excluded_genres: Tags | None = None
    excluded_themes: Tags | None = None
    liked_movie_ids: list[CompoundId] = Field(default_factory=list, max_length=20)
    disliked_movie_ids: list[CompoundId] = Field(default_factory=list, max_length=20)

    @field_validator("liked_movie_ids", "disliked_movie_ids")
    @classmethod
    def movie_feedback(cls, ids: list[str]) -> list[str]:
        if any(not key.startswith("movie:") for key in ids):
            raise ValueError("Movie feedback requires movie IDs")
        return list(dict.fromkeys(ids))

    exclude_ids: list[CompoundId] = Field(default_factory=list, max_length=500)
    limit: StrictInt = Field(default=8, ge=1, le=8)
    surprise: bool = False
    similar_to: CompoundId | None = None
    hidden_gems: bool = False
    use_reviewed_picks: bool = True
    liked_genres: Tags = Field(default_factory=list)
    seed: StrictInt = Field(default=42, ge=0, le=2**31 - 1)

    # Compatibility fields for existing CLI, benchmark, and tests
    text: str | None = Field(default=None, max_length=2000)
    controls: Controls | None = None
    displayed: list[CompoundId] = Field(default_factory=list, max_length=500)
    available_ids: list[CompoundId] | None = Field(default=None, max_length=25000)
    include_references: bool = False

    @field_validator("query", "text")
    @classmethod
    def validate_safe_text(cls, value: str | None) -> str | None:
        if value is not None and _CONTROL_CHAR_RE.search(value):
            raise ValueError("Input contains unsupported control characters")
        return value

    @field_validator("mood")
    @classmethod
    def validate_mood(cls, value: str | None) -> str | None:
        if value is None:
            return None
        key = value.casefold().strip()
        if key not in _MOOD_CANONICAL:
            raise ValueError("Unsupported mood selection")
        return _MOOD_CANONICAL[key]

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = normalize_language_input(value)
        if not re.fullmatch(r"[a-z]{2,3}", normalized):
            raise ValueError("Language must be an ISO code or supported language name")
        return normalized

    @field_validator("preferred_genres", "excluded_genres")
    @classmethod
    def validate_genres(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return None
        for item in values:
            if not _GENRE_TOKEN_RE.fullmatch(item):
                raise ValueError(f"Unsupported genre token: {item}")
        return values

    def effective_text(self) -> str:
        if self.query is not None:
            return self.query
        return self.text or ""

    def effective_exclude_ids(self) -> list[str]:
        return list(dict.fromkeys([*self.exclude_ids, *self.displayed]))

    def to_intent_request(self) -> IntentRequest:
        base = self.controls.model_dump(exclude_unset=True) if self.controls is not None else {}
        if self.mood is not None:
            base["current_mood"] = self.mood
        if self.desired_emotions is not None:
            base["desired_emotions"] = self.desired_emotions
        if self.watching_with is not None:
            base["watching_with"] = self.watching_with
        if self.media_type is not None:
            base["media_type"] = self.media_type
        if self.language is not None:
            base["original_language"] = self.language
        if self.max_runtime is not None:
            base["maximum_runtime"] = self.max_runtime
        if self.preferred_genres is not None:
            base["preferred_genres"] = self.preferred_genres
        if self.excluded_genres is not None:
            existing_excluded = list(base.get("excluded_genres", []))
            base["excluded_genres"] = list(
                dict.fromkeys([*existing_excluded, *self.excluded_genres])
            )
        if self.excluded_themes is not None:
            existing_themes = list(base.get("excluded_themes", []))
            base["excluded_themes"] = list(dict.fromkeys([*existing_themes, *self.excluded_themes]))
        return IntentRequest(
            text=self.effective_text(),
            controls=Controls(**base),
            surprise=self.surprise,
        )

    def has_search_signal(self) -> bool:
        intent_req = self.to_intent_request()
        ctrl = intent_req.controls
        has_text = bool(intent_req.text.strip()) and any(c.isalnum() for c in intent_req.text)
        has_controls = bool(
            ctrl.current_mood
            or ctrl.desired_emotions
            or ctrl.watching_with
            or ctrl.preferred_genres
            or ctrl.excluded_genres
            or ctrl.excluded_themes
            or ctrl.original_language
            or ctrl.maximum_runtime is not None
            or ctrl.media_type in ("movie", "series")
            or self.available_ids is not None
        )
        return bool(
            has_text or has_controls or self.surprise or self.similar_to or self.hidden_gems
        )


class ParsedPreferences(BaseModel):
    subject: str = ""
    mood: str | None = None
    desired_emotions: list[str] = Field(default_factory=list)
    situation: list[str] = Field(default_factory=list)
    watching_with: str | None = None
    media_type: Literal["movie", "series", "both"] | None = None
    language: str | None = None
    language_name: str | None = None
    max_runtime: int | None = None
    preferred_genres: list[str] = Field(default_factory=list)
    excluded_genres: list[str] = Field(default_factory=list)
    excluded_themes: list[str] = Field(default_factory=list)
    reference_titles: list[str] = Field(default_factory=list)
    semantic_query: str = ""
    surprise: bool = False
    intent_mode: Literal["rules", "embedding"] = "rules"
    uncertainty: list[str] = Field(default_factory=list)


class RecommendationItem(BaseModel):
    id: str
    media_type: Literal["movie", "series"]
    source_id: int
    source_url: str | None = None
    title: str
    overview: str
    genres: list[str] = Field(default_factory=list)
    release_date: str | None = None
    release_year: int | None = None
    rating: float | None = None
    vote_count: int | None = None
    runtime: int | None = None
    movie_runtime: int | None = None
    episode_runtime: int | None = None
    original_language: str
    language: str
    language_name: str
    poster_path: str | None = None
    backdrop_path: str | None = None
    poster: ImageAsset | None = None
    backdrop: ImageAsset | None = None
    reason: str
    explanation: str
    debug: dict[str, Any] = Field(default_factory=dict)


class RecommendationResponse(BaseModel):
    ranking_version: int = 2
    feedback_model_loaded: bool = False
    mode: Literal["semantic", "tfidf"]
    heading: str
    parsed_preferences: ParsedPreferences
    intent: dict[str, Any]
    eligible: int
    filtered: dict[str, int]
    warnings: list[str]
    results: list[RecommendationItem]
