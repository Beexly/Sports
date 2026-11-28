"""Unified X/Instagram 80-Rule, 12-Law, Q1-Q51, Referee & Intel-Plus Settlement Audit Bridge.

Connects previously isolated situational and market-microstructure assets directly to the live spine:
  - `packages/prediction-engine/src/nfl/x-situational-80-rules.ts` (Themes 1, 6A, 6C, 8 parity)
  - `intelligence/coaching/x_situational_layer2_compiler.py` (`LAW_S1..LAW_S12` & `Q1..Q51`)
  - `data/calibration/x_sweep_and_referee_team_profiles_2026.json` (32 NFL teams + referees)
  - `intelligence/intel_plus_2026_11_27/engines/settlement_audit.csv` (560 Kalshi series)
  - `intelligence/intel_plus_2026_11_27/divergence_matrix.csv` (24 cross-book house-rule divergences)
  - `intelligence/intel_plus_2026_11_27/engines/calibration_grid.csv` (36 steam cells)
"""
from __future__ import annotations

import csv
import re
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from intelligence.coaching.x_situational_layer2_compiler import (
    compile_x_situational_layer2_overlay,
    evaluate_q1_to_q51_feature_registry,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
_OL_POS_TOKENS = {"OL", "OT", "LT", "RT", "OG", "LG", "RG", "C", "G", "T"}
_INACTIVE_TOKENS = ("OUT", "INJURED RESERVE", "DOUBTFUL", ": IR")

_CSV_CACHE: Dict[str, Tuple[int, int, Any]] = {}


def _load_csv_cached(path: Path) -> List[Dict[str, str]]:
    if not path.is_file():
        return []
    st = path.stat()
    key = str(path.resolve())
    cached = _CSV_CACHE.get(key)
    if cached and cached[0] == int(st.st_mtime_ns) and cached[1] == int(st.st_size):
        return cached[2]
    with path.open("r", encoding="utf-8", errors="ignore") as fh:
        rows = list(csv.DictReader(fh))
    _CSV_CACHE[key] = (int(st.st_mtime_ns), int(st.st_size), rows)
    return rows


def compute_leverage_adjusted_epa_py(
    *,
    wp_before: float,
    ep_before: float,
    ep_after: float,
    quarter: int,
    half_seconds_remaining: float,
    short_yardage_conversion: bool = False,
    is_overtime: bool = False,
) -> Dict[str, Any]:
    """Theme 1 Records 1.1-1.10 parity: filter garbage-time EPA (|wp-0.5|>0.40 and Q>=3)."""
    raw_epa = float(ep_after) - float(ep_before)
    lev_mult = 1.5 if abs(float(wp_before) - 0.5) < 0.30 else 0.6
    edge_boost = 2.0 if ((int(quarter) >= 4 and float(half_seconds_remaining) < 120.0) or is_overtime) else 1.0
    garbage = (abs(float(wp_before) - 0.5) > 0.40) and (int(quarter) >= 3)
    garbage_w = 0.0 if garbage else 1.0
    short_credit = 0.03 if short_yardage_conversion else 0.0
    adj_epa = raw_epa * lev_mult * edge_boost * garbage_w + (0.0 if garbage else short_credit)
    return {
        "raw_epa": round(raw_epa, 6),
        "leverage_multiplier": lev_mult,
        "edge_boost": edge_boost,
        "garbage_time_weight": garbage_w,
        "leverage_adjusted_epa": round(adj_epa, 6),
    }


def evaluate_ol_attrition_cluster_py(injury_entries: Sequence[str]) -> Dict[str, Any]:
    """Theme 6C Records 6.6-6.10: detect offensive line attrition cluster (>= 2 OL out/doubtful/IR)."""
    ol_out: List[str] = []
    for raw in injury_entries or []:
        s = str(raw or "").strip()
        upper = s.upper()
        if not any(tok in upper for tok in _INACTIVE_TOKENS):
            continue
        m = re.search(r"\(([^)]+)\)", upper)
        pos = m.group(1).strip() if m else ""
        if pos in _OL_POS_TOKENS:
            ol_out.append(s)
    count = len(ol_out)
    triggered = count >= 2
    mult = round(1.0 + (0.28 + 0.10 * max(0, count - 2) if triggered else 0.06 * count), 4)
    return {
        "ol_starters_out": count,
        "cluster_triggered": triggered,
        "pressure_surge_mult": mult,
        "players": ol_out,
    }


def evaluate_backup_qb_decoupling_py(
    *,
    is_backup_qb: bool,
    team_pass_rate_drop: float = 0.08,
    slot_te_share_shift: float = 0.05,
) -> Dict[str, Any]:
    """Theme 6A Records 6.1-6.2: decouple WR deep targets and shift share to TE/RB checkdowns."""
    if not is_backup_qb:
        return {"backup_qb_active": False, "deep_wr_haircut": 1.0, "checkdown_te_boost": 1.0}
    return {
        "backup_qb_active": True,
        "deep_wr_haircut": round(max(0.65, 1.0 - 1.5 * float(team_pass_rate_drop)), 4),
        "checkdown_te_boost": round(min(1.25, 1.0 + float(slot_te_share_shift)), 4),
    }


def validate_feature_against_misleading_stats_py(
    *,
    is_raw_unadjusted_sack_count: bool = False,
    uses_garbage_time_stats: bool = False,
    uses_season_dvp_without_recency: bool = False,
    missing_active_gp_denominator: bool = False,
) -> Dict[str, Any]:
    """Theme 8 Records 8.1-8.10 firewall: reject misleading unadjusted stat signals."""
    violations: List[str] = []
    if is_raw_unadjusted_sack_count:
        violations.append("MISLEADING_RAW_SACK_TOTAL_WITHOUT_PRESSURE_RATE")
    if uses_garbage_time_stats:
        violations.append("MISLEADING_GARBAGE_TIME_INFLATED_STATS")
    if uses_season_dvp_without_recency:
        violations.append("MISLEADING_STALE_SEASON_DVP_WITHOUT_RECENCY")
    if missing_active_gp_denominator:
        violations.append("MISLEADING_TEAM_GP_DENOMINATOR_VS_ACTIVE_PLAYER_GP")
    return {
        "passed": len(violations) == 0,
        "violations": violations,
    }


def audit_venue_settlement_series(
    series_ticker: str,
    *,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Check Kalshi/exchange settlement source reliability & multi-source ambiguity from 560-series audit."""
    csv_p = repo_root / "intelligence" / "intel_plus_2026_11_27" / "engines" / "settlement_audit.csv"
    rows = _load_csv_cached(csv_p)
    target = str(series_ticker or "").strip().upper()
    row = next((r for r in rows if str(r.get("series") or "").strip().upper() == target), None)
    if row is None:
        return {
            "found": False,
            "series": target,
            "total_audited_series": len(rows),
            "risk_veto": False,
        }
    grade = str(row.get("grade") or "").strip().upper()
    flag = str(row.get("gameable_flag") or "").strip().lower()
    risk = (grade in ("DEAD", "PAYWALLED")) or ("multi-source" in flag)
    return {
        "found": True,
        "series": target,
        "category": row.get("category"),
        "grade": grade,
        "gameable_flag": flag,
        "n_sources": int(row.get("n_sources") or 0),
        "risk_veto": risk,
        "total_audited_series": len(rows),
    }


def get_intel_plus_divergence_and_steam_context(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    """Return live counts & best steam calibration cell from intel-plus divergence/calibration CSVs."""
    div_rows = _load_csv_cached(repo_root / "intelligence" / "intel_plus_2026_11_27" / "divergence_matrix.csv")
    cal_rows = _load_csv_cached(repo_root / "intelligence" / "intel_plus_2026_11_27" / "engines" / "calibration_grid.csv")
    settle_rows = _load_csv_cached(repo_root / "intelligence" / "intel_plus_2026_11_27" / "engines" / "settlement_audit.csv")
    best_cell: Dict[str, Any] = {}
    if cal_rows:
        best = max(cal_rows, key=lambda r: float(r.get("f1") or 0.0))
        best_cell = {
            "z": float(best.get("z") or 0.0),
            "vel": int(float(best.get("vel") or 0.0)),
            "precision": float(best.get("precision") or 0.0),
            "recall": float(best.get("recall") or 0.0),
            "f1": float(best.get("f1") or 0.0),
        }
    return {
        "settlement_series_count": len(settle_rows),
        "divergence_rules_count": len(div_rows),
        "steam_grid_cells_count": len(cal_rows),
        "best_steam_cell": best_cell,
    }


def load_xsweep_and_referee_profiles(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    p = repo_root / "data" / "calibration" / "x_sweep_and_referee_team_profiles_2026.json"
    if not p.is_file():
        return {"teams": {}, "referees": {}}
    st = p.stat()
    key = str(p.resolve())
    cached = _CSV_CACHE.get(key)
    if cached and cached[0] == int(st.st_mtime_ns) and cached[1] == int(st.st_size):
        return cached[2]
    doc = json.loads(p.read_text(encoding="utf-8"))
    _CSV_CACHE[key] = (int(st.st_mtime_ns), int(st.st_size), doc)
    return doc


def audit_game_xsituational_and_settlement(
    *,
    away_team: str,
    home_team: str,
    injuries_by_team: Optional[Dict[str, Sequence[str]]] = None,
    referee_name: Optional[str] = None,
    q_inputs: Optional[Dict[str, Any]] = None,
    layer2_context: Optional[Dict[str, Any]] = None,
    series_ticker: Optional[str] = None,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Run unified X-situational 12 laws + Q1..Q51 + OL attrition + X-sweep/referee + 560-series audit."""
    aw = str(away_team or "").strip().upper()
    hm = str(home_team or "").strip().upper()
    inj_map = injuries_by_team or {}
    ol_away = evaluate_ol_attrition_cluster_py(inj_map.get(aw) or [])
    ol_home = evaluate_ol_attrition_cluster_py(inj_map.get(hm) or [])

    l2 = compile_x_situational_layer2_overlay(layer2_context or {})
    q51 = evaluate_q1_to_q51_feature_registry(q_inputs or {})

    profiles = load_xsweep_and_referee_profiles(repo_root)
    aw_prof = (profiles.get("teams") or {}).get(aw) or {}
    hm_prof = (profiles.get("teams") or {}).get(hm) or {}
    ref_prof = (profiles.get("referees") or {}).get(str(referee_name or "").strip(), {}) if referee_name else {}

    ip_ctx = get_intel_plus_divergence_and_steam_context(repo_root)
    series_audit = audit_venue_settlement_series(series_ticker, repo_root=repo_root) if series_ticker else None

    return {
        "schema": "gse.xsituational_and_settlement_audit.v1",
        "away_team": aw,
        "home_team": hm,
        "laws_evaluated_count": int(l2.get("laws_evaluated_count") or 0),
        "laws_triggered_count": int(l2.get("laws_triggered_count") or 0),
        "q1_to_q51_feature_count": int(q51.get("feature_count") or 0),
        "q1_to_q51_all_present": bool(q51.get("all_51_present", False)),
        "ol_attrition": {aw: ol_away, hm: ol_home},
        "xsweep_profiles_loaded": {
            aw: {"lev_epa": aw_prof.get("leverage_adjusted_non_garbage_epa"), "net_pen_diff": (aw_prof.get("hidden_yardage_and_penalties") or {}).get("net_penalty_differential")},
            hm: {"lev_epa": hm_prof.get("leverage_adjusted_non_garbage_epa"), "net_pen_diff": (hm_prof.get("hidden_yardage_and_penalties") or {}).get("net_penalty_differential")},
        },
        "referee_crew_profile": ref_prof,
        "settlement_series_count": ip_ctx["settlement_series_count"],
        "divergence_rules_count": ip_ctx["divergence_rules_count"],
        "steam_grid_cells_count": ip_ctx["steam_grid_cells_count"],
        "best_steam_cell": ip_ctx["best_steam_cell"],
        "series_audit": series_audit,
    }
