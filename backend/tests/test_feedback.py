from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _payload() -> dict[str, object]:
    return {
        "session_id": "session_12345678901234567890",
        "content_id": "movie:123",
        "title": "A Good Film",
        "media_type": "movie",
        "choice": "Good match",
        "action": "set",
        "genres": ["Drama", "Romance"],
        "mood": "sad",
        "language": "Hindi",
        "query": "something emotional",
    }


def test_feedback_accepts_event_without_storage_configuration() -> None:
    settings = Settings(_env_file=None)

    with TestClient(create_app(settings)) as client:
        response = client.post("/api/v1/feedback", json=_payload())

    assert response.status_code == 202
    assert response.json() == {"accepted": True, "stored": False}


def test_feedback_rejects_invalid_session_id() -> None:
    settings = Settings(_env_file=None)
    payload = _payload()
    payload["session_id"] = "too-short"

    with TestClient(create_app(settings)) as client:
        response = client.post("/api/v1/feedback", json=payload)

    assert response.status_code == 422
