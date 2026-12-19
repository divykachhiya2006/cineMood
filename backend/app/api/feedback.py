from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool

from app.database.feedback_repo import store_feedback
from app.models.feedback import FeedbackRequest, FeedbackResponse

router = APIRouter(tags=["feedback"])


@router.post("/feedback", response_model=FeedbackResponse, status_code=202)
async def feedback(payload: FeedbackRequest, request: Request):
    settings = request.app.state.settings
    stored = await run_in_threadpool(store_feedback, settings, payload)
    return FeedbackResponse(accepted=True, stored=stored)
