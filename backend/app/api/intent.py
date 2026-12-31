from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool

from app.models.intent import Intent, IntentRequest
from app.services.intent import parse_intent

router = APIRouter(tags=["intent"])


@router.post("/intent", response_model=Intent)
async def intent(request: IntentRequest) -> Intent:
    return await run_in_threadpool(parse_intent, request)
