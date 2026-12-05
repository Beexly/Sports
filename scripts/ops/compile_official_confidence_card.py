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
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.confidence_tier_lock_engine import (
    CalibratedConfidenceDecision,
    load_and_calibrate_confidence,
)
from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
    bk579_inductive_and_cross_venn_abers_calibrate,
    bk583_smooth_kernel_ece_and_distance_to_calibration,
)

COMPILER_ID = "scripts/ops/compile_official_confidence_card.py"
CARD_SCHEMA_V2 = "gse_official_tracked_confidence_card_v2"
TEAM_VOLUME_OVER_CLUSTER_CAP_UNITS = 1.50
QB_RUSH_MICRO_UNDER_MAX_LINE = 6.5
QB_CARRIES_MICRO_UNDER_MAX_LINE = 3.5
MAX_SINGLE_PROP_HEAVY_JUICE_AMERICAN = -150
TEAM_IMPLIED_PTS_UNDER_VETO_THRESHOLD = -3.0
SIM_TOTAL_DIVERGENCE_ALT_UNDER_THRESHOLD = -4.5
DOME_ALT_TOTAL_UNDER_MIN_BOOK_TOTAL = 50.5
BACKUP_RB_MICRO_OVER_MAX_LINE = 24.5
BELLCOW_RB1_MIN_CARRIES_MEAN = 14.0
BELLCOW_RB1_MIN_SCRIMMAGE_MEAN = 85.0
REVENGE_REGISTRY_PATH = REPO_ROOT / "data" / "engine" / "narrative_revenge_registry_2026.json"
QUESTIONABLE_PROB_HAIRCUT_DELTA = 0.025
QUESTIONABLE_KELLY_HAIRCUT_MULT = 0.70

V66_MAX_EPISTEMIC_INTERVAL_WIDTH = 0.10
V66_SMOOTHECE_HAIRCUT_START = 0.030
V66_SMOOTHECE_VETO_CEILING = 0.080
V66_MIN_CALIBRATION_SAMPLES = 4
V66_OOS_CALIBRATION_ARTIFACT = (
    REPO_ROOT / "data" / "calibration" / "sovereign_v66_walkforward_oos_calibration_2026.json"
)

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


def _is_binary_int_prop(stat_key: str, market: str) -> bool:
    sk = str(stat_key or "").strip().lower()
    mkt_low = str(market or "").strip().lower()
    return sk == "interceptions" or "interception" in mkt_low


def _is_qb_rush_micro_under(pos: str, stat_key: str, market: str, lean: str, line: Any) -> bool:
    try:
        ln_val = float(line)
    except (TypeError, ValueError):
        return False
    if str(pos or "").strip().upper() != "QB" or str(lean or "").strip().upper() != "UNDER":
        return False
    sk = str(stat_key or "").strip().lower()
    mkt_low = str(market or "").strip().lower()
    is_rush_yds = sk == "rush_yds" or ("rushing yards" in mkt_low)
    is_carries = sk == "carries" or ("carries" in mkt_low) or ("rushing attempts" in mkt_low)
    return (is_rush_yds and ln_val <= QB_RUSH_MICRO_UNDER_MAX_LINE) or (
        is_carries and ln_val <= QB_CARRIES_MICRO_UNDER_MAX_LINE
    )


def _norm_matchup_key(matchup: str) -> str:
    return str(matchup or "").replace(" ", "").upper()


