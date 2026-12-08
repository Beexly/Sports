#!/usr/bin/env python3
"""
scripts/ops/publish_founder_command_brief_to_neon.py

Builds and publishes the Founder Daily Command Brief (`founder_daily_command_brief_v1_latest`,
windowSlot=`FOUNDER_COMMAND_BRIEF`, lockVersion=`v1`) into Neon PostgreSQL (`nba_sealed_slate_packets`).

Aggregates all 6 autonomous NFL + NBA pipelines plus Film Room & RL autopsy highlights:
  1. NFL Member Sniper Card (`member_sniper_card_v1_latest`)
  2. NFL Public Stage-5 Gate (`nfl_public_sniper_gate_v1_latest`)
  3. NFL DraftKings Pool & Top 5 Showdown Lineups (`nfl_active_dfs_pool_v1_latest`)
  4. NFL Live Schedule & 32-Team Standings (`nfl_live_schedule_standings_v1_latest`)
  5. NBA Daily Slate & Tier-B Paper Card (`windowSlot = 'daily_slate'`)
  6. PrizePicks & Underdog +EV Scanner (`ev_board_v1_latest`)

Enforces the 08:30-12:30 UTC Neon sleep window and pure 7-bit ASCII.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.publish_member_card_to_neon import (
    NEON_MEMBER_CARD_PACKET_ID,
    _connect_neon,
    is_neon_sleep_window,
)
from scripts.ops.publish_nfl_slate_to_neon import (
    NFL_ACTIVE_DFS_POOL_ID,
    NFL_LIVE_SCHED_STANDINGS_ID,
    NFL_PUBLIC_SNIPER_GATE_ID,
    _sha256_ascii,
    _upsert_nba_sealed_singleton,
    solve_showdown_top5_lineups,
)

LOGGER = logging.getLogger(__name__)
ET_TZ = ZoneInfo("America/New_York")

FOUNDER_COMMAND_BRIEF_PACKET_ID = "founder_daily_command_brief_v1_latest"
FOUNDER_COMMAND_BRIEF_WINDOW_SLOT = "FOUNDER_COMMAND_BRIEF"
FOUNDER_COMMAND_BRIEF_LOCK_VERSION = "v1"


def _read_json_optional(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else None
    except Exception as exc:
        LOGGER.warning("Optional JSON load failed (%s): %s", path, exc)
        return None


def _load_local_fallbacks(repo_root: Path) -> Dict[str, Any]:
    manifest = _read_json_optional(repo_root / "data" / "published" / "active_member_delivery_manifest.json") or {}
    rel_card = str(manifest.get("calibrated_card_relpath") or "").strip()
    calibrated_card = _read_json_optional(repo_root / rel_card) if rel_card else None
    public_gate = _read_json_optional(repo_root / "data" / "published" / "active_sniper_card.json")
    dfs_pool = _read_json_optional(repo_root / "apps" / "web" / "lib" / "fantasy" / "active-dk-nfl-pool.json")
    nba_summary = _read_json_optional(repo_root / "data" / "engine" / "nba" / "nba_connected_workflow_latest_summary.json")
    nba_dfs = _read_json_optional(repo_root / "data" / "nba" / "nba_dk_dfs_verification_receipt.json")
    ev_board = _read_json_optional(repo_root / "data" / "ev" / "live_ev_board.json")
    nfl_film = _read_json_optional(repo_root / "data" / "engine" / "snap_film_room_2026_w1_w13_master.json")
    nba_film = _read_json_optional(repo_root / "data" / "engine" / "nba" / "nba_contextual_film_room_2026_27_master.json")
    return {
        "manifest": manifest,
        "calibrated_card": calibrated_card,
        "public_gate": public_gate,
        "dfs_pool": dfs_pool,
        "nba_summary": nba_summary,
        "nba_dfs": nba_dfs,
        "ev_board": ev_board,
        "nfl_film": nfl_film,
        "nba_film": nba_film,
    }


def _fetch_neon_packets_snapshot(conn: Any) -> Dict[str, Dict[str, Any]]:
    packets: Dict[str, Dict[str, Any]] = {}
    singleton_ids = (
        NEON_MEMBER_CARD_PACKET_ID,
        NFL_PUBLIC_GATE_ID := NFL_PUBLIC_SNIPER_GATE_ID,
        NFL_ACTIVE_DFS_POOL_ID,
        NFL_LIVE_SCHED_STANDINGS_ID,
        "ev_board_v1_latest",
    )
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT "id", "slateDate", "windowSlot", "readinessTier", "publishOfficialPicksAllowed",
                   "payloadJson", "dfsJson", "sealedAt"
            FROM "nba_sealed_slate_packets"
            WHERE "id" = ANY(%s)
            """,
            (list(singleton_ids),),
        )
        for row in cur.fetchall():
            pid, sdate, wslot, tier, pub_allowed, pjson, djson, sealed_at = row
            packets[str(pid)] = {
                "slateDate": sdate,
                "windowSlot": wslot,
                "readinessTier": tier,
                "publishOfficialPicksAllowed": bool(pub_allowed),
                "payloadJson": pjson if isinstance(pjson, dict) else {},
                "dfsJson": djson if isinstance(djson, dict) else {},
                "sealedAt": sealed_at.isoformat() if hasattr(sealed_at, "isoformat") else None,
            }

        cur.execute(
            """
            SELECT "id", "slateDate", "windowSlot", "readinessTier", "publishOfficialPicksAllowed",
                   "payloadJson", "dfsJson", "sealedAt"
            FROM "nba_sealed_slate_packets"
            WHERE "windowSlot" IN ('DAILY_MORNING', 'daily_slate')
            ORDER BY "slateDate" DESC, "sealedAt" DESC
            LIMIT 1
            """
        )
        nba_row = cur.fetchone()
        if nba_row:
            _, sdate, wslot, tier, pub_allowed, pjson, djson, sealed_at = nba_row
            packets["nba_daily_latest"] = {
                "slateDate": sdate,
                "windowSlot": wslot,
                "readinessTier": tier,
                "publishOfficialPicksAllowed": bool(pub_allowed),
                "payloadJson": pjson if isinstance(pjson, dict) else {},
                "dfsJson": djson if isinstance(djson, dict) else {},
                "sealedAt": sealed_at.isoformat() if hasattr(sealed_at, "isoformat") else None,
            }
    return packets


