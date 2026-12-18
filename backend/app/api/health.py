from fastapi import APIRouter

from app.models.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Report API liveness only; this is not a model or database readiness check."""
    return HealthResponse(status="ok", service="cinemood-api", version="0.1.0")
