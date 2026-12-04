"""Fail-closed engine reader for live X API v2 NFL and NBA situational intel feeds."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

SportFilter = Literal["NFL", "NBA", "CROSS_SPORT"]
_VALID_SPORT_FILTERS: frozenset[str] = frozenset({"NFL", "NBA", "CROSS_SPORT"})

DEFAULT_X_API_INTEL_PATH = Path("data/engine/x_api_nfl_nba_situational_intel_2026_12_04.json")


def _validate_sport_filter(sport: str | None) -> None:
    if sport is not None and sport not in _VALID_SPORT_FILTERS:
        raise ValueError(
            f"Invalid sport filter {sport!r}; expected one of {sorted(_VALID_SPORT_FILTERS)}"
        )


def _parse_utc(ts: str) -> datetime:
    cleaned = ts.strip()
    if not cleaned:
        raise ValueError("Feed generated_at timestamp cannot be blank")
    if cleaned.endswith(("Z", "z")):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _validate_payload_schema(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("X API situational intel payload must be a JSON object")
    if payload.get("schema_version") != "x_api_sports_situational_intel_v1":
        ver = payload.get("schema_version")
        raise ValueError(f"Unsupported X API intel schema_version: {ver!r}")
    if not isinstance(payload.get("counts"), dict):
        raise ValueError("X API situational intel payload requires a 'counts' object")
    signals = payload.get("signals")
    if not isinstance(signals, list):
        raise ValueError("X API situational intel payload requires a 'signals' list")
    required_list_fields = (
        "teams_mentioned",
        "signal_families",
        "metrics_mentioned",
        "engine_wire_targets",
    )
    seen_post_ids: set[str] = set()
    for idx, sig in enumerate(signals):
        if not isinstance(sig, dict):
            raise ValueError(f"Signal record at index {idx} must be an object")
        pid = sig.get("post_id")
        if not isinstance(pid, str) or not pid.strip():
            raise ValueError(f"Signal record at index {idx} missing non-empty post_id")
        if pid in seen_post_ids:
            raise ValueError(f"Duplicate signal post_id detected: {pid!r}")
        seen_post_ids.add(pid)
        if sig.get("sport") not in _VALID_SPORT_FILTERS:
            raise ValueError(
                f"Signal record {pid!r} has invalid sport {sig.get('sport')!r}"
            )
        for field_name in required_list_fields:
            if not isinstance(sig.get(field_name), list):
                raise ValueError(
                    f"Signal record {pid!r} field {field_name!r} must be a list"
                )
    return payload


def load_x_api_situational_pack(
    path: Path | str = DEFAULT_X_API_INTEL_PATH,
    *,
    sport: SportFilter | None = None,
    max_age_hours: float | None = 24.0,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Load structured X API v2 situational signals with optional sport and freshness gating."""
    _validate_sport_filter(sport)
    if now_utc is not None and now_utc.tzinfo is None:
        raise ValueError("now_utc must be timezone-aware when provided")

    feed_path = Path(path)
    if not feed_path.is_file():
        raise FileNotFoundError(f"X API situational intel file not found: {feed_path}")

    raw_payload: Any = json.loads(feed_path.read_text(encoding="ascii"))
    payload = _validate_payload_schema(raw_payload)

    generated_at = _parse_utc(str(payload.get("generated_at") or ""))
    if max_age_hours is not None:
        if max_age_hours <= 0.0:
            raise ValueError("max_age_hours must be > 0 when provided")
        ref_now = now_utc or datetime.now(UTC)
        age_hours = (ref_now - generated_at).total_seconds() / 3600.0
        if age_hours < 0.0:
            raise ValueError(
                f"X API situational intel pack generated_at is in the future: {age_hours:.2f}h"
            )
        if age_hours > max_age_hours:
            raise ValueError(
                f"X API situational intel pack is stale: {age_hours:.2f}h > {max_age_hours:.2f}h"
            )

    if sport is None:
        return payload

    filtered_signals = [sig for sig in payload["signals"] if sig.get("sport") == sport]
    active_users = {str(sig.get("username") or "") for sig in filtered_signals}
    filtered_analysts = [
        analyst
        for analyst in (payload.get("analysts") or [])
        if str(analyst.get("username") or "") in active_users
    ]
    base_counts = payload.get("counts") or {}
    filtered_counts = {
        **base_counts,
        "total_unique_posts": len(filtered_signals),
        "nfl_posts": len(filtered_signals) if sport == "NFL" else 0,
        "nba_posts": len(filtered_signals) if sport == "NBA" else 0,
        "cross_sport_posts": len(filtered_signals) if sport == "CROSS_SPORT" else 0,
        "unique_analysts": len(filtered_analysts),
        "newly_discovered_analysts": sum(
            1 for analyst in filtered_analysts if analyst.get("is_newly_discovered_analyst")
        ),
    }
    return {
        **payload,
        "sport_filter": sport,
        "counts": filtered_counts,
        "analysts": filtered_analysts,
        "signals": filtered_signals,
    }


def summarize_team_situational_flags(
    pack: dict[str, Any],
    team_abbr: str,
    *,
    sport: SportFilter | None = None,
) -> dict[str, Any]:
    """Summarize active injury, trench/scheme, tracking, and rest flags for one team."""
    _validate_sport_filter(sport)
    if not isinstance(pack, dict) or not isinstance(pack.get("signals"), list):
        raise ValueError("pack must be a valid X API situational intel payload")

    target = team_abbr.strip().upper()
    if not target:
        raise ValueError("team_abbr must be non-empty")

    matched = [
        sig
        for sig in pack["signals"]
        if (sport is None or sig.get("sport") == sport)
        and target in {str(t).upper() for t in (sig.get("teams_mentioned") or [])}
    ]
    families: set[str] = set()
    metrics: set[str] = set()
    wire_targets: set[str] = set()
    for sig in matched:
        families.update(str(f) for f in (sig.get("signal_families") or []))
        metrics.update(str(m) for m in (sig.get("metrics_mentioned") or []))
        wire_targets.update(str(w) for w in (sig.get("engine_wire_targets") or []))

    return {
        "team": target,
        "sport": sport,
        "signal_count": len(matched),
        "signal_families": sorted(families),
        "metrics_mentioned": sorted(metrics),
        "engine_wire_targets": sorted(wire_targets),
        "top_signals": matched[:5],
    }
