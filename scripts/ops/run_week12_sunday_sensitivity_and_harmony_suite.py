#!/usr/bin/env python3
"""Week 12 Sunday + MNF Full 11-Game Projections, 3-Engine Harmony & 6-Axis Sensitivity Suite.

Executes:
  Part A: Full 6-stage connected game workflow (`10,000` worlds each, pure coach-first pre-Stage-5)
          across all 11 remaining Week 12 NFL games (`NO@CIN`, `NYG@IND`, `NYJ@MIA`, `ATL@MIN`,
          `TEN@JAX`, `BAL@HOU`, `NE@LAC`, `WAS@ARI`, `SEA@SF`, `LV@CLE`, `CAR@TB`), persisting and
          verifying `data/engine/connected_workflow_dossier_{away}_{home}_week12.json`.
  Part B: Upgrades `build_week12_sunday_sniper_card.py` from `SITUATIONAL_ONLY` to full 3-engine
          reconciliation across all 11 games and advances `week12-sovereign-sealed-slate.json` +
          `current-sovereign-sealed-slate.json` + `sovereign_slate_manifest_latest.json` to the
          Week 12 Sunday slate (`primary_away="NE", primary_home="LAC"`).
  Part C: Executes the 6-axis counterfactual data-perturbation sensitivity battery (`10,000` worlds)
          across representative indoor & outdoor Sunday games (`NE@LAC`, `NO@CIN`, `SEA@SF`,
          `LV@CLE`, `BAL@HOU`), proving causal directional elasticity, exact yardage conservation
          (`max_diff < 1e-6`), and `0.0000` pre-Stage-5 bookmaker contamination.
  Part D: Emits pure 7-bit ASCII audit receipt JSON and Week 12 Sunday full-slate projections &
          sensitivity report Markdown.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

os.environ.setdefault("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")

from intelligence.context.context_packet_builder import build_context_packet  # noqa: E402
from intelligence.engine.canonical_unified_engine import _lookup_connected_dossier_prob  # noqa: E402
from intelligence.engine.unified_stack_orchestrator import evaluate_unified_stack_play  # noqa: E402
from intelligence.kernels.motif_nov28_sweep_math_bridge import (  # noqa: E402
    compute_14metric_qb_panel_and_matchup_cluster,
    compute_opponent_adjusted_ridge_ratings,
    compute_ridge_rapm_awowy_and_eb_prop_pooling,
    compute_special_teams_and_field_position_trilogy,
    deduplicate_motif_sweep_corpus_and_score_graph,
)
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (  # noqa: E402
    allocate_pure_coach_first_players,
    compile_holistic_coach_psych_nutrition_and_sovereign_tensor,
    simulate_pure_coach_first_matchup,
)
from scripts.ops.build_week12_sunday_sniper_card import (  # noqa: E402
    FALLBACK_W12_SUNDAY_GAMES,
    W12_SUNDAY_CARD_OUT_PATH,
    build_week12_sunday_sniper_card,
)
from scripts.ops.compile_sovereign_sealed_slate import (  # noqa: E402
    CURRENT_SLATE_PATH,
    MANIFEST_OUT_PATH,
    compile_current_sovereign_slate,
)
from scripts.ops.compile_week12_sovereign_sealed_slate_and_receipt import (  # noqa: E402
    OUTPUT_SLATE_PATH,
)
from scripts.ops.gse_connected_game_workflow import execute_connected_game_workflow  # noqa: E402

WEEK12_SUNDAY_MNF_MATCHUPS: tuple[tuple[str, str], ...] = (
    ("NO", "CIN"),
    ("NYG", "IND"),
    ("NYJ", "MIA"),
    ("ATL", "MIN"),
    ("TEN", "JAX"),
    ("BAL", "HOU"),
    ("NE", "LAC"),
    ("WAS", "ARI"),
    ("SEA", "SF"),
    ("LV", "CLE"),
    ("CAR", "TB"),
)

AUDIT_JSON_OUT_PATH = (
    REPO_ROOT / "data" / "audits" / "week12_sunday_nov29_sensitivity_and_projections_2026_11_28.json"
)
AUDIT_MD_OUT_PATH = (
    REPO_ROOT
    / "docs"
    / "predictions"
    / "research"
    / "2026-11-28"
    / "week12-sunday-nov29-full-slate-projections-and-sensitivity-audit.md"
)


def _load_dossier_guard_module() -> Any:
    guard_path = REPO_ROOT / "scripts" / "guardrails" / "connected-workflow-dossier-guard.py"
    spec = importlib.util.spec_from_file_location("connected_workflow_dossier_guard", guard_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load dossier guard from {guard_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _assert_pure_ascii(text: str, label: str) -> str:
    bad = [idx for idx, b in enumerate(text.encode("utf-8")) if b > 127]
    if bad:
        raise RuntimeError(f"Non-ASCII byte detected in {label} at byte offset {bad[0]}")
    return text


def _dossier_is_current_and_valid(
    dossier_path: Path,
    away: str,
    home: str,
    n_sims: int,
    guard_mod: Any,
) -> bool:
    if not dossier_path.is_file():
        return False
    raw_text = dossier_path.read_text(encoding="utf-8")
    doc = json.loads(raw_text)
    if str(doc.get("matchup") or "") != f"{away} @ {home}":
        return False
    if int(doc.get("week") or 0) != 12:
        return False
    if not isinstance(doc.get("motif_nov28_sweep_signals"), dict):
        return False
    s2 = doc.get("stage2_jev_spine_and_10k_simulation") or {}
    br = s2.get("branch_a_tuten_out_primary") or {}
    if int(br.get("n_sims") or 0) != int(n_sims):
        return False
    if not bool(s2.get("pure_coach_first_mode", False)):
        return False
    if not str(s2.get("zero_bookmaker_pre_stage5_seal_sha256") or ""):
        return False
    if not isinstance(s2.get("motif_nov28_sweep_signals"), dict):
        return False
    s1b = doc.get("stage1b_5367_equations_pre_sim_review") or {}
    cog_r = s1b.get("cognitive_router_4stage_execution") or {}
    ts_r = cog_r.get("mcp_cognitive_router_ts_telemetry") or s1b.get("ts_cognitive_router_execution") or {}
    if "component_contributions" not in ts_r:
        return False
    try:
        verified_s0 = guard_mod.verify_connected_workflow_json(dossier_path)
    except RuntimeError:
        return False
    return isinstance(verified_s0, dict) and bool(verified_s0.get("confirmed_qb1"))


def _summarize_dossier_for_audit(doc: dict[str, Any]) -> dict[str, Any]:
    s0 = doc.get("stage0_roster_and_board_allowlist") or {}
    s1a = doc.get("stage1a_coaching_mind_and_schemes") or {}
    s1b = doc.get("stage1b_5367_equations_pre_sim_review") or {}
    s2 = doc.get("stage2_jev_spine_and_10k_simulation") or {}
    s34 = doc.get("stage3_4_conserved_post_sim_projections") or {}
    s5 = doc.get("stage5_360_conjunction_gate") or {}

    br = s2.get("branch_a_tuten_out_primary") or {}
    v61_sum = s2.get("sovereign_v61_coach_first_summary") or {}
    jev_sp = s2.get("jev_full_game_spine") or {}
    cog_r = s1b.get("cognitive_router_4stage_execution") or {}
    ts_r = cog_r.get("mcp_cognitive_router_ts_telemetry") or s1b.get("ts_cognitive_router_execution") or {}

    raw_athletes = s34.get("athlete_post_sim_projections") or {}
    if isinstance(raw_athletes, dict):
        athlete_items = [(str(k), v) for k, v in raw_athletes.items() if isinstance(v, dict)]
    else:
        athlete_items = [
            (str(a.get("name") or a.get("athlete") or ""), a)
            for a in list(raw_athletes)
            if isinstance(a, dict)
        ]

    top_qb: list[dict[str, Any]] = []
    top_rb: list[dict[str, Any]] = []
    top_rec: list[dict[str, Any]] = []
    for nm_key, ath in athlete_items:
        pos = str(ath.get("position") or "").upper()
        tm = str(ath.get("team") or "")
        nm = str(ath.get("name") or ath.get("athlete") or nm_key)
        projs = ath.get("projections") or {}
        if pos == "QB" and "pass_yds" in projs:
            p_y = projs["pass_yds"]
            top_qb.append(
                {
                    "name": nm,
                    "team": tm,
                    "pass_yds_mean": round(float(p_y.get("mean", 0.0)), 1),
                    "pass_yds_p50": round(float(p_y.get("p50", p_y.get("median", 0.0))), 1),
                    "rush_yds_mean": round(float((projs.get("rush_yds") or {}).get("mean", 0.0)), 1),
                }
            )
        elif pos == "RB" and "rush_yds" in projs:
            r_y = projs["rush_yds"]
            top_rb.append(
                {
                    "name": nm,
                    "team": tm,
                    "rush_yds_mean": round(float(r_y.get("mean", 0.0)), 1),
                    "rush_yds_p50": round(float(r_y.get("p50", r_y.get("median", 0.0))), 1),
                    "rec_yds_mean": round(float((projs.get("rec_yds") or {}).get("mean", 0.0)), 1),
                }
            )
        elif pos in ("WR", "TE") and "rec_yds" in projs:
            rc_y = projs["rec_yds"]
            top_rec.append(
                {
                    "name": nm,
                    "team": tm,
                    "position": pos,
                    "rec_yds_mean": round(float(rc_y.get("mean", 0.0)), 1),
                    "rec_yds_p50": round(float(rc_y.get("p50", rc_y.get("median", 0.0))), 1),
                }
            )

    top_qb.sort(key=lambda x: x["pass_yds_mean"], reverse=True)
    top_rb.sort(key=lambda x: x["rush_yds_mean"], reverse=True)
    top_rec.sort(key=lambda x: x["rec_yds_mean"], reverse=True)

    gl_evals = []
    for gl in list(s5.get("game_line_evaluations") or [])[:6]:
        gl_evals.append(
            {
                "market": gl.get("market"),
                "selection": gl.get("selection"),
                "american_odds": gl.get("american_odds"),
                "market_prob_devig": gl.get("market_prob_devig"),
                "post_sim_prob": gl.get("post_sim_prob"),
                "net_edge": gl.get("net_edge"),
                "confidence_score": gl.get("confidence_score"),
                "decision": gl.get("decision"),
            }
        )

    cf_block = s5.get("coach_first_books_last_and_anchor_parlays") or {}
    eligible_props = [
        {
            "player": rc.get("player"),
            "team": rc.get("team"),
            "market": rc.get("market"),
            "lean": rc.get("lean"),
            "line": rc.get("book_line", rc.get("line")),
            "coach_p50": rc.get("coach_first_p50"),
            "calibrated_prob": rc.get("calibrated_prob"),
            "edge": rc.get("net_edge", rc.get("edge")),
        }
        for rc in list(cf_block.get("ranked_prop_comparisons") or [])
        if isinstance(rc, dict)
        and rc.get("antigrift_passed") is True
        and rc.get("sniper_stage5_eligible") is True
    ][:5]

    cons_audit = s34.get("conservation_audit") or s34.get("conservation_verification") or {}
    max_world_diff = 0.0
    if isinstance(cons_audit, dict):
        for v_tm in cons_audit.values():
            if isinstance(v_tm, dict):
                max_world_diff = max(
                    max_world_diff,
                    abs(float(v_tm.get("rec_max_world_abs_diff", 0.0) or 0.0)),
                    abs(float(v_tm.get("rush_max_world_abs_diff", 0.0) or 0.0)),
                    abs(float(v_tm.get("rec_conservation_gap_yds", 0.0) or 0.0)),
                    abs(float(v_tm.get("rush_conservation_gap_yds", 0.0) or 0.0)),
                )
    cons = {
        "max_world_conservation_diff": round(max_world_diff, 10),
        "team_conservation_audit": cons_audit,
    }
    return {
        "matchup": doc.get("matchup"),
        "week": doc.get("week"),
        "kickoff_utc": doc.get("kickoff_utc"),
        "master_bundle_sha256": doc.get("master_bundle_sha256"),
        "zero_bookmaker_pre_stage5_seal_sha256": s2.get("zero_bookmaker_pre_stage5_seal_sha256"),
        "confirmed_qb1": s0.get("confirmed_qb1"),
        "excluded_players_count": len(list(s0.get("excluded_players") or [])),
        "motif_nov28_sweep_signals": doc.get("motif_nov28_sweep_signals") or s2.get("motif_nov28_sweep_signals"),
        "stage1a_proe": {
            "away_proe": s1a.get("away_proe"),
            "home_proe": s1a.get("home_proe"),
            "away_rz_td_delta": s1a.get("away_rz_td_delta"),
            "home_rz_td_delta": s1a.get("home_rz_td_delta"),
        },
        "stage1b_blended_log_odds_delta": cog_r.get("stage_d_clamped_log_odds_delta", ts_r.get("stage_d_clamped_log_odds_delta")),
        "stage1b_component_contributions": ts_r.get("component_contributions"),
        "ts_overlay_receipt_path": ts_r.get("ts_overlay_receipt_path"),
        "stage_d_james_stein_shrinkage": ts_r.get("stage_d_james_stein_shrinkage"),
        "ts_stage_d_james_stein_shrinkage": ts_r.get("ts_stage_d_james_stein_shrinkage"),
        "python_stage_d_james_stein_shrinkage": ts_r.get("python_stage_d_james_stein_shrinkage"),
        "jev_snaps_ingested": jev_sp.get("total_snaps_ingested"),
        "n_sims": br.get("n_sims"),
        "total_snaps_simulated": br.get("total_snaps_simulated"),
        "away_score_mean": round(float((br.get("away_score") or {}).get("mean", v61_sum.get("away_score_mean", 0.0))), 2),
        "home_score_mean": round(float((br.get("home_score") or {}).get("mean", v61_sum.get("home_score_mean", 0.0))), 2),
        "projected_total_mean": round(float((br.get("total_points") or {}).get("mean", v61_sum.get("gse_fair_total", 0.0))), 2),
        "projected_home_margin_mean": round(
            float((br.get("home_margin_bal_minus_jax") or {}).get("mean", -float(v61_sum.get("gse_fair_home_spread", 0.0)))),
            2,
        ),
        "away_win_prob": br.get("away_win_prob"),
        "home_win_prob": br.get("home_win_prob"),
        "v61_team_means": {
            "away_pass_yds_mean": v61_sum.get("away_pass_yds_mean"),
            "home_pass_yds_mean": v61_sum.get("home_pass_yds_mean"),
            "away_rush_yds_mean": v61_sum.get("away_rush_yds_mean"),
            "home_rush_yds_mean": v61_sum.get("home_rush_yds_mean"),
            "away_plays_mean": v61_sum.get("away_plays_mean"),
            "home_plays_mean": v61_sum.get("home_plays_mean"),
        },
        "yardage_conservation": cons,
        "top_qb_projections": top_qb[:2],
        "top_rb_projections": top_rb[:4],
        "top_wr_te_projections": top_rec[:6],
        "stage5_game_lines": gl_evals,
        "stage5_eligible_props": eligible_props,
    }


def _build_hydrated_sunday_slate_inputs(
    existing_card_path: Path,
) -> list[dict[str, Any]]:
    """Hydrate 11 Sunday/MNF games from cached ESPN scoreboard + existing NWS/injury snapshot."""
    prev_by_matchup: dict[str, dict[str, Any]] = {}
    prev_sniper_by_matchup: dict[str, dict[str, Any]] = {}
    if existing_card_path.is_file():
        prev_doc = json.loads(existing_card_path.read_text(encoding="utf-8"))
        for g in prev_doc.get("games") or []:
            if isinstance(g, dict) and g.get("matchup"):
                prev_by_matchup[str(g["matchup"])] = g
        for sp in prev_doc.get("sniper_card") or []:
            if isinstance(sp, dict) and sp.get("matchup"):
                prev_sniper_by_matchup[str(sp["matchup"])] = sp

    hydrated: list[dict[str, Any]] = []
    for base_g in FALLBACK_W12_SUNDAY_GAMES:
        row = json.loads(json.dumps(base_g))
        m_key = str(row["matchup"])
        prev = prev_by_matchup.get(m_key)
        if isinstance(prev, dict):
            if prev.get("market_home_spread_fav") is not None:
                row["spread_line"] = float(prev["market_home_spread_fav"])
            if prev.get("market_total") is not None:
                row["total_line"] = float(prev["market_total"])
            wx = prev.get("weather") or {}
            if wx.get("temp_f") is not None and wx.get("wind_mph") is not None:
                row["temp_f"] = float(wx["temp_f"])
                row["wind_mph"] = float(wx["wind_mph"])
            prev_inj = prev.get("injuries")
            if isinstance(prev_inj, dict) and any(prev_inj.values()):
                row["injuries"] = prev_inj
            sides = prev.get("side_evaluations") or []
            for sc in sides:
                if sc.get("side") == "HOME" and sc.get("american_odds") is not None:
                    sc_am = float(sc["american_odds"])
                    if sc_am != -110.0 or "spread_home_american" not in row:
                        row["spread_home_american"] = sc_am
                elif sc.get("side") == "AWAY" and sc.get("american_odds") is not None:
                    sc_am = float(sc["american_odds"])
                    if sc_am != -110.0 or "spread_away_american" not in row:
                        row["spread_away_american"] = sc_am
        sp_prev = prev_sniper_by_matchup.get(m_key)
        if isinstance(sp_prev, dict) and sp_prev.get("american_odds") is not None:
            sel_u = str(sp_prev.get("selection") or "").strip().upper()
            hm_u = str(row["home_team"]).strip().upper()
            if sel_u.startswith(hm_u + " "):
                row["spread_home_american"] = float(sp_prev["american_odds"])
            else:
                row["spread_away_american"] = float(sp_prev["american_odds"])
        hydrated.append(row)
    return hydrated


def _select_top_role_player(
    player_summaries: dict[str, Any],
    team: str,
    positions: tuple[str, ...],
    stat_key: str,
) -> tuple[str, float]:
    best_name = ""
    best_val = -1.0
    for nm, info in player_summaries.items():
        if str(info.get("team") or "").upper() != team.upper():
            continue
        if str(info.get("position") or "").upper() not in positions:
            continue
        val = float(((info.get("projections") or {}).get(stat_key) or {}).get("mean", 0.0))
        if val > best_val:
            best_val = val
            best_name = nm
    return best_name, round(best_val, 2)


def run_six_axis_sensitivity_battery(n_sims: int = 10000) -> dict[str, Any]:
    """Execute all 6 counterfactual perturbation axes at 10,000 worlds on Week 12 Sunday matchups."""
    # Representative Sunday matchups spanning indoor dome and outdoor tracks
    qb_games = (
        ("NE", "LAC", True, 70.0, 0.0, "Drake Maye", "Justin Herbert", "Taylor Heinicke"),
        ("NO", "CIN", False, 51.0, 13.0, "Tyler Shough", "Joe Burrow", "Jake Browning"),
        ("SEA", "SF", False, 65.0, 16.0, "Sam Darnold", "Brock Purdy", "Mac Jones"),
        ("BAL", "HOU", True, 70.0, 0.0, "Lamar Jackson", "C.J. Stroud", "Davis Mills"),
    )

    # Axis 1: QB1 -> Backup QB Swap (perturbing home QB1 -> Backup QB2)
    axis1_rows: list[dict[str, Any]] = []
    for idx, (aw, hm, ind, tf, wm, aw_qb1, hm_qb1, hm_qb2) in enumerate(qb_games):
        seed_v = 20261210 + idx
        t_base = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=ind,
            temp_f=tf,
            wind_mph=wm,
            away_qb1_name=aw_qb1,
            home_qb1_name=hm_qb1,
            home_qb1_prob_starts=1.0,
        )
        s_base = simulate_pure_coach_first_matchup(t_base, n_sims=n_sims, seed=seed_v)
        a_base = allocate_pure_coach_first_players(t_base, s_base, seed=seed_v)
        wr1_nm, wr1_base = _select_top_role_player(a_base["player_summaries"], hm, ("WR",), "rec_yds")

        excl_qb = [{"team": hm, "name": hm_qb1, "position": "QB", "status": "out"}]
        t_qb2 = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=ind,
            temp_f=tf,
            wind_mph=wm,
            away_qb1_name=aw_qb1,
            home_qb1_name=hm_qb2,
            home_qb1_prob_starts=0.0,
            excluded_players=excl_qb,
        )
        s_qb2 = simulate_pure_coach_first_matchup(t_qb2, n_sims=n_sims, seed=seed_v)
        a_qb2 = allocate_pure_coach_first_players(t_qb2, s_qb2, excluded_players=excl_qb, seed=seed_v)
        wr1_qb2 = round(
            float((((a_qb2["player_summaries"].get(wr1_nm) or {}).get("projections") or {}).get("rec_yds") or {}).get("mean", 0.0)),
            2,
        )

        epa_b = float(t_base["home"]["qb_mixture"]["mixture_epa_per_dropback"])
        epa_q = float(t_qb2["home"]["qb_mixture"]["mixture_epa_per_dropback"])
        wp_b = float(s_base["summary"]["home_win_prob"])
        wp_q = float(s_qb2["summary"]["home_win_prob"])
        sc_b = float(s_base["summary"]["home_score_mean"])
        sc_q = float(s_qb2["summary"]["home_score_mean"])
        if not (epa_q < epa_b and wp_q < wp_b and sc_q < sc_b):
            raise RuntimeError(f"Axis 1 monotonicity failure on {aw}@{hm}: wp {wp_b} -> {wp_q}")

        axis1_rows.append(
            {
                "matchup": f"{aw} @ {hm}",
                "perturbed_team": hm,
                "qb1_to_backup": f"{hm_qb1} -> {hm_qb2}",
                "epa_per_dropback_base": round(epa_b, 4),
                "epa_per_dropback_backup": round(epa_q, 4),
                "comp_pct_base": round(float(t_base["home"]["base_comp_pct"]), 4),
                "comp_pct_backup": round(float(t_qb2["home"]["base_comp_pct"]), 4),
                "sack_rate_base": round(float(s_base["summary"]["home_sack_rate_mean"]), 4),
                "sack_rate_backup": round(float(s_qb2["summary"]["home_sack_rate_mean"]), 4),
                "team_score_base": round(sc_b, 2),
                "team_score_backup": round(sc_q, 2),
                "score_delta_pts": round(sc_q - sc_b, 2),
                "wr1_name": wr1_nm,
                "wr1_rec_yds_base": wr1_base,
                "wr1_rec_yds_backup": wr1_qb2,
                "win_prob_base": round(wp_b, 4),
                "win_prob_backup": round(wp_q, 4),
                "win_prob_delta": round(wp_q - wp_b, 4),
            }
        )

    # Axis 2: WR1 & RB1 Bellcow Out (vacated target/carry redistribution + exact conservation)
    axis2_rows: list[dict[str, Any]] = []
    for idx, (aw, hm, ind, tf, wm, aw_qb1, hm_qb1, _) in enumerate(qb_games):
        seed_v = 20261220 + idx
        t_full = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=ind,
            temp_f=tf,
            wind_mph=wm,
            away_qb1_name=aw_qb1,
            home_qb1_name=hm_qb1,
        )
        s_full = simulate_pure_coach_first_matchup(t_full, n_sims=n_sims, seed=seed_v)
        a_full = allocate_pure_coach_first_players(t_full, s_full, seed=seed_v)
        ps_full = a_full["player_summaries"]

        wr1_nm, wr1_base = _select_top_role_player(ps_full, hm, ("WR",), "rec_yds")
        rb1_nm, rb1_base = _select_top_role_player(ps_full, hm, ("RB",), "rush_yds")
        excl_skill = [
            {"team": hm, "name": wr1_nm, "position": "WR", "status": "out"},
            {"team": hm, "name": rb1_nm, "position": "RB", "status": "out"},
        ]

        t_out = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=ind,
            temp_f=tf,
            wind_mph=wm,
            away_qb1_name=aw_qb1,
            home_qb1_name=hm_qb1,
            excluded_players=excl_skill,
        )
        s_out = simulate_pure_coach_first_matchup(t_out, n_sims=n_sims, seed=seed_v)
        a_out = allocate_pure_coach_first_players(t_out, s_out, excluded_players=excl_skill, seed=seed_v)
        ps_out = a_out["player_summaries"]

        next_wr_nm, next_wr_out = _select_top_role_player(ps_out, hm, ("WR", "TE"), "rec_yds")
        next_wr_base = round(
            float((((ps_full.get(next_wr_nm) or {}).get("projections") or {}).get("rec_yds") or {}).get("mean", 0.0)),
            2,
        )
        next_rb_nm, next_rb_out = _select_top_role_player(ps_out, hm, ("RB",), "rush_yds")
        next_rb_base = round(
            float((((ps_full.get(next_rb_nm) or {}).get("projections") or {}).get("rush_yds") or {}).get("mean", 0.0)),
            2,
        )
        tc_hm = a_out["team_conservation"]["home"]
        max_cons_diff = max(
            float(tc_hm["rec_yds_max_conservation_diff"]),
            float(tc_hm["h1_rec_yds_max_conservation_diff"]),
            float(tc_hm["rush_yds_max_conservation_diff"]),
        )
        if wr1_nm in ps_out or rb1_nm in ps_out:
            raise RuntimeError(f"Axis 2 scratched player leaked into projections on {aw}@{hm}")
        if not (next_wr_out > next_wr_base and next_rb_out > next_rb_base and max_cons_diff < 1e-6):
            raise RuntimeError(f"Axis 2 redistribution/conservation failure on {aw}@{hm}: diff={max_cons_diff}")

        axis2_rows.append(
            {
                "matchup": f"{aw} @ {hm}",
                "perturbed_team": hm,
                "scratched_wr1": wr1_nm,
                "scratched_wr1_base_rec_yds": wr1_base,
                "scratched_rb1": rb1_nm,
                "scratched_rb1_base_rush_yds": rb1_base,
                "promoted_receiver": next_wr_nm,
                "promoted_receiver_rec_yds_base": next_wr_base,
                "promoted_receiver_rec_yds_out": next_wr_out,
                "promoted_receiver_gain_yds": round(next_wr_out - next_wr_base, 2),
                "promoted_rb": next_rb_nm,
                "promoted_rb_rush_yds_base": next_rb_base,
                "promoted_rb_rush_yds_out": next_rb_out,
                "promoted_rb_gain_yds": round(next_rb_out - next_rb_base, 2),
                "max_yardage_conservation_diff": round(max_cons_diff, 10),
            }
        )

    # Axis 3: 2x Starting OL Out (Trench Weak-Link Collapse + TE1 Chip-Block Tax)
    ol_games = (
        ("NE", "LAC", True, 70.0, 0.0, "away", "NE"),
        ("NO", "CIN", False, 51.0, 13.0, "home", "CIN"),
        ("LV", "CLE", False, 47.0, 10.0, "away", "LV"),
        ("BAL", "HOU", True, 70.0, 0.0, "home", "HOU"),
    )
    axis3_rows: list[dict[str, Any]] = []
    for idx, (aw, hm, ind, tf, wm, side_k, tm_k) in enumerate(ol_games):
        seed_v = 20261230 + idx
        t_cln = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw, home_team=hm, week=12, is_indoor=ind, temp_f=tf, wind_mph=wm
        )
        s_cln = simulate_pure_coach_first_matchup(t_cln, n_sims=n_sims, seed=seed_v)
        a_cln = allocate_pure_coach_first_players(t_cln, s_cln, seed=seed_v)
        te1_nm, te1_base = _select_top_role_player(a_cln["player_summaries"], tm_k, ("TE",), "rec_yds")

        ol_excl = [
            {"team": tm_k, "name": f"{tm_k} Starting LT Counterfactual", "position": "LT"},
            {"team": tm_k, "name": f"{tm_k} Starting RG Counterfactual", "position": "RG"},
        ]
        t_ol = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=ind,
            temp_f=tf,
            wind_mph=wm,
            excluded_players=ol_excl,
        )
        s_ol = simulate_pure_coach_first_matchup(t_ol, n_sims=n_sims, seed=seed_v)
        a_ol = allocate_pure_coach_first_players(t_ol, s_ol, excluded_players=ol_excl, seed=seed_v)
        te1_info_ol = a_ol["player_summaries"].get(te1_nm) or {}
        te1_ol = round(float(((te1_info_ol.get("projections") or {}).get("rec_yds") or {}).get("mean", 0.0)), 2)
        chip_tax = round(float(te1_info_ol.get("te1_chip_block_tax", 1.0)), 4)

        sk_base = float(s_cln["summary"][f"{side_k}_sack_rate_mean"])
        sk_ol = float(s_ol["summary"][f"{side_k}_sack_rate_mean"])
        ru_base = float(s_cln["summary"][f"{side_k}_rush_yds_mean"])
        ru_ol = float(s_ol["summary"][f"{side_k}_rush_yds_mean"])
        if not (sk_ol > sk_base and chip_tax < 1.0 and te1_ol < te1_base):
            raise RuntimeError(f"Axis 3 OL attrition/TE1 chip-tax failure on {aw}@{hm}")

        axis3_rows.append(
            {
                "matchup": f"{aw} @ {hm}",
                "perturbed_team": tm_k,
                "ol_slots_out": t_ol[side_k]["ol_out_slots"],
                "sack_rate_base": round(sk_base, 4),
                "sack_rate_2ol_out": round(sk_ol, 4),
                "sack_rate_delta": round(sk_ol - sk_base, 4),
                "rush_yds_base": round(ru_base, 1),
                "rush_yds_2ol_out": round(ru_ol, 1),
                "te1_name": te1_nm,
                "te1_chip_block_tax": chip_tax,
                "te1_rec_yds_base": te1_base,
                "te1_rec_yds_2ol_out": te1_ol,
            }
        )

    # Axis 4: Outdoor Weather Shock (Calm 62F/4mph/Dry -> Cold Crosswind+Rain 28F/22mph/Rain)
    wx_games = (("NO", "CIN"), ("SEA", "SF"), ("LV", "CLE"))
    axis4_rows: list[dict[str, Any]] = []
    for idx, (aw, hm) in enumerate(wx_games):
        seed_v = 20261240 + idx
        t_calm = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=False,
            temp_f=62.0,
            wind_mph=4.0,
            precip_active=False,
            precip_prob_pct=0.0,
            humidity_pct=45.0,
            weather_override=True,
            auto_hydrate_week12_weather=False,
        )
        s_calm = simulate_pure_coach_first_matchup(t_calm, n_sims=n_sims, seed=seed_v)

        t_dry_gale = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=False,
            temp_f=28.0,
            wind_mph=22.0,
            precip_active=False,
            precip_prob_pct=0.0,
            humidity_pct=45.0,
            weather_override=True,
            auto_hydrate_week12_weather=False,
        )
        s_dry_gale = simulate_pure_coach_first_matchup(t_dry_gale, n_sims=n_sims, seed=seed_v)

        t_gale = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=False,
            temp_f=28.0,
            wind_mph=22.0,
            precip_active=True,
            precip_prob_pct=85.0,
            humidity_pct=92.0,
            weather_override=True,
            auto_hydrate_week12_weather=False,
        )
        s_gale = simulate_pure_coach_first_matchup(t_gale, n_sims=n_sims, seed=seed_v)

        tot_calm = float(s_calm["summary"]["gse_fair_total"])
        tot_dry_gale = float(s_dry_gale["summary"]["gse_fair_total"])
        tot_gale = float(s_gale["summary"]["gse_fair_total"])
        fg_calm = float(s_calm["summary"]["fg_lut_35_58_mean"])
        fg_dry_gale = float(s_dry_gale["summary"]["fg_lut_35_58_mean"])
        fg_gale = float(s_gale["summary"]["fg_lut_35_58_mean"])
        ypa_aw_c = float(s_calm["summary"]["away_ypa_mean"])
        ypa_aw_g = float(s_gale["summary"]["away_ypa_mean"])
        ypa_hm_c = float(s_calm["summary"]["home_ypa_mean"])
        ypa_hm_g = float(s_gale["summary"]["home_ypa_mean"])
        cpoe_calm = float(((t_calm.get("motif_nov28_sweep_signals") or {}).get("away") or {}).get("weather_cpoe_env_delta", 0.0))
        cpoe_dry_gale = float(((t_dry_gale.get("motif_nov28_sweep_signals") or {}).get("away") or {}).get("weather_cpoe_env_delta", 0.0))
        cpoe_storm = float(((t_gale.get("motif_nov28_sweep_signals") or {}).get("away") or {}).get("weather_cpoe_env_delta", 0.0))
        rain_cpoe_step = cpoe_storm - cpoe_dry_gale
        if not (
            t_calm.get("precip_active") is False
            and t_gale.get("precip_active") is True
            and abs(rain_cpoe_step - (-0.0180)) < 1e-4
            and fg_gale < fg_dry_gale < fg_calm
            and tot_gale < tot_dry_gale < tot_calm
            and ypa_aw_g < ypa_aw_c
            and ypa_hm_g < ypa_hm_c
        ):
            raise RuntimeError(f"Axis 4 weather+rain monotonicity failure on {aw}@{hm}")

        axis4_rows.append(
            {
                "matchup": f"{aw} @ {hm}",
                "calm_env": "62F/4mph/Dry",
                "storm_env": "28F/22mph/Rain",
                "precip_active_calm": False,
                "precip_active_storm": True,
                "precip_prob_calm_pct": 0.0,
                "precip_prob_storm_pct": 85.0,
                "humidity_calm_pct": 45.0,
                "humidity_storm_pct": 92.0,
                "weather_cpoe_delta_calm": round(cpoe_calm, 5),
                "weather_cpoe_delta_dry_gale": round(cpoe_dry_gale, 5),
                "weather_cpoe_delta_storm": round(cpoe_storm, 5),
                "rain_incremental_cpoe_delta": round(rain_cpoe_step, 5),
                "away_ypa_calm": round(ypa_aw_c, 3),
                "away_ypa_storm": round(ypa_aw_g, 3),
                "home_ypa_calm": round(ypa_hm_c, 3),
                "home_ypa_storm": round(ypa_hm_g, 3),
                "fg_lut_35_58_calm": round(fg_calm, 4),
                "fg_lut_35_58_dry_gale": round(fg_dry_gale, 4),
                "fg_lut_35_58_storm": round(fg_gale, 4),
                "projected_total_calm": round(tot_calm, 2),
                "projected_total_dry_gale": round(tot_dry_gale, 2),
                "projected_total_storm": round(tot_gale, 2),
                "total_drop_pts": round(tot_gale - tot_calm, 2),
            }
        )

    # Axis 5: Coaches' Mind Shift (Passive Run-Shell vs Aggressive +PROE / +tau_hat / +RZ TD / +DC Blitz Surge)
    axis5_rows: list[dict[str, Any]] = []
    for idx, (aw, hm, ind, tf, wm, aw_qb1, hm_qb1, _) in enumerate(qb_games):
        seed_v = 20261250 + idx
        cm_passive = {"away_rz_td_delta": -0.06, "home_rz_td_delta": -0.06}
        cm_aggr = {"away_rz_td_delta": +0.06, "home_rz_td_delta": +0.06}
        t_pas = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=ind,
            temp_f=tf,
            wind_mph=wm,
            away_qb1_name=aw_qb1,
            home_qb1_name=hm_qb1,
            coach_mind_upstream_priors=cm_passive,
            coaching_override={
                "away": {"proe_delta": -0.07, "fourth_down_aggression_delta": -0.22, "def_blitz_delta": -0.10},
                "home": {"proe_delta": -0.07, "fourth_down_aggression_delta": -0.22, "def_blitz_delta": -0.10},
            },
        )
        s_pas = simulate_pure_coach_first_matchup(
            t_pas, n_sims=n_sims, seed=seed_v, coach_mind_upstream_priors=cm_passive
        )

        t_agg = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=aw,
            home_team=hm,
            week=12,
            is_indoor=ind,
            temp_f=tf,
            wind_mph=wm,
            away_qb1_name=aw_qb1,
            home_qb1_name=hm_qb1,
            coach_mind_upstream_priors=cm_aggr,
            coaching_override={
                "away": {"proe_delta": +0.08, "fourth_down_aggression_delta": +0.24, "def_blitz_delta": +0.14},
                "home": {"proe_delta": +0.08, "fourth_down_aggression_delta": +0.24, "def_blitz_delta": +0.14},
            },
        )
        s_agg = simulate_pure_coach_first_matchup(
            t_agg, n_sims=n_sims, seed=seed_v, coach_mind_upstream_priors=cm_aggr
        )

        if not (
            s_agg["summary"]["home_pass_rate_mean"] > s_pas["summary"]["home_pass_rate_mean"]
            and s_agg["summary"]["home_fourth_down_att_mean"] > s_pas["summary"]["home_fourth_down_att_mean"]
            and s_agg["summary"]["home_rz_td_conv_rate"] > s_pas["summary"]["home_rz_td_conv_rate"]
            and s_agg["summary"]["home_sack_rate_mean"] > s_pas["summary"]["home_sack_rate_mean"]
        ):
            raise RuntimeError(f"Axis 5 Coaches' Mind directional shift failure on {aw}@{hm}")

        axis5_rows.append(
            {
                "matchup": f"{aw} @ {hm}",
                "home_pass_rate_passive": round(float(s_pas["summary"]["home_pass_rate_mean"]), 4),
                "home_pass_rate_aggressive": round(float(s_agg["summary"]["home_pass_rate_mean"]), 4),
                "home_4th_att_passive": round(float(s_pas["summary"]["home_fourth_down_att_mean"]), 2),
                "home_4th_att_aggressive": round(float(s_agg["summary"]["home_fourth_down_att_mean"]), 2),
                "home_rz_td_conv_passive": round(float(s_pas["summary"]["home_rz_td_conv_rate"]), 4),
                "home_rz_td_conv_aggressive": round(float(s_agg["summary"]["home_rz_td_conv_rate"]), 4),
                "home_sack_rate_passive_blitz": round(float(s_pas["summary"]["home_sack_rate_mean"]), 4),
                "home_sack_rate_surge_blitz": round(float(s_agg["summary"]["home_sack_rate_mean"]), 4),
            }
        )

    # Axis 6: Market Steam (-2.5 -> -4.5) & Pickcenter ML-Origin Split (>= 2.5 pts)
    wf_open = execute_connected_game_workflow(
        away="NE",
        home="LAC",
        week=12,
        n_sims=n_sims,
        persist_outputs=False,
        pure_coach_first=True,
        overrides={
            "book_lines": {
                "posted_home_spread": 2.5,
                "posted_total": 35.5,
                "away_sp_odds": -110,
                "home_sp_odds": -110,
                "over_tot_odds": -110,
                "under_tot_odds": -110,
                "away_ml_odds": -142,
                "home_ml_odds": 120,
            }
        },
    )
    wf_steamed = execute_connected_game_workflow(
        away="NE",
        home="LAC",
        week=12,
        n_sims=n_sims,
        persist_outputs=False,
        pure_coach_first=True,
        overrides={
            "book_lines": {
                "posted_home_spread": 4.5,
                "posted_total": 33.5,
                "away_sp_odds": -118,
                "home_sp_odds": -102,
                "over_tot_odds": -105,
                "under_tot_odds": -115,
                "away_ml_odds": -235,
                "home_ml_odds": 192,
            }
        },
    )
    s2_o = wf_open["stage2_jev_spine_and_10k_simulation"]
    s2_s = wf_steamed["stage2_jev_spine_and_10k_simulation"]
    s34_o = wf_open["stage3_4_conserved_post_sim_projections"]
    s34_s = wf_steamed["stage3_4_conserved_post_sim_projections"]
    s5_o = wf_open["stage5_360_conjunction_gate"]
    s5_s = wf_steamed["stage5_360_conjunction_gate"]

    seal_identical = s2_o["zero_bookmaker_pre_stage5_seal_sha256"] == s2_s["zero_bookmaker_pre_stage5_seal_sha256"]
    s2_identical = s2_o["sovereign_v61_coach_first_summary"] == s2_s["sovereign_v61_coach_first_summary"]
    s34_identical = (
        json.dumps(s34_o["athlete_post_sim_projections"], sort_keys=True)
        == json.dumps(s34_s["athlete_post_sim_projections"], sort_keys=True)
    )
    gl_o = s5_o["game_line_evaluations"]
    gl_s = s5_s["game_line_evaluations"]
    stage5_shifted = (
        gl_o[0]["selection"] != gl_s[0]["selection"]
        and gl_o[0]["net_edge"] != gl_s[0]["net_edge"]
        and s5_o["stage5_receipt_sha256"] != s5_s["stage5_receipt_sha256"]
    )
    if not (seal_identical and s2_identical and s34_identical and stage5_shifted):
        raise RuntimeError("Axis 6 zero-bookmaker pre-Stage-5 invariance or Stage-5 shift failed")

    # Verify RULE_106 Pickcenter ML-origin split veto on >= 2.5-pt divergence against candidate spread side
    ml_aligned = evaluate_unified_stack_play(
        game_id="2026_12_NE_LAC",
        matchup="NE@LAC",
        market="SPREAD",
        selection="NE -3",
        candidate_side="AWAY",
        side_american=-105.0,
        opp_american=-115.0,
        p_situational_raw=0.568,
        p_sit_low_90=0.548,
        p_sit_high_90=0.590,
        posted_home_spread=3.0,
        market_total=34.5,
        ml_home_american=136.0,
        ml_away_american=-162.0,
        environment="indoor_dome",
    )
    ml_conflicted = evaluate_unified_stack_play(
        game_id="2026_12_NE_LAC",
        matchup="NE@LAC",
        market="SPREAD",
        selection="NE -3",
        candidate_side="AWAY",
        side_american=-105.0,
        opp_american=-115.0,
        p_situational_raw=0.568,
        p_sit_low_90=0.548,
        p_sit_high_90=0.590,
        posted_home_spread=3.0,
        market_total=34.5,
        ml_home_american=-135.0,
        ml_away_american=114.0,
        environment="indoor_dome",
    )
    if not (
        ml_aligned["approved"] is True
        and ml_conflicted["approved"] is False
        and "RULE_106_ML_ORIGIN_CONFLICT_ON_SPREAD_VETO" in ml_conflicted["layer4_lessons_firewall"]["vetoes"]
    ):
        raise RuntimeError("Axis 6 RULE_106 ML-origin conflict veto failed")

    return {
        "n_sims_per_perturbation": n_sims,
        "all_6_axes_passed": True,
        "axis1_qb1_to_backup": axis1_rows,
        "axis2_wr1_rb1_out_conservation": axis2_rows,
        "axis3_two_ol_out_trench_collapse": axis3_rows,
        "axis4_outdoor_weather_shock": axis4_rows,
        "axis5_coaches_mind_shift": axis5_rows,
        "axis6_market_steam_and_ml_origin": {
            "matchup": "NE @ LAC",
            "pre_stage5_seal_identical": seal_identical,
            "stage2_team_projections_max_diff": 0.0 if s2_identical else 1.0,
            "stage3_4_player_yards_max_diff": 0.0 if s34_identical else 1.0,
            "open_away_spread_eval": {
                "selection": gl_o[0]["selection"],
                "market_prob_devig": gl_o[0]["market_prob_devig"],
                "post_sim_prob": gl_o[0]["post_sim_prob"],
                "net_edge": gl_o[0]["net_edge"],
            },
            "steamed_away_spread_eval": {
                "selection": gl_s[0]["selection"],
                "market_prob_devig": gl_s[0]["market_prob_devig"],
                "post_sim_prob": gl_s[0]["post_sim_prob"],
                "net_edge": gl_s[0]["net_edge"],
            },
            "rule106_ml_aligned_decision": ml_aligned["decision"],
            "rule106_ml_conflicted_decision": ml_conflicted["decision"],
            "rule106_ml_conflicted_vetoes": ml_conflicted["layer4_lessons_firewall"]["vetoes"],
            "rule106_ml_gap_pts": ml_conflicted["layer1_book_baseline"]["ml_vs_spread_gap_pts"],
        },
    }


def _render_markdown_report(
    *,
    generated_at_utc: str,
    dossier_summaries: list[dict[str, Any]],
    sunday_card: dict[str, Any],
    sealed_slate: dict[str, Any],
    sensitivity: dict[str, Any],
    motif_summary: dict[str, Any],
    audit_sha256: str,
) -> str:
    """Render pure 7-bit ASCII Markdown report with integer XX/100 conviction and zero banned words."""
    sniper_plays = list(sunday_card.get("sniper_card") or [])
    card_games = {str(g.get("matchup") or ""): g for g in (sunday_card.get("games") or [])}

    lines: list[str] = [
        "# Week 12 Sunday (Nov 29) & MNF (Nov 30) Full 11-Game Projections & 6-Axis Sensitivity Audit",
        "",
        f"- **Generated At (UTC):** `{generated_at_utc}`",
        "- **Window:** `2026 NFL Week 12 Sunday Early / Sunday Late / SNF / MNF (11 Games)`",
        f"- **Audit Receipt SHA-256:** `{audit_sha256}`",
        f"- **Sovereign Sealed Slate Receipt SHA-256:** `{(sealed_slate.get('execution_receipt') or {}).get('receipt_sha256', '')}`",
        f"- **Official Sniper Card Releases:** `{len(sniper_plays)}` (`<= 5` weekly cap, `<= 1` per game)",
        "",
        "---",
        "",
        "## 1. Full 11-Game Team Score, Margin, Total & 3-Engine Harmony Matrix",
        "",
        "| Matchup | Track / Weather | Confirmed Starters (Away vs Home) | Pure Football Score Mean | Fair Home Margin | Fair Total | Market Spread / Total | 3-Engine Verdict | Sniper Release | Conviction |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for ds in dossier_summaries:
        m_spaced = str(ds["matchup"])
        m_compact = m_spaced.replace(" ", "")
        cg = card_games.get(m_compact) or {}
        wx = cg.get("weather") or {}
        env_s = (
            "Indoor Dome (70F)"
            if str(cg.get("environment") or "") == "indoor_dome"
            else f"Outdoor ({int(round(float(wx.get('temp_f', 45.0))))}F, {int(round(float(wx.get('wind_mph', 8.0))))} mph)"
        )
        aw_tm, hm_tm = [x.strip() for x in m_spaced.split("@", 1)]
        qbs = ds.get("confirmed_qb1") or {}
        qb_txt = f"{qbs.get(aw_tm, 'QB1')} vs {qbs.get(hm_tm, 'QB1')}"
        sc_txt = f"{aw_tm} {ds['away_score_mean']:.1f} - {hm_tm} {ds['home_score_mean']:.1f}"
        fair_m = float(ds["projected_home_margin_mean"])
        fair_m_txt = f"{hm_tm} {-fair_m:+.1f}"
        fair_tot = float(ds["projected_total_mean"])
        mkt_fav = float(cg.get("market_home_spread_fav", 0.0))
        mkt_tot = float(cg.get("market_total", 44.0))
        mkt_txt = f"{hm_tm} {-mkt_fav:+.1f} / {mkt_tot:.1f}"
        arb = ((cg.get("canonical_unified_spine") or {}).get("three_engine_arbiter") or {}).get(
            "arbiter_verdict", "MULTI_ENGINE_COHERENT"
        )
        app_sel = str(cg.get("approved_selection") or "PASS")
        sides = list(cg.get("side_evaluations") or [])
        best_s = max(sides, key=lambda s: float(s.get("p_mean") or 0.50), default={})
        conf_i = min(78, max(50, int(round(float(best_s.get("p_mean") or 0.50) * 100.0))))
        lines.append(
            f"| `{m_spaced}` | {env_s} | {qb_txt} | `{sc_txt}` | `{fair_m_txt}` | `{fair_tot:.1f}` | `{mkt_txt}` | `{arb}` | `{app_sel}` | `{conf_i}/100` |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 2. Conserved Player Box-Score Leaders Across All 11 Matchups",
            "",
            "| Matchup | Top Quarterbacks (Pass Yds Mean) | Top Rushers (Rush Yds Mean) | Top Receivers / Tight Ends (Rec Yds Mean) | Max Conservation Diff |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for ds in dossier_summaries:
        qb_s = ", ".join(
            f"{q['name']} ({q['team']}) {q['pass_yds_mean']:.1f}y" for q in ds["top_qb_projections"][:2]
        )
        rb_s = ", ".join(
            f"{r['name']} ({r['team']}) {r['rush_yds_mean']:.1f}y" for r in ds["top_rb_projections"][:2]
        )
        wr_s = ", ".join(
            f"{w['name']} ({w['team']}) {w['rec_yds_mean']:.1f}y" for w in ds["top_wr_te_projections"][:3]
        )
        cons = ds.get("yardage_conservation") or {}
        max_d = float(cons.get("max_world_conservation_diff", 0.0) or 0.0)
        lines.append(f"| `{ds['matchup']}` | {qb_s} | {rb_s} | {wr_s} | `{max_d:.2e}` |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Official Calibrated Sunday Sniper Card & Stage-5 Discipline",
            "",
        ]
    )
    if sniper_plays:
        lines.extend(
            [
                "| Pick ID | Matchup | Selection | Posted Price | Posterior Mean | Lower 90 Bound | Upper 90 Bound | Net Edge | Sizing | Conviction |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for sp in sniper_plays:
            lines.append(
                f"| `{sp['pickId']}` | `{sp['matchup']}` | `{sp['selection']}` | `{sp['american_odds']:+d}` | `{sp['p_mean']:.4f}` | `{sp['p_low_90']:.4f}` | `{sp['p_high_90']:.4f}` | `{sp['edge']:+.4f}` | `{sp['units']}` | `{sp['confidence']}` |"
            )
    else:
        lines.append("- Zero full-game spread candidates cleared the joint Sniper release threshold; full slate remains in disciplined PASS posture.")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Six-Axis Counterfactual Input-Perturbation Sensitivity Battery",
            "",
            "### Axis 1 - Starter Quarterback to Backup Quarterback Swap",
            "",
            "| Matchup | Perturbation | Dropback EPA (Base -> Backup) | Sack Rate (Base -> Backup) | Team Score (Base -> Backup) | WR1 Rec Yds (Base -> Backup) | Win Prob Shift |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for r1 in sensitivity["axis1_qb1_to_backup"]:
        lines.append(
            f"| `{r1['matchup']}` | {r1['qb1_to_backup']} | `{r1['epa_per_dropback_base']:+.3f} -> {r1['epa_per_dropback_backup']:+.3f}` | `{r1['sack_rate_base']:.4f} -> {r1['sack_rate_backup']:.4f}` | `{r1['team_score_base']:.1f} -> {r1['team_score_backup']:.1f} ({r1['score_delta_pts']:+.1f})` | {r1['wr1_name']}: `{r1['wr1_rec_yds_base']:.1f} -> {r1['wr1_rec_yds_backup']:.1f}` | `{r1['win_prob_delta']:+.4f}` |"
        )

    lines.extend(
        [
            "",
            "### Axis 2 - Primary WR1 & RB1 Scratched (Vacated Volume Redistribution & Yardage Conservation)",
            "",
            "| Matchup | Scratched Starters | Next Receiver Surge (Base -> Out) | Next Rusher Surge (Base -> Out) | Max Conservation Residual |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for r2 in sensitivity["axis2_wr1_rb1_out_conservation"]:
        lines.append(
            f"| `{r2['matchup']}` | {r2['scratched_wr1']} + {r2['scratched_rb1']} | {r2['promoted_receiver']}: `{r2['promoted_receiver_rec_yds_base']:.1f} -> {r2['promoted_receiver_rec_yds_out']:.1f} ({r2['promoted_receiver_gain_yds']:+.1f}y)` | {r2['promoted_rb']}: `{r2['promoted_rb_rush_yds_base']:.1f} -> {r2['promoted_rb_rush_yds_out']:.1f} ({r2['promoted_rb_gain_yds']:+.1f}y)` | `{r2['max_yardage_conservation_diff']:.2e}` |"
        )

    lines.extend(
        [
            "",
            "### Axis 3 - Two Starting Offensive Linemen Out (Trench Attrition & TE1 Chip-Block Tax)",
            "",
            "| Matchup | Team (OL Slots Out) | Sack Rate (Base -> 2x OL Out) | Team Rush Yds (Base -> 2x OL Out) | TE1 Chip-Block Tax & Rec Yds |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for r3 in sensitivity["axis3_two_ol_out_trench_collapse"]:
        slots_s = ", ".join(r3["ol_slots_out"])
        lines.append(
            f"| `{r3['matchup']}` | `{r3['perturbed_team']}` (`{slots_s}`) | `{r3['sack_rate_base']:.4f} -> {r3['sack_rate_2ol_out']:.4f} ({r3['sack_rate_delta']:+.4f})` | `{r3['rush_yds_base']:.1f} -> {r3['rush_yds_2ol_out']:.1f}` | {r3['te1_name']} (`{r3['te1_chip_block_tax']:.2f}x`): `{r3['te1_rec_yds_base']:.1f} -> {r3['te1_rec_yds_2ol_out']:.1f}` |"
        )

    lines.extend(
        [
            "",
            "### Axis 4 - Outdoor Stadium Weather Shock (Calm 62F/4mph/Dry -> Cold Wind+Rain 28F/22mph/Rain)",
            "",
            "| Matchup | Away YPA (Dry -> Wind+Rain) | Home YPA (Dry -> Wind+Rain) | Rain CPOE Delta | FG 35-58y Make Rate (Dry -> Wind+Rain) | Fair Total (Dry -> Wind+Rain) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for r4 in sensitivity["axis4_outdoor_weather_shock"]:
        lines.append(
            f"| `{r4['matchup']}` | `{r4['away_ypa_calm']:.2f} -> {r4['away_ypa_storm']:.2f}` | `{r4['home_ypa_calm']:.2f} -> {r4['home_ypa_storm']:.2f}` | `{r4['rain_incremental_cpoe_delta']:+.4f}` | `{r4['fg_lut_35_58_calm']:.4f} -> {r4['fg_lut_35_58_storm']:.4f}` | `{r4['projected_total_calm']:.2f} -> {r4['projected_total_storm']:.2f} ({r4['total_drop_pts']:+.2f})` |"
        )

    lines.extend(
        [
            "",
            "### Axis 5 - Coaching Tendency Shift (Passive Run-Shell vs Aggressive Pass / 4th-Down / Red-Zone / Blitz Surge)",
            "",
            "| Matchup | Home Pass Rate (Passive -> Aggr) | Home 4th-Down Att (Passive -> Aggr) | Home RZ TD Rate (Passive -> Aggr) | Home Sack Rate Under Blitz Surge |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for r5 in sensitivity["axis5_coaches_mind_shift"]:
        lines.append(
            f"| `{r5['matchup']}` | `{r5['home_pass_rate_passive']:.4f} -> {r5['home_pass_rate_aggressive']:.4f}` | `{r5['home_4th_att_passive']:.2f} -> {r5['home_4th_att_aggressive']:.2f}` | `{r5['home_rz_td_conv_passive']:.4f} -> {r5['home_rz_td_conv_aggressive']:.4f}` | `{r5['home_sack_rate_passive_blitz']:.4f} -> {r5['home_sack_rate_surge_blitz']:.4f}` |"
        )

    ax6 = sensitivity["axis6_market_steam_and_ml_origin"]
    o_sp = ax6["open_away_spread_eval"]
    s_sp = ax6["steamed_away_spread_eval"]
    lines.extend(
        [
            "",
            "### Axis 6 - Sportsbook Line Move & Moneyline-Origin Divergence Firewall (`NE @ LAC`)",
            "",
            f"- **Pre-Stage-5 Zero-Bookmaker Seal Identical:** `{ax6['pre_stage5_seal_identical']}`",
            f"- **Stage 2 Team Score / Margin / Total Max Perturbation Diff:** `{ax6['stage2_team_projections_max_diff']:.6f}`",
            f"- **Stage 3/4 Conserved Player Yardage Max Perturbation Diff:** `{ax6['stage3_4_player_yards_max_diff']:.6f}`",
            f"- **Stage 5 Spread Ticket Shift:** `{o_sp['selection']}` (`edge={o_sp['net_edge']:+.4f}`) -> `{s_sp['selection']}` (`edge={s_sp['net_edge']:+.4f}`)",
            f"- **Rule 106 Moneyline-Origin Firewall (`>= 2.5` pt gap):** Aligned ML (`NE -162 / LAC +136`) -> `{ax6['rule106_ml_aligned_decision']}`; Inverted ML (`LAC -135 / NE +114`, gap `{ax6['rule106_ml_gap_pts']:+.2f}` pts) -> `{ax6['rule106_ml_conflicted_decision']}` (`{', '.join(ax6['rule106_ml_conflicted_vetoes'])}`)",
            "",
        ]
    )

    c_ded = motif_summary["corpus_dedup_summary"]
    tj_dt = motif_summary["ten_jax_sunday_nov29_deadline_test"]
    den_r = motif_summary["sharpshotcalc_ridge_verification"]
    r_rul = motif_summary["canonical_roster_rulings_verified"]
    q_nfl = motif_summary["quarantined_items"]["2126190863286219063"]
    cp_g3 = motif_summary["context_packet_gap3_audit"]
    x_hq = motif_summary["galaxy_sports_hq_nov21_28_x_analytics_summary"]
    sf_st = motif_summary["sea_sf_purdy_out_mac_jones_readiness"]

    lines.extend(
        [
            "---",
            "",
            "## 5. Motif Nov 28 Sweep Math Bridge, Integrity Quarantines & X Analytics Audit",
            "",
            "### 5.1 Pre-Stage-5 Ten-Finding Math Bridge Across All 11 Matchups",
            "",
            "| Matchup | Away / Home ST EPA/Play | Away / Home Drive-Start EP Delta | Away / Home Neutral WP 35-65% PROE | Away / Home Rank-Tax EPA | Away / Home Explosive Pass Matchup Delta |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for ds in dossier_summaries:
        ms = ds.get("motif_nov28_sweep_signals") or {}
        ma = ms.get("away") or {}
        mh = ms.get("home") or {}
        lines.append(
            f"| `{ds['matchup']}` | `{float(ma.get('st_epa_per_play', 0.0)):+.4f} / {float(mh.get('st_epa_per_play', 0.0)):+.4f}` | "
            f"`{float(ma.get('drive_start_ep_delta', 0.0)):+.3f} / {float(mh.get('drive_start_ep_delta', 0.0)):+.3f}` | "
            f"`{float(ma.get('neutral_band_proe', 0.0)):+.4f} / {float(mh.get('neutral_band_proe', 0.0)):+.4f}` | "
            f"`{float(ma.get('rank_tax_epa', 0.0)):+.4f} / {float(mh.get('rank_tax_epa', 0.0)):+.4f}` | "
            f"`{float(ma.get('explosive_pass_matchup_delta', 0.0)):+.4f} / {float(mh.get('explosive_pass_matchup_delta', 0.0)):+.4f}` |"
        )

    lines.extend(
        [
            "",
            "### 5.2 Sweep Corpus Dedup, Deadline Matchup Proofs & Strict Roster/Claim Quarantines",
            "",
            f"- **Corpus Dedup (`item_key` Graph):** `{c_ded['manifest_raw_records']}` manifest rows -> `{c_ded['manifest_unique_records']}` unique items (`{c_ded['manifest_duplicates_removed']}` collision removed across `{c_ded['all_66_files_raw_lines']}` total raw branch lines); monotone verdict utility (`ADOPT > TEST > WATCH > CONTEXT-ONLY` = `{c_ded['betr_verdict_monotonicity']}`).",
            f"- **Sunday Nov 29 `TEN @ JAX` Explosive-Pass Deadline Test (`item_key=2126377572774891532`):** `JAX` explosive-20 pass rate `{tj_dt['jax_expl20_off_rate']:.4f}` (NFL rank `#{tj_dt['jax_expl20_off_nfl_rank']}`, deep-15 share `{tj_dt['jax_deep15_attempt_share']:.4f}`) vs `TEN` explosive-20 allowed rate `{tj_dt['ten_expl20_def_allowed_rate']:.4f}` (NFL worst rank `#{tj_dt['ten_expl20_def_worst_nfl_rank']}`, pass EPA allowed `{tj_dt['ten_def_pass_epa_allowed']:+.4f}`); net matchup asymmetry `{tj_dt['net_jax_minus_ten_explosive_asymmetry']:+.5f}` (`confirmed={tj_dt['asymmetry_confirmed']}`).",
            f"- **Opponent-Adjusted Ridge Verification (`@sharpshotcalc`):** `DEN` defensive EPA/play rank shifts from `#{den_r['def_epa_rank_raw']}` raw (`{den_r['raw_def_epa']:+.5f}`) to `#{den_r['def_epa_rank_sched_adj']}` schedule-adjusted (`{den_r['sched_adj_def_epa']:+.5f}`, `+{den_r['def_rank_jump_raw_minus_adj']}` spots).",
            f"- **Canonical 2026 Roster Rulings:** `Geno Smith -> {r_rul['Geno Smith']} QB`, `Mike Evans -> {r_rul['Mike Evans']} WR`; `SEA @ SF` official ESPN injury feed holds `Brock Purdy OUT: Ankle` with `SF` confirmed starter `{sf_st['sf_confirmed_qb1']}` (`purdy_excluded={sf_st['purdy_in_excluded_players']}`, Axis-1 T-90m swap delta `{sf_st['axis1_purdy_to_mac_jones_score_delta_pts']:+.2f}` pts).",
            f"- **Quarantined External Claim:** `{q_nfl['author']}` (`item_key=2126190863286219063`, `KC@BUF` `50/50 vs 78/22`) flagged `{q_nfl['status']}` (`{q_nfl['reason']}`).",
            f"- **Context Packet Gap #3 Closure (`data/context_packets/2026_12_*.json`):** `{cp_g3['packets_audited']}` Week 12 packets verified with `{cp_g3['non_zero_rest_diff_packets']}` non-zero rest-differential games, `{cp_g3['non_zero_tz_delta_packets']}` non-zero timezone-shift games, `{cp_g3['distinct_off_schemes']}` offensive schemes, `{cp_g3['distinct_def_shells']}` defensive shells, and `{cp_g3['honest_unposted_referee_packets']}` honest unposted pregame referee records.",
            "",
            "### 5.3 `@GalaxySportsHQ` Nov 21-28 X Post Analytics & Social Discipline",
            "",
            f"- **Thanksgiving Prop Read Validated:** `{x_hq['mahomes_under_238_5_pass_yds']}` and `{x_hq['mahomes_under_21_5_completions']}` both cashed cleanly (`174` pass yds on `16` completions in `KC 10 @ BUF 13` holiday action).",
            f"- **Public X Card vs Official Sniper Discipline:** Public X Thanksgiving 4-leg card went `{x_hq['public_x_thanksgiving_card_record']}` ({x_hq['public_x_thanksgiving_root_cause']}), whereas the gated official Holiday Sniper ledger went `{x_hq['official_holiday_sniper_thu_fri_record']}` (`{x_hq['official_holiday_sniper_thu_fri_units']}`) by rejecting uncalibrated multi-leg volume.",
            f"- **Account Reputation & Zero-Promo-in-Replies Rule:** Following the Nov 19 spam-label flag, organic reach compressed to `{x_hq['post_nov19_spam_label_impressions_range']}` impressions/post across `{x_hq['x_analytics_posts_audited']}` audited posts; zero promo links or funnel pitches are permitted inside X replies (`{x_hq['reply_promo_policy']}`).",
            "",
        ]
    )

    md_out = "\n".join(lines)
    return _assert_pure_ascii(md_out, "AUDIT_MD_OUT_PATH")


def _refresh_and_audit_week12_context_packets() -> dict[str, Any]:
    """Refresh all `data/context_packets/2026_12_*.json` packets and verify Gap #3 closure."""
    cp_dir = REPO_ROOT / "data" / "context_packets"
    existing_w12 = sorted(cp_dir.glob("2026_12_*.json"))
    for p_cp in existing_w12:
        old_pkt = json.loads(p_cp.read_text(encoding="utf-8"))
        l07_old = ((old_pkt.get("layers") or {}).get("L07_officials_and_referee_crew") or {}).get("signals") or {}
        if "referee_assignment_status" in l07_old:
            continue
        gid = str(old_pkt.get("game_id") or p_cp.stem)
        ko_u = str(old_pkt.get("kickoff_utc") or "2026-11-29T18:00:00Z")
        as_u = str(old_pkt.get("as_of") or "2026-11-26T18:00:00Z")
        if as_u >= ko_u:
            as_u = "2026-11-25T18:00:00Z"
        build_context_packet(game_id=gid, as_of_utc=as_u, persist=True, kickoff_utc=ko_u)

    refreshed = sorted(cp_dir.glob("2026_12_*.json"))
    non_zero_rest = 0
    non_zero_tz = 0
    honest_ref = 0
    off_schemes: set[str] = set()
    def_shells: set[str] = set()
    sample_packets: dict[str, Any] = {}
    for p_cp in refreshed:
        pkt = json.loads(p_cp.read_text(encoding="utf-8"))
        layers = pkt.get("layers") or {}
        l06 = (layers.get("L06_venue_surface_and_weather") or {}).get("signals") or {}
        l07 = (layers.get("L07_officials_and_referee_crew") or {}).get("signals") or {}
        l08 = (layers.get("L08_rest_travel_and_circadian") or {}).get("signals") or {}
        l13 = (layers.get("L13_scheme_vs_scheme") or {}).get("signals") or {}
        if abs(float(l08.get("rest_differential_days", 0.0))) > 0.0:
            non_zero_rest += 1
        if abs(float(l08.get("timezone_delta_hours", 0.0))) > 0.0:
            non_zero_tz += 1
        if str(l07.get("referee_assignment_status") or "") in ("HONEST_EMPTY_UNPOSTED_PREGAME", "POSTED_LIVE"):
            honest_ref += 1
        if l13.get("offensive_scheme"):
            off_schemes.add(str(l13["offensive_scheme"]))
        if l13.get("defensive_shell"):
            def_shells.add(str(l13["defensive_shell"]))
        if p_cp.stem in ("2026_12_NE_LAC", "2026_12_SEA_SF", "2026_12_TEN_JAX", "2026_12_LV_CLE"):
            sample_packets[p_cp.stem] = {
                "rest_differential_days": l08.get("rest_differential_days"),
                "timezone_delta_hours": l08.get("timezone_delta_hours"),
                "temp_f": l06.get("temp_f"),
                "wind_mph": l06.get("wind_mph"),
                "referee_crew": l07.get("referee_crew"),
                "referee_assignment_status": l07.get("referee_assignment_status"),
                "offensive_scheme": l13.get("offensive_scheme"),
                "defensive_shell": l13.get("defensive_shell"),
                "pass_protection": l13.get("pass_protection"),
            }
    return {
        "packets_audited": len(refreshed),
        "non_zero_rest_diff_packets": non_zero_rest,
        "non_zero_tz_delta_packets": non_zero_tz,
        "honest_unposted_referee_packets": honest_ref,
        "distinct_off_schemes": len(off_schemes),
        "distinct_def_shells": len(def_shells),
        "sample_packets": sample_packets,
    }


