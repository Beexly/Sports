"""Wave 7 Step 15 — van der Aalst Weekly Cycle Process Conformance & Stall Detector."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Sequence

CANONICAL_WEEKLY_CYCLE: tuple[str, ...] = (
    "ingest",
    "context_packet",
    "reasoning",
    "simulation",
    "slate_board",
    "grading",
)


def check_trace_conformance(
    observed_events: Sequence[str],
    expected_sequence: Sequence[str] = CANONICAL_WEEKLY_CYCLE,
) -> dict[str, Any]:
    """van der Aalst token-replay conformance fitness f = 0.5*(1 - m/c) + 0.5*(1 - r/p)."""
    obs = list(observed_events)
    exp = list(expected_sequence)
    consumed = len(exp)
    produced = len(obs)
    missing = sum(1 for step in exp if step not in obs)
    remaining = max(0, produced - sum(1 for step in obs if step in exp))

    # Order violations along the canonical backbone
    positions = [obs.index(step) for step in exp if step in obs]
    order_ok = positions == sorted(positions)
    order_pen = 0 if order_ok else 1
    fitness = 0.5 * (1.0 - (missing + order_pen) / max(1, consumed)) + 0.5 * (1.0 - remaining / max(1, produced or 1))
    fitness = max(0.0, min(1.0, fitness))
    return {
        "expected_steps": exp,
        "observed_steps": obs,
        "missing_steps": [step for step in exp if step not in obs],
        "order_preserved": order_ok,
        "token_replay_fitness": round(fitness, 4),
        "conformant": bool(missing == 0 and order_ok),
    }


def detect_pipeline_stall(
    last_stage_timestamp_iso: str,
    now_iso: str | None = None,
    max_stall_minutes: float = 90.0,
) -> dict[str, Any]:
    """Detect stalled stages in the weekly production pipeline."""
    t_last = datetime.fromisoformat(last_stage_timestamp_iso.replace("Z", "+00:00"))
    t_now = (
        datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
        if now_iso
        else datetime.now(timezone.utc)
    )
    elapsed_min = max(0.0, (t_now - t_last).total_seconds() / 60.0)
    return {
        "elapsed_minutes": round(elapsed_min, 2),
        "max_stall_minutes": float(max_stall_minutes),
        "stalled": bool(elapsed_min > max_stall_minutes),
    }
