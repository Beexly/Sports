#!/usr/bin/env python3
"""Helper for Google Workspace wave step verification (read-back proof).

Supports running read-back verification via the ``gws`` CLI (when available on
PATH) or validating saved Workspace read-back JSON snapshots by checking:
  1. Safe path containment, file existence, non-empty payload, mtime >= run_started_at
  2. Non-empty Workspace resource ID (matching expected ID if specified)
  3. Resource modifiedTime / updated / verified_at >= run_started_at
  4. Expected content substring assertions across extracted Workspace fields
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _common import (  # noqa: E402
    is_within_allowed_roots,
    parse_iso_utc_timestamp,
    read_json_utf8,
    to_posix_str,
    utc_now_floored,
    write_json_lf,
)

RESOURCE_ID_KEYS = (
    "resource_id",
    "id",
    "documentId",
    "spreadsheetId",
    "presentationId",
    "fileId",
    "threadId",
    "messageId",
    "eventId",
)

TIMESTAMP_KEYS = (
    "modifiedTime",
    "updated",
    "revision_time",
    "internalDateIso",
)


def _extract_first_str(obj: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for k in keys:
        v = obj.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    # Check nested "resource" or "result" envelope returned by gws CLI
    for sub_key in ("resource", "result", "data", "file", "document", "spreadsheet"):
        sub = obj.get(sub_key)
        if isinstance(sub, dict):
            for k in keys:
                v = sub.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()
    return None


def run_gws_readback(gws_args: list[str], save_snapshot_path: Path | None = None) -> dict[str, Any]:
    """Execute ``gws`` CLI read-back command and optionally persist a timestamped snapshot."""
    gws_bin = shutil.which("gws")
    if not gws_bin:
        return {
            "ok": False,
            "error": "gws CLI is not installed or not on PATH",
        }
    proc = subprocess.run(
        [gws_bin, *gws_args],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        return {
            "ok": False,
            "exit_code": proc.returncode,
            "error": (proc.stderr or proc.stdout or "gws command failed").strip()[:500],
        }
    try:
        parsed = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return {
            "ok": False,
            "error": f"gws stdout was not valid JSON: {exc}",
        }
    if not isinstance(parsed, dict):
        parsed = {"data": parsed}
    local_readback_at, _ = utc_now_floored()
    parsed.setdefault("local_readback_at", local_readback_at)
    if save_snapshot_path is not None:
        write_json_lf(save_snapshot_path, parsed)
    return {"ok": True, "snapshot": parsed}


def verify_workspace_snapshot(
    snapshot_path: Path,
    *,
    run_started_epoch: float,
    expected_resource_id: str | None = None,
    assertions: list[str] | None = None,
    allowed_roots: list[Path] | None = None,
) -> dict[str, Any]:
    """Validate a saved Google Workspace read-back JSON snapshot."""
    reasons: list[str] = []

    if allowed_roots and not is_within_allowed_roots(snapshot_path, allowed_roots):
        return {
            "verified": False,
            "resource_id": None,
            "modified_at": None,
            "reasons": [f"Workspace snapshot {to_posix_str(snapshot_path)} escapes allowed roots"],
        }

    if not snapshot_path.is_file():
        return {
            "verified": False,
            "resource_id": None,
            "modified_at": None,
            "reasons": [f"Workspace snapshot missing at {to_posix_str(snapshot_path)}"],
        }

    stat = snapshot_path.stat()
    if stat.st_size <= 0:
        reasons.append(f"Workspace snapshot {to_posix_str(snapshot_path)} is empty (0 bytes)")
    if stat.st_mtime < run_started_epoch:
        reasons.append(
            f"Workspace snapshot {to_posix_str(snapshot_path)} is stale "
            f"(mtime {stat.st_mtime:.6f} < run_started_at {run_started_epoch:.6f})"
        )

    try:
        payload = read_json_utf8(snapshot_path)
    except Exception as exc:
        return {
            "verified": False,
            "resource_id": None,
            "modified_at": None,
            "reasons": [*reasons, f"Invalid JSON in Workspace snapshot: {exc}"],
        }

    if not isinstance(payload, dict):
        return {
            "verified": False,
            "resource_id": None,
            "modified_at": None,
            "reasons": [*reasons, "Workspace snapshot root must be a JSON object"],
        }

    resource_id = _extract_first_str(payload, RESOURCE_ID_KEYS)
    if not resource_id:
        reasons.append(
            f"Workspace snapshot missing resource ID (expected one of {', '.join(RESOURCE_ID_KEYS)})"
        )
    elif expected_resource_id and resource_id != expected_resource_id.strip():
        reasons.append(
            f"Workspace resource_id mismatch: expected {expected_resource_id!r}, got {resource_id!r}"
        )

    ts_raw = _extract_first_str(payload, TIMESTAMP_KEYS)
    if not ts_raw:
        reasons.append(
            f"Workspace snapshot missing modification/read-back timestamp "
            f"(expected one of {', '.join(TIMESTAMP_KEYS)})"
        )
    else:
        try:
            ts_epoch = parse_iso_utc_timestamp(ts_raw)
            if ts_epoch < run_started_epoch:
                reasons.append(
                    f"Workspace resource timestamp {ts_raw!r} precedes run_started_at"
                )
        except ValueError as exc:
            reasons.append(f"Invalid Workspace timestamp {ts_raw!r}: {exc}")

    if assertions:
        serialized = json.dumps(payload, ensure_ascii=False)
        for expected_sub in assertions:
            if expected_sub and expected_sub not in serialized:
                reasons.append(
                    f"Workspace snapshot missing expected content assertion: {expected_sub!r}"
                )

    return {
        "verified": len(reasons) == 0,
        "resource_id": resource_id,
        "modified_at": ts_raw,
        "reasons": reasons,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify Google Workspace step evidence via gws CLI read-back or saved JSON snapshot."
    )
    parser.add_argument("--snapshot", required=True, help="Path to saved (or output) Workspace JSON snapshot.")
    parser.add_argument(
        "--run-started-at",
        required=True,
        help="ISO8601 UTC run_started_at timestamp from run-lock.json.",
    )
    parser.add_argument("--expected-id", help="Expected Google Workspace resource ID.")
    parser.add_argument(
        "--assert-contains",
        action="append",
        default=[],
        help="Expected substring assertion in Workspace read-back JSON (repeatable).",
    )
    parser.add_argument(
        "--gws-args",
        nargs=argparse.REMAINDER,
        help="Optional gws CLI arguments to execute live read-back into --snapshot before verifying.",
    )
    args = parser.parse_args(argv)

    snap_path = Path(args.snapshot).resolve()
    try:
        started_epoch = parse_iso_utc_timestamp(args.run_started_at)
    except ValueError as exc:
        print(json.dumps({"verified": False, "reasons": [f"Invalid --run-started-at: {exc}"]}))
        return 2

    if args.gws_args:
        gws_res = run_gws_readback(args.gws_args, save_snapshot_path=snap_path)
        if not gws_res.get("ok"):
            print(json.dumps({"verified": False, "reasons": [str(gws_res.get("error"))]}))
            return 2

    verdict = verify_workspace_snapshot(
        snap_path,
        run_started_epoch=started_epoch,
        expected_resource_id=args.expected_id,
        assertions=args.assert_contains,
    )
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["verified"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
