import pytest
from pydantic import ValidationError

from app.core.config import BACKEND_ROOT, Settings


@pytest.mark.parametrize(
    "origin",
    ["*", "https://example.com/", "ftp://example.com", "https://user:pass@example.com"],
)
def test_reject_unsafe_origins(origin):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, cors_origins=[origin])


def test_environment_configuration(monkeypatch):
    monkeypatch.setenv("CINEMOOD_ENVIRONMENT", "test")
    monkeypatch.setenv("CINEMOOD_CORS_ORIGINS", '["https://cinemood.example"]')
    settings = Settings(_env_file=None)
    assert settings.environment == "test"
    assert settings.cors_origins == ["https://cinemood.example"]


def test_database_path_is_independent_of_working_directory():
    settings = Settings(_env_file=None, database_path="data/test.sqlite3")
    assert settings.database_path == BACKEND_ROOT / "data" / "test.sqlite3"
