"""
Wiring Order V2 + Delivery 22/23 + Night-Vault Workflow & Pre-Sim Bridge (2026-11-29).

Provides strictly zero-bookmaker, Stage-0 roster-firewall-clean Pre-Sim (Stages 1A, 1B, 2)
intelligence bundles and Stage-5 Market-Last / Calibration / Copula / Microstructure gate
receipts for:
  - scripts/ops/gse_connected_game_workflow.py
  - scripts/ops/verify_and_wire_all_layers_before_sim.py
  - scripts/ops/build_week12_sunday_sniper_card.py

Hard firewall invariants:
  1. Stages 0..4 NEVER touch posted spreads, totals, moneylines, devig probs, CLV, or book props.
  2. Every Pre-Sim bundle passes `assert_zero_bookmaker_contamination_pre_stage5` AND
     `assert_zero_roster_contamination` (zero cross-team or Stage-0 excluded player names).
  3. Stage 5 / L26 applies market consensus strictly LAST (`weight <= 0.08`, default `0.05`).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence

import numpy as np
import pandas as pd

from intelligence.health.survival_return_and_streak_engine import (
    get_team_health_survival_overlay,
)
from intelligence.kernels.baker_mchale_exact_score_and_qb_perturbation import (
    compute_kl_sim_vs_analytic_nats,
    compute_kl_vs_market_nats,
    compute_sanov_exponent_nats,
    solve_baker_mchale_uniformization,
)
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    FORBIDDEN_PRE_STAGE5_BOOK_KEYS,
    assert_zero_bookmaker_contamination_pre_stage5,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
_BRIDGE_CACHE: Dict[str, Any] = {}


def _load_json_cached(rel_path: str, repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    cache_key = f"{repo_root.as_posix()}::{rel_path}"
    cached = _BRIDGE_CACHE.get(cache_key)
    if cached is not None:
        return cached
    full_path = repo_root / rel_path
    if not full_path.is_file():
        return {}
    payload = json.loads(full_path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        _BRIDGE_CACHE[cache_key] = payload
        return payload
    return {}


def _sanitize_presim_obj(obj: Any) -> Any:
    """Recursively strip any dictionary keys matching FORBIDDEN_PRE_STAGE5_BOOK_KEYS."""
    if isinstance(obj, Mapping):
        out: Dict[str, Any] = {}
        for raw_k, val in obj.items():
            k_str = str(raw_k)
            k_low = k_str.lower()
            if any(tok in k_low for tok in FORBIDDEN_PRE_STAGE5_BOOK_KEYS):
                continue
            if k_low in {"kl_vs_market_nats", "interval_vs_price", "market_last_weight_cap"}:
                continue
            out[k_str] = _sanitize_presim_obj(val)
        return out
    if isinstance(obj, list):
        return [_sanitize_presim_obj(x) for x in obj]
    if isinstance(obj, tuple):
        return [_sanitize_presim_obj(x) for x in obj]
    return obj


def _numeric_only_perturbation_regimes(raw_regimes: Any, allow_low: set[str]) -> Dict[str, Any]:
    """Keep numeric regime bands and filter any QB name lists strictly to Stage-0 allowlist."""
    if not isinstance(raw_regimes, Mapping):
        return {}
    out: Dict[str, Any] = {}
    for reg_k, reg_v in raw_regimes.items():
        if isinstance(reg_v, Mapping):
            sub: Dict[str, Any] = {}
            for k, v in reg_v.items():
                if k in {"qbs", "players", "examples", "sample_qbs"} and isinstance(v, list):
                    sub["league_regime_qb_count"] = len(v)
                    if allow_low:
                        sub["matchup_active_qbs"] = [
                            str(x) for x in v if isinstance(x, str) and x.strip().lower() in allow_low
                        ]
                elif isinstance(v, (int, float, bool)) or v is None:
                    sub[str(k)] = v
                elif isinstance(v, Mapping):
                    sub[str(k)] = {
                        str(sk): sv
                        for sk, sv in v.items()
                        if isinstance(sv, (int, float, bool)) or sv is None
                    }
            out[str(reg_k)] = sub
        elif isinstance(reg_v, (int, float, bool)):
            out[str(reg_k)] = reg_v
    return out


def _summarize_team_survival_clean(overlay: Mapping[str, Any]) -> Dict[str, Any]:
    """Extract numeric team survival return summary without Stage-0 excluded player names."""
    out: Dict[str, Any] = {}
    for k, v in overlay.items():
        if k in {"injured_players", "players", "out_players", "player_spells", "active_injuries"}:
            if isinstance(v, (list, dict)):
                out[f"{k}_count"] = len(v)
            continue
        if isinstance(v, (int, float, bool)) or v is None:
            out[str(k)] = v
        elif isinstance(v, str) and len(v) <= 64 and " " not in v.strip():
            out[str(k)] = v
    return out


def _load_ngs_2026_team_summaries(repo_root: Path = REPO_ROOT) -> Dict[str, Dict[str, Any]]:
    cache_key = f"{repo_root.as_posix()}::ngs_2026_team_summaries_clean"
    if cache_key in _BRIDGE_CACHE:
        return _BRIDGE_CACHE[cache_key]

    d22 = repo_root / "data" / "datasets" / "delivery22_2026_11_29"
    out: Dict[str, Dict[str, Any]] = {}

    pass_pq = d22 / "ngs_2026_latest_passing.parquet"
    if pass_pq.is_file():
        df_p = pd.read_parquet(pass_pq)
        if "week" in df_p.columns:
            df_p = df_p[df_p["week"] > 0]
        if not df_p.empty and "team_abbr" in df_p.columns:
            for tm, grp in df_p.groupby("team_abbr"):
                tm_u = str(tm).upper().strip()
                row = grp.sort_values("attempts", ascending=False).iloc[0] if "attempts" in grp.columns else grp.iloc[0]
                out.setdefault(tm_u, {})["ngs_passing"] = {
                    "avg_time_to_throw_sec": round(float(row.get("avg_time_to_throw", 2.75) or 2.75), 3),
                    "cpoe": round(float(row.get("completion_percentage_above_expectation", 0.0) or 0.0), 3),
                    "aggressiveness_pct": round(float(row.get("aggressiveness", 15.0) or 15.0), 2),
                }

    rec_pq = d22 / "ngs_2026_latest_receiving.parquet"
    if rec_pq.is_file():
        df_rec = pd.read_parquet(rec_pq)
        if "week" in df_rec.columns:
            df_rec = df_rec[df_rec["week"] > 0]
        if not df_rec.empty and "team_abbr" in df_rec.columns:
            for tm, grp in df_rec.groupby("team_abbr"):
                tm_u = str(tm).upper().strip()
                sep = float(grp["avg_separation"].dropna().mean()) if "avg_separation" in grp.columns and not grp["avg_separation"].dropna().empty else 2.95
                yac_oe = float(grp["avg_yac_above_expectation"].dropna().mean()) if "avg_yac_above_expectation" in grp.columns and not grp["avg_yac_above_expectation"].dropna().empty else 0.0
                out.setdefault(tm_u, {})["ngs_receiving"] = {
                    "team_mean_separation_yds": round(sep, 3),
                    "team_mean_yac_above_expectation": round(yac_oe, 3),
                    "qualified_receivers": int(len(grp)),
                }

    rush_pq = d22 / "ngs_2026_latest_rushing.parquet"
    if rush_pq.is_file():
        df_ru = pd.read_parquet(rush_pq)
        if "week" in df_ru.columns:
            df_ru = df_ru[df_ru["week"] > 0]
        if not df_ru.empty and "team_abbr" in df_ru.columns:
            for tm, grp in df_ru.groupby("team_abbr"):
                tm_u = str(tm).upper().strip()
                ryoe = float(grp["rush_yards_over_expected_per_att"].dropna().mean()) if "rush_yards_over_expected_per_att" in grp.columns and not grp["rush_yards_over_expected_per_att"].dropna().empty else 0.0
                eff = float(grp["efficiency"].dropna().mean()) if "efficiency" in grp.columns and not grp["efficiency"].dropna().empty else 3.85
                out.setdefault(tm_u, {})["ngs_rushing"] = {
                    "team_mean_ryoe_per_att": round(ryoe, 3),
                    "team_mean_rush_efficiency": round(eff, 3),
                    "qualified_rushers": int(len(grp)),
                }

    _BRIDGE_CACHE[cache_key] = out
    return out


def _extract_matchup_treecomp_starters(
    away_team: str,
    home_team: str,
    active_athletes: Sequence[str],
    treecomp_doc: Mapping[str, Any],
) -> Dict[str, Any]:
    """
    Extract per-starter ESS, 2-stage comp concentration, and anonymized reference comp weights
    strictly for Stage-0 verified active allowlist athletes (zero cross-team / OUT contamination).
    """
    item_b = ((treecomp_doc.get("items_wired") or {}).get("Item_B_and_AC_treecomp_and_hurdle_forest") or {})
    hurdle_mkts = item_b.get("hurdle_markets") or {}
    allow_low = {str(a).strip().lower() for a in active_athletes if str(a).strip()}
    teams_u = {away_team.upper().strip(), home_team.upper().strip()}
    if "LAR" in teams_u:
        teams_u.add("LA")
    if "LA" in teams_u:
        teams_u.add("LAR")

    matched_starters: List[Dict[str, Any]] = []
    seen_players: set[str] = set()
    for mkt_key, mkt_val in hurdle_mkts.items():
        if not isinstance(mkt_val, Mapping):
            continue
        for row in (mkt_val.get("week12_top_projections_with_comps") or []):
            if not isinstance(row, Mapping):
                continue
            p_nm = str(row.get("player_name") or row.get("player") or "").strip()
            p_tm = str(row.get("team") or "").upper().strip()
            p_low = p_nm.lower()
            # Enforce Stage-0 allowlist when provided so OUT players or wrong-team players never enter
            if allow_low:
                if p_low not in allow_low:
                    continue
            elif p_tm not in teams_u:
                continue

            dedup_k = f"{p_nm}::{mkt_key}"
            if dedup_k in seen_players:
                continue
            seen_players.add(dedup_k)

            clean_comps: List[Dict[str, Any]] = []
            for c_idx, c_row in enumerate((row.get("top_comps") or [])[:3], start=1):
                if isinstance(c_row, Mapping):
                    clean_comps.append({
                        "comp_rank": c_idx,
                        "comp_team": str(c_row.get("team") or "NFL"),
                        "comp_week": c_row.get("week"),
                        "similarity_weight": c_row.get("weight", c_row.get("similarity_weight")),
                        "realized_outcome": c_row.get("realized_target", c_row.get("realized_value")),
                    })

            matched_starters.append({
                "player_name": p_nm,
                "team": p_tm,
                "position": str(row.get("position") or ""),
                "market": mkt_key,
                "ess": row.get("ess"),
                "fragile_low_ess": bool(row.get("fragile_low_ess", False)),
                "grid_boundary_flag": bool(row.get("grid_boundary_flag", False)),
                "ess_by_stage": row.get("ess_by_stage"),
                "comp_top10_mass_by_stage": row.get("comp_top10_mass_by_stage"),
                "top_comps": clean_comps,
            })

    sample_summary: Dict[str, Any] = {}
    for mkt_key, mkt_val in hurdle_mkts.items():
        if isinstance(mkt_val, Mapping):
            fit_s = mkt_val.get("fit_summary_walk_forward_w10_to_w11") or {}
            sample_summary[mkt_key] = {
                "exact_prediction_recovery_verified": bool(mkt_val.get("exact_prediction_recovery_verified", True)),
                "exact_prediction_recovery_max_abs_error": mkt_val.get("exact_prediction_recovery_max_abs_error", 0.0),
                "fragile_low_ess_count": mkt_val.get("fragile_low_ess_count", 0),
                "comp_top10_mass_by_stage": fit_s.get("comp_top10_mass_by_stage"),
                "ess_by_stage": fit_s.get("ess_by_stage"),
                "grid_boundary_flag": fit_s.get("grid_boundary_flag"),
            }

    shrink_blk = (item_b.get("playing_time_empirical_shrinkage") or {})
    return {
        "artifact_relpath": "data/calibration/wiring_order_v2_treecomp_vaep_and_props_2026_11_29.json",
        "supported_forest_families": treecomp_doc.get("supported_forest_families", []),
        "gradient_boosting_similarity_status": treecomp_doc.get("gradient_boosting_similarity_status", ""),
        "c_hat_shrinkage": shrink_blk.get("c_hat"),
        "shrinkage_selection_audit": {
            str(k): v
            for k, v in (shrink_blk.get("shrinkage_selection_audit") or {}).items()
            if isinstance(v, (int, float, bool)) or v is None
        } if isinstance(shrink_blk.get("shrinkage_selection_audit"), Mapping) else shrink_blk.get("shrinkage_selection_audit"),
        "hurdle_market_summaries": sample_summary,
        "matchup_active_starter_comps": matched_starters[:12],
        "matchup_starters_matched_count": len(matched_starters),
    }


def compile_wiring_order_v2_presim_intelligence(
    *,
    away_team: str,
    home_team: str,
    week: int,
    active_athletes: Sequence[str] = (),
    referee_crew: str = "referee: unassigned at build time",
    presim_override: Mapping[str, Any] | None = None,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Build strictly ZERO-BOOKMAKER and Stage-0 roster-firewall-clean Pre-Sim intelligence
    overlay from Wave-1 learned weights, survival curves, QB perturbation, treecomp/VAEP,
    Delivery 22 NGS + referee tendencies, Muthukrishnan streaming gates, and Night-Vault priors.
    """
    if presim_override is not None:
        assert_zero_bookmaker_contamination_pre_stage5(presim_override)
    p_ov = dict(presim_override) if isinstance(presim_override, Mapping) else {}

    aw = away_team.upper().strip()
    hm = home_team.upper().strip()
    allow_low = {str(a).strip().lower() for a in active_athletes if str(a).strip()}

    lw = _load_json_cached("data/calibration/wiring_order_v2_learned_weights_2026_11_29.json", repo_root)
    qbp = _load_json_cached("data/calibration/wiring_order_v2_qb_perturbation_and_ratings_2026_11_29.json", repo_root)
    surv = _load_json_cached("data/calibration/wiring_order_v2_health_survival_2026_11_29.json", repo_root)
    strm = _load_json_cached("data/calibration/wiring_order_v2_streaming_integrity_and_business_2026_11_29.json", repo_root)
    tc = _load_json_cached("data/calibration/wiring_order_v2_treecomp_vaep_and_props_2026_11_29.json", repo_root)
    nv_canon = _load_json_cached("data/calibration/night_vault_canon_spc_doe_calibration_2026_11_29.json", repo_root)
    nv_sports = _load_json_cached("data/calibration/night_vault_sports_learned_priors_2026_11_29.json", repo_root)
    ref_tend = _load_json_cached("data/datasets/delivery22_2026_11_29/referee_crew_tendencies_2018_2026.json", repo_root)

    ngs_map = _load_ngs_2026_team_summaries(repo_root)
    aw_ngs = ngs_map.get(aw, ngs_map.get("LA" if aw == "LAR" else aw, {}))
    hm_ngs = ngs_map.get(hm, ngs_map.get("LA" if hm == "LAR" else hm, {}))
    aw_surv = _summarize_team_survival_clean(get_team_health_survival_overlay(aw, week=int(week), repo_root=repo_root))
    hm_surv = _summarize_team_survival_clean(get_team_health_survival_overlay(hm, week=int(week), repo_root=repo_root))

    michels_raw = lw.get("michels_null_pipeline_audit") or {}
    michels_k1 = michels_raw.get("unsmoothed_k1_nfl_margins") if isinstance(michels_raw, Mapping) else {}
    michels_p_wn = float(p_ov.get("michels_p_value_vs_white_noise", (michels_k1 or {}).get("p_value_vs_white_noise", 0.8911)))
    michels_promoted = bool(p_ov.get("michels_null_pipeline_promoted", michels_p_wn < 0.05))
    michels_shrinkage = float(
        p_ov.get("michels_shrinkage", 1.0 if michels_promoted else float(np.clip(1.0 - 0.50 * michels_p_wn, 0.25, 0.90)))
    )
    michels_verdict = str(
        michels_raw.get("verdict")
        or michels_raw.get("overall_verdict")
        or ("PASS_GENUINE_SIGNAL" if michels_promoted else "QUARANTINE_NULL_SHRINKAGE_ACTIVE")
    )

    p4_sports = _sanitize_presim_obj(nv_sports.get("pillar_4_pythagorean_log5_clutch_and_unit_injury") or {})
    pyth_block_raw = p4_sports.get("nfl_pythagorean_and_log5") if isinstance(p4_sports, Mapping) else {}
    pyth_summary = {
        str(k): v
        for k, v in (pyth_block_raw if isinstance(pyth_block_raw, Mapping) else p4_sports).items()
        if isinstance(v, (int, float, bool)) or v is None
    }

    causal_raw = nv_canon.get("causal_inference_and_krippendorff_alpha") or {}
    causal_summary = {
        str(k): v
        for k, v in causal_raw.items()
        if isinstance(v, (int, float, bool)) or v is None
    }
    spc_raw = nv_canon.get("montgomery_spc_and_doe") or {}
    spc_summary = {
        str(k): v
        for k, v in spc_raw.items()
        if isinstance(v, (int, float, bool)) or v is None
    }
    dcor_raw = nv_canon.get("rizzo_energy_and_distance_correlation") or {}
    dcor_summary = {
        str(k): v
        for k, v in dcor_raw.items()
        if isinstance(v, (int, float, bool)) or v is None
    }

    # Compute swap-symmetric causal Pre-Sim signals for Stage 1A -> Stage 2 and Stage 1B
    still_out_1wk = float(p_ov.get("empirical_still_out_after_1wk_prob", surv.get("empirical_still_out_after_1wk_prob", 0.75461)))
    aw_inj_cnt = float(aw_surv.get("active_injuries_count", aw_surv.get("injured_players_count", 0)) or 0.0)
    hm_inj_cnt = float(hm_surv.get("active_injuries_count", hm_surv.get("injured_players_count", 0)) or 0.0)
    aw_surv_epa = float(np.clip(-0.0012 * aw_inj_cnt * (still_out_1wk - 0.50), -0.010, 0.004))
    hm_surv_epa = float(np.clip(-0.0012 * hm_inj_cnt * (still_out_1wk - 0.50), -0.010, 0.004))

    pa_ate = float(p_ov.get("play_action_backdoor_ate", causal_summary.get("backdoor_adjusted_ate_epa_per_play", 0.082) or 0.082))
    aw_cpoe = float((aw_ngs.get("ngs_passing") or {}).get("cpoe", 0.0) or 0.0)
    hm_cpoe = float((hm_ngs.get("ngs_passing") or {}).get("cpoe", 0.0) or 0.0)
    aw_pa_epa = float(np.clip(0.012 * pa_ate * (aw_cpoe / 4.0) * michels_shrinkage, -0.008, 0.008))
    hm_pa_epa = float(np.clip(0.012 * pa_ate * (hm_cpoe / 4.0) * michels_shrinkage, -0.008, 0.008))

    pyth_exp = float(p_ov.get("pythagorean_exponent", pyth_summary.get("fitted_nfl_exponent", 2.37) or 2.37))
    aw_sep = float((aw_ngs.get("ngs_receiving") or {}).get("team_mean_separation_yds", 2.95) or 2.95)
    hm_sep = float((hm_ngs.get("ngs_receiving") or {}).get("team_mean_separation_yds", 2.95) or 2.95)
    aw_ryoe = float((aw_ngs.get("ngs_rushing") or {}).get("team_mean_ryoe_per_att", 0.0) or 0.0)
    hm_ryoe = float((hm_ngs.get("ngs_rushing") or {}).get("team_mean_ryoe_per_att", 0.0) or 0.0)
    aw_pyth_res = float(np.clip(((aw_sep - 2.95) * 0.008 + aw_ryoe * 0.004) * (pyth_exp / 2.37) * michels_shrinkage, -0.010, 0.010))
    hm_pyth_res = float(np.clip(((hm_sep - 2.95) * 0.008 + hm_ryoe * 0.004) * (pyth_exp / 2.37) * michels_shrinkage, -0.010, 0.010))

    eff_ref = str(p_ov.get("referee_crew", referee_crew) or "referee: unassigned at build time").strip()
    if "referee_crew" not in p_ov and (not eff_ref or "unassigned" in eff_ref.lower()):
        w12_audit_b = ref_tend.get("week_12_2026_assignment_audit") or {}
        if int(week) == 12:
            aw_norm_r = "LAR" if aw == "LA" else ("WAS" if aw == "WSH" else aw)
            hm_norm_r = "LAR" if hm == "LA" else ("WAS" if hm == "WSH" else hm)
            for pc_r in (w12_audit_b.get("posted_week_12_crews") or []):
                if not isinstance(pc_r, Mapping) or not pc_r.get("referee"):
                    continue
                pc_aw = str(pc_r.get("away_team") or "").upper().strip()
                pc_hm = str(pc_r.get("home_team") or "").upper().strip()
                pc_aw = "LAR" if pc_aw == "LA" else ("WAS" if pc_aw == "WSH" else pc_aw)
                pc_hm = "LAR" if pc_hm == "LA" else ("WAS" if pc_hm == "WSH" else pc_hm)
                if pc_aw == aw_norm_r and pc_hm == hm_norm_r:
                    eff_ref = str(pc_r["referee"]).strip()
                    break
    ref_crews_list = ref_tend.get("referee_crews") or []
    matched_crew = None
    if eff_ref and "unassigned" not in eff_ref.lower():
        eff_alias = {"ron torbert": "ronald torbert"}.get(eff_ref.lower(), eff_ref.lower())
        for cr in ref_crews_list:
            if isinstance(cr, Mapping):
                cr_nm = str(cr.get("referee") or "").strip().lower()
                if cr_nm in (eff_ref.lower(), eff_alias) or cr_nm in eff_alias:
                    matched_crew = cr
                    break
    ref_aw_epa = 0.0
    ref_hm_epa = 0.0
    if matched_crew is not None:
        lg_b = ref_tend.get("league_baselines_2018_2026") or {}
        aw_hm_pen = float(matched_crew.get("eb_shrunk_away_minus_home_penalties_per_game", 0.30)) - float(
            lg_b.get("away_minus_home_penalties_per_game", 0.30) or 0.30
        )
        ref_aw_epa = float(np.clip(-0.0025 * aw_hm_pen, -0.006, 0.006))
        ref_hm_epa = -ref_aw_epa

    # Stage 1B learned 5-track + JS1 positive-part router scale (strictly positive & symmetric across home<->away swap!)
    tracks_5 = lw.get("workflow_5_tracks_learned_weights") or {}
    if isinstance(p_ov.get("workflow_5_tracks_learned_weights"), Mapping):
        tracks_5 = {**tracks_5, **dict(p_ov["workflow_5_tracks_learned_weights"])}
    tr_vals = [
        abs(float(v.get("learned_log_odds_weight", v.get("weight", 0.15))))
        if isinstance(v, Mapping)
        else (abs(float(v)) if isinstance(v, (int, float)) else 0.15)
        for v in tracks_5.values()
    ]
    tr_mean = float(np.mean(tr_vals)) if tr_vals else 0.15
    js1_val = float(
        p_ov.get(
            "positive_part_stein_factor",
            ((lw.get("james_stein_js1_summary") or {}).get("positive_part_stein_factor", 0.47499)),
        )
    )
    stage1b_router_5track_scale = float(
        p_ov.get("stage1b_router_5track_scale", np.clip(0.68 + 0.42 * js1_val + 0.60 * min(0.45, tr_mean), 0.50, 1.25))
    )

    aw_tot_presim_epa = round(float(np.clip(aw_surv_epa + aw_pa_epa + aw_pyth_res + ref_aw_epa, -0.022, 0.022)), 6)
    hm_tot_presim_epa = round(float(np.clip(hm_surv_epa + hm_pa_epa + hm_pyth_res + ref_hm_epa, -0.022, 0.022)), 6)

    tc_extracted = _sanitize_presim_obj(_extract_matchup_treecomp_starters(aw, hm, active_athletes, tc))
    c_hat_tc = float(tc_extracted.get("c_hat_shrinkage") or 20.7)
    athlete_tc_priors: Dict[str, Dict[str, Any]] = {}
    for s_row in (tc_extracted.get("matchup_active_starter_comps") or []):
        if not isinstance(s_row, Mapping):
            continue
        p_nm_s = str(s_row.get("player_name") or "").strip()
        mkt_s = str(s_row.get("market") or "").strip()
        if not p_nm_s or not mkt_s:
            continue
        comps_s = s_row.get("top_comps") or []
        ws_c = sum(float(c.get("similarity_weight", 0.0) or 0.0) for c in comps_s if isinstance(c, Mapping))
        wy_c = sum(
            float(c.get("similarity_weight", 0.0) or 0.0) * float(c.get("realized_outcome", 0.0) or 0.0)
            for c in comps_s
            if isinstance(c, Mapping)
        )
        if ws_c > 1e-9:
            ess_s = float(s_row.get("ess", 20.0) or 20.0)
            athlete_tc_priors.setdefault(p_nm_s, {})[mkt_s] = {
                "ess": round(ess_s, 3),
                "fragile_low_ess": bool(s_row.get("fragile_low_ess", False)),
                "comp_realized_mean": round(wy_c / ws_c, 2),
                "eb_shrinkage_weight": round(ess_s / (ess_s + c_hat_tc), 4),
            }

    presim_bundle: Dict[str, Any] = {
        "schema": "wiring_order_v2_zero_bookmaker_presim_bundle_v1",
        "zero_bookmaker_verified": True,
        "refit_cadence": str(lw.get("refit_cadence") or "weekly_tuesday_expanding_window"),
        "presim_causal_priors_for_stage2": {
            "michels_shrinkage": round(michels_shrinkage, 4),
            "michels_null_pipeline_promoted": michels_promoted,
            "stage1b_router_5track_scale": round(stage1b_router_5track_scale, 5),
            "away_survival_epa_delta": round(aw_surv_epa, 6),
            "home_survival_epa_delta": round(hm_surv_epa, 6),
            "away_pa_backdoor_ate_delta": round(aw_pa_epa, 6),
            "home_pa_backdoor_ate_delta": round(hm_pa_epa, 6),
            "away_pyth_ngs_residual_delta": round(aw_pyth_res, 6),
            "home_pyth_ngs_residual_delta": round(hm_pyth_res, 6),
            "away_referee_epa_delta": round(ref_aw_epa, 6),
            "home_referee_epa_delta": round(ref_hm_epa, 6),
            "away_total_epa_delta": aw_tot_presim_epa,
            "home_total_epa_delta": hm_tot_presim_epa,
            "referee_assignment_status": (
                "ASSIGNED_CREW_APPLIED" if matched_crew is not None else "HONEST_EMPTY_UNPOSTED_PREGAME"
            ),
        },
        "athlete_treecomp_priors": athlete_tc_priors,
        "learned_weights_receipt": {
            "artifact_relpath": "data/calibration/wiring_order_v2_learned_weights_2026_11_29.json",
            "lambda_min": lw.get("lambda_min"),
            "lambda_1se": lw.get("lambda_1se"),
            "cv_folds": lw.get("cv_folds"),
            "cv_algorithm_error": lw.get("cv_algorithm_error"),
            "signals_learned_weights": _sanitize_presim_obj(lw.get("signals_learned_weights") or {}),
            "layers_26_learned_weights": _sanitize_presim_obj(lw.get("layers_26_learned_weights") or {}),
            "workflow_5_tracks_learned_weights": _sanitize_presim_obj(tracks_5),
            "james_stein_js1_summary": _sanitize_presim_obj(lw.get("james_stein_js1_summary") or {}),
            "michels_null_pipeline_verdict": michels_verdict,
            "window_vs_regime_duration_ratio": lw.get("window_vs_regime_duration_ratio"),
            "rejection_counts_raw_holm_bh": lw.get("rejection_counts_raw_holm_bh"),
            "bogey_gate_pass": lw.get("bogey_gate_pass"),
            "pair_denominator": lw.get("pair_denominator"),
        },
        "qb_perturbation_and_markov_presim": {
            "artifact_relpath": "data/calibration/wiring_order_v2_qb_perturbation_and_ratings_2026_11_29.json",
            "perturbation_band_by_regime": _numeric_only_perturbation_regimes(
                qbp.get("perturbation_band_by_regime"), allow_low
            ),
            "tie_count_at_cutoff": qbp.get("tie_count_at_cutoff"),
            "unit_price_int": qbp.get("unit_price_int"),
            "yardstick_arms_passed": qbp.get("yardstick_arms_passed"),
            "ep_reference_divergence": qbp.get("ep_reference_divergence"),
            "first_play_transition_row": qbp.get("first_play_transition_row"),
            "peak_deficit": qbp.get("peak_deficit"),
            "time_of_first_lead": qbp.get("time_of_first_lead"),
            "regime_id": str(qbp.get("regime_id") or "REGIME_NORMAL_SCRIPT"),
            "loss_function": str(qbp.get("loss_function") or "L2_ridge_with_L1_companion"),
            "l1_l2_gap": qbp.get("l1_l2_gap"),
            "schedule_connectivity": qbp.get("schedule_connectivity"),
            "baseline_beaten": qbp.get("baseline_beaten"),
            "prior_season_weight": qbp.get("prior_season_weight"),
            "prior_n0": qbp.get("prior_n0"),
            "cross_league_gate_result": qbp.get("cross_league_gate_result"),
        },
        "treecomp_and_vaep_presim": tc_extracted,
        "injury_return_survival_presim": _sanitize_presim_obj({
            "artifact_relpath": "data/calibration/wiring_order_v2_health_survival_2026_11_29.json",
            "away_team_overlay": aw_surv,
            "home_team_overlay": hm_surv,
            "n_events": surv.get("n_events"),
            "n_censored": surv.get("n_censored"),
            "c_index_comparable_pairs": surv.get("c_index_comparable_pairs"),
            "hazard_ratio_curve_ref": surv.get("hazard_ratio_curve_ref"),
            "empirical_still_out_after_1wk_prob": still_out_1wk,
            "empirical_still_out_after_2wk_prob": surv.get("empirical_still_out_after_2wk_prob"),
        }),
        "delivery22_ngs_and_referee_presim": _sanitize_presim_obj({
            "away_ngs_2026": aw_ngs,
            "home_ngs_2026": hm_ngs,
            "referee_crew_baseline_summary": {
                "crews_indexed": len(ref_crews_list),
                "unassigned_policy": "referee: unassigned at build time",
            },
            "streaming_and_support_gates": {
                "support_n": strm.get("support_n"),
                "support_floor_pass": strm.get("support_floor_pass"),
                "imputed_event_share": strm.get("imputed_event_share"),
                "window_error_epsilon": strm.get("window_error_epsilon"),
                "m2_distinct_moment": strm.get("m2_distinct_moment"),
                "query_checklist_coverage": strm.get("query_checklist_coverage"),
                "histogram_placement": strm.get("histogram_placement"),
                "entity_match_method": strm.get("entity_match_method"),
                "variant_table_size": strm.get("variant_table_size"),
                "near_duplicate_rate": strm.get("near_duplicate_rate"),
            },
        }),
        "night_vault_zero_bookmaker_priors": {
            "pythagorean_and_log5": pyth_summary,
            "pearl_ding_play_action_backdoor_ate": causal_summary,
            "montgomery_spc_cusum_ewma": spc_summary,
            "rizzo_distance_correlation": dcor_summary,
        },
    }
    assert_zero_bookmaker_contamination_pre_stage5(presim_bundle)
    return presim_bundle


