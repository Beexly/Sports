"""DeepInfra batch worker script with strict provider-label hygiene."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

CANONICAL_PROVIDER = "deepinfra"
DEFAULT_MODEL = "Qwen/Qwen2.5-72B-Instruct"
DISALLOWED_ALIASES = {"anthropic", "claude", "omniroute"}


def resolve_batch_provider(requested_provider: str | None = None) -> str:
    """Return canonical DeepInfra provider label, rejecting mislabeled aliases."""
    if requested_provider is None or not requested_provider.strip():
        return CANONICAL_PROVIDER
    normalized = requested_provider.strip().lower()
    if normalized in DISALLOWED_ALIASES:
        raise ValueError(
            f"Provider label conflict: DeepInfra batch worker cannot be labeled '{requested_provider}'."
        )
    if normalized != CANONICAL_PROVIDER:
        raise ValueError(f"Unsupported batch provider '{requested_provider}'; expected '{CANONICAL_PROVIDER}'.")
    return CANONICAL_PROVIDER


def run_batch_job(tasks: list[dict[str, Any]], model: str = DEFAULT_MODEL) -> list[dict[str, Any]]:
    """Build validated batch job payloads tagged strictly with provider='deepinfra'."""
    results: list[dict[str, Any]] = []
    for t in tasks:
        provider = resolve_batch_provider(t.get("provider"))
        results.append(
            {
                "task_id": t.get("id"),
                "provider": provider,
                "model": t.get("model", model),
                "status": "queued",
            }
        )
    return results
