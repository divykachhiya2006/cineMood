from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.models.ready import ReadinessResponse
from app.recommender.engine import peek_loaded_engine
from app.services.readiness import evaluate_readiness

router = APIRouter(tags=["health"])


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse}},
)
async def ready(request: Request):
    """Report SQLite catalog and local ML readiness without triggering heavy model loads."""
    settings: Settings = request.app.state.settings
    loaded = peek_loaded_engine(settings)
    payload = await run_in_threadpool(evaluate_readiness, settings, loaded_engine=loaded)
    if not payload["ready"]:
        return JSONResponse(status_code=503, content=payload)
    return payload
