"""Append-only feedback storage through a Supabase-compatible REST endpoint."""

import json
import urllib.error
import urllib.request
from datetime import UTC, datetime

from app.core.config import Settings
from app.models.feedback import FeedbackRequest


def store_feedback(settings: Settings, payload: FeedbackRequest) -> bool:
    if not settings.feedback_api_url or not settings.feedback_api_key:
        return False

    body = json.dumps(
        {
            "session_id": payload.session_id,
            "content_id": payload.content_id,
            "title": payload.title,
            "media_type": payload.media_type,
            "choice": payload.choice,
            "action": payload.action,
            "genres": payload.genres,
            "mood": payload.mood,
            "language": payload.language,
            "query": payload.query,
            "created_at": datetime.now(UTC).isoformat(),
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        settings.feedback_api_url,
        data=body,
        headers={
            "apikey": settings.feedback_api_key,
            "Authorization": f"Bearer {settings.feedback_api_key}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            return 200 <= response.status < 300
    except (OSError, urllib.error.URLError):
        return False
