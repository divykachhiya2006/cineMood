import sqlite3

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from app.core.config import Settings
from app.database.catalog_repo import get_preference_options
from app.models.preferences import PreferencesOptionsResponse

router = APIRouter(tags=["preferences"])


@router.get("/preferences/options", response_model=PreferencesOptionsResponse)
async def preferences_options(request: Request):
    settings: Settings = request.app.state.settings
    try:
        return await run_in_threadpool(get_preference_options, settings.database_path)
    except (OSError, ValueError, sqlite3.Error) as error:
        raise HTTPException(status_code=503, detail=f"Catalog unavailable: {error}") from error
