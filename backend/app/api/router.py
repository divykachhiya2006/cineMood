from fastapi import APIRouter

from app.api.content import router as content_router
from app.api.feedback import router as feedback_router
from app.api.health import router as health_router
from app.api.intent import router as intent_router
from app.api.preferences import router as preferences_router
from app.api.ready import router as ready_router
from app.api.recommendations import router as recommendation_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(ready_router)
api_router.include_router(intent_router)
api_router.include_router(recommendation_router)
api_router.include_router(content_router)
api_router.include_router(feedback_router)
api_router.include_router(preferences_router)
