"""Thin synchronous client around Ollama's HTTP API.

These functions use `requests` and block, by design -- callers (routers)
are responsible for running them off the asyncio event loop (via
`starlette.concurrency.run_in_threadpool` / `iterate_in_threadpool` or
`asyncio.to_thread`) so a slow Ollama call never stalls the server.
"""
import json
from typing import Iterator

import requests

from config import OLLAMA_URL, OLLAMA_TIMEOUT, HEALTH_PROBE_TIMEOUT


def list_models() -> list[dict]:
    """Return Ollama's installed models, trimmed to name + size."""
    resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=OLLAMA_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    return [
        {"name": m.get("name"), "size": m.get("size")}
        for m in data.get("models", [])
    ]


def chat(messages: list[dict], model: str) -> Iterator[str]:
    """Stream a chat completion from Ollama.

    Yields raw assistant-content fragments (str) as they arrive. This is a
    plain blocking generator -- iterate it inside a threadpool.
    """
    payload = {"model": model, "messages": messages, "stream": True}
    with requests.post(
        f"{OLLAMA_URL}/api/chat",
        json=payload,
        stream=True,
        timeout=OLLAMA_TIMEOUT,
    ) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            chunk = json.loads(line)
            content = chunk.get("message", {}).get("content", "")
            if content:
                yield content
            if chunk.get("done"):
                break


def ping() -> bool:
    """Short-timeout liveness probe for /health."""
    try:
        resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=HEALTH_PROBE_TIMEOUT)
        return resp.ok
    except requests.RequestException:
        return False