def _compute_team_implied_point_diffs(
    matchup: str,
    game_line_comparison: dict[str, Any],
) -> dict[str, float]:
    """Compute per-team simulated vs market implied point gaps plus game total gap."""
    if not isinstance(game_line_comparison, dict) or "@" not in str(matchup or ""):
        return {}
    sim_tot = game_line_comparison.get("gse_fair_total")
    mkt_tot = game_line_comparison.get("book_total")
    sim_hs = game_line_comparison.get("gse_fair_home_spread")
    mkt_hs = game_line_comparison.get("book_home_spread")
    if any(isinstance(v, bool) or v is None for v in (sim_tot, mkt_tot, sim_hs, mkt_hs)):
        return {}
    parts = [p.strip().upper() for p in str(matchup).split("@", 1)]
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return {}
    away_tm, home_tm = parts
    sim_tot_f = float(sim_tot)
    mkt_tot_f = float(mkt_tot)
    sim_hs_f = float(sim_hs)
    mkt_hs_f = float(mkt_hs)
    home_sim_pts = (sim_tot_f - sim_hs_f) / 2.0
    away_sim_pts = (sim_tot_f + sim_hs_f) / 2.0
    home_mkt_pts = (mkt_tot_f - mkt_hs_f) / 2.0
    away_mkt_pts = (mkt_tot_f + mkt_hs_f) / 2.0
    return {
        away_tm: round(away_sim_pts - away_mkt_pts, 4),
        home_tm: round(home_sim_pts - home_mkt_pts, 4),
        "_total_diff": round(sim_tot_f - mkt_tot_f, 4),
        "_book_total": mkt_tot_f,
    }


def _has_same_team_bellcow_rb(
    team: str,
    athlete_norm: str,
    athlete_projections: dict[str, Any],
) -> bool:
    """True when another RB on the same team projects bellcow carry or scrimmage volume."""
    if not isinstance(athlete_projections, dict):
        return False
    tm_up = str(team or "").strip().upper()
    for name, payload in athlete_projections.items():
        if not isinstance(payload, dict):
            continue
        if str(name or "").strip().lower() == athlete_norm:
            continue
        if str(payload.get("team") or "").strip().upper() != tm_up:
            continue
        if str(payload.get("position") or "").strip().upper() != "RB":
            continue
        projs = payload.get("projections") or {}
        if not isinstance(projs, dict):
            continue
        carries_mean = float(((projs.get("carries") or {}).get("mean")) or 0.0)
        scrim_mean = float(((projs.get("rush_plus_rec_yds") or {}).get("mean")) or 0.0)
        if carries_mean >= BELLCOW_RB1_MIN_CARRIES_MEAN or scrim_mean >= BELLCOW_RB1_MIN_SCRIMMAGE_MEAN:
            return True
    return False


