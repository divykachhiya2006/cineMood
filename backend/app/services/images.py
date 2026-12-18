"""Safe responsive image URL generation from local SQLite path metadata."""

import re
from typing import Literal
from urllib.parse import urlsplit

from app.core.config import DEFAULT_IMAGE_BASE_URL

SAFE_RELATIVE_IMAGE_PATH = re.compile(r"^/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp)$", re.I)

POSTER_SIZES = ("w185", "w342", "w500", "w780")
BACKDROP_SIZES = ("w300", "w780", "w1280")
DEFAULT_SIZE = {"poster": "w500", "backdrop": "w1280"}


def _is_safe_absolute_url(value: str) -> bool:
    parsed = urlsplit(value)
    return (
        parsed.scheme in {"http", "https"}
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
    )


def build_image_asset(
    raw_path: str | None,
    kind: Literal["poster", "backdrop"],
    base_url: str | None = DEFAULT_IMAGE_BASE_URL,
) -> dict[str, object] | None:
    """Build responsive CDN URLs from dataset poster/backdrop paths without API calls."""
    if not raw_path or not isinstance(raw_path, str):
        return None
    cleaned = raw_path.strip()
    if not cleaned:
        return None
    if _is_safe_absolute_url(cleaned):
        return {"path": cleaned, "url": cleaned, "sizes": {}}
    if not base_url or not SAFE_RELATIVE_IMAGE_PATH.fullmatch(cleaned):
        return None
    prefix = base_url.rstrip("/")
    widths = POSTER_SIZES if kind == "poster" else BACKDROP_SIZES
    sizes = {size: f"{prefix}/{size}{cleaned}" for size in widths}
    return {
        "path": cleaned,
        "url": sizes[DEFAULT_SIZE[kind]],
        "sizes": sizes,
    }
