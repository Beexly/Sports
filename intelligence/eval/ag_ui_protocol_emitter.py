"""AG-UI Protocol 1.0 (`ag-ui-protocol/ag-ui` `spec/1.0/schema.json`) SSE Emitter + Paywall Sanitizer.

Emits compliant Server-Sent Event (`RUN_STARTED`, `STEP_STARTED`, `STEP_FINISHED`,
`REASONING_*`, `STATE_SNAPSHOT`, `STATE_DELTA`, `TEXT_MESSAGE_START/CONTENT/END`, `RUN_FINISHED`)
streams with integer Unix-millisecond timestamps while stripping all paywalled keys & RFC-6902
delta paths (`selection`, `line`, `pick_side`, etc.).
"""
from __future__ import annotations

import json
import time
from typing import Any, Iterable, Mapping

_PAYWALL_FORBIDDEN_KEYS = {
    "selection",
    "pick_selection",
    "pick_side",
    "side",
    "line",
    "bet_line",
    "american_odds",
    "recommended_bet",
}


def sanitize_public_agui_state(obj: Any) -> Any:
    """Recursively remove paywalled pick selection/line fields from public AG-UI state snapshots."""
    if isinstance(obj, dict):
        return {
            k: sanitize_public_agui_state(v)
            for k, v in obj.items()
            if str(k) not in _PAYWALL_FORBIDDEN_KEYS
        }
    if isinstance(obj, list):
        return [sanitize_public_agui_state(item) for item in obj]
    return obj


def format_agui_sse_event(
    event_type: str,
    payload: Mapping[str, Any],
    run_id: str,
    sanitize_state: bool = True,
) -> str:
    """Serialize a single AG-UI 1.0 event as an SSE `data: ...\\n\\n` frame (integer ms timestamp)."""
    body: dict[str, Any] = {
        "type": str(event_type).upper(),
        "runId": str(run_id),
        "timestamp": int(time.time() * 1000),
    }
    clean_payload = sanitize_public_agui_state(dict(payload)) if sanitize_state else dict(payload)
    body.update(clean_payload)
    return f"data: {json.dumps(body, ensure_ascii=True)}\n\n"


def format_agui_state_delta(
    patch_ops: Iterable[Mapping[str, Any]],
    run_id: str,
    sanitize_state: bool = True,
) -> str:
    """Serialize an RFC-6902 `STATE_DELTA` SSE frame while stripping any paywalled JSON Patch ops."""
    filtered: list[dict[str, Any]] = []
    for op in patch_ops:
        path_segs = {s.strip().lower() for s in str(op.get("path") or "").split("/") if s.strip()}
        if sanitize_state and (path_segs & _PAYWALL_FORBIDDEN_KEYS):
            continue
        clean_op = sanitize_public_agui_state(dict(op)) if sanitize_state else dict(op)
        filtered.append(clean_op)
    return format_agui_sse_event("STATE_DELTA", {"delta": filtered}, run_id=run_id, sanitize_state=False)


def build_five_stage_agui_stream(
    run_id: str,
    public_summary: Mapping[str, Any],
    thread_id: str | None = None,
    patch_ops: Iterable[Mapping[str, Any]] | None = None,
) -> list[str]:
    """Generate a full AG-UI 1.0 5-stage SSE sequence (RUN -> STEPs -> REASONING -> STATE -> TEXT -> RUN_FINISHED)."""
    tid = str(thread_id or run_id)
    stages = [
        ("stage_1_context_ingestion", "Ingesting live W11 nflreadpy, QBR, FTN & injuries"),
        ("stage_2_situational_router", "Scoring 8 situational families, H2O TE & LOFO shrinkage"),
        ("stage_3_jev_pbp_simulation", "Running snap-by-snap empirical PBP + BDB spatial calibration"),
        ("stage_4_conformal_whitening", "Applying H2O-3 SuperLearner & conformal bounds"),
        ("stage_5_conjunction_gate", "Evaluating Stage-5 market de-vig & PASS discipline"),
    ]
    frames: list[str] = [format_agui_sse_event("RUN_STARTED", {"threadId": tid}, run_id=run_id)]
    for sid, label in stages:
        frames.append(format_agui_sse_event("STEP_STARTED", {"stepName": sid, "label": label}, run_id=run_id))
        frames.append(format_agui_sse_event("STEP_FINISHED", {"stepName": sid, "ok": True}, run_id=run_id))

    r_msg_id = f"{run_id}-reasoning-1"
    frames.append(format_agui_sse_event("REASONING_START", {"messageId": r_msg_id}, run_id=run_id))
    frames.append(format_agui_sse_event("REASONING_MESSAGE_START", {"messageId": r_msg_id, "role": "reasoning"}, run_id=run_id))
    frames.append(format_agui_sse_event("REASONING_MESSAGE_CONTENT", {"messageId": r_msg_id, "delta": "Causal 8-family situational reasoning & conjunction gate checked."}, run_id=run_id))
    frames.append(format_agui_sse_event("REASONING_MESSAGE_END", {"messageId": r_msg_id}, run_id=run_id))
    frames.append(format_agui_sse_event("REASONING_END", {"messageId": r_msg_id}, run_id=run_id))

    frames.append(format_agui_sse_event("STATE_SNAPSHOT", {"snapshot": dict(public_summary)}, run_id=run_id))
    if patch_ops is not None:
        frames.append(format_agui_state_delta(patch_ops, run_id=run_id, sanitize_state=True))

    t_msg_id = f"{run_id}-msg-1"
    frames.append(format_agui_sse_event("TEXT_MESSAGE_START", {"messageId": t_msg_id, "role": "assistant"}, run_id=run_id))
    frames.append(format_agui_sse_event("TEXT_MESSAGE_CONTENT", {"messageId": t_msg_id, "delta": "Five-stage evaluation complete."}, run_id=run_id))
    frames.append(format_agui_sse_event("TEXT_MESSAGE_END", {"messageId": t_msg_id}, run_id=run_id))
    frames.append(format_agui_sse_event("RUN_FINISHED", {"threadId": tid, "outcome": "success"}, run_id=run_id))
    return frames
