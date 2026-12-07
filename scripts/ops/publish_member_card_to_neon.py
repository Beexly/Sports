#!/usr/bin/env python3
"""
scripts/ops/publish_member_card_to_neon.py

Builds a salted Merkle v2 commitment + Neon member packet (`NbaSealedSlatePacket`
id="member_sniper_card_v1_latest") so paid Sniper 5 / member card JSONs no longer
need to live inside the git repository when Beexly/Sports flips private.

Doctrines enforced:
  - Neon sleep window (08:30-12:30 UTC / 02:30-06:30 America/Chicago): skip DB writes.
  - Salted Merkle v2: public receipt has ZERO selections, ZERO salts, ZERO canonicalPayload.
  - Pure 7-bit ASCII ONLY.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.verification.salted_merkle import (  # noqa: E402
    build_public_salted_commitment,
    generate_leaf_salt_hex,
    resolve_pick_id,
)

NEON_MEMBER_CARD_PACKET_ID = "member_sniper_card_v1_latest"
WINDOW_SLOT = "MEMBER_SNIPER_CARD"
LOCK_VERSION = "v2-salted-merkle"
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
    except ImportError:
        pass
    try:
        import psycopg2  # type: ignore[import-not-found]

        return psycopg2.connect(db_url, connect_timeout=10), None
    except ImportError:
        return None, "PSYCOPG_UNAVAILABLE"
    except Exception as exc:
        return None, f"NEON_CONNECT_ERROR:{type(exc).__name__}"


def load_active_card_source(
    repo_root: Path = REPO_ROOT,
    manifest_relpath: str = "data/published/active_member_delivery_manifest.json",
    card_path: Optional[Path] = None,
) -> Dict[str, Any]:
    manifest: Dict[str, Any] = {}
    manifest_file = repo_root / manifest_relpath
    if manifest_file.is_file():
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))

    target_card = card_path
    if target_card is None:
        rel = str(manifest.get("calibrated_card_relpath") or "").strip()
        if not rel:
            raise FileNotFoundError("Missing calibrated_card_relpath in manifest and no --card-path provided.")
        target_card = repo_root / rel

    card_doc = json.loads(target_card.read_text(encoding="utf-8"))
    if not isinstance(card_doc, dict):
        raise ValueError("Calibrated sniper card JSON must be an object.")
    return {"manifest": manifest, "card": card_doc}


def build_member_neon_packet(
    *,
    plays: Sequence[Mapping[str, Any]],
    slate_key: str,
    frozen_at_utc: str,
    season: Optional[int] = None,
    week: Optional[int] = None,
    sgp_constructions: Sequence[Mapping[str, Any]] = (),
    cross_game_parlays: Sequence[Mapping[str, Any]] = (),
    props_360_summary: Optional[Mapping[str, Any]] = None,
    salts: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    resolved_salts: Dict[str, str] = {}
    for idx, play in enumerate(plays):
        pid = resolve_pick_id(play, fallback_idx=idx, slate_key=slate_key)
        resolved_salts[pid] = (
            str(salts[pid]).strip().lower()
            if salts and pid in salts
            else generate_leaf_salt_hex(16)
        )

    commitment = build_public_salted_commitment(
        plays,
        resolved_salts,
        frozen_at_utc=frozen_at_utc,
        slate_key=slate_key,
    )

    payload_json = {
        "schema": "gse.member_sniper_neon_packet.v2",
        "slate_key": slate_key,
        "season": season,
        "week": week,
        "frozen_at_utc": frozen_at_utc,
        "sniper_card": [dict(p) for p in plays],
        "sgp_constructions": [dict(p) for p in sgp_constructions],
        "cross_game_parlays": [dict(p) for p in cross_game_parlays],
        "props_360_summary": dict(props_360_summary) if props_360_summary else None,
        "salts": resolved_salts,
        "commitment": commitment,
    }
    sha256_receipt = hashlib.sha256(
        json.dumps(payload_json, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "id": NEON_MEMBER_CARD_PACKET_ID,
        "slate_date": frozen_at_utc[:10],
        "window_slot": WINDOW_SLOT,
        "lock_version": LOCK_VERSION,
        "sha256_receipt": sha256_receipt,
        "public_commitment": commitment,
        "payload_json": payload_json,
    }


def publish_member_card_to_neon(
    packet: Mapping[str, Any],
    *,
    now_utc: Optional[datetime] = None,
    database_url: Optional[str] = None,
    force_sleep_override: bool = False,
    dry_run: bool = False,
    upload_cloud: bool = False,
) -> Dict[str, Any]:
    ref_now = now_utc or datetime.now(timezone.utc)
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=timezone.utc)
    else:
        ref_now = ref_now.astimezone(timezone.utc)

    commitment = packet["public_commitment"]
    result: Dict[str, Any] = {
        "ok": True,
        "id": str(packet["id"]),
        "schema": commitment["schema"],
        "merkle_root": commitment["merkle_root"],
        "committed_count": commitment["committed_count"],
        "sha256_receipt": packet["sha256_receipt"],
        "persisted": False,
    }

    if dry_run:
        result["skipped_reason"] = "DRY_RUN"
        return result

    if is_neon_sleep_window(ref_now) and not force_sleep_override:
        result["skipped_reason"] = "NEON_SLEEP_WINDOW_0830_1230_UTC"
        return result

    if upload_cloud:
        try:
            from scripts.ops.gse_cloud_artifact_bus import publish_artifact_to_cloud

            tmp_receipt = REPO_ROOT / "data" / "published" / "active_member_commitment_v2.json"
            tmp_receipt.parent.mkdir(parents=True, exist_ok=True)
            tmp_receipt.write_text(json.dumps(commitment, indent=2) + "\n", encoding="ascii")
            result["cloud_bus"] = publish_artifact_to_cloud(
                tmp_receipt,
                "active_member_commitment_v2.json",
            )
        except Exception as exc:
            result["cloud_bus"] = {"ok": False, "error": f"{type(exc).__name__}:{exc}"}

    conn, conn_err = _connect_neon(database_url=database_url)
    if conn is None:
        result["skipped_reason"] = conn_err or "NEON_UNAVAILABLE"
        return result

    payload_text = json.dumps(packet["payload_json"], separators=(",", ":"), default=str)
    receipt_text = json.dumps(commitment, separators=(",", ":"), default=str)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO "nba_sealed_slate_packets" (
                    "id", "slateDate", "windowSlot", "lockVersion",
                    "status", "readinessTier", "publishOfficialPicksAllowed", "paperLedgerOnly",
                    "payloadJson", "proseJson", "dfsJson",
                    "sha256Receipt", "stage0ReceiptSha256", "governedSignature", "r2ObjectKey",
                    "sealedAt", "createdAt", "updatedAt"
                ) VALUES (
                    %s, %s, %s, %s,
                    'SEALED', %s, %s, %s,
                    %s::jsonb, %s::jsonb, NULL,
                    %s, %s, %s, NULL,
                    %s, %s, %s
                )
                ON CONFLICT ("id") DO UPDATE SET
                    "slateDate" = EXCLUDED."slateDate",
                    "windowSlot" = EXCLUDED."windowSlot",
                    "lockVersion" = EXCLUDED."lockVersion",
                    "status" = EXCLUDED."status",
                    "readinessTier" = EXCLUDED."readinessTier",
                    "publishOfficialPicksAllowed" = EXCLUDED."publishOfficialPicksAllowed",
                    "paperLedgerOnly" = EXCLUDED."paperLedgerOnly",
                    "payloadJson" = EXCLUDED."payloadJson",
                    "proseJson" = EXCLUDED."proseJson",
                    "sha256Receipt" = EXCLUDED."sha256Receipt",
                    "stage0ReceiptSha256" = EXCLUDED."stage0ReceiptSha256",
                    "governedSignature" = EXCLUDED."governedSignature",
                    "sealedAt" = EXCLUDED."sealedAt",
                    "updatedAt" = EXCLUDED."updatedAt"
                """,
                (
                    str(packet["id"]),
                    str(packet["slate_date"]),
                    WINDOW_SLOT,
                    LOCK_VERSION,
                    "TIER_A_MEMBER_SALTED_MERKLE_V2",
                    True,
                    False,
                    payload_text,
                    receipt_text,
                    str(packet["sha256_receipt"]),
                    str(commitment["merkle_root"]),
                    f"merkle-v2:{commitment['merkle_root']}",
                    ref_now,
                    ref_now,
                    ref_now,
                ),
            )
        conn.commit()
        result["persisted"] = True
        result["sealed_at"] = ref_now.isoformat()
        return result
    except Exception as exc:
        try:
            conn.rollback()
        except Exception:
            pass
        result["skipped_reason"] = f"NEON_WRITE_ERROR:{type(exc).__name__}"
        return result
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build salted Merkle v2 commitment and publish member sniper card to Neon."
    )
    parser.add_argument("--card-path", type=Path, default=None, help="Optional explicit calibrated card JSON path")
    parser.add_argument("--frozen-at-utc", default=None, help="Override UTC seal timestamp (must precede all kickoffs)")
    parser.add_argument("--write-public-commitment", type=Path, default=None, help="Optional path to write public salted commitment receipt JSON")
    parser.add_argument("--dry-run", action="store_true", help="Build commitment and verify without DB writes")
    parser.add_argument("--upload-cloud", action="store_true", help="Mirror public commitment v2 to cloud artifact bus")
    parser.add_argument("--force-sleep-override", action="store_true", help="Override 08:30-12:30 UTC Neon sleep window guard")
    args = parser.parse_args(argv)

    loaded = load_active_card_source(card_path=args.card_path)
    manifest = loaded["manifest"]
    card = loaded["card"]

    plays = card.get("sniper_card") or []
    slate_key = str(card.get("slate_key") or manifest.get("slate_key") or "nfl_sniper_card")
    frozen_at = str(
        args.frozen_at_utc
        or card.get("generated_at_utc")
        or manifest.get("updated_at_utc")
        or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    season = card.get("season") or manifest.get("season")
    week = card.get("week") or manifest.get("week")

    packet = build_member_neon_packet(
        plays=plays,
        slate_key=slate_key,
        frozen_at_utc=frozen_at,
        season=int(season) if season is not None else None,
        week=int(week) if week is not None else None,
        sgp_constructions=card.get("sgp_constructions") or [],
        cross_game_parlays=card.get("cross_game_parlays") or [],
        props_360_summary=card.get("props_360_summary"),
    )
    if args.write_public_commitment is not None:
        args.write_public_commitment.parent.mkdir(parents=True, exist_ok=True)
        args.write_public_commitment.write_text(
            json.dumps(packet["public_commitment"], indent=2) + "\n",
            encoding="ascii",
        )

    res = publish_member_card_to_neon(
        packet,
        force_sleep_override=bool(args.force_sleep_override),
        dry_run=bool(args.dry_run),
        upload_cloud=bool(args.upload_cloud),
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