def _load_calibrated_q50_lookup(week: int, matchup: str) -> dict[tuple[str, str], float]:
    """Load calibrated sniper q50 medians matching `(player_lower, market_key_lower)`."""
    if not week:
        return {}
    target_matchup = _norm_matchup_key(matchup)
    out: dict[tuple[str, str], float] = {}
    engine_dir = REPO_ROOT / "data" / "engine"
    if not engine_dir.is_dir():
        return out
    for card_p in sorted(engine_dir.glob(f"week{week}_*calibrated_sniper_card*.json")):
        try:
            doc = json.loads(card_p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for proj in doc.get("player_prop_projections") or []:
            if not isinstance(proj, dict):
                continue
            if _norm_matchup_key(str(proj.get("matchup") or "")) != target_matchup:
                continue
            player = str(proj.get("player") or "").strip().lower()
            mkt = str(proj.get("market") or "").strip().lower()
            q50 = proj.get("q50")
            if player and mkt and q50 is not None and not isinstance(q50, bool):
                out[(player, mkt)] = float(q50)
    return out


def _load_revenge_under_veto_athletes(week: int, matchup: str) -> set[str]:
    """Load documented revenge-game athletes whose offensive-volume Unders are vetoed."""
    if not REVENGE_REGISTRY_PATH.is_file():
        return set()
    try:
        doc = json.loads(REVENGE_REGISTRY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return set()
    target_matchup = _norm_matchup_key(matchup)
    out: set[str] = set()
    for entry in doc.get("entries") or []:
        if not isinstance(entry, dict) or entry.get("veto_offensive_under") is not True:
            continue
        if int(entry.get("week") or 0) != int(week):
            continue
        if _norm_matchup_key(str(entry.get("matchup") or "")) != target_matchup:
            continue
        ath = str(entry.get("athlete") or "").strip().lower()
        if ath:
            out.add(ath)
    return out


def _calibrate_confidence_decision(
    win_prob: float,
    market_family: str = "PROP",
    ledger_path: Path | str | None = None,
) -> CalibratedConfidenceDecision:
    return load_and_calibrate_confidence(
        win_prob,
        market_family=market_family,
        ledger_path=ledger_path,
        hard_ceiling=78,
    )


def _calibrated_confidence_str(win_prob: float, market_family: str = "PROP") -> str:
    return _calibrate_confidence_decision(win_prob, market_family=market_family).confidence_str


def _validate_finite_float(val: Any, name: str) -> float:
    if isinstance(val, bool) or val is None:
        raise ValueError(f"{name} must be a finite numeric value")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"{name} must be finite")
    return f


def _find_smooth_ece_recursive(obj: Any) -> float | None:
    if isinstance(obj, dict):
        if "smooth_ece" in obj and obj["smooth_ece"] is not None:
            return float(obj["smooth_ece"])
        for v in obj.values():
            found = _find_smooth_ece_recursive(v)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_smooth_ece_recursive(item)
            if found is not None:
                return found
    return None


def _load_v66_oos_fallback_smooth_ece() -> float:
    """Read verified V66 winner model SmoothECE from OOS artifact; fail conservative at haircut start."""
    if V66_OOS_CALIBRATION_ARTIFACT.is_file():
        payload = json.loads(V66_OOS_CALIBRATION_ARTIFACT.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            winner = payload.get("selected_winner_model")
            cands = payload.get("candidate_oos_metrics")
            if isinstance(winner, str) and isinstance(cands, dict):
                win_block = cands.get(winner)
                if isinstance(win_block, dict) and win_block.get("smooth_ece") is not None:
                    val = float(win_block["smooth_ece"])
                    if math.isfinite(val) and 0.0 <= val <= 1.0:
                        return val
        found = _find_smooth_ece_recursive(payload)
        if found is not None and math.isfinite(found) and 0.0 <= found <= 1.0:
            return float(found)
    return V66_SMOOTHECE_HAIRCUT_START


def evaluate_v66_venn_abers_epistemic_gate(
    *,
    win_prob: float,
    devig_market_prob: float,
    cal_scores: Any,
    cal_labels: Any,
    fold_ids: Any = None,
    max_epistemic_width: float = V66_MAX_EPISTEMIC_INTERVAL_WIDTH,
    min_edge_vs_devig: float | None = None,
) -> dict[str, Any]:
    """Evaluate BK-579 Cross/Inductive Venn-Abers interval [p0, p1] against market breakeven."""
    wp = _validate_finite_float(win_prob, "win_prob")
    dp = _validate_finite_float(devig_market_prob, "devig_market_prob")
    if not (0.0 < wp < 1.0) or not (0.0 < dp < 1.0):
        raise ValueError("win_prob and devig_market_prob must lie strictly in (0, 1)")
    max_w = _validate_finite_float(max_epistemic_width, "max_epistemic_width")
    if max_w <= 0.0:
        raise ValueError("max_epistemic_width must be strictly positive")

    scores_list = list(cal_scores)
    labels_list = list(cal_labels)
    if len(scores_list) < V66_MIN_CALIBRATION_SAMPLES or len(scores_list) != len(labels_list):
        raise ValueError("cal_scores and cal_labels must have equal length >= 4")

    clean_scores = [_validate_finite_float(s, "cal_score") for s in scores_list]
    clean_labels: list[float] = []
    for y in labels_list:
        yv = _validate_finite_float(y, "cal_label")
        if yv not in (0.0, 1.0):
            raise ValueError("cal_labels must contain binary values 0 or 1")
        clean_labels.append(yv)

    clean_folds: list[int] | None = None
    if fold_ids is not None:
        raw_folds = list(fold_ids)
        if len(raw_folds) != len(clean_scores):
            raise ValueError("fold_ids length must match cal_scores length")
        clean_folds = [int(f) for f in raw_folds]

    va = bk579_inductive_and_cross_venn_abers_calibrate(
        clean_scores,
        clean_labels,
        [wp],
        fold_ids=clean_folds,
    )
    p0 = float(va["p0_lower"][0])
    p1 = float(va["p1_upper"][0])
    p_cal = float(va["p_calibrated"][0])
    width = float(va["epistemic_interval_width"][0])
    cal_edge = p_cal - dp

    veto_reasons: list[str] = []
    if width > max_w + 1e-12:
        veto_reasons.append("epistemic_width_exceeds_cap")
    if p0 <= dp + 1e-12:
        veto_reasons.append("p0_lower_below_devig_breakeven")
    if min_edge_vs_devig is not None:
        min_e = _validate_finite_float(min_edge_vs_devig, "min_edge_vs_devig")
        if cal_edge < min_e - 1e-12:
            veto_reasons.append("calibrated_edge_below_floor")

    return {
        "passed": len(veto_reasons) == 0,
        "veto_reason": veto_reasons[0] if veto_reasons else None,
        "veto_reasons": veto_reasons,
        "mode": va["mode"],
        "p0_lower": p0,
        "p1_upper": p1,
        "p_calibrated": p_cal,
        "epistemic_interval_width": width,
        "calibrated_edge_vs_devig": round(cal_edge, 8),
        "n_calibration": len(clean_scores),
    }


def apply_v66_smoothece_unit_sizing(
    *,
    base_units: float,
    epistemic_interval_width: float,
    smooth_ece: float,
    max_epistemic_width: float = V66_MAX_EPISTEMIC_INTERVAL_WIDTH,
    haircut_start: float = V66_SMOOTHECE_HAIRCUT_START,
    veto_ceiling: float = V66_SMOOTHECE_VETO_CEILING,
    min_units: float = 0.25,
    max_units: float = 0.65,
) -> dict[str, Any]:
    """Scale or veto fractional-Kelly units smoothly from epistemic width and BK-583 SmoothECE."""
    bu = _validate_finite_float(base_units, "base_units")
    w = _validate_finite_float(epistemic_interval_width, "epistemic_interval_width")
    ece = _validate_finite_float(smooth_ece, "smooth_ece")
    min_u = _validate_finite_float(min_units, "min_units")
    max_u = _validate_finite_float(max_units, "max_units")
    max_w = _validate_finite_float(max_epistemic_width, "max_epistemic_width")
    h_start = _validate_finite_float(haircut_start, "haircut_start")
    v_ceil = _validate_finite_float(veto_ceiling, "veto_ceiling")

    if bu < 0.0 or w < 0.0 or ece < 0.0 or ece > 1.0 or min_u < 0.0 or max_u < min_u or max_w <= 0.0 or h_start >= v_ceil:
        raise ValueError("Invalid domain parameter for V66 SmoothECE unit sizing")

    if ece > v_ceil + 1e-12:
        return {
            "vetoed": True,
            "reason": "smoothece_exceeds_veto_ceiling",
            "base_units": bu,
            "sized_units": 0.0,
            "sizing_multiplier": 0.0,
            "epistemic_interval_width": w,
            "smooth_ece": ece,
        }
    if w > max_w + 1e-12:
        return {
            "vetoed": True,
            "reason": "epistemic_width_exceeds_cap",
            "base_units": bu,
            "sized_units": 0.0,
            "sizing_multiplier": 0.0,
            "epistemic_interval_width": w,
            "smooth_ece": ece,
        }

    width_mult = max(0.65, 1.0 - 0.35 * (w / max_w))
    if ece <= h_start:
        ece_mult = 1.0
    else:
        ece_mult = max(0.50, 1.0 - 0.50 * ((ece - h_start) / (v_ceil - h_start)))
    mult = float(width_mult * ece_mult)

    if bu == 0.0:
        sized = 0.0
    else:
        sized = round(min(max_u, max(min_u, bu * mult)), 2)

    return {
        "vetoed": False,
        "reason": None,
        "base_units": bu,
        "sized_units": sized,
        "sizing_multiplier": mult,
        "epistemic_interval_width": w,
        "smooth_ece": ece,
    }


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

    s1a = (
        dossier.get("stage1a_coaching_mind_and_schemes")
        or dossier.get("stage1a_coaching_film_and_matchup")
        or dossier.get("stage1a")
        or {}
    )
    kickoff_utc = str(
        dossier.get("kickoff_utc")
        or ((s1a.get("matchup_environment") or {}).get("kickoff_utc"))
        or ""
    ).strip()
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
    for _ex_item in (s0.get("excluded_players") or []):
        _ex_nm = _ex_item.get("name") if isinstance(_ex_item, dict) else _ex_item
        if str(_ex_nm or "").strip():
            excluded_norm.add(str(_ex_nm).strip().lower())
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
    game_line_cmp = pack.get("game_line_comparison") or {}
    team_pt_diffs = _compute_team_implied_point_diffs(matchup, game_line_cmp)
    athlete_projs = s34.get("athlete_post_sim_projections") or {}
    calibrated_q50_map = _load_calibrated_q50_lookup(week, matchup)
    revenge_veto_athletes = _load_revenge_under_veto_athletes(week, matchup)
    env_info = s1a.get("matchup_environment") or {}
    is_indoor_env = bool(env_info.get("is_indoor") or env_info.get("is_dome"))

    v66_ctx = s5.get("v66_calibration_context")
    v66_cal_scores: list[float] | None = None
    v66_cal_labels: list[float] | None = None
    v66_fold_ids: list[int] | None = None
    v66_mode = "oos_artifact_smoothece_fallback"
    if isinstance(v66_ctx, dict):
        raw_scores = list(v66_ctx.get("cal_scores") or [])
        raw_labels = list(v66_ctx.get("cal_labels") or [])
        raw_folds = v66_ctx.get("fold_ids")
        if len(raw_scores) < V66_MIN_CALIBRATION_SAMPLES or len(raw_scores) != len(raw_labels):
            raise ValueError("v66_calibration_context requires equal-length cal_scores and cal_labels (>= 4)")
        v66_cal_scores = [_validate_finite_float(s, "cal_score") for s in raw_scores]
        v66_cal_labels = []
        for y in raw_labels:
            yv = _validate_finite_float(y, "cal_label")
            if yv not in (0.0, 1.0):
                raise ValueError("v66_calibration_context cal_labels must be binary (0 or 1)")
            v66_cal_labels.append(yv)
        if raw_folds is not None:
            v66_fold_ids = [int(f) for f in raw_folds]
            if len(v66_fold_ids) != len(v66_cal_scores):
                raise ValueError("v66_calibration_context fold_ids length must match cal_scores")
        override_ece = v66_ctx.get("smooth_ece_override")
        if override_ece is not None:
            v66_smooth_ece = _validate_finite_float(override_ece, "smooth_ece_override")
        else:
            v66_smooth_ece = float(
                bk583_smooth_kernel_ece_and_distance_to_calibration(
                    v66_cal_scores, v66_cal_labels
                )["smooth_ece"]
            )
        distinct_folds = sorted(set(v66_fold_ids)) if v66_fold_ids is not None else []
        use_cvap = len(distinct_folds) >= 2 and all(
            sum(1 for f in (v66_fold_ids or []) if f == fk) >= 3 for fk in distinct_folds
        )
        v66_mode = "cross_venn_abers_geometric" if use_cvap else "inductive_venn_abers_exact"
    else:
        v66_smooth_ece = _load_v66_oos_fallback_smooth_ece()

    v66_vetoed_epistemic_count = 0
    v66_vetoed_smoothece_count = 0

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
        raw_line = rc.get("book_line") if rc.get("book_line") is not None else (rc.get("line") if rc.get("line") is not None else 0.0)
        line_f = float(raw_line)
        am_odds = rc.get("american_odds")

        if ath_norm in excluded_norm:
            rejected_reasons["stage0_excluded_player"] = rejected_reasons.get("stage0_excluded_player", 0) + 1
            continue
        if _is_binary_int_prop(sk, mkt):
            rejected_reasons["binary_int_prop_ban"] = rejected_reasons.get("binary_int_prop_ban", 0) + 1
            continue
        if am_odds is None:
            rejected_reasons["unpriced_market"] = rejected_reasons.get("unpriced_market", 0) + 1
            continue
        if int(am_odds) < MAX_SINGLE_PROP_HEAVY_JUICE_AMERICAN:
            rejected_reasons["heavy_juice_below_minus_150"] = (
                rejected_reasons.get("heavy_juice_below_minus_150", 0) + 1
            )
            continue
        if _is_qb_rush_micro_under(pos, sk, mkt, lean, line_f):
            rejected_reasons["qb_rush_micro_under_ban"] = rejected_reasons.get("qb_rush_micro_under_ban", 0) + 1
            continue

        is_off_vol_cand = _is_offensive_volume_market(sk, mkt)
        if (
            lean == "UNDER"
            and is_off_vol_cand
            and tm in team_pt_diffs
            and team_pt_diffs[tm] <= TEAM_IMPLIED_PTS_UNDER_VETO_THRESHOLD
        ):
            rejected_reasons["team_implied_pts_divergence_under_veto"] = (
                rejected_reasons.get("team_implied_pts_divergence_under_veto", 0) + 1
            )
            continue

        if (
            pos == "RB"
            and lean == "OVER"
            and sk.lower() in {"rush_yds", "rush_plus_rec_yds", "carries"}
            and line_f <= BACKUP_RB_MICRO_OVER_MAX_LINE
            and _has_same_team_bellcow_rb(tm, ath_norm, athlete_projs)
        ):
            rejected_reasons["backup_rb_micro_over_cannibalization_veto"] = (
                rejected_reasons.get("backup_rb_micro_over_cannibalization_veto", 0) + 1
            )
            continue

        if (
            lean == "UNDER"
            and is_off_vol_cand
            and (ath_norm, sk.lower()) in calibrated_q50_map
            and calibrated_q50_map[(ath_norm, sk.lower())] > line_f
        ):
            rejected_reasons["calibrated_q50_contradiction_veto"] = (
                rejected_reasons.get("calibrated_q50_contradiction_veto", 0) + 1
            )
            continue

        if (
            lean == "UNDER"
            and is_off_vol_cand
            and (ath_norm in revenge_veto_athletes or rc.get("revenge_spot") is True)
        ):
            rejected_reasons["revenge_narrative_under_veto"] = (
                rejected_reasons.get("revenge_narrative_under_veto", 0) + 1
            )
            continue

        wp = float(rc.get("win_prob") if rc.get("win_prob") is not None else 0.0)
        devig_p = float(rc.get("devig_market_prob") if rc.get("devig_market_prob") is not None else 0.5)
        edge_devig = float(rc.get("edge_vs_devig") if rc.get("edge_vs_devig") is not None else (wp - devig_p))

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

        v66_va_meta: dict[str, Any] | None = None
        if v66_smooth_ece > V66_SMOOTHECE_VETO_CEILING + 1e-12:
            v66_vetoed_smoothece_count += 1
            rejected_reasons["v66_smoothece_exceeds_veto_ceiling"] = (
                rejected_reasons.get("v66_smoothece_exceeds_veto_ceiling", 0) + 1
            )
            continue

        # V67 YARA-AST Trap Radar HARD_VETO gate
        trap_action = str(rc.get("trap_radar_action") or "").strip().upper()
        if trap_action == "HARD_VETO":
            rejected_reasons["trap_radar_hard_veto"] = rejected_reasons.get("trap_radar_hard_veto", 0) + 1
            continue

        # V69 BK-610 Kalkhoven/Fails structural tissue decoy OVER veto (non-clinical sports workload)
        if lean == "OVER" and rc.get("structural_decoy_prob") is not None:
            decoy_p = _validate_finite_float(rc["structural_decoy_prob"], "structural_decoy_prob")
            if decoy_p >= 0.55:
                rejected_reasons["kalkhoven_structural_decoy_over_veto"] = (
                    rejected_reasons.get("kalkhoven_structural_decoy_over_veto", 0) + 1
                )
                continue

        row_va_p0: float | None = None
        row_va_width: float | None = None
        row_smooth_ece_val: float | None = None
        if v66_cal_scores is not None and v66_cal_labels is not None:
            va_res = evaluate_v66_venn_abers_epistemic_gate(
                win_prob=wp,
                devig_market_prob=devig_p,
                cal_scores=v66_cal_scores,
                cal_labels=v66_cal_labels,
                fold_ids=v66_fold_ids,
            )
            if not va_res["passed"]:
                v66_vetoed_epistemic_count += 1
                v_key = f"v66_{va_res['veto_reason'] or 'epistemic_veto'}"
                rejected_reasons[v_key] = rejected_reasons.get(v_key, 0) + 1
                continue
            sizing = apply_v66_smoothece_unit_sizing(
                base_units=raw_units,
                epistemic_interval_width=va_res["epistemic_interval_width"],
                smooth_ece=v66_smooth_ece,
            )
            if sizing["vetoed"]:
                v66_vetoed_smoothece_count += 1
                s_key = f"v66_{sizing['reason'] or 'smoothece_veto'}"
                rejected_reasons[s_key] = rejected_reasons.get(s_key, 0) + 1
                continue
            raw_units = float(sizing["sized_units"])
            row_va_p0 = float(va_res["p0_lower"])
            row_va_width = float(va_res["epistemic_interval_width"])
            row_smooth_ece_val = round(v66_smooth_ece, 8)
            v66_va_meta = {
                "mode": va_res["mode"],
                "p0_lower": va_res["p0_lower"],
                "p1_upper": va_res["p1_upper"],
                "p_calibrated": va_res["p_calibrated"],
                "epistemic_interval_width": va_res["epistemic_interval_width"],
                "smoothece_sizing_mult": sizing["sizing_multiplier"],
                "smooth_ece": round(v66_smooth_ece, 8),
            }
        else:
            # Pre-calibrated / row-level candidate enforcement: check Stage-5 edge band [0.035, 0.12]
            if edge_devig < 0.035 - 1e-9:
                rejected_reasons["below_stage5_min_edge_floor"] = (
                    rejected_reasons.get("below_stage5_min_edge_floor", 0) + 1
                )
                continue
            if edge_devig > 0.12 + 1e-9:
                rejected_reasons["PASS_MODEL_DIVERGENCE_AUDIT"] = (
                    rejected_reasons.get("PASS_MODEL_DIVERGENCE_AUDIT", 0) + 1
                )
                continue

            eff_ece = (
                _validate_finite_float(rc["smooth_ece"], "row_smooth_ece")
                if rc.get("smooth_ece") is not None
                else v66_smooth_ece
            )
            if eff_ece > V66_SMOOTHECE_VETO_CEILING + 1e-12:
                v66_vetoed_smoothece_count += 1
                rejected_reasons["smooth_ece_above_stage5_ceiling"] = (
                    rejected_reasons.get("smooth_ece_above_stage5_ceiling", 0) + 1
                )
                continue

            eff_width = 0.0
            if rc.get("p0_lower") is not None and rc.get("p1_upper") is not None:
                p0_r = _validate_finite_float(rc["p0_lower"], "p0_lower")
                p1_r = _validate_finite_float(rc["p1_upper"], "p1_upper")
                eff_width = max(0.0, p1_r - p0_r)
                if eff_width > V66_MAX_EPISTEMIC_INTERVAL_WIDTH + 1e-12:
                    v66_vetoed_epistemic_count += 1
                    rejected_reasons["venn_abers_epistemic_width_exceeded"] = (
                        rejected_reasons.get("venn_abers_epistemic_width_exceeded", 0) + 1
                    )
                    continue
                if p0_r <= devig_p + 1e-12:
                    v66_vetoed_epistemic_count += 1
                    rejected_reasons["venn_abers_p0_below_devig_market"] = (
                        rejected_reasons.get("venn_abers_p0_below_devig_market", 0) + 1
                    )
                    continue
                row_va_p0 = round(p0_r, 6)
                row_va_width = round(eff_width, 6)

            if rc.get("smooth_ece") is not None:
                row_smooth_ece_val = round(eff_ece, 6)

            sizing = apply_v66_smoothece_unit_sizing(
                base_units=raw_units,
                epistemic_interval_width=eff_width,
                smooth_ece=eff_ece,
            )
            if sizing["vetoed"]:
                v66_vetoed_smoothece_count += 1
                s_key = f"v66_{sizing['reason'] or 'smoothece_veto'}"
                rejected_reasons[s_key] = rejected_reasons.get(s_key, 0) + 1
                continue
            raw_units = float(sizing["sized_units"])

        banned_jargon = (
            "romano cqr",
            "sinkhorn",
            "cholesky",
            "hmnn",
            "dropconnect",
            "tau_hat",
            "10,000 worlds",
            "jev",
            "venn-abers",
            "smoothece",
        )
        raw_badges = rc.get("customer_badges")
        clean_badges: list[str] | None = None
        if isinstance(raw_badges, list):
            clean_badges = [
                str(b).strip()
                for b in raw_badges
                if str(b).strip() and not any(tok in str(b).lower() for tok in banned_jargon)
            ]

        conf_decision = _calibrate_confidence_decision(
            wp,
            market_family=(sk or mkt or "PROP"),
        )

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
            "confidence": conf_decision.confidence_str,
            "calibrated_confidence": conf_decision.locked_confidence_score,
            "confidence_tier_lock": {
                "calibrated_p": conf_decision.calibrated_p,
                "p0_lower": conf_decision.p0_lower,
                "p1_upper": conf_decision.p1_upper,
                "confidence_tier": conf_decision.confidence_tier,
                "max_allowed_confidence": conf_decision.max_allowed_confidence,
                "drift_lock_status": conf_decision.drift_lock_status,
                "market_family": conf_decision.market_family,
                "source": conf_decision.source,
            },
            "recommended_units": round(min(0.65, max(0.25, raw_units)), 2),
            "questionable_haircut_applied": is_q,
            "v66_venn_abers": v66_va_meta,
            "venn_abers_p0": row_va_p0,
            "venn_abers_width": row_va_width,
            "smooth_ece": row_smooth_ece_val,
            "customer_badges": clean_badges,
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        })

    # Enforce deterministic ranking by edge first + max 1 single per athlete + <= 1.50u cluster cap
    candidates.sort(key=lambda c: (-c["edge_vs_devig"], -c["win_prob"], c["athlete"], c["market"]))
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
            "calibrated_confidence": c["calibrated_confidence"],
            "confidence_tier_lock": c["confidence_tier_lock"],
            "recommended_units": units,
            "questionable_haircut_applied": c["questionable_haircut_applied"],
            **({"v66_venn_abers": c["v66_venn_abers"]} if c.get("v66_venn_abers") is not None else {}),
            **({"venn_abers_p0": c["venn_abers_p0"]} if c.get("venn_abers_p0") is not None else {}),
            **({"venn_abers_width": c["venn_abers_width"]} if c.get("venn_abers_width") is not None else {}),
            **({"smooth_ece": c["smooth_ece"]} if c.get("smooth_ece") is not None else {}),
            **({"customer_badges": c["customer_badges"]} if c.get("customer_badges") is not None else {}),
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
        total_diff_val = team_pt_diffs.get("_total_diff")
        book_tot_val = team_pt_diffs.get("_book_total")
        if anc_kind == "alt_total_under" and (
            (total_diff_val is not None and total_diff_val <= SIM_TOTAL_DIVERGENCE_ALT_UNDER_THRESHOLD)
            or (
                is_indoor_env
                and book_tot_val is not None
                and book_tot_val >= DOME_ALT_TOTAL_UNDER_MIN_BOOK_TOTAL
            )
        ):
            rejected_reasons["dome_or_divergent_alt_total_under_ban"] = (
                rejected_reasons.get("dome_or_divergent_alt_total_under_ban", 0) + 1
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
        "v70_chi_det_postgame_gates_enforced": True,
        "team_volume_over_cluster_cap_units": TEAM_VOLUME_OVER_CLUSTER_CAP_UNITS,
        "game_line_verdict": game_line_verdict,
        "official_tracked_single_confidence_picks": singles,
        "official_tracked_giveaway_x_high_conf_parlays": qualified_parlays,
        "team_over_volume_exposure_units": team_over_volume_units,
        "v66_calibration_gate_summary": {
            "enforced": True,
            "mode": v66_mode,
            "smooth_ece_observed": round(v66_smooth_ece, 8),
            "n_calibration": len(v66_cal_scores) if v66_cal_scores is not None else 0,
            "vetoed_epistemic_count": v66_vetoed_epistemic_count,
            "vetoed_smoothece_count": v66_vetoed_smoothece_count,
            "max_epistemic_width_cap": V66_MAX_EPISTEMIC_INTERVAL_WIDTH,
            "smoothece_veto_ceiling": V66_SMOOTHECE_VETO_CEILING,
        },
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
