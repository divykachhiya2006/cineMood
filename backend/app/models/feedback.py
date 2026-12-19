from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.recommendations import CompoundId, Tags

FeedbackChoice = Literal["Good match", "Poor match", "Already watched", "Loved it"]
FeedbackAction = Literal["set", "clear"]


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    session_id: str = Field(min_length=20, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    content_id: CompoundId
    title: str = Field(min_length=1, max_length=300)
    media_type: Literal["movie", "series"]
    choice: FeedbackChoice
    action: FeedbackAction
    genres: Tags = Field(default_factory=list, max_length=16)
    mood: str | None = Field(default=None, max_length=40)
    language: str | None = Field(default=None, max_length=10)
    query: str | None = Field(default=None, max_length=2000)


class FeedbackResponse(BaseModel):
    accepted: bool
    stored: bool