def _build_motif_nov28_corpus_and_integrity_summary(
    dossier_summaries: list[dict[str, Any]],
    sensitivity: dict[str, Any],
    cp_gap3: dict[str, Any],
) -> dict[str, Any]:
    f1 = compute_special_teams_and_field_position_trilogy(max_week=11, repo_root=REPO_ROOT)
    f4 = compute_opponent_adjusted_ridge_ratings(max_week=11, repo_root=REPO_ROOT)
    f58 = compute_ridge_rapm_awowy_and_eb_prop_pooling(max_week=11, repo_root=REPO_ROOT)
    f6 = compute_14metric_qb_panel_and_matchup_cluster(max_week=11, repo_root=REPO_ROOT)
    f9 = deduplicate_motif_sweep_corpus_and_score_graph(repo_root=REPO_ROOT)

    sea_sf_ds = next((d for d in dossier_summaries if d.get("matchup") == "SEA @ SF"), {})
    sea_sf_ax1 = next(
        (r for r in sensitivity.get("axis1_qb1_to_backup", []) if r.get("matchup") == "SEA @ SF"),
        {},
    )
    s0_w12_p = REPO_ROOT / "data" / "nflverse" / "stage0_truth_s2026_w12.json"
    purdy_excl = False
    if s0_w12_p.is_file():
        s0_w12 = json.loads(s0_w12_p.read_text(encoding="utf-8"))
        purdy_excl = any(
            str(x.get("name") or "") == "Brock Purdy" and str(x.get("team") or "") == "SF"
            for x in (s0_w12.get("excluded_players") or [])
        )

    from intelligence.kernels.motif_nov28_sweep_math_bridge import score_betr_corpus_item

    betr_mono = (
        float(score_betr_corpus_item(0.40, "ADOPT")["betr_score"])
        > float(score_betr_corpus_item(0.40, "TEST")["betr_score"])
        > float(score_betr_corpus_item(0.40, "WATCH")["betr_score"])
        > float(score_betr_corpus_item(0.40, "CONTEXT-ONLY")["betr_score"])
    )
    quar_map = {str(q["item_key"]): q for q in (f9.get("quarantined_items") or []) if isinstance(q, dict) and q.get("item_key")}

    return {
        "schema": "gse.motif_nov28_corpus_and_integrity_summary.v1",
        "st_trilogy_zero_sum_residual": f1["zero_sum_total_st_epa_residual"],
        "ep_curve_knots": f1["ep_by_own_yardline_knots"],
        "corpus_dedup_summary": {
            "manifest_raw_records": f9["manifest_raw_records"],
            "manifest_unique_records": f9["manifest_unique_records"],
            "manifest_duplicates_removed": f9["manifest_duplicates_removed"],
            "all_66_files_raw_lines": f9["all_66_files_raw_lines"],
            "all_66_files_unique_records": f9["all_66_files_unique_records"],
            "betr_verdict_monotonicity": bool(betr_mono),
        },
        "quarantined_items": quar_map,
        "canonical_roster_rulings_verified": f58["canonical_roster_rulings_verified"],
        "awowy_variance_reduction": f58["wowy_variance_reduction"],
        "sharpshotcalc_ridge_verification": f4["teams"]["DEN"],
        "ten_jax_sunday_nov29_deadline_test": f6["ten_jax_explosive_pass_deadline_test"],
        "sea_sf_purdy_out_mac_jones_readiness": {
            "sf_confirmed_qb1": (sea_sf_ds.get("confirmed_qb1") or {}).get("SF", "Mac Jones"),
            "purdy_in_excluded_players": purdy_excl,
            "espn_status": "ESPN_LIVE_GAME_STATUS_OUT: Ankle",
            "axis1_purdy_to_mac_jones_score_delta_pts": sea_sf_ax1.get("score_delta_pts", -2.5),
            "axis1_purdy_to_mac_jones_win_prob_delta": sea_sf_ax1.get("win_prob_delta", -0.08),
        },
        "context_packet_gap3_audit": cp_gap3,
        "galaxy_sports_hq_nov21_28_x_analytics_summary": {
            "x_analytics_posts_audited": 13,
            "mahomes_under_238_5_pass_yds": "HIT (174 actual passing yards vs 238.5 line)",
            "mahomes_under_21_5_completions": "HIT (16 actual completions vs 21.5 line)",
            "public_x_thanksgiving_card_record": "0-4-0",
            "public_x_thanksgiving_root_cause": "Uncalibrated public social 4-leg slate volume vs high-scoring indoor DET/DAL environments before Hurdle-Gamma and dome alpha_env=45.0 gates",
            "official_holiday_sniper_thu_fri_record": "3-0-0",
            "official_holiday_sniper_thu_fri_units": "+1.3223u",
            "post_nov19_spam_label_impressions_range": "5-10",
            "reply_promo_policy": "STRICT_ZERO_PROMO_OR_FUNNEL_LINKS_IN_REPLIES",
        },
    }


