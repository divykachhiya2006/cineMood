from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool

from app.models.intent import Intent, IntentRequest
from app.models.recommendations import RecommendationRequest
from app.recommender import v6
from app.recommender.engine import CONFIG
from app.services.intent import parse_intent

router = APIRouter(tags=["intent"])


def _interpret(request: IntentRequest) -> Intent:
    parsed = parse_intent(request)
    if CONFIG["active_version"] == 6:
        v6.resolve(
            parsed,
            RecommendationRequest(
                text=request.text, controls=request.controls, surprise=request.surprise
            ),
        )
    return parsed


@router.post("/intent", response_model=Intent)
async def intent(request: IntentRequest) -> Intent:
    return await run_in_threadpool(_interpret, request)
