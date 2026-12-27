from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EMBEDDINGS_PATH = BACKEND_ROOT / "data" / "embeddings"
DEFAULT_MODEL_PATH = BACKEND_ROOT / "data" / "models" / "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DEFAULT_IMAGE_BASE_URL = "https://image.tmdb.org/t/p"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CINEMOOD_",
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    feedback_db: Path = BACKEND_ROOT / "data" / "feedback.sqlite3"
    environment: Literal["development", "test", "production"] = "development"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    database_path: Path = BACKEND_ROOT / "data" / "cinemood.sqlite3"
    embeddings_path: Path = DEFAULT_EMBEDDINGS_PATH
    model_path: Path = DEFAULT_MODEL_PATH
    image_base_url: str | None = DEFAULT_IMAGE_BASE_URL
    log_mood_queries: bool = False
    feedback_api_url: str | None = None
    feedback_api_key: str | None = None

    @field_validator("cors_origins")
    @classmethod
    def validate_origins(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            parsed = urlsplit(origin)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
                or "*" in origin
            ):
                raise ValueError("CORS origins must be exact http(s) origins without a path")
            try:
                _ = parsed.port
            except ValueError as error:
                raise ValueError("CORS origin has an invalid port") from error
        return origins

    @field_validator("database_path", "embeddings_path", "model_path")
    @classmethod
    def resolve_path(cls, path: Path) -> Path:
        return path if path.is_absolute() else BACKEND_ROOT / path

    @field_validator("image_base_url")
    @classmethod
    def validate_image_base_url(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip().rstrip("/")
        parsed = urlsplit(cleaned)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("image_base_url must be an HTTP(S) base URL without credentials")
        return cleaned
