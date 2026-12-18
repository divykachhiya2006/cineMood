from typing import Literal

from pydantic import BaseModel, Field

from app.models.images import ImageAsset


class ContentDetailResponse(BaseModel):
    id: str
    media_type: Literal["movie", "series"]
    source_id: int
    source_url: str | None = None
    title: str
    overview: str
    genres: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    release_date: str | None = None
    release_year: int | None = None
    status: str
    rating: float | None = None
    vote_count: int | None = None
    weighted_rating: float | None = None
    runtime: int | None = None
    movie_runtime: int | None = None
    episode_runtime: int | None = None
    original_language: str
    language_name: str
    poster_path: str | None = None
    backdrop_path: str | None = None
    poster: ImageAsset | None = None
    backdrop: ImageAsset | None = None
    family_suitability: str
    emotions: dict[str, float] = Field(default_factory=dict)
    situations: dict[str, float] = Field(default_factory=dict)
