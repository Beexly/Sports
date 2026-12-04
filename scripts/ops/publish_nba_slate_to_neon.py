#!/usr/bin/env python3
"""
scripts/ops/publish_nba_slate_to_neon.py

Publishes today's sealed NBA slate packet (workflow summary, game dossiers,
Stage-0 truth, and DraftKings DFS receipt) into Neon PostgreSQL
("nba_sealed_slate_packets").

Doctrines enforced:
  - Neon sleep window (08:30-12:30 UTC): strictly skip DB writes.
  - Fail-closed TIER_B gate: readinessTier =
    "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING",
    publishOfficialPicksAllowed = false, paperLedgerOnly = true.
  - Graceful no-op when DATABASE_URL is unset or psycopg is unavailable.
  - Pure 7-bit ASCII ONLY.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_ENGINE_NBA_DIR = REPO_ROOT / "data" / "engine" / "nba"
DATA_NBA_DIR = REPO_ROOT / "data" / "nba"

TIER_B_LABEL = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
WINDOW_SLOT = "daily_slate"
LOCK_VERSION = "v1"
NEON_SLEEP_START_UTC_HM = 830
NEON_SLEEP_END_UTC_HM = 1230


def is_neon_sleep_window(now_utc: Optional[datetime] = None) -> bool:
    ref = now_utc or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    else:
        ref = ref.astimezone(timezone.utc)
    hm = ref.hour * 100 + ref.minute
    return NEON_SLEEP_START_UTC_HM <= hm < NEON_SLEEP_END_UTC_HM


def _connect_neon(database_url: Optional[str] = None) -> Tuple[Any, Optional[str]]:
    db_url = (
        database_url if database_url is not None else os.environ.get("DATABASE_URL", "")
    ).strip()
    if not db_url:
        return None, "DATABASE_URL_UNSET"
    try:
        import psycopg  # type: ignore[import-not-found]

        return psycopg.connect(db_url, connect_timeout=10), None
    except ImportError as imp_exc:
        _ = imp_exc
    try:
        import psycopg2  # type: ignore[import-not-found]

        return psycopg2.connect(db_url, connect_timeout=10), None
    except ImportError:
        return None, "PSYCOPG_UNAVAILABLE"
    except Exception as exc:
        return None, f"NEON_CONNECT_ERROR:{type(exc).__name__}"


def _read_json_optional(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _run_local_refresh(slate_date_override: Optional[str]) -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from scripts.ops.nba_connected_game_workflow import main as wf_main
    from intelligence.nba.dfs.nba_dk_classic_and_showdown_optimizer import main as dfs_main

    wf_args = ["--date", slate_date_override] if slate_date_override else []
    wf_rc = wf_main(wf_args)
    if wf_rc != 0:
        raise RuntimeError(f"nba_connected_game_workflow exited with {wf_rc}")
    orig_argv = sys.argv[:]
    try:
        sys.argv = [orig_argv[0]]
        dfs_rc = dfs_main()
    finally:
        sys.argv = orig_argv
    if dfs_rc != 0:
        raise RuntimeError(f"nba_dk_classic_and_showdown_optimizer exited with {dfs_rc}")


def _load_dossiers(
    summary: Optional[Dict[str, Any]],
    slate_date: str,
) -> List[Dict[str, Any]]:
    dossiers: List[Dict[str, Any]] = []
    seen_paths: set[Path] = set()

    if summary and isinstance(summary.get("games"), list):
        for game in summary["games"]:
            if not isinstance(game, dict):
                continue
            rel = game.get("dossier_rel_path")
            if not isinstance(rel, str) or not rel.strip():
                continue
            candidate = (REPO_ROOT / rel).resolve()
            if candidate in seen_paths:
                continue
            doc = _read_json_optional(candidate)
            if doc is not None:
                seen_paths.add(candidate)
                dossiers.append(doc)

    if DATA_ENGINE_NBA_DIR.exists():
        pattern = f"nba_workflow_dossier_{slate_date}_*.json"
        for fp in sorted(DATA_ENGINE_NBA_DIR.glob(pattern)):
            resolved = fp.resolve()
            if resolved in seen_paths:
                continue
            doc = _read_json_optional(resolved)
            if doc is not None:
                seen_paths.add(resolved)
                dossiers.append(doc)

    return dossiers


def _resolve_slate_date(
    explicit_date: Optional[str],
    summary: Optional[Dict[str, Any]],
    stage0: Optional[Dict[str, Any]],
    now_utc: datetime,
) -> str:
    if explicit_date and explicit_date.strip():
        return explicit_date.strip()[:10]
    if summary and isinstance(summary.get("slate_date"), str) and summary["slate_date"].strip():
        return summary["slate_date"].strip()[:10]
    if stage0 and isinstance(stage0.get("slate_date"), str) and stage0["slate_date"].strip():
        return stage0["slate_date"].strip()[:10]
    return (now_utc - timedelta(hours=5)).strftime("%Y-%m-%d")


def _compute_sha256(payload_json: Dict[str, Any], dfs_json: Dict[str, Any]) -> str:
    canonical = json.dumps(
        {"payloadJson": payload_json, "dfsJson": dfs_json},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def upload_nba_slate_r2_mirror(
    bundle_payload: Dict[str, Any],
    *,
    slate_date: str,
    packet_id: Optional[str] = None,
    dry_run: bool = False,
    r2_client: Any = None,
) -> Dict[str, Any]:
    """Upload compact NBA slate bundle to Cloudflare R2 when configured."""
    endpoint = os.environ.get("R2_ENDPOINT_URL", "").strip()
    access_key = os.environ.get("R2_ACCESS_KEY_ID", "").strip()
    secret_key = os.environ.get("R2_SECRET_ACCESS_KEY", "").strip()
    bucket = os.environ.get("R2_BUCKET", "").strip()

    if not (endpoint and access_key and secret_key and bucket):
        return {"uploaded": False, "reason": "r2_unconfigured"}

    resolved_packet_id = packet_id or f"nba_daily_{slate_date}_{LOCK_VERSION}"
    keys = ["nba_active_slate_bundle.json", f"{resolved_packet_id}.json"]
    body = json.dumps(
        bundle_payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")

    if dry_run:
        return {
            "uploaded": False,
            "reason": "dry_run",
            "dry_run": True,
            "bucket": bucket,
            "keys": keys,
            "bytes": len(body),
        }

    client = r2_client
    if client is None:
        try:
            import boto3  # type: ignore[import-not-found]
        except ImportError:
            return {"uploaded": False, "reason": "r2_unconfigured"}
        client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name="auto",
        )

    try:
        for key in keys:
            client.put_object(
                Bucket=bucket,
                Key=key,
                Body=body,
                ContentType="application/json",
            )
    except Exception as exc:
        return {
            "uploaded": False,
            "reason": f"r2_upload_error:{type(exc).__name__}",
        }

    return {
        "uploaded": True,
        "bucket": bucket,
        "keys": keys,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
    }


def publish_slate_packet(
    *,
    refresh_local: bool = False,
    dry_run: bool = False,
    slate_date_override: Optional[str] = None,
    database_url: Optional[str] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    ref_utc = now_utc or datetime.now(timezone.utc)
    if ref_utc.tzinfo is None:
        ref_utc = ref_utc.replace(tzinfo=timezone.utc)

    if refresh_local:
        _run_local_refresh(slate_date_override)

    summary = _read_json_optional(
        DATA_ENGINE_NBA_DIR / "nba_connected_workflow_latest_summary.json"
    )
    stage0 = _read_json_optional(DATA_NBA_DIR / "stage0_truth_latest.json")
    slate_date = _resolve_slate_date(slate_date_override, summary, stage0, ref_utc)
    if stage0 is None:
        stage0 = _read_json_optional(DATA_NBA_DIR / f"stage0_truth_{slate_date}.json")

    dossiers = _load_dossiers(summary, slate_date)
    dk_dfs = _read_json_optional(DATA_NBA_DIR / "nba_dk_dfs_verification_receipt.json")

    payload_json: Dict[str, Any] = {
        "summary": summary,
        "dossiers": dossiers,
        "stage0": stage0,
    }
    dfs_json: Dict[str, Any] = {
        "dk_dfs": dk_dfs,
    }
    sha256_receipt = _compute_sha256(payload_json, dfs_json)
    stage0_sha256 = None
    if isinstance(summary, dict) and isinstance(summary.get("stage0_receipt_sha256"), str):
        stage0_sha256 = summary["stage0_receipt_sha256"][:64]
    elif isinstance(stage0, dict) and isinstance(stage0.get("receipt_sha256"), str):
        stage0_sha256 = stage0["receipt_sha256"][:64]

    packet_id = f"nba_daily_{slate_date}_{LOCK_VERSION}"
    sleep_active = is_neon_sleep_window(ref_utc)
    r2_bundle: Dict[str, Any] = {
        "packet_id": packet_id,
        "slate_date": slate_date,
        "window_slot": WINDOW_SLOT,
        "lock_version": LOCK_VERSION,
        "readiness_tier": TIER_B_LABEL,
        "publish_official_picks_allowed": False,
        "paper_ledger_only": True,
        "sha256_receipt": sha256_receipt,
        "stage0_receipt_sha256": stage0_sha256,
        "dossiers_count": len(dossiers),
        "summary": summary,
        "dk_dfs": dk_dfs,
    }
    r2_mirror = upload_nba_slate_r2_mirror(
        r2_bundle,
        slate_date=slate_date,
        packet_id=packet_id,
        dry_run=dry_run,
    )

    result: Dict[str, Any] = {
        "ok": True,
        "packet_id": packet_id,
        "slate_date": slate_date,
        "window_slot": WINDOW_SLOT,
        "lock_version": LOCK_VERSION,
        "readiness_tier": TIER_B_LABEL,
        "publish_official_picks_allowed": False,
        "paper_ledger_only": True,
        "sha256_receipt": sha256_receipt,
        "dossiers_count": len(dossiers),
        "has_summary": summary is not None,
        "has_stage0": stage0 is not None,
        "has_dk_dfs": dk_dfs is not None,
        "dry_run": dry_run,
        "sleep_window_active": sleep_active,
        "persisted": False,
        "skipped_reason": None,
        "r2_mirror": r2_mirror,
    }

    if dry_run:
        result["skipped_reason"] = "DRY_RUN"
        return result

    if sleep_active:
        result["skipped_reason"] = "NEON_SLEEP_WINDOW"
        return result

    conn, err = _connect_neon(database_url=database_url)
    if conn is None:
        result["skipped_reason"] = err or "NEON_UNAVAILABLE"
        return result

    upsert_sql = """
    INSERT INTO "nba_sealed_slate_packets" (
        "id",
        "slateDate",
        "windowSlot",
        "lockVersion",
        "status",
        "readinessTier",
        "publishOfficialPicksAllowed",
        "paperLedgerOnly",
        "payloadJson",
        "dfsJson",
        "sha256Receipt",
        "stage0ReceiptSha256",
        "sealedAt",
        "createdAt",
        "updatedAt"
    ) VALUES (
        %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, NOW(), NOW(), NOW()
    )
    ON CONFLICT ("slateDate", "windowSlot", "lockVersion") DO UPDATE SET
        "status" = EXCLUDED."status",
        "readinessTier" = EXCLUDED."readinessTier",
        "publishOfficialPicksAllowed" = EXCLUDED."publishOfficialPicksAllowed",
        "paperLedgerOnly" = EXCLUDED."paperLedgerOnly",
        "payloadJson" = EXCLUDED."payloadJson",
        "dfsJson" = EXCLUDED."dfsJson",
        "sha256Receipt" = EXCLUDED."sha256Receipt",
        "stage0ReceiptSha256" = EXCLUDED."stage0ReceiptSha256",
        "sealedAt" = NOW(),
        "updatedAt" = NOW()
    """
    payload_str = json.dumps(payload_json, separators=(",", ":"), ensure_ascii=True)
    dfs_str = json.dumps(dfs_json, separators=(",", ":"), ensure_ascii=True)

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    upsert_sql,
                    (
                        packet_id,
                        slate_date,
                        WINDOW_SLOT,
                        LOCK_VERSION,
                        "SEALED",
                        TIER_B_LABEL,
                        False,
                        True,
                        payload_str,
                        dfs_str,
                        sha256_receipt,
                        stage0_sha256,
                    ),
                )
        result["persisted"] = True
    finally:
        conn.close()

    return result


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Publish today's sealed NBA slate packet to Neon PostgreSQL."
    )
    parser.add_argument(
        "--refresh-local",
        action="store_true",
        help="Run nba_connected_game_workflow.py and nba_dk_classic_and_showdown_optimizer.py first.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build and hash the packet without writing to Neon.",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Optional slate date override (YYYY-MM-DD).",
    )
    args = parser.parse_args(argv)

    summary = publish_slate_packet(
        refresh_local=args.refresh_local,
        dry_run=args.dry_run,
        slate_date_override=args.date,
    )
    print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
