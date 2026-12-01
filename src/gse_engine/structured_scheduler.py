"""Structured JSON output validation (llguidance/XGrammar-2 compatible) & hivemind-style async scheduler."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Awaitable, Callable


def validate_constrained_json(raw_text: str, required_keys: dict[str, type]) -> dict[str, Any]:
    """Validate strict JSON payload against expected field types (llguidance/XGrammar-2 fallback guard)."""
    data = json.loads(raw_text)
    if not isinstance(data, dict):
        raise TypeError("Structured output must be a JSON object.")
    for key, expected_type in required_keys.items():
        if key not in data:
            raise KeyError(f"Missing required structured field: {key}")
        if not isinstance(data[key], expected_type):
            raise TypeError(f"Field '{key}' expected {expected_type.__name__}, got {type(data[key]).__name__}")
    return data


async def run_bounded_concurrent(
    items: list[Any],
    worker_fn: Callable[[Any], Awaitable[Any]],
    max_concurrency: int = 4,
) -> list[Any]:
    """Hivemind-inspired bounded concurrent LLM task scheduler."""
    sem = asyncio.Semaphore(max(1, max_concurrency))

    async def _guarded(item: Any) -> Any:
        async with sem:
            return await worker_fn(item)

    return await asyncio.gather(*(_guarded(it) for it in items))
