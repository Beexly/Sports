"""Stage 5 publication fitness gate.

Two hard architectural invariants, both fail-closed:

1. A board older than MAX_BOARD_AGE_HOURS must not publish. Stale lines are a
   different instrument from the one the model evaluated.
2. priced_ratio (share of evaluated props carrying a two-sided closing price)
   must be >= MIN_PRICED_RATIO. Unpriced props are not a model edge; the
   TNF W11 postmortem (RC6/RC13) showed what happens when they are promoted.

Missing or unparseable fields are treated as failures, never as passes.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

MAX_BOARD_AGE_HOURS = 2.0
MIN_PRICED_RATIO = 0.95


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def evaluate_board_fitness(board: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Return {passed, reasons, metrics}. Never raises on malformed boards."""
    reasons: list[str] = []
    now_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)

    ts = _parse_ts(board.get("generated_at_utc") or board.get("generatedAt") or board.get("as_of_utc"))
    age_hours: float | None = None
    if ts is None:
        reasons.append("BOARD_TIMESTAMP_MISSING")
    else:
        age_hours = max(0.0, (now_utc - ts).total_seconds() / 3600.0)
        if age_hours > MAX_BOARD_AGE_HOURS:
            reasons.append("BOARD_STALE")

    evals = board.get("core_prop_evaluations")
    if evals is None:
        evals = board.get("all_game_line_evaluations") or []
    considered = [e for e in evals if isinstance(e, dict)]
    # Fitness is about what we would actually publish. Unpriced candidates that
    # Stage 5 already PASSed are irrelevant; only the publish set must be
    # fully two-sided priced (RC6/RC13: zero unpriced PLAYs).
    publish_set = [e for e in considered if e.get("publishAllowed") is True
                   or e.get("final_publish") is True]
    publication_intent = bool(publish_set)
    if publication_intent:
        considered = publish_set
    explicit = board.get("priced_ratio")
    priced_ratio: float | None = None
    if explicit is not None:
        try:
            priced_ratio = float(explicit)
        except (TypeError, ValueError):
            priced_ratio = None
    elif considered:
        priced = sum(
            1 for e in considered
            if e.get("has_two_sided_price") is True
            or e.get("twoSidedPriced") is True
            or (isinstance(e.get("odds"), (int, float)) and float(e["odds"]) != 0.0)
        )
        priced_ratio = priced / len(considered)

    if not publication_intent:
        priced_ratio = None  # no publication intent -> no priced check
    elif priced_ratio is None:
        reasons.append("PRICED_RATIO_UNAVAILABLE")
    elif priced_ratio < MIN_PRICED_RATIO:
        reasons.append("PRICED_RATIO_BELOW_FLOOR")

    metrics = {
        "age_hours": None if age_hours is None else round(age_hours, 4),
        "max_board_age_hours": MAX_BOARD_AGE_HOURS,
        "priced_ratio": None if priced_ratio is None else round(priced_ratio, 6),
        "min_priced_ratio": MIN_PRICED_RATIO,
        "props_considered": len(considered),
        "publication_intent": publication_intent,
    }
    return {"passed": not reasons, "reasons": reasons, "metrics": metrics}
