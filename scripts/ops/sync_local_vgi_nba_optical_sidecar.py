#!/usr/bin/env python3
"""Offline-safe contract validator and sync script for the local VGI/optical NBA sidecar.

Enforces schema completeness, INTERNAL_RESEARCH_ONLY licensing, pure 7-bit ASCII
serialization, deterministic ordering, and bitemporal available_at_utc <= tipoff_utc
leak protection with zero external or paid API calls.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE_PATH = REPO_ROOT / "data" / "nba" / "vgi_optical_sidecar_raw.json"
DEFAULT_OUTPUT_PATH = REPO_ROOT / "data" / "nba" / "vgi_optical_sidecar_latest.json"

ALLOWED_SOURCE_LICENSE = "INTERNAL_RESEARCH_ONLY"
REQUIRED_FIELDS: tuple[str, ...] = (
    "season",
    "game_id",
    "player_id",
    "available_at_utc",
    "spacing_gravity",
    "rim_contest_rate",
    "off_ball_speed_mph",
    "source_license",
)


class SidecarValidationError(ValueError):
    """Raised when a VGI/optical NBA sidecar payload violates the schema contract."""


class BitemporalLeakError(SidecarValidationError):
    """Raised when available_at_utc is strictly after tipoff_utc or as_of_utc."""


def parse_utc_timestamp(value: Any, *, field_name: str = "timestamp") -> datetime:
    """Parse an ISO-8601 UTC timestamp string into a timezone-aware UTC datetime."""
    if not isinstance(value, str) or not value.strip():
        raise SidecarValidationError(f"{field_name} must be a non-empty ISO-8601 UTC string")
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise SidecarValidationError(
            f"Invalid ISO-8601 timestamp for {field_name}: {value!r}"
        ) from exc
    if dt.tzinfo is None:
        raise SidecarValidationError(
            f"{field_name} must include explicit UTC timezone offset: {value!r}"
        )
    return dt.astimezone(UTC)


def _require_non_empty_str(record: dict[str, Any], field_name: str) -> str:
    val = record.get(field_name)
    if not isinstance(val, str) or not val.strip():
        raise SidecarValidationError(f"Field '{field_name}' must be a non-empty string")
    return val.strip()


def _require_finite_float(
    record: dict[str, Any],
    field_name: str,
    *,
    min_value: float | None = None,
    max_value: float | None = None,
) -> float:
    val = record.get(field_name)
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise SidecarValidationError(f"Field '{field_name}' must be a finite number")
    try:
        num = float(val)
    except (TypeError, ValueError, OverflowError) as exc:
        raise SidecarValidationError(
            f"Field '{field_name}' must be a finite number, got {val!r}"
        ) from exc
    if not math.isfinite(num):
        raise SidecarValidationError(f"Field '{field_name}' must be finite, got {val!r}")
    if min_value is not None and num < min_value:
        raise SidecarValidationError(
            f"Field '{field_name}' ({num}) must be >= {min_value}"
        )
    if max_value is not None and num > max_value:
        raise SidecarValidationError(
            f"Field '{field_name}' ({num}) must be <= {max_value}"
        )
    return num


def validate_record(
    record: Any,
    *,
    tipoff_by_game: dict[str, str] | None = None,
    as_of_utc: datetime | None = None,
) -> dict[str, Any]:
    """Validate a single VGI/optical NBA sidecar record and enforce bitemporal safety."""
    if not isinstance(record, dict):
        raise SidecarValidationError("Each sidecar record must be a JSON object")

    missing = [field for field in REQUIRED_FIELDS if field not in record or record[field] is None]
    if missing:
        raise SidecarValidationError(f"Missing required fields: {', '.join(missing)}")

    season_raw = record["season"]
    if (
        isinstance(season_raw, bool)
        or not isinstance(season_raw, int)
        or not (2000 <= season_raw <= 2100)
    ):
        raise SidecarValidationError(
            f"Field 'season' must be an integer in [2000, 2100], got {season_raw!r}"
        )

    game_id = _require_non_empty_str(record, "game_id")
    player_id = _require_non_empty_str(record, "player_id")
    source_license = _require_non_empty_str(record, "source_license")
    if source_license != ALLOWED_SOURCE_LICENSE:
        raise SidecarValidationError(
            f"Field 'source_license' must be '{ALLOWED_SOURCE_LICENSE}', got {source_license!r}"
        )

    available_dt = parse_utc_timestamp(record["available_at_utc"], field_name="available_at_utc")

    tipoff_raw = record.get("tipoff_utc")
    if tipoff_raw is None and tipoff_by_game is not None:
        tipoff_raw = tipoff_by_game.get(game_id)
    if tipoff_raw is None:
        raise SidecarValidationError(
            f"Missing required tipoff_utc for game_id={game_id}, player_id={player_id}"
        )
    tipoff_dt = parse_utc_timestamp(tipoff_raw, field_name="tipoff_utc")
    if available_dt > tipoff_dt:
        raise BitemporalLeakError(
            f"Bitemporal leak detected for game_id={game_id}, player_id={player_id}: "
            f"available_at_utc ({available_dt.isoformat()}) > tipoff_utc ({tipoff_dt.isoformat()})"
        )

    if as_of_utc is not None and available_dt > as_of_utc:
        raise BitemporalLeakError(
            f"Bitemporal leak detected for game_id={game_id}, player_id={player_id}: "
            f"available_at_utc ({available_dt.isoformat()}) > as_of_utc ({as_of_utc.isoformat()})"
        )

    spacing_gravity = _require_finite_float(record, "spacing_gravity")
    rim_contest_rate = _require_finite_float(
        record, "rim_contest_rate", min_value=0.0, max_value=1.0
    )
    off_ball_speed_mph = _require_finite_float(
        record, "off_ball_speed_mph", min_value=0.0, max_value=30.0
    )

    normalized: dict[str, Any] = {
        "season": season_raw,
        "game_id": game_id,
        "player_id": player_id,
        "available_at_utc": available_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tipoff_utc": tipoff_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "spacing_gravity": round(spacing_gravity, 6),
        "rim_contest_rate": round(rim_contest_rate, 6),
        "off_ball_speed_mph": round(off_ball_speed_mph, 6),
        "source_license": ALLOWED_SOURCE_LICENSE,
    }
    return normalized


def validate_sidecar_payload(
    payload: Any,
    *,
    tipoff_by_game: dict[str, str] | None = None,
    as_of_utc: datetime | None = None,
) -> list[dict[str, Any]]:
    """Validate and deterministically sort a sidecar list or envelope dict."""
    merged_tipoff = dict(tipoff_by_game or {})
    if isinstance(payload, dict):
        if isinstance(payload.get("tipoff_by_game"), dict):
            for gid, ts in payload["tipoff_by_game"].items():
                merged_tipoff.setdefault(str(gid), str(ts))
        records_raw = payload.get("records")
    elif isinstance(payload, list):
        records_raw = payload
    else:
        raise SidecarValidationError(
            "Sidecar payload must be a list of records or a dict containing 'records'"
        )

    if not isinstance(records_raw, list):
        raise SidecarValidationError("'records' must be a list")

    validated = [
        validate_record(rec, tipoff_by_game=merged_tipoff or None, as_of_utc=as_of_utc)
        for rec in records_raw
    ]
    validated.sort(key=lambda r: (r["season"], r["game_id"], r["player_id"], r["available_at_utc"]))
    return validated


def build_deterministic_sample_records() -> list[dict[str, Any]]:
    """Return deterministic offline-safe sample records for dry-run verification."""
    return [
        {
            "season": 2026,
            "game_id": "NBA_2026_12_02_BOS_NYK",
            "player_id": "nba_tatum_jayson",
            "available_at_utc": "2026-12-02T18:00:00Z",
            "tipoff_utc": "2026-12-03T00:30:00Z",
            "spacing_gravity": 1.42,
            "rim_contest_rate": 0.315,
            "off_ball_speed_mph": 4.28,
            "source_license": ALLOWED_SOURCE_LICENSE,
        },
        {
            "season": 2026,
            "game_id": "NBA_2026_12_02_DEN_LAL",
            "player_id": "nba_jokic_nikola",
            "available_at_utc": "2026-12-02T20:00:00Z",
            "tipoff_utc": "2026-12-03T03:00:00Z",
            "spacing_gravity": 1.68,
            "rim_contest_rate": 0.442,
            "off_ball_speed_mph": 3.74,
            "source_license": ALLOWED_SOURCE_LICENSE,
        },
    ]


def _load_json_file(path: Path) -> Any:
    raw_text = path.read_text(encoding="ascii")
    return json.loads(raw_text)


def run_sidecar(
    mode: str,
    *,
    source_path: Path | None = None,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    dry_run: bool = False,
    as_of_utc: str | None = None,
) -> dict[str, Any]:
    """Execute validate or sync mode deterministically without network calls."""
    if mode not in ("validate", "sync"):
        raise ValueError(f"Unsupported mode: {mode!r}")

    as_of_dt = parse_utc_timestamp(as_of_utc, field_name="as_of_utc") if as_of_utc else None

    if mode == "validate":
        target = source_path if source_path is not None else output_path
        if target.exists():
            raw_payload = _load_json_file(target)
        elif dry_run:
            raw_payload = build_deterministic_sample_records()
        else:
            raise FileNotFoundError(f"Sidecar file not found for validation: {target}")
        validated = validate_sidecar_payload(raw_payload, as_of_utc=as_of_dt)
        return {
            "status": "ok",
            "mode": "validate",
            "dry_run": dry_run,
            "offline_only": True,
            "source_license": ALLOWED_SOURCE_LICENSE,
            "record_count": len(validated),
            "target_path": str(target),
            "records": validated,
        }

    # mode == "sync"
    src = source_path if source_path is not None else DEFAULT_SOURCE_PATH
    if src.exists():
        raw_payload = _load_json_file(src)
    elif dry_run:
        raw_payload = build_deterministic_sample_records()
    else:
        raise FileNotFoundError(f"Local VGI/optical source file not found: {src}")

    validated = validate_sidecar_payload(raw_payload, as_of_utc=as_of_dt)
    output_envelope: dict[str, Any] = {
        "schema_version": "1.0.0",
        "source_license": ALLOWED_SOURCE_LICENSE,
        "offline_only": True,
        "record_count": len(validated),
        "records": validated,
    }

    wrote_file = False
    if not dry_run:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(output_envelope, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
        tmp_path = output_path.with_suffix(output_path.suffix + ".tmp")
        tmp_path.write_text(serialized, encoding="ascii")
        tmp_path.replace(output_path)
        wrote_file = True

    return {
        "status": "ok",
        "mode": "sync",
        "dry_run": dry_run,
        "wrote_file": wrote_file,
        "offline_only": True,
        "source_license": ALLOWED_SOURCE_LICENSE,
        "record_count": len(validated),
        "output_path": str(output_path),
        "payload": output_envelope,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for VGI/optical NBA sidecar validation and sync."""
    parser = argparse.ArgumentParser(
        description="Validate and sync local VGI/optical NBA sidecar data (offline-safe)."
    )
    parser.add_argument(
        "--mode",
        choices=("validate", "sync"),
        required=True,
        help="Operation mode: validate existing sidecar or sync local source to output.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Run validation/sync without writing files; falls back to deterministic "
            "sample if source is absent."
        ),
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Optional local JSON source path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help=f"Output JSON path (default: {DEFAULT_OUTPUT_PATH}).",
    )
    parser.add_argument(
        "--as-of-utc",
        type=str,
        default=None,
        help="Optional ISO-8601 UTC cutoff timestamp for bitemporal leak checks.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for offline-safe VGI/optical NBA sidecar validation and sync."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    try:
        result = run_sidecar(
            args.mode,
            source_path=args.source,
            output_path=args.output,
            dry_run=args.dry_run,
            as_of_utc=args.as_of_utc,
        )
    except FileNotFoundError as exc:
        err_payload = {
            "status": "error",
            "error_type": "FileNotFoundError",
            "message": str(exc),
        }
        print(json.dumps(err_payload, ensure_ascii=True), file=sys.stderr)
        return 1
    except SidecarValidationError as exc:
        err_payload = {
            "status": "error",
            "error_type": type(exc).__name__,
            "message": str(exc),
        }
        print(json.dumps(err_payload, ensure_ascii=True), file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
