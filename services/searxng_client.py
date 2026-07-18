"""Thin synchronous client around a local SearXNG instance's JSON API.

Blocking by design -- run via threadpool from async routers, same as
ollama_client.
"""
import requests

from config import SEARXNG_URL, SEARXNG_TIMEOUT, HEALTH_PROBE_TIMEOUT


def search(query: str, limit: int = 5) -> list[dict]:
    """Query SearXNG and return up to `limit` {title, url, snippet} results.

    Raises requests exceptions on failure/timeout -- callers that want to
    degrade gracefully (e.g. the chat endpoint) should catch around this.
    """
    resp = requests.get(
        f"{SEARXNG_URL}/search",
        params={"q": query, "format": "json"},
        timeout=SEARXNG_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    results = []
    for item in data.get("results", [])[:limit]:
        results.append(
            {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": item.get("content", ""),
            }
        )
    return results


def ping() -> bool:
    """Short-timeout liveness probe for /health."""
    try:
        resp = requests.get(
            f"{SEARXNG_URL}/search",
            params={"q": "ping", "format": "json"},
            timeout=HEALTH_PROBE_TIMEOUT,
        )
        return resp.ok
    except requests.RequestException:
        return False
