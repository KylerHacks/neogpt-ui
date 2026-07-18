"""Static configuration for neogpt-ui.

Kept as plain module-level constants -- no env-var indirection needed for
a single-host MVP. Adjust values here directly if ports/URLs change.
"""

# Ollama
OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "gemma2:2b"

# SearXNG
SEARXNG_URL = "http://localhost:8080"

# Timeouts (seconds)
OLLAMA_TIMEOUT = 120
SEARXNG_TIMEOUT = 5
HEALTH_PROBE_TIMEOUT = 2

# Web search context
SEARCH_RESULTS_LIMIT = 5
