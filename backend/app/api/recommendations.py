import logging
import sqlite3
import time

from anyio import CapacityLimiter, to_thread
from fastapi import APIRouter, HTTPException, Request

from app.core.config import Settings
from app.models.recommendations import RecommendationRequest, RecommendationResponse
from app.recommender.engine import MissingReferenceError, get_engine, get_engine_for_settings

router = APIRouter(tags=["recommendations"])
LOGGER = logging.getLogger(__name__)
_DEFAULT_GET_ENGINE = get_engine
# Queue before acquiring a worker thread so health checks can still run.
_production_slots = CapacityLimiter(1)


def _resolve_engine(settings: Settings):
    if get_engine is not _DEFAULT_GET_ENGINE:
        return get_engine()
    return get_engine_for_settings(settings)


def _execute_recommendations(settings: Settings, request_data: RecommendationRequest):
    engine = _resolve_engine(settings)
    if not request_data.has_search_signal():
        raise HTTPException(
            status_code=422,
            detail=(
                "Provide a mood, situation description, preference filter, or enable Surprise me."
            ),
        )
    if settings.environment == "production" and engine.vectors is None:
        raise HTTPException(status_code=503, detail="Semantic recommendation engine unavailable")
    try:
        result = engine.recommend(request_data)
    except MissingReferenceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if settings.environment == "production" and result["mode"] != "semantic":
        raise HTTPException(status_code=503, detail="Semantic inference unavailable")
    return result


@router.post("/recommendations", response_model=RecommendationResponse)
async def recommendations(payload: RecommendationRequest, request: Request):
    settings: Settings = request.app.state.settings
    started = time.perf_counter()
    try:
        limiter = _production_slots if settings.environment == "production" else None
        response = await to_thread.run_sync(
            _execute_recommendations, settings, payload, limiter=limiter
        )
    except HTTPException:
        raise
    except (OSError, ValueError, sqlite3.Error) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    effective_query = payload.effective_text().strip()
    LOGGER.info(
        "recommendations mode=%s eligible=%s returned=%s surprise=%s duration_ms=%.1f "
        "has_query=%s query_length=%s",
        response["mode"],
        response["eligible"],
        len(response["results"]),
        payload.surprise,
        elapsed_ms,
        bool(effective_query),
        len(effective_query),
    )
    if settings.log_mood_queries and settings.environment == "development":
        LOGGER.debug(
            "local_debug mood=%s query=%r",
            payload.mood,
            effective_query,
        )
    return response