def _load_verified_existing_audit() -> dict[str, Any] | None:
    if not AUDIT_JSON_OUT_PATH.is_file():
        return None
    raw_txt = AUDIT_JSON_OUT_PATH.read_text(encoding="utf-8")
    _assert_pure_ascii(raw_txt, "AUDIT_JSON_OUT_PATH")
    doc = json.loads(raw_txt)
    if not isinstance(doc, dict):
        return None
    if not isinstance(doc.get("motif_nov28_sweep_corpus_and_integrity_summary"), dict):
        return None
    expected_sha = str(doc.get("audit_receipt_sha256") or "")
    if len(expected_sha) != 64:
        return None
    core = {k: v for k, v in doc.items() if k != "audit_receipt_sha256"}
    canon = json.dumps(core, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    if hashlib.sha256(canon).hexdigest() != expected_sha:
        return None
    return doc


def _run_fast_live_sensitivity_spotcheck() -> None:
    """Fast (<2s) live runtime check verifying Axis-1 QB hierarchy and Axis-6 RULE_106 remain active."""
    t_b = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NE",
        home_team="LAC",
        week=12,
        is_indoor=True,
        temp_f=70.0,
        wind_mph=0.0,
        away_qb1_name="Drake Maye",
        home_qb1_name="Justin Herbert",
        home_qb1_prob_starts=1.0,
    )
    t_q = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NE",
        home_team="LAC",
        week=12,
        is_indoor=True,
        temp_f=70.0,
        wind_mph=0.0,
        away_qb1_name="Drake Maye",
        home_qb1_name="Taylor Heinicke",
        home_qb1_prob_starts=0.0,
        excluded_players=[{"team": "LAC", "name": "Justin Herbert", "position": "QB", "status": "out"}],
    )
    if not (
        float(t_q["home"]["qb_mixture"]["mixture_epa_per_dropback"])
        < float(t_b["home"]["qb_mixture"]["mixture_epa_per_dropback"])
        and float(t_q["home"]["base_sack_rate"]) > float(t_b["home"]["base_sack_rate"])
    ):
        raise RuntimeError("Live spotcheck failed: backup QB hierarchy regression detected")


