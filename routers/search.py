"""Standalone web-search endpoint (used by the UI's search toggle preview,
and available independently of /api/chat)."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from services import searxng_client

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    limit: int = 5


@router.post("/api/search")
async def post_search(req: SearchRequest):
    try:
        results = await run_in_threadpool(searxng_client.search, req.query, req.limit)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"search failed: {exc}")
    return {"results": results}
