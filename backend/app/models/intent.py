from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Token = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Tags = Annotated[list[Token], Field(max_length=32)]


class Controls(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    current_mood: Token | None = None
    desired_emotions: Tags = Field(default_factory=list)
    watching_with: Literal["alone", "family", "friends", "partner"] | None = None
    preferred_genres: Tags = Field(default_factory=list)
    excluded_genres: Tags = Field(default_factory=list)
    excluded_themes: Tags = Field(default_factory=list)
    original_language: Token | None = None
    media_type: Literal["movie", "series", "both"] | None = None
    maximum_runtime: int | None = Field(default=None, ge=1, le=1440)


class IntentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(default="", max_length=2000)
    controls: Controls = Field(default_factory=Controls)
    surprise: bool = False


class Intent(Controls):
    subject: str = ""
    tone_preferences: list[str] = Field(default_factory=list, exclude=True)
    situation: list[str] = Field(default_factory=list)
    reference_titles: list[str] = Field(default_factory=list)
    semantic_query: str = ""
    uncertainty: list[str] = Field(default_factory=list)
    surprise: bool = False
    mode: Literal["rules", "embedding"] = "rules"
