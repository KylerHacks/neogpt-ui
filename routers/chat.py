"""Chat + model-listing endpoints."""
import json
import logging

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool, iterate_in_threadpool

from config import DEFAULT_MODEL, SEARCH_RESULTS_LIMIT
from services import ollama_client, searxng_client

log = logging.getLogger(__name__)
router = APIRouter()


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str = DEFAULT_MODEL
    messages: list[ChatMessage]
    web_search: bool = False


@router.get("/api/models")
async def get_models():
    models = await run_in_threadpool(ollama_client.list_models)
    return {"models": models}


@router.post("/api/chat")
async def post_chat(req: ChatRequest):
    messages = [m.model_dump() for m in req.messages]
    sources: list[dict] = []

    if req.web_search and messages:
        # Use the latest user message as the search query.
        last_user_msg = next(
            (m["content"] for m in reversed(messages) if m["role"] == "user"),
            None,
        )
        if last_user_msg:
            try:
                sources = await run_in_threadpool(
                    searxng_client.search, last_user_msg, SEARCH_RESULTS_LIMIT
                )
            except Exception:
                # Degrade gracefully: no web context, but the turn continues.
                log.warning("SearXNG search failed; continuing without web context", exc_info=True)
                sources = []

        if sources:
            context_lines = "\n".join(
                f"- {s['title']}: {s['snippet']} ({s['url']})" for s in sources
            )
            context_message = {
                "role": "system",
                "content": (
                    "Web search results for context (use if relevant, "
                    "cite sources by URL when you use them):\n" + context_lines
                ),
            }
            # Prepend as context ahead of the user's message.
            insert_at = len(messages) - 1
            messages = messages[:insert_at] + [context_message] + messages[insert_at:]

    async def stream():
        gen = ollama_client.chat(messages, req.model)
        async for content in iterate_in_threadpool(gen):
            yield json.dumps({"content": content, "done": False}) + "\n"
        yield json.dumps({"done": True, "sources": sources}) + "\n"

    return StreamingResponse(stream(), media_type="application/x-ndjson")
