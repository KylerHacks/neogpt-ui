"""neogpt-ui: minimal personal chat UI backed by local Ollama + SearXNG."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from routers import chat, search
from services import ollama_client, searxng_client

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="neogpt-ui")

app.include_router(chat.router)
app.include_router(search.router)


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health():
    ollama_ok = await run_in_threadpool(ollama_client.ping)
    searxng_ok = await run_in_threadpool(searxng_client.ping)
    return {"ok": True, "ollama": ollama_ok, "searxng": searxng_ok}


# Mount static assets (js/css) under /static; index.html itself is served
# explicitly at "/" above.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
