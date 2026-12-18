from typing import Literal

from pydantic import BaseModel, Field


class ReadinessResponse(BaseModel):
    status: Literal["ready", "degraded", "unavailable"]
    ready: bool
    service: Literal["cinemood-api"]
    version: str
    recommendation_mode: Literal["semantic", "tfidf"] | None
    catalog_available: bool
    model_available: bool
    embeddings_available: bool
    catalog_counts: dict[str, int] = Field(default_factory=dict)
    total_titles: int = 0
    warnings: list[str] = Field(default_factory=list)
    detail: str | None = None