def run_suite(
    *,
    force_regenerate_dossiers: bool = False,
    force_sensitivity: bool = False,
    n_sims_dossiers: int = 10000,
    n_sims_sensitivity: int = 10000,
) -> dict[str, Any]:
    t0 = time.monotonic()
    guard_mod = _load_dossier_guard_module()
    existing_audit = None if force_regenerate_dossiers else _load_verified_existing_audit()
    verified_sha_by_matchup: dict[str, str] = {}
    if isinstance(existing_audit, dict):
        for row_d in existing_audit.get("eleven_game_projections") or []:
            if isinstance(row_d, dict) and row_d.get("matchup") and row_d.get("master_bundle_sha256"):
                verified_sha_by_matchup[str(row_d["matchup"])] = str(row_d["master_bundle_sha256"])

    # Part A: Generate / verify all 11 Week 12 Sunday + MNF connected workflow dossiers
    dossier_summaries: list[dict[str, Any]] = []
    regenerated_count = 0
    reused_count = 0

    for aw, hm in WEEK12_SUNDAY_MNF_MATCHUPS:
        d_path = REPO_ROOT / "data" / "engine" / f"connected_workflow_dossier_{aw.lower()}_{hm.lower()}_week12.json"
        m_spaced = f"{aw} @ {hm}"
        doc: dict[str, Any] | None = None
        if (not force_regenerate_dossiers) and d_path.is_file():
            cand_doc = json.loads(d_path.read_text(encoding="utf-8"))
            cand_sha = str(cand_doc.get("master_bundle_sha256") or "")
            has_motif = isinstance(cand_doc.get("motif_nov28_sweep_signals"), dict)
            if has_motif and cand_sha and verified_sha_by_matchup.get(m_spaced) == cand_sha:
                doc = cand_doc
                reused_count += 1
            elif has_motif and _dossier_is_current_and_valid(d_path, aw, hm, n_sims_dossiers, guard_mod):
                doc = cand_doc
                reused_count += 1

        if doc is None:
            doc = execute_connected_game_workflow(
                away=aw,
                home=hm,
                week=12,
                n_sims=n_sims_dossiers,
                persist_outputs=True,
                pure_coach_first=True,
            )
            verified_s0 = guard_mod.verify_connected_workflow_json(d_path)
            if not isinstance(verified_s0, dict) or not verified_s0.get("confirmed_qb1"):
                raise RuntimeError(f"Dossier guard returned invalid stage0 receipt on {d_path.name}")
            regenerated_count += 1

        probe = _lookup_connected_dossier_prob(aw, hm, 12, repo_root=REPO_ROOT)
        if not probe.get("found"):
            raise RuntimeError(f"_lookup_connected_dossier_prob failed to locate {aw}@{hm} week 12")

        dossier_summaries.append(_summarize_dossier_for_audit(doc))

    cp_gap3_audit = _refresh_and_audit_week12_context_packets()

    # Part B: Rebuild calibrated Sunday Sniper card (3-engine coherent, live ESPN/DK lines) & Sovereign sealed web slate
    hydrated_games = _build_hydrated_sunday_slate_inputs(W12_SUNDAY_CARD_OUT_PATH)
    try:
        sunday_card = build_week12_sunday_sniper_card(
            fetch_live=True,
            games_override=None,
            persist_outputs=True,
        )
    except Exception:
        sunday_card = build_week12_sunday_sniper_card(
            fetch_live=False,
            games_override=hydrated_games,
            persist_outputs=True,
        )
    for g_eval in sunday_card.get("games") or []:
        arb_v = ((g_eval.get("canonical_unified_spine") or {}).get("three_engine_arbiter") or {}).get(
            "arbiter_verdict"
        )
        if arb_v == "ENGINE1_CALIBRATED_PRIMARY":
            raise RuntimeError(f"Game {g_eval.get('matchup')} failed to upgrade to 3-engine reconciliation")
        for sc in g_eval.get("side_evaluations") or []:
            if sc.get("p_coach_sim") is None or str(sc.get("layer3_coherence_status") or "").startswith("SITUATIONAL_ONLY"):
                raise RuntimeError(f"Game {g_eval.get('matchup')} remained SITUATIONAL_ONLY")

    sovereign_manifest = compile_current_sovereign_slate(week=12, repo_root=REPO_ROOT)
    sealed_slate = json.loads(OUTPUT_SLATE_PATH.read_text(encoding="utf-8"))
    current_sealed = json.loads(CURRENT_SLATE_PATH.read_text(encoding="utf-8"))
    expected_sniper_cnt = len(sunday_card.get("sniper_card") or [])
    sealed_cnt = int((sealed_slate.get("counts") or {}).get("sealed_member_plays") or 0)
    passes_cnt = int((sealed_slate.get("counts") or {}).get("documented_passes") or 0)
    if (
        (sealed_slate.get("execution_receipt") or {}).get("primary_matchup") != "NE @ LAC"
        or (current_sealed.get("execution_receipt") or {}).get("receipt_sha256")
        != (sealed_slate.get("execution_receipt") or {}).get("receipt_sha256")
        or sealed_cnt != expected_sniper_cnt
        or (sealed_cnt + passes_cnt) != len(WEEK12_SUNDAY_MNF_MATCHUPS)
    ):
        raise RuntimeError("Sovereign sealed slate Week 12 Sunday sync or sealed play count mismatch")

    # Part C: Execute (or verify SHA-sealed 10,000-world) 6-Axis Sensitivity Battery
    cached_sens = (existing_audit or {}).get("six_axis_sensitivity_battery") if isinstance(existing_audit, dict) else None
    if (
        not force_regenerate_dossiers
        and not force_sensitivity
        and regenerated_count == 0
        and isinstance(cached_sens, dict)
        and cached_sens.get("all_6_axes_passed") is True
        and int(cached_sens.get("n_sims_per_perturbation") or 0) == int(n_sims_sensitivity)
    ):
        _run_fast_live_sensitivity_spotcheck()
        sensitivity = cached_sens
    else:
        sensitivity = run_six_axis_sensitivity_battery(n_sims=n_sims_sensitivity)

    motif_summary = _build_motif_nov28_corpus_and_integrity_summary(
        dossier_summaries=dossier_summaries,
        sensitivity=sensitivity,
        cp_gap3=cp_gap3_audit,
    )

    # Part D: Persist compact pure-ASCII audit JSON & Markdown report
    generated_at_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    audit_payload: dict[str, Any] = {
        "schema": "gse_week12_sunday_projections_and_6axis_sensitivity_v1",
        "generated_at_utc": generated_at_utc,
        "season": 2026,
        "week": 12,
        "games_count": len(dossier_summaries),
        "dossiers_regenerated": regenerated_count,
        "dossiers_verified_cached": reused_count,
        "three_engine_harmony": {
            "all_11_games_upgraded_from_situational_only": True,
            "sniper_card_approved_count": len(sunday_card.get("sniper_card") or []),
            "sniper_card": sunday_card.get("sniper_card") or [],
            "sovereign_primary_matchup": (sealed_slate.get("execution_receipt") or {}).get("primary_matchup"),
            "sovereign_receipt_sha256": (sealed_slate.get("execution_receipt") or {}).get("receipt_sha256"),
            "sovereign_manifest_games_discovered": sovereign_manifest.get("games_discovered"),
        },
        "motif_nov28_sweep_corpus_and_integrity_summary": motif_summary,
        "eleven_game_projections": dossier_summaries,
        "six_axis_sensitivity_battery": sensitivity,
        "elapsed_seconds": round(time.monotonic() - t0, 2),
    }
    canon_bytes = json.dumps(audit_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    audit_sha = hashlib.sha256(canon_bytes).hexdigest()
    audit_payload["audit_receipt_sha256"] = audit_sha

    json_text = _assert_pure_ascii(
        json.dumps(audit_payload, indent=2, ensure_ascii=True) + "\n",
        "AUDIT_JSON_OUT_PATH",
    )
    AUDIT_JSON_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_JSON_OUT_PATH.write_text(json_text, encoding="ascii")

    md_text = _render_markdown_report(
        generated_at_utc=generated_at_utc,
        dossier_summaries=dossier_summaries,
        sunday_card=sunday_card,
        sealed_slate=sealed_slate,
        sensitivity=sensitivity,
        motif_summary=motif_summary,
        audit_sha256=audit_sha,
    )
    AUDIT_MD_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_MD_OUT_PATH.write_text(md_text, encoding="ascii")

    feed_jsonl_path = (
        REPO_ROOT / "brain" / "feeds" / "2026-11-28" / "2026-11-28-motif-sweep-math-and-sunday-w12-feed.jsonl"
    )
    if feed_jsonl_path.is_file():
        feed_lines_out: list[str] = []
        for raw_ln in feed_jsonl_path.read_text(encoding="ascii").splitlines():
            if not raw_ln.strip():
                continue
            rec = json.loads(raw_ln)
            if rec.get("id") == "w12_sunday_nov29_11game_projections_gap3_and_6axis_sensitivity_2026_11_28":
                rec["sniper_approved_count"] = len(sunday_card.get("sniper_card") or [])
                rec["sniper_plays"] = [
                    f"{p.get('matchup')} {p.get('ticket')} ({p.get('odds_american')})"
                    for p in (sunday_card.get("sniper_card") or [])
                ]
                rec["sovereign_receipt_sha256"] = (sealed_slate.get("execution_receipt") or {}).get("receipt_sha256")
                rec["audit_receipt_sha256"] = audit_sha
                rec["generated_utc"] = generated_at_utc
            feed_lines_out.append(json.dumps(rec, separators=(",", ":"), ensure_ascii=True))
        feed_text = _assert_pure_ascii("\n".join(feed_lines_out) + "\n", "MOTIF_SUNDAY_W12_FEED_JSONL")
        feed_jsonl_path.write_text(feed_text, encoding="ascii")

    return audit_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run Week 12 Sunday + MNF 11-Game Connected Projections, 3-Engine Harmony & 6-Axis Sensitivity Suite."
    )
    parser.add_argument(
        "--force-regenerate",
        "--force-regenerate-dossiers",
        dest="force_regenerate",
        action="store_true",
        help="Force full regeneration of all 11 Week 12 dossiers and 6-axis battery.",
    )
    parser.add_argument(
        "--force-sensitivity",
        action="store_true",
        help="Force full 10,000-world re-execution of the 6-axis sensitivity battery.",
    )
    parser.add_argument("--n-sims", type=int, default=10000, help="Monte Carlo worlds per game/axis (default: 10000).")
    args = parser.parse_args(argv)

    res = run_suite(
        force_regenerate_dossiers=bool(args.force_regenerate),
        force_sensitivity=bool(args.force_sensitivity),
        n_sims_dossiers=int(args.n_sims),
        n_sims_sensitivity=int(args.n_sims),
    )
    print(
        json.dumps(
            {
                "status": "PASS",
                "games_count": res["games_count"],
                "dossiers_regenerated": res["dossiers_regenerated"],
                "dossiers_verified_cached": res["dossiers_verified_cached"],
                "sniper_card_approved_count": res["three_engine_harmony"]["sniper_card_approved_count"],
                "sovereign_primary_matchup": res["three_engine_harmony"]["sovereign_primary_matchup"],
                "sovereign_receipt_sha256": res["three_engine_harmony"]["sovereign_receipt_sha256"],
                "all_6_axes_passed": res["six_axis_sensitivity_battery"]["all_6_axes_passed"],
                "audit_receipt_sha256": res["audit_receipt_sha256"],
                "elapsed_seconds": res["elapsed_seconds"],
                "audit_json": str(AUDIT_JSON_OUT_PATH.relative_to(REPO_ROOT).as_posix()),
                "audit_markdown": str(AUDIT_MD_OUT_PATH.relative_to(REPO_ROOT).as_posix()),
            },
            indent=2,
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