def build_founder_command_brief(
    *,
    repo_root: Path = REPO_ROOT,
    neon_packets: Optional[Mapping[str, Mapping[str, Any]]] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    ref_utc = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    now_iso = ref_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    local = _load_local_fallbacks(repo_root)
    pkts = neon_packets or {}

    member_pkt = pkts.get(NEON_MEMBER_CARD_PACKET_ID) or {}
    gate_pkt = pkts.get(NFL_PUBLIC_SNIPER_GATE_ID) or {}
    dfs_pkt = pkts.get(NFL_ACTIVE_DFS_POOL_ID) or {}
    sched_pkt = pkts.get(NFL_LIVE_SCHED_STANDINGS_ID) or {}
    nba_pkt = pkts.get("nba_daily_latest") or {}
    ev_pkt = pkts.get("ev_board_v1_latest") or {}

    member_payload = member_pkt.get("payloadJson") or local["calibrated_card"] or {}
    gate_payload = gate_pkt.get("payloadJson") or local["public_gate"] or {}
    dfs_payload = dfs_pkt.get("dfsJson") or local["dfs_pool"] or {}
    sched_payload = sched_pkt.get("payloadJson") or {}
    nba_payload = nba_pkt.get("payloadJson") or {"summary": local["nba_summary"]}
    ev_payload = ev_pkt.get("payloadJson") or local["ev_board"] or {}

    nfl_plays = list(member_payload.get("sniper_card") or [])
    nfl_sgps = list(member_payload.get("sgp_constructions") or [])
    nfl_parlays = list(member_payload.get("cross_game_parlays") or [])
    gate_plays = list(gate_payload.get("plays") or [])

    showdown_lineups = list(dfs_payload.get("showdownLineups") or [])
    if not showdown_lineups and dfs_payload.get("players"):
        sd_dgs = [int(s["draftGroupId"]) for s in (dfs_payload.get("slates") or []) if "Showdown" in str(s.get("gameType") or "")]
        if sd_dgs:
            showdown_lineups = solve_showdown_top5_lineups(dfs_payload.get("players") or [], draft_group_id=sd_dgs[-1])

    nba_summary = (nba_payload.get("summary") or {}) if isinstance(nba_payload, Mapping) else {}
    nba_stage5 = (nba_summary.get("stage5_slate_selection") or {}) if isinstance(nba_summary, Mapping) else {}
    nba_plays = list(nba_stage5.get("selected_paper_plays") or [])
    nba_dfs_json = nba_pkt.get("dfsJson") or {"dk_dfs": local["nba_dfs"]}
    nba_dk_lineups_cnt = len(((nba_dfs_json.get("dk_dfs") or {}).get("top_lineups")) or []) if isinstance(nba_dfs_json, Mapping) else 0

    ev_edges = sorted(
        [e for e in (ev_payload.get("edges") or []) if isinstance(e, Mapping) and float(e.get("ev_5flex_pct") or 0.0) >= 3.0],
        key=lambda x: -float(x.get("ev_5flex_pct") or 0.0),
    )[:12]

    sched_games = list(sched_payload.get("games") or [])
    if not sched_games and isinstance(dfs_payload, Mapping):
        sched_games = list(dfs_payload.get("games") or [])

    nfl_film = local["nfl_film"] or {}
    nba_film = local["nba_film"] or {}
    highlights: List[str] = []
    if nfl_film:
        dist = nfl_film.get("season_distortion_totals") or {}
        highlights.append(
            f"NFL Film Room audited {nfl_film.get('total_completed_games', 0)} games / "
            f"{nfl_film.get('total_plays_analyzed', 0)} snaps "
            f"({dist.get('dpi_hidden_count', 0)} DPI-hidden plays, {dist.get('wiped_explosives_count', 0)} wiped explosives)."
        )
    if nba_film:
        sig = nba_film.get("rl_policy_signals") or {}
        highlights.append(
            f"NBA Film Room audited {nba_film.get('total_completed_games', 0)} games "
            f"(blowout starter min delta: {sig.get('blowout_starter_minutes_delta', 0)}, "
            f"early foul-trouble delta: {sig.get('early_foul_trouble_starter_minutes_delta', 0)})."
        )

    heartbeats = [
        {
            "key": "nfl_member_sniper",
            "label": "NFL Member Sniper Card",
            "status": "OK" if nfl_plays else "MISSING",
            "updatedAtUtc": member_pkt.get("sealedAt") or member_payload.get("generated_at_utc"),
            "itemCount": len(nfl_plays),
            "detail": f"{len(nfl_plays)} member Sniper plays" if nfl_plays else "No active plays",
        },
        {
            "key": "nfl_public_gate",
            "label": "NFL Public Stage-5 Gate",
            "status": "OK" if gate_payload else "MISSING",
            "updatedAtUtc": gate_pkt.get("sealedAt") or gate_payload.get("generated_at_utc"),
            "itemCount": len(gate_plays),
            "detail": f"{len(gate_plays)} public gate records",
        },
        {
            "key": "nfl_dfs_pool",
            "label": "NFL DraftKings Pool & Lineups",
            "status": "OK" if dfs_payload.get("players") else "MISSING",
            "updatedAtUtc": dfs_pkt.get("sealedAt") or dfs_payload.get("generatedUtc"),
            "itemCount": len(showdown_lineups),
            "detail": f"Week {dfs_payload.get('week', '?')} ({len(showdown_lineups)} Showdown lineups)",
        },
        {
            "key": "nfl_schedule_standings",
            "label": "NFL Schedule & 32-Team Standings",
            "status": "OK" if sched_games else "MISSING",
            "updatedAtUtc": sched_pkt.get("sealedAt") or sched_payload.get("generatedAtUtc"),
            "itemCount": len(sched_games),
            "detail": f"Week {sched_payload.get('activeWeek', dfs_payload.get('week', '?'))} ({len(sched_games)} games)",
        },
        {
            "key": "nba_daily_slate",
            "label": "NBA Daily Slate & Paper Card",
            "status": "OK" if nba_summary else "MISSING",
            "updatedAtUtc": nba_pkt.get("sealedAt") or nba_summary.get("generated_at_utc"),
            "itemCount": len(nba_plays),
            "detail": f"Date {nba_pkt.get('slateDate') or nba_summary.get('slate_date', '?')} ({len(nba_plays)} paper plays)",
        },
        {
            "key": "ev_live_scanner",
            "label": "PrizePicks & Underdog +EV Scanner",
            "status": "OK" if ev_payload.get("edges") is not None else "MISSING",
            "updatedAtUtc": ev_pkt.get("sealedAt") or ev_payload.get("generated_at"),
            "itemCount": len(ev_edges),
            "detail": f"{len(ev_edges)} live +EV slips (>= 3.0 pct)",
        },
    ]

    all_ok = all(h["status"] == "OK" for h in heartbeats)
    action_summary = (
        f"System GREEN: {len(nfl_plays)} NFL plays, {len(nba_plays)} NBA paper plays, "
        f"{len(ev_edges)} +EV slips, and {len(showdown_lineups)} DK Showdown lineups ready."
        if all_ok
        else f"Partial sync ready: {sum(1 for h in heartbeats if h['status'] == 'OK')}/6 pipelines OK; inspect pending tiles."
    )

    return {
        "schema": "gse.founder_command_brief.v1",
        "generatedAtUtc": now_iso,
        "systemHealth": "GREEN" if all_ok else "DEGRADED",
        "actionSummary": action_summary,
        "heartbeats": heartbeats,
        "nflCard": {
            "season": member_payload.get("season") or local["manifest"].get("season") or 2026,
            "week": member_payload.get("week") or local["manifest"].get("week") or dfs_payload.get("week"),
            "slateKey": member_payload.get("slate_key") or local["manifest"].get("slate_key") or "nfl_sniper_card",
            "frozenAtUtc": member_payload.get("frozen_at_utc") or local["manifest"].get("updated_at_utc"),
            "plays": nfl_plays,
            "sgps": nfl_sgps,
            "parlays": nfl_parlays,
        },
        "nbaCard": {
            "slateDate": nba_pkt.get("slateDate") or nba_summary.get("slate_date"),
            "readinessTier": nba_pkt.get("readinessTier") or nba_summary.get("readiness_tier") or "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING",
            "publishOfficialPicksAllowed": bool(nba_pkt.get("publishOfficialPicksAllowed") or False),
            "plays": nba_plays,
            "dkTopLineupsCount": nba_dk_lineups_cnt,
        },
        "evSlips": ev_edges,
        "dfsLineups": {
            "season": dfs_payload.get("season") or 2026,
            "week": dfs_payload.get("week"),
            "showdownLineups": showdown_lineups,
        },
        "filmRoomSummary": {
            "nflGamesAnalyzed": int(nfl_film.get("total_completed_games") or 0),
            "nflPlaysAnalyzed": int(nfl_film.get("total_plays_analyzed") or 0),
            "nflUpdatedAtUtc": nfl_film.get("generated_at_utc"),
            "nbaGamesAnalyzed": int(nba_film.get("total_completed_games") or 0),
            "nbaUpdatedAtUtc": nba_film.get("generated_at_utc"),
            "highlights": highlights,
        },
    }


def publish_founder_command_brief_to_neon(
    *,
    repo_root: Path = REPO_ROOT,
    dry_run: bool = False,
    force_sleep_override: bool = False,
    database_url: Optional[str] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    ref_utc = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    slate_date = ref_utc.astimezone(ET_TZ).strftime("%Y-%m-%d")

    if dry_run:
        brief = build_founder_command_brief(repo_root=repo_root, now_utc=ref_utc)
        return {
            "ok": True,
            "id": FOUNDER_COMMAND_BRIEF_PACKET_ID,
            "slate_date": slate_date,
            "system_health": brief["systemHealth"],
            "sha256_receipt": _sha256_ascii(brief),
            "dry_run": True,
            "sleep_window_active": is_neon_sleep_window(ref_utc),
            "persisted": False,
            "skipped_reason": "DRY_RUN",
        }

    if is_neon_sleep_window(ref_utc) and not force_sleep_override:
        return {
            "ok": True,
            "id": FOUNDER_COMMAND_BRIEF_PACKET_ID,
            "slate_date": slate_date,
            "dry_run": False,
            "sleep_window_active": True,
            "persisted": False,
            "skipped_reason": "NEON_SLEEP_WINDOW_0830_1230_UTC",
        }

    conn, conn_err = _connect_neon(database_url=database_url)
    if conn is None:
        brief = build_founder_command_brief(repo_root=repo_root, now_utc=ref_utc)
        return {
            "ok": True,
            "id": FOUNDER_COMMAND_BRIEF_PACKET_ID,
            "slate_date": slate_date,
            "system_health": brief["systemHealth"],
            "sha256_receipt": _sha256_ascii(brief),
            "persisted": False,
            "skipped_reason": conn_err or "NEON_UNAVAILABLE",
        }

    try:
        neon_packets = _fetch_neon_packets_snapshot(conn)
        brief = build_founder_command_brief(
            repo_root=repo_root,
            neon_packets=neon_packets,
            now_utc=ref_utc,
        )
        sha_receipt = _sha256_ascii(brief)
        with conn.cursor() as cur:
            _upsert_nba_sealed_singleton(
                cur,
                packet_id=FOUNDER_COMMAND_BRIEF_PACKET_ID,
                slate_date=slate_date,
                window_slot=FOUNDER_COMMAND_BRIEF_WINDOW_SLOT,
                lock_version=FOUNDER_COMMAND_BRIEF_LOCK_VERSION,
                readiness_tier="FOUNDER_INTERNAL_COMMAND_BRIEF",
                publish_official_allowed=False,
                paper_ledger_only=False,
                payload_json=brief,
                prose_json=None,
                dfs_json=None,
                sha256_receipt=sha_receipt,
                stage0_sha256=None,
                governed_signature=None,
                now_utc=ref_utc,
            )
        conn.commit()
        return {
            "ok": True,
            "id": FOUNDER_COMMAND_BRIEF_PACKET_ID,
            "slate_date": slate_date,
            "system_health": brief["systemHealth"],
            "heartbeats_ok": sum(1 for h in brief["heartbeats"] if h["status"] == "OK"),
            "sha256_receipt": sha_receipt,
            "persisted": True,
            "skipped_reason": None,
        }
    except Exception as exc:
        try:
            conn.rollback()
        except Exception as rb_exc:
            LOGGER.debug("Rollback skipped: %s", rb_exc)
        return {
            "ok": False,
            "id": FOUNDER_COMMAND_BRIEF_PACKET_ID,
            "persisted": False,
            "skipped_reason": f"NEON_WRITE_ERROR:{type(exc).__name__}",
        }
    finally:
        try:
            conn.close()
        except Exception as cl_exc:
            LOGGER.debug("Close skipped: %s", cl_exc)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and publish Founder Daily Command Brief to Neon."
    )
    parser.add_argument("--dry-run", action="store_true", help="Compile brief without writing to Neon")
    parser.add_argument("--force-sleep-override", action="store_true", help="Override 08:30-12:30 UTC sleep guard")
    args = parser.parse_args(argv)

    res = publish_founder_command_brief_to_neon(
        dry_run=bool(args.dry_run),
        force_sleep_override=bool(args.force_sleep_override),
    )
    print(json.dumps(res, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
