#!/usr/bin/env python3
"""
Single Deterministic Stage-5 Official Confidence Card Compiler (v2).

Fail-closed guarantees (post-2026-11-25 GB@LAR autopsy):
1. Manual card authoring is retired. Only this compiler may emit v2 official cards
   directly from a verified `connected_workflow_dossier_*.json`.
2. Every single prop ticket MUST match an entry in the dossier's
   `ranked_prop_comparisons` with `antigrift_passed == True AND sniper_stage5_eligible == True`.
3. Team offensive-volume OVER cluster cap <= 1.50u (and max 1 single per athlete).
4. Zero `PLAYER_VOLUME_OVER` / `player_milestone_over` parlay anchors (`GAME_ENV` only).
5. Zero QB rushing yards `UNDER <= 6.5` micro-lines.
6. Live Questionable tags from `stage0` / `injury_decoy_audit` apply mandatory
   win-prob/Kelly haircuts and veto Questionable OVER decoy traps.
7. Emits deterministic 64-char `compiler_card_sha256` verified by
   `scripts/guardrails/connected-workflow-dossier-guard.py`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

COMPILER_ID = "scripts/ops/compile_official_confidence_card.py"
CARD_SCHEMA_V2 = "gse_official_tracked_confidence_card_v2"
TEAM_VOLUME_OVER_CLUSTER_CAP_UNITS = 1.50
QB_RUSH_MICRO_UNDER_MAX_LINE = 6.5
QUESTIONABLE_PROB_HAIRCUT_DELTA = 0.025
QUESTIONABLE_KELLY_HAIRCUT_MULT = 0.70

OFFENSIVE_VOLUME_STAT_KEYS = frozenset({
    "pass_yds",
    "pass_attempts",
    "pass_completions",
    "pass_tds",
    "rush_yds",
    "carries",
    "rec_yds",
    "receptions",
    "rush_plus_rec_yds",
    "longest_completion",
    "longest_reception",
    "longest_rush",
})

OFFENSIVE_VOLUME_MARKET_TERMS = (
    "passing yards",
    "pass completions",
    "passing attempts",
    "passing touchdowns",
    "rushing yards",
    "carries",
    "receiving yards",
    "receptions",
    "rushing plus receiving yards",
    "longest completion",
    "longest reception",
    "longest rush",
)


def compute_compiler_card_sha256(card_payload: dict[str, Any]) -> str:
    """Compute canonical SHA-256 checksum over the card payload excluding `compiler_card_sha256`."""
    body = {k: v for k, v in card_payload.items() if k != "compiler_card_sha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _is_offensive_volume_market(stat_key: str, market: str) -> bool:
    sk = str(stat_key or "").strip().lower()
    if sk in OFFENSIVE_VOLUME_STAT_KEYS:
        return True
    mkt_low = str(market or "").strip().lower()
    return any(term in mkt_low for term in OFFENSIVE_VOLUME_MARKET_TERMS)


def _is_qb_rush_micro_under(pos: str, stat_key: str, market: str, lean: str, line: Any) -> bool:
    try:
        ln_val = float(line)
    except (TypeError, ValueError):
        return False
    is_rush = str(stat_key or "").strip().lower() == "rush_yds" or ("rushing yards" in str(market or "").strip().lower())
    return (
        str(pos or "").strip().upper() == "QB"
        and is_rush
        and str(lean or "").strip().upper() == "UNDER"
        and ln_val <= QB_RUSH_MICRO_UNDER_MAX_LINE
    )


def _calibrated_confidence_str(win_prob: float) -> str:
    conf_int = min(78, max(51, int(round(50.0 + abs(float(win_prob) - 0.50) * 100.0))))
    return f"{conf_int}/100"


def compile_official_card_from_dossier(
    dossier_path: Path,
    out_card_path: Path | None = None,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Deterministically compile an official tracked confidence card v2 from a dossier."""
    dossier_path = Path(dossier_path).resolve()
    if not dossier_path.is_file():
        raise FileNotFoundError(f"COMPILER_FAIL: Dossier not found: {dossier_path}")

    dossier = json.loads(dossier_path.read_text(encoding="utf-8"))
    master_sha = str(dossier.get("master_bundle_sha256") or "").strip()
    if len(master_sha) != 64:
        raise RuntimeError(f"COMPILER_FAIL: Missing valid 64-char master_bundle_sha256 in {dossier_path.name}")

    exec_receipt = dossier.get("execution_receipt")
    if not isinstance(exec_receipt, dict) or exec_receipt.get("gates_1_to_5_pass") is not True:
        raise RuntimeError(f"COMPILER_FAIL: execution_receipt.gates_1_to_5_pass != True in {dossier_path.name}")

    matchup = str(dossier.get("matchup") or "").strip()
    week = int(dossier.get("week") or 0)
    season = int(dossier.get("season") or 2026)

    s0 = (
        dossier.get("stage0_roster_and_board_allowlist")
        or dossier.get("stage0_allowlist")
        or dossier.get("stage0_roster_and_environment_truth")
        or {}
    )
    s34 = (
        dossier.get("stage3_4_conserved_post_sim_projections")
        or dossier.get("stage3_and_4_projections_and_situational")
        or dossier.get("stage3_4_player_distributions")
        or dossier.get("stage3_4_post_sim_projections")
        or {}
    )
    s5 = (
        dossier.get("stage5_360_conjunction_gate")
        or dossier.get("stage5_360_conjunction_gate_and_call_sheet")
        or {}
    )

    kickoff_utc = str(dossier.get("kickoff_utc") or "").strip()
    if not kickoff_utc:
        venues = s0.get("venues") or {}
        if isinstance(venues, dict):
            ev = venues.get(matchup) or next(iter(venues.values()), {})
            if isinstance(ev, dict):
                kickoff_utc = str(ev.get("kickoff_utc") or "").strip()

    excluded_norm = {
        str(x).strip().lower()
        for x in (s0.get("excluded_players_union") or [])
        if str(x).strip()
    }
    questionable_s0_norm = {
        str(qp.get("name") or "").strip().lower()
        for qp in (s0.get("questionable_players") or [])
        if isinstance(qp, dict) and str(qp.get("name") or "").strip()
    }
    decoy_audit = s34.get("injury_decoy_audit") or {}
    core_props_lookup = {
        (str(pe.get("athlete") or "").strip().lower(), str(pe.get("market") or "").strip().lower()): pe
        for pe in (s5.get("core_prop_evaluations") or [])
        if isinstance(pe, dict)
    }

    pack = s5.get("coach_first_books_last_and_anchor_parlays") or {}
    ranked_comparisons = list(pack.get("ranked_prop_comparisons") or [])

    approved_game_lines = [
        gl
        for gl in (s5.get("game_line_evaluations") or [])
        if isinstance(gl, dict) and gl.get("publishAllowed") is True and str(gl.get("decision") or "").upper() == "PLAY"
    ]
    if approved_game_lines:
        game_line_verdict: Any = approved_game_lines[0]
    else:
        game_line_verdict = {
            "verdict": "PASS",
            "reason": "0 qualified game lines passed Stage-5 Conjunction Gate",
        }

    # Filter strictly to rows passing BOTH Stage-5 flags
    candidates: list[dict[str, Any]] = []
    rejected_reasons: dict[str, int] = {}
    for idx, rc in enumerate(ranked_comparisons):
        if not isinstance(rc, dict):
            continue
        ag_ok = rc.get("antigrift_passed") is True
        s5_ok = rc.get("sniper_stage5_eligible") is True
        if not (ag_ok and s5_ok):
            for reason in (rc.get("antigrift_failures") or ["sniper_stage5_eligible_false"]):
                rejected_reasons[str(reason)] = rejected_reasons.get(str(reason), 0) + 1
            continue

        ath = str(rc.get("athlete") or "").strip()
        ath_norm = ath.lower()
        tm = str(rc.get("team") or "").strip().upper()
        pos = str(rc.get("position") or "").strip().upper()
        mkt = str(rc.get("market") or "").strip()
        sk = str(rc.get("stat_key") or "").strip()
        lean = str(rc.get("lean") or "").strip().upper()
        line_f = float(rc.get("book_line") or rc.get("line") or 0.0)
        am_odds = rc.get("american_odds")

        if ath_norm in excluded_norm:
            rejected_reasons["stage0_excluded_player"] = rejected_reasons.get("stage0_excluded_player", 0) + 1
            continue
        if _is_qb_rush_micro_under(pos, sk, mkt, lean, line_f):
            rejected_reasons["qb_rush_micro_under_ban"] = rejected_reasons.get("qb_rush_micro_under_ban", 0) + 1
            continue
        if am_odds is None:
            rejected_reasons["unpriced_market"] = rejected_reasons.get("unpriced_market", 0) + 1
            continue

        wp = float(rc.get("win_prob") or 0.0)
        devig_p = float(rc.get("devig_market_prob") or 0.5)
        edge_devig = float(rc.get("edge_vs_devig") or (wp - devig_p))

        core_pe = core_props_lookup.get((ath_norm, mkt.lower())) or {}
        if core_pe and core_pe.get("recommended_kelly_units") is not None and float(core_pe.get("recommended_kelly_units") or 0.0) > 0:
            raw_units = float(core_pe["recommended_kelly_units"])
        else:
            raw_units = max(0.25, min(0.65, round(edge_devig * 6.0, 2)))

        decoy_info = decoy_audit.get(ath) or {}
        is_q = (
            bool(decoy_info.get("questionable"))
            or bool(decoy_info.get("is_decoy_trap"))
            or (ath_norm in questionable_s0_norm)
        )
        if is_q:
            if lean == "OVER" and decoy_info.get("block_over_bets", True):
                rejected_reasons["questionable_over_decoy_veto"] = rejected_reasons.get("questionable_over_decoy_veto", 0) + 1
                continue
            wp = max(0.501, wp - QUESTIONABLE_PROB_HAIRCUT_DELTA)
            edge_devig = wp - devig_p
            if edge_devig < 0.035:
                rejected_reasons["questionable_haircut_below_edge_floor"] = (
                    rejected_reasons.get("questionable_haircut_below_edge_floor", 0) + 1
                )
                continue
            raw_units = round(max(0.25, raw_units * QUESTIONABLE_KELLY_HAIRCUT_MULT), 2)

        candidates.append({
            "_sort_idx": idx,
            "athlete": ath,
            "team": tm,
            "position": pos,
            "market": mkt,
            "stat_key": sk,
            "lean": lean,
            "line": line_f,
            "american_odds": int(am_odds),
            "win_prob": round(wp, 4),
            "devig_market_prob": round(devig_p, 4),
            "edge_vs_devig": round(edge_devig, 4),
            "confidence": _calibrated_confidence_str(wp),
            "recommended_units": round(min(0.65, max(0.25, raw_units)), 2),
            "questionable_haircut_applied": is_q,
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        })

    # Enforce deterministic ranking + max 1 single per athlete + <= 1.50u team offensive-volume OVER cap
    candidates.sort(key=lambda c: (-c["win_prob"], -c["edge_vs_devig"], c["athlete"], c["market"]))
    singles: list[dict[str, Any]] = []
    seen_athletes: set[str] = set()
    team_over_volume_units: dict[str, float] = {}

    for c in candidates:
        ath_norm = c["athlete"].lower()
        if ath_norm in seen_athletes:
            rejected_reasons["duplicate_athlete_single"] = rejected_reasons.get("duplicate_athlete_single", 0) + 1
            continue
        is_off_vol_over = c["lean"] == "OVER" and _is_offensive_volume_market(c["stat_key"], c["market"])
        tm = c["team"]
        units = float(c["recommended_units"])
        if is_off_vol_over:
            used_u = team_over_volume_units.get(tm, 0.0)
            remaining_u = round(TEAM_VOLUME_OVER_CLUSTER_CAP_UNITS - used_u, 4)
            if remaining_u < 0.25 - 1e-6:
                rejected_reasons["team_volume_over_cluster_cap_1_50u"] = (
                    rejected_reasons.get("team_volume_over_cluster_cap_1_50u", 0) + 1
                )
                continue
            units = round(min(units, remaining_u), 2)
            team_over_volume_units[tm] = round(used_u + units, 4)

        seen_athletes.add(ath_norm)
        pick_num = len(singles) + 1
        pick_id = f"W{week}_{matchup.replace(' ', '').replace('@', '_')}_S5_{pick_num:02d}"
        singles.append({
            "pick_id": pick_id,
            "athlete": c["athlete"],
            "team": tm,
            "position": c["position"],
            "market": c["market"],
            "stat_key": c["stat_key"],
            "lean": c["lean"],
            "line": c["line"],
            "american_odds": c["american_odds"],
            "selection": f"{c['athlete']} {c['lean']} {c['line']:g} {c['market']}",
            "win_prob": c["win_prob"],
            "devig_market_prob": c["devig_market_prob"],
            "edge_vs_devig": c["edge_vs_devig"],
            "confidence": c["confidence"],
            "recommended_units": units,
            "questionable_haircut_applied": c["questionable_haircut_applied"],
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        })

    # Filter parlays strictly: ZERO PLAYER_VOLUME_OVER anchors + edge leg MUST be Stage-5 eligible
    eligible_keys = {(s["athlete"].lower(), s["market"].lower()) for s in singles}
    raw_parlays = list(pack.get("anchor_plus_edge_two_leg_parlays") or []) + list(pack.get("ranked_two_leg_anchor_parlays") or [])
    qualified_parlays: list[dict[str, Any]] = []
    for p_idx, parlay in enumerate(raw_parlays, start=1):
        if not isinstance(parlay, dict):
            continue
        anc_leg = parlay.get("anchor_leg")
        edge_leg = parlay.get("edge_leg")
        if isinstance(anc_leg, dict):
            anc_kind = str(anc_leg.get("kind") or parlay.get("anchor_kind") or "").strip().lower()
            anc_cat = str(anc_leg.get("anchor_category") or parlay.get("anchor_category") or "").strip().upper()
        else:
            anc_kind = str(parlay.get("anchor_kind") or "").strip().lower()
            anc_cat = str(parlay.get("anchor_category") or "").strip().upper()
        if anc_cat == "PLAYER_VOLUME_OVER" or anc_kind in {"player_milestone_over", "player_alt_over"}:
            rejected_reasons["banned_player_volume_over_anchor"] = (
                rejected_reasons.get("banned_player_volume_over_anchor", 0) + 1
            )
            continue
        if isinstance(edge_leg, dict):
            edge_key = (
                str(edge_leg.get("athlete") or parlay.get("edge_athlete") or "").strip().lower(),
                str(edge_leg.get("market") or parlay.get("edge_market") or "").strip().lower(),
            )
        else:
            edge_key = (
                str(parlay.get("edge_athlete") or "").strip().lower(),
                str(parlay.get("edge_market") or "").strip().lower(),
            )
        if edge_key not in eligible_keys:
            rejected_reasons["parlay_edge_leg_failed_stage5"] = (
                rejected_reasons.get("parlay_edge_leg_failed_stage5", 0) + 1
            )
            continue
        qualified_parlays.append({
            **parlay,
            "parlay_id": f"W{week}_{matchup.replace(' ', '').replace('@', '_')}_PARLAY_{p_idx:02d}",
            "anchor_category": "GAME_ENV",
        })

    try:
        rel_dossier = str(dossier_path.relative_to(REPO_ROOT).as_posix())
    except ValueError:
        rel_dossier = dossier_path.name

    card_payload: dict[str, Any] = {
        "schema": CARD_SCHEMA_V2,
        "compiled_by": COMPILER_ID,
        "source_dossier": rel_dossier,
        "season": season,
        "week": week,
        "matchup": matchup,
        "kickoff_utc": kickoff_utc,
        "master_bundle_sha256": master_sha,
        "execution_receipt": exec_receipt,
        "stage5_filter_enforced": True,
        "antigrift_required": True,
        "team_volume_over_cluster_cap_units": TEAM_VOLUME_OVER_CLUSTER_CAP_UNITS,
        "game_line_verdict": game_line_verdict,
        "official_tracked_single_confidence_picks": singles,
        "official_tracked_giveaway_x_high_conf_parlays": qualified_parlays,
        "team_over_volume_exposure_units": team_over_volume_units,
        "rejected_stage5_summary": {
            "ranked_comparisons_total": len(ranked_comparisons),
            "qualified_singles_count": len(singles),
            "qualified_parlays_count": len(qualified_parlays),
            "rejected_counts_by_reason": rejected_reasons,
        },
    }
    card_payload["compiler_card_sha256"] = compute_compiler_card_sha256(card_payload)

    if not dry_run:
        if out_card_path is None:
            matchup_slug = matchup.lower().replace(" @ ", "_").replace("@", "_").replace(" ", "_")
            date_slug = kickoff_utc[:10].replace("-", "_") if len(kickoff_utc) >= 10 else "s2026"
            out_card_path = REPO_ROOT / "data" / "engine" / f"week{week}_{matchup_slug}_official_confidence_card_{date_slug}.json"
        out_card_path.parent.mkdir(parents=True, exist_ok=True)
        out_card_path.write_text(json.dumps(card_payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    return card_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile deterministic v2 Stage-5 official confidence card from dossier")
    parser.add_argument("--dossier", required=True, help="Path to connected_workflow_dossier_*.json")
    parser.add_argument("--out", default="", help="Optional explicit output card path")
    parser.add_argument("--dry-run", action="store_true", help="Compile in memory and print summary without writing file")
    args = parser.parse_args()

    out_p = Path(args.out) if args.out else None
    card = compile_official_card_from_dossier(Path(args.dossier), out_card_path=out_p, dry_run=args.dry_run)
    print(
        f"COMPILED {card['matchup']} (week={card['week']}): "
        f"{len(card['official_tracked_single_confidence_picks'])} singles, "
        f"{len(card['official_tracked_giveaway_x_high_conf_parlays'])} parlays, "
        f"sha={card['compiler_card_sha256'][:16]}..."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