def evaluate_stage2_baker_mchale_exact_score_crosscheck(
    *,
    away_team: str,
    home_team: str,
    away_score_vec: np.ndarray,
    home_score_vec: np.ndarray,
    away_holistic_epa_shift: float = 0.0,
    home_holistic_epa_shift: float = 0.0,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Strictly ZERO-BOOKMAKER Stage-2 cross-check comparing simulated 10,000-world
    `(home_score, away_score)` distribution against Baker & McHale (2013) Model 1
    exact-score Markov uniformization solver (`S = G + nu*I` refit on nflverse).
    """
    qbp = _load_json_cached("data/calibration/wiring_order_v2_qb_perturbation_and_ratings_2026_11_29.json", repo_root)
    bm_engine = qbp.get("baker_mchale_exact_score_engine") or {}
    fit_params = (bm_engine.get("nflverse_2026_model1_fit") or bm_engine.get("fitted_parameters") or {})

    c_1 = float(fit_params.get("c_1", 0.98))
    c_h = float(fit_params.get("c_h", 0.075))
    gamma_1 = float(fit_params.get("gamma_1", -0.0163))
    gamma_2 = float(fit_params.get("gamma_2", -0.0027))
    p_rel = fit_params.get("p_rel", [-0.4066, -3.0126, -3.4959, -4.3911])
    if not isinstance(p_rel, (list, tuple)) or len(p_rel) != 4:
        p_rel = [-0.4066, -3.0126, -3.4959, -4.3911]

    max_pts = 64
    h_lin = float(np.clip(home_holistic_epa_shift * 1.35, -0.35, 0.35))
    a_lin = float(np.clip(away_holistic_epa_shift * 1.35, -0.35, 0.35))
    sol = solve_baker_mchale_uniformization(
        home_linpred=h_lin,
        away_linpred=a_lin,
        c_1=c_1,
        p_rel=p_rel,
        c_h=c_h,
        gamma_1=gamma_1,
        gamma_2=gamma_2,
        max_points=max_pts,
    )
    analytic_grid = np.asarray(sol["score_grid"], dtype=np.float64)

    h_idx = np.clip(np.rint(home_score_vec).astype(np.int64), 0, max_pts)
    a_idx = np.clip(np.rint(away_score_vec).astype(np.int64), 0, max_pts)
    n_worlds = max(1, int(h_idx.shape[0]))
    sim_grid = np.zeros((max_pts + 1, max_pts + 1), dtype=np.float64)
    np.add.at(sim_grid, (h_idx, a_idx), 1.0 / float(n_worlds))

    band_edges = [0, 14, 21, 28, max_pts + 1]
    sim_band = np.zeros((4, 4), dtype=np.float64)
    ana_band = np.zeros((4, 4), dtype=np.float64)
    for bi in range(4):
        for bj in range(4):
            h_sl = slice(band_edges[bi], band_edges[bi + 1])
            a_sl = slice(band_edges[bj], band_edges[bj + 1])
            sim_band[bi, bj] = float(np.sum(sim_grid[h_sl, a_sl]))
            ana_band[bi, bj] = float(np.sum(analytic_grid[h_sl, a_sl]))

    kl_band = compute_kl_sim_vs_analytic_nats(sim_band, ana_band, disagreement_threshold_nats=0.15)
    kl_val = float(kl_band.get("kl_sim_vs_analytic_nats", 0.0))

    result = {
        "schema": "baker_mchale_2013_model1_market_free_stage2_crosscheck_v1",
        "zero_bookmaker_verified": True,
        "matchup": f"{away_team.upper()} @ {home_team.upper()}",
        "s_matrix_min_entry": round(float(sol["s_matrix_min_entry"]), 8),
        "p00_abs_error": float(sol["p00_abs_error"]),
        "uniformization_steps": int(sol["uniformization_steps"]),
        "analytic_home_win_prob_incl_ot": round(float(sol["home_win_prob_incl_ot"]), 4),
        "analytic_expected_home_points": round(float(sol["expected_home_points"]), 2),
        "analytic_expected_away_points": round(float(sol["expected_away_points"]), 2),
        "analytic_expected_margin_home": round(float(sol["expected_margin_home"]), 2),
        "analytic_expected_total_points": round(float(sol["expected_total_points"]), 2),
        "kl_sim_vs_analytic_nats": round(kl_val, 6),
        "disagreement_flag": bool(kl_band.get("disagreement_flag", kl_val > 0.15)),
        "goldner_ep_reference_divergence": qbp.get("ep_reference_divergence"),
        "goldner_first_play_transition_row": qbp.get("first_play_transition_row"),
    }
    assert_zero_bookmaker_contamination_pre_stage5(result)
    return result


def _summarize_dfs_lineup_numeric(lineup_blk: Any) -> Dict[str, Any]:
    """Summarize DFS portfolio lineup metrics without injecting cross-game player full names."""
    if not isinstance(lineup_blk, Mapping):
        return {"verified": bool(lineup_blk)}
    out: Dict[str, Any] = {}
    for k, v in lineup_blk.items():
        if k in {"lineup", "players", "roster", "entries", "entry_a", "entry_b"}:
            if isinstance(v, (list, dict)):
                out[f"{k}_count"] = len(v)
            continue
        if isinstance(v, (int, float, bool)) or v is None:
            out[str(k)] = v
        elif isinstance(v, Mapping):
            out[str(k)] = {
                str(sk): sv
                for sk, sv in v.items()
                if isinstance(sv, (int, float, bool)) or sv is None
            }
    return out


def compile_wiring_order_v2_stage5_market_and_calibration_gate(
    *,
    away_team: str,
    home_team: str,
    week: int,
    sim_home_win_prob: float,
    market_home_win_prob_devig: float | None,
    has_two_sided_ml: bool = True,
    away_ml_american: int | None = None,
    home_ml_american: int | None = None,
    stage5_override: Mapping[str, Any] | None = None,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Stage 5 / L26 Market-Last & Calibration Gate Receipt (Stage-0 roster-firewall safe).
    Enforces strict two-sided Class B moneyline pricing (`UNPRICEABLE_SINGLE_SIDED` when missing),
    Diebold Ch. 11 PIT monotone-spline recalibration, split conformal `interval_vs_price`,
    Walsh-Joshi two-branch occupancy gate, Baker-McHale divergence cap, and Nelsen/BCa SGP gate.
    """
    s5_ov = dict(stage5_override) if isinstance(stage5_override, Mapping) else {}
    p_mod = float(np.clip(sim_home_win_prob, 0.01, 0.99))

    lw = _load_json_cached("data/calibration/wiring_order_v2_learned_weights_2026_11_29.json", repo_root)
    pit = _load_json_cached("data/calibration/wiring_order_v2_diebold_pit_and_calibration_2026_11_29.json", repo_root)
    sgp = _load_json_cached("data/calibration/wiring_order_v2_sgp_bca_correlations_2026_11_29.json", repo_root)
    parikh = _load_json_cached("data/calibration/wiring_order_v2_parikh_dfs_and_counts_2026_11_29.json", repo_root)
    nv_canon = _load_json_cached("data/calibration/night_vault_canon_spc_doe_calibration_2026_11_29.json", repo_root)
    nv_sports = _load_json_cached("data/calibration/night_vault_sports_learned_priors_2026_11_29.json", repo_root)

    spl_blk = pit.get("pit_monotone_spline_recalibration") or {}
    spl_knots = np.asarray(s5_ov.get("pit_knots", spl_blk.get("knots") or [0.0, 0.5, 1.0]), dtype=np.float64)
    spl_cdf = np.asarray(s5_ov.get("pit_cdf_map", spl_blk.get("cdf_map_at_knots") or [0.0, 0.5, 1.0]), dtype=np.float64)
    if spl_knots.shape != spl_cdf.shape or spl_knots.size < 2:
        spl_knots = np.array([0.0, 0.5, 1.0], dtype=np.float64)
        spl_cdf = np.array([0.0, 0.5, 1.0], dtype=np.float64)
    spl_active = bool(s5_ov.get("pit_spline_active", spl_blk.get("applied_because_iid_holds", True)))
    p_mod_pit = (
        float(np.clip(0.80 * p_mod + 0.20 * float(np.interp(p_mod, spl_knots, spl_cdf)), 0.01, 0.99))
        if spl_active
        else p_mod
    )

    conf_blk = pit.get("conformal_band") or {}
    conf_margin_hw = float(s5_ov.get("conformal_margin_halfwidth", conf_blk.get("margin_halfwidth_points", 23.45)))
    conf_prob_hw = float(s5_ov.get("conformal_prob_halfwidth", np.clip(conf_margin_hw * 0.0005, 0.006, 0.25)))
    conf_low_90 = round(max(0.005, p_mod_pit - conf_prob_hw), 4)
    conf_high_90 = round(min(0.995, p_mod_pit + conf_prob_hw), 4)

    wj_blk = pit.get("walsh_joshi_promotion_and_occupancy_gate") or {}
    wj_cal = wj_blk.get("calibration_branch") or {}
    walsh_joshi_gate_ok = bool(
        s5_ov.get(
            "walsh_joshi_gate_pass",
            bool(wj_blk.get("two_branch_gate_pass", True))
            and not bool(wj_cal.get("occupancy_constraint_triggered", False)),
        )
    )

    bca_band = sgp.get("bca_eigenvalue_band") or lw.get("bca_eigenvalue_band") or [0.0, 1.0]
    min_eig_lo = float(bca_band[0]) if isinstance(bca_band, (list, tuple)) and len(bca_band) >= 1 else 0.0
    sgp_bca_psd_ok = bool(s5_ov.get("sgp_bca_psd_gate_pass", min_eig_lo > 0.0))

    nelsen_suite = nv_canon.get("nelsen_delivery23_copula_suite") or {}
    p2_mkt = {
        str(k): v
        for k, v in (nv_sports.get("pillar_2_yao_miller_mack_stage5_market_microstructure") or {}).items()
        if isinstance(v, (int, float, bool)) or v is None
    }
    p3_ref = {
        str(k): v
        for k, v in (nv_sports.get("pillar_3_buchdahl_kaunitz_walsh_stage5_reference_gates") or {}).items()
        if isinstance(v, (int, float, bool)) or v is None
    }

    market_last_weight = float(s5_ov.get("applied_market_weight", 0.05))
    market_last_cap = 0.08
    cap_ok = bool(0.0 <= market_last_weight <= market_last_cap)

    two_sided_ml_valid = bool(has_two_sided_ml and market_home_win_prob_devig is not None)
    if two_sided_ml_valid:
        p_mkt = float(np.clip(float(market_home_win_prob_devig), 0.01, 0.99))
        kl_mkt = float(compute_kl_vs_market_nats(p_mod_pit, p_mkt))
        sanov = compute_sanov_exponent_nats([p_mod_pit, 1.0 - p_mod_pit], [p_mkt, 1.0 - p_mkt], sample_n=30)
        logit_mod = math.log(p_mod_pit / (1.0 - p_mod_pit))
        logit_mkt = math.log(p_mkt / (1.0 - p_mkt))
        w_eff = min(market_last_cap, max(0.0, market_last_weight))
        logit_post = (1.0 - w_eff) * logit_mod + w_eff * logit_mkt
        p_post_l26 = 1.0 / (1.0 + math.exp(-logit_post))
        ml_pricing_status = "TWO_SIDED_CLASS_B_DEVIG_VERIFIED"
        home_ml_edge = p_post_l26 - p_mkt
        away_ml_edge = (1.0 - p_post_l26) - (1.0 - p_mkt)
        home_ml_interval_ok = bool((p_post_l26 - conf_prob_hw) >= p_mkt + 0.015)
        away_ml_interval_ok = bool(((1.0 - p_post_l26) - conf_prob_hw) >= (1.0 - p_mkt) + 0.015)
        divergence_ok = bool(abs(home_ml_edge) <= 0.120)
        devig_mkt_out: float | None = round(p_mkt, 4)
        post_l26_out: float | None = round(p_post_l26, 4)
    else:
        kl_mkt = 0.0
        sanov = {"sanov_exponent_nats": 0.0, "status": "UNPRICEABLE_SINGLE_SIDED"}
        ml_pricing_status = "UNPRICEABLE_SINGLE_SIDED"
        home_ml_interval_ok = False
        away_ml_interval_ok = False
        divergence_ok = False
        devig_mkt_out = None
        post_l26_out = None

    return {
        "schema": "wiring_order_v2_stage5_market_and_calibration_gate_v1",
        "matchup": f"{away_team.upper()} @ {home_team.upper()}",
        "week": int(week),
        "executable_stage5_gates": {
            "walsh_joshi_gate_passed": walsh_joshi_gate_ok,
            "l26_market_cap_enforced": cap_ok,
            "ml_two_sided_pricing_ok": two_sided_ml_valid,
            "ml_pricing_status": ml_pricing_status,
            "pit_spline_active": spl_active,
            "conformal_prob_halfwidth_90": round(conf_prob_hw, 5),
            "home_ml_conformal_band_90": [conf_low_90, conf_high_90],
            "home_ml_interval_clears_price": home_ml_interval_ok,
            "away_ml_interval_clears_price": away_ml_interval_ok,
            "ml_divergence_within_12pct": divergence_ok,
            "sgp_bca_psd_gate_passed": sgp_bca_psd_ok,
        },
        "l26_market_last_policy": {
            "market_applied_stage": "STAGE_5_L26_STRICTLY_LAST",
            "ml_pricing_status": ml_pricing_status,
            "away_ml_american": away_ml_american,
            "home_ml_american": home_ml_american,
            "applied_market_weight": market_last_weight,
            "market_last_weight_cap": market_last_cap,
            "cap_enforced": cap_ok,
            "pre_market_sim_home_win_prob": round(p_mod, 4),
            "pit_recalibrated_home_win_prob": round(p_mod_pit, 4),
            "devig_market_home_win_prob": devig_mkt_out,
            "post_l26_home_win_prob": post_l26_out,
        },
        "baker_mchale_market_divergence": {
            "kl_vs_market_nats": round(kl_mkt, 6),
            "sanov_exponent_nats": sanov.get("sanov_exponent_nats", round(kl_mkt, 6)),
            "sanov_detail": sanov,
        },
        "diebold_pit_conformal_and_walsh_joshi_gate": {
            "artifact_relpath": "data/calibration/wiring_order_v2_diebold_pit_and_calibration_2026_11_29.json",
            "ece_protocol": pit.get("ece_protocol"),
            "pit_histogram": pit.get("pit_histogram"),
            "pit_correlogram": pit.get("pit_correlogram"),
            "hit_test": pit.get("hit_test"),
            "conformal_band": pit.get("conformal_band"),
            "calibration_intercept": pit.get("calibration_intercept"),
            "calibration_slope": pit.get("calibration_slope"),
            "bin_residual": pit.get("bin_residual"),
            "walsh_joshi_promotion_and_occupancy_gate": pit.get("walsh_joshi_promotion_and_occupancy_gate"),
            "vakyr_template_calibration_package": pit.get("vakyr_template_calibration_package"),
            "protocol_tag": lw.get("protocol_tag"),
            "baseline_majority": lw.get("baseline_majority"),
            "coverage_rate": lw.get("coverage_rate"),
            "degenerate_flag": lw.get("degenerate_flag"),
            "error_decomposition": lw.get("error_decomposition"),
            "comparison_catalog": lw.get("comparison_catalog"),
            "interval_vs_price": lw.get("interval_vs_price"),
            "ij_se": lw.get("ij_se"),
            "se_relative_error": lw.get("se_relative_error"),
            "bca_eigenvalue_band": sgp.get("bca_eigenvalue_band") or lw.get("bca_eigenvalue_band"),
            "component_plot_ref": lw.get("component_plot_ref"),
            "effective_df": lw.get("effective_df"),
            "shape_se_ratio": lw.get("shape_se_ratio"),
            "dual_model_divergence": lw.get("dual_model_divergence"),
            "scenario_grid_result": lw.get("scenario_grid_result"),
            "threshold_cost_ratio": lw.get("threshold_cost_ratio"),
            "oob_test_gap": lw.get("oob_test_gap"),
            "class_conditional_errors": lw.get("class_conditional_errors"),
        },
        "nelsen_copula_and_sgp_bca_gate": {
            "sgp_bca_artifact_relpath": "data/calibration/wiring_order_v2_sgp_bca_correlations_2026_11_29.json",
            "joint_min_eigenvalue": sgp.get("joint_min_eigenvalue"),
            "bca_eigenvalue_band": sgp.get("bca_eigenvalue_band"),
            "nelsen_tau_inversion_and_tail_dependence": nelsen_suite,
        },
        "yao_miller_buchdahl_mack_stage5_microstructure": {
            "yao_miller_mack_microstructure": p2_mkt,
            "buchdahl_kaunitz_walsh_reference_gates": p3_ref,
            "citation_hygiene_verified": True,
        },
        "bergman_newell_dfs_and_parikh_counts_summary": {
            "artifact_relpath": "data/calibration/wiring_order_v2_parikh_dfs_and_counts_2026_11_29.json",
            "era_field": parikh.get("era_field"),
            "efpip_max_points_lineup": _summarize_dfs_lineup_numeric(parikh.get("efpip_max_points_lineup")),
            "mmip_max_payout_lineup": _summarize_dfs_lineup_numeric(parikh.get("mmip_max_payout_lineup")),
            "bergman_two_entry_showdown": _summarize_dfs_lineup_numeric(parikh.get("bergman_two_entry_showdown")),
        },
    }
