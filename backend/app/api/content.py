import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Request
from fastapi.concurrency import run_in_threadpool

from app.core.config import Settings
from app.database.catalog_repo import get_content_by_id
from app.models.content import ContentDetailResponse

router = APIRouter(tags=["content"])


@router.get("/content/{media_type}/{source_id}", response_model=ContentDetailResponse)
async def content_detail(
    request: Request,
    media_type: Literal["movie", "series"],
    source_id: Annotated[int, Path(ge=1, le=2**53 - 1)],
):
    settings: Settings = request.app.state.settings
    try:
        item = await run_in_threadpool(
            get_content_by_id,
            settings.database_path,
            media_type,
            source_id,
            settings.image_base_url,
        )
    except (OSError, sqlite3.Error) as error:
        raise HTTPException(status_code=503, detail=f"Catalog unavailable: {error}") from error
    if item is None:
        raise HTTPException(status_code=404, detail="Content item not found in local catalog.")
    return item
