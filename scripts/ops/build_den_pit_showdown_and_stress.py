#!/usr/bin/env python3
"""Build DEN @ PIT Stress Sensitivity & DraftKings Showdown #157076 Optimal Artifacts."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts" / "ops"))

from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    simulate_pure_coach_first_matchup,
)
from scripts.ops.solve_showdown_dfs_milp import (
    solve_dk_showdown_milp,
    solve_dk_showdown_portfolio_milp,
)

DOSSIER_PATH = REPO_ROOT / "data" / "engine" / "connected_workflow_dossier_den_pit_week12.json"
ROSTER_GATE_PATH = REPO_ROOT / "data" / "nflverse" / "week12_live_roster_transactions_and_starters_2026.json"
SHOWDOWN_OUT = REPO_ROOT / "data" / "engine" / "week12_den_pit_dk_showdown_157076_optimal_2026_11_27.json"
STRESS_OUT = REPO_ROOT / "data" / "engine" / "week12_den_pit_stress_sensitivity_2026_11_27.json"

SYNTHETIC_SALARIES: dict[tuple[str, str], int] = {
    ("DEN", "QB"): 10400,
    ("PIT", "QB"): 8400,
    ("DEN", "PK"): 5000,
    ("PIT", "PK"): 5200,
    ("DEN", "K"): 5000,
    ("PIT", "K"): 5200,
    ("DEN", "DST"): 5000,
    ("PIT", "DST"): 4800,
}

SYNTHETIC_OWNERSHIP: dict[str, float] = {
    "Bo Nix": 0.44,
    "Mason Rudolph": 0.24,
    "Jaylen Warren": 0.48,
    "Jonah Coleman": 0.36,
    "RJ Harvey": 0.22,
    "Tyler Badie": 0.08,
    "Cody Schrader": 0.04,
    "Courtland Sutton": 0.31,
    "Jaylen Waddle": 0.29,
    "Pat Bryant": 0.14,
    "Evan Engram": 0.19,
    "DK Metcalf": 0.32,
    "Pat Freiermuth": 0.22,
    "Roman Wilson": 0.18,
    "Michael Pittman Jr.": 0.16,
    "Michael Pittman": 0.16,
    "Chris Boswell": 0.26,
    "Wil Lutz": 0.24,
    "DEN DST": 0.25,
    "PIT DST": 0.23,
}


def _summarize_stress(vecs: dict[str, np.ndarray], n_sims: int) -> dict[str, Any]:
    aw = np.asarray(vecs["away_score"], dtype=np.float64)
    hm = np.asarray(vecs["home_score"], dtype=np.float64)
    margin = hm - aw
    tot = aw + hm
    return {
        "n_sims": int(n_sims),
        "away_score_mean": round(float(np.mean(aw)), 2),
        "home_score_mean": round(float(np.mean(hm)), 2),
        "total_mean": round(float(np.mean(tot)), 2),
        "home_margin_mean": round(float(np.mean(margin)), 2),
        "home_win_prob": round(float(np.mean(hm > aw)), 4),
        "away_win_prob": round(float(np.mean(aw > hm)), 4),
        "pit_plus_4_5_cover_prob": round(float(np.mean(margin > -4.5)), 4),
        "under_37_5_prob": round(float(np.mean(tot < 37.5)), 4),
    }


def _dk_fpts_for_athlete(pos: str, pr: dict[str, Any]) -> tuple[float, float, float]:
    def _q(sk: str, k: str = "mean") -> float:
        return float((pr.get(sk) or {}).get(k, 0.0) or 0.0)

    if pos == "QB":
        med = (
            _q("pass_yds") * 0.04
            + _q("pass_tds") * 4.0
            - _q("interceptions") * 1.0
            + _q("rush_yds") * 0.1
            + _q("rush_tds") * 6.0
        )
    elif pos in ("K", "PK"):
        med = _q("fg_made") * 3.5 + _q("pat_made") * 1.0
    elif pos in ("WR", "TE", "RB"):
        med = (
            _q("rush_yds") * 0.1
            + _q("rec_yds") * 0.1
            + _q("receptions") * 1.0
            + (_q("rush_tds") + _q("rec_tds")) * 6.0
        )
    else:
        med = 0.0

    p25 = max(0.0, med * 0.68)
    p90 = max(med * 1.15, med * 1.52 + (2.0 if pos in ("QB", "WR", "RB") else 1.0))
    return round(med, 2), round(p25, 2), round(p90, 2)


def _synthetic_salary(name: str, team: str, pos: str, med_fpts: float) -> int:
    if (team, pos) in SYNTHETIC_SALARIES:
        return SYNTHETIC_SALARIES[(team, pos)]
    raw = int(round(max(2000.0, min(11600.0, 1200.0 + med_fpts * 580.0)) / 200.0) * 200)
    if "warren" in name.lower():
        return 11200
    if "sutton" in name.lower():
        return 9000
    if "metcalf" in name.lower():
        return 9200
    return raw


def main() -> int:
    dossier = json.loads(DOSSIER_PATH.read_text(encoding="utf-8"))
    roster_gate = json.loads(ROSTER_GATE_PATH.read_text(encoding="utf-8")) if ROSTER_GATE_PATH.is_file() else {}
    s2 = dossier["stage2_jev_spine_and_10k_simulation"]
    s34 = dossier["stage3_4_conserved_post_sim_projections"]
    v61_tensor = s2.get("v61_tensor_coach_first")
    if not isinstance(v61_tensor, dict):
        raise RuntimeError("Missing stage2.v61_tensor_coach_first in DEN@PIT dossier")

    # 1. Stress Sensitivity Matrix (5,000 sims per scenario from post-Red-Team v61_tensor)
    t_base = copy.deepcopy(v61_tensor)
    t_gusts = copy.deepcopy(v61_tensor)
    t_gusts["wind_mph"] = 22.0
    for sk in ("away", "home"):
        t_gusts[sk]["base_comp_pct"] = round(max(0.48, float(t_gusts[sk]["base_comp_pct"]) - 0.015), 4)
        t_gusts[sk]["stadium_physics"]["fg_50plus_prob_delta"] = round(
            float(t_gusts[sk]["stadium_physics"].get("fg_50plus_prob_delta", 0.0)) - 0.03, 5
        )

    t_holcomb = copy.deepcopy(v61_tensor)
    t_holcomb["away"]["holistic_epa_shift"] = round(float(t_holcomb["away"]["holistic_epa_shift"]) - 0.012, 5)
    t_holcomb["away"]["base_rush_ypc"] = round(max(3.15, float(t_holcomb["away"]["base_rush_ypc"]) - 0.12), 3)

    t_badie = copy.deepcopy(v61_tensor)
    t_badie["away"]["holistic_epa_shift"] = round(float(t_badie["away"]["holistic_epa_shift"]) + 0.004, 5)

    scenarios = {
        "baseline_live": _summarize_stress(simulate_pure_coach_first_matchup(t_base, n_sims=5000, seed=20261127)["vectors"], 5000),
        "acrisure_22mph_rain_gusts": _summarize_stress(simulate_pure_coach_first_matchup(t_gusts, n_sims=5000, seed=20261128)["vectors"], 5000),
        "holcomb_active_lb_defense_boost": _summarize_stress(simulate_pure_coach_first_matchup(t_holcomb, n_sims=5000, seed=20261129)["vectors"], 5000),
        "tyler_badie_active_den_rb2_depth": _summarize_stress(simulate_pure_coach_first_matchup(t_badie, n_sims=5000, seed=20261130)["vectors"], 5000),
    }
    stress_doc = {
        "schema": "gse_stress_sensitivity_v1",
        "matchup": "DEN @ PIT",
        "week": 12,
        "scenarios": scenarios,
    }
    STRESS_OUT.write_text(json.dumps(stress_doc, indent=2) + "\n", encoding="utf-8")

    # 2. DraftKings Showdown #157076 Pool + Cash + 20-Max GPP MILP (DEN DST, PIT DST, Pittman, Badie, Bryant DTD cap <=30%)
    q_lookup = {
        str(qp.get("name") or "").strip().lower(): qp
        for qp in (roster_gate.get("questionable_players") or [])
        if str(qp.get("team") or "").upper() in {"DEN", "PIT"}
    }
    ath_projs = s34.get("athlete_post_sim_projections") or {}
    decoy_audit = s34.get("injury_decoy_audit") or {}
    pool: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    for name, ap in ath_projs.items():
        tm = str(ap.get("team") or "").upper()
        pos = str(ap.get("position") or "").upper()
        if tm not in {"DEN", "PIT"} or pos not in {"QB", "RB", "WR", "TE", "K", "PK"}:
            continue
        med, p25, p90 = _dk_fpts_for_athlete(pos, ap.get("projections") or {})
        if med <= 0.1:
            continue
        aud = decoy_audit.get(name) or {}
        is_q = bool(aud.get("is_decoy_trap") or aud.get("questionable") or (name.lower() in q_lookup))
        if is_q:
            # Haircut Questionable/Day-To-Day athletes (Pat Bryant, Tyler Badie) cleanly
            med = round(med * 0.80, 2)
            p25 = round(p25 * 0.72, 2)
            p90 = round(p90 * 0.90, 2)
        sal = _synthetic_salary(name, tm, pos, med)
        own = SYNTHETIC_OWNERSHIP.get(name, round(min(0.32, max(0.04, med * 0.016)), 3))
        pool.append({
            "name": name,
            "team": tm,
            "pos": "K" if pos == "PK" else pos,
            "salary": sal,
            "median_fpts": med,
            "p25_floor_fpts": p25,
            "p90_ceiling_fpts": p90,
            "ownership": own,
            "is_decoy_trap": is_q,
            "block_cash_dfs": is_q,
            "questionable_status": (q_lookup.get(name.lower()) or {}).get("injury", ""),
        })
        seen_names.add(name.lower())

    # Ensure active returnees / depth RB on pool even if synthetic DK prop board omitted them
    if "tyler badie" not in seen_names:
        pool.append({
            "name": "Tyler Badie",
            "team": "DEN",
            "pos": "RB",
            "salary": 3200,
            "median_fpts": 5.4,
            "p25_floor_fpts": 2.8,
            "p90_ceiling_fpts": 10.6,
            "ownership": 0.07,
            "is_decoy_trap": True,
            "block_cash_dfs": True,
            "questionable_status": "Thumb - Fracture (Activated from IR 2026-11-26)",
        })
    if "cody schrader" not in seen_names:
        pool.append({
            "name": "Cody Schrader",
            "team": "DEN",
            "pos": "RB",
            "salary": 2400,
            "median_fpts": 3.4,
            "p25_floor_fpts": 1.6,
            "p90_ceiling_fpts": 7.8,
            "ownership": 0.03,
            "is_decoy_trap": False,
            "block_cash_dfs": False,
        })
    if "michael pittman" not in seen_names and "michael pittman jr." not in seen_names:
        pool.append({
            "name": "Michael Pittman Jr.",
            "team": "PIT",
            "pos": "WR",
            "salary": 6400,
            "median_fpts": 7.4,
            "p25_floor_fpts": 4.2,
            "p90_ceiling_fpts": 14.2,
            "ownership": 0.14,
            "is_decoy_trap": False,
            "block_cash_dfs": False,
        })

    # Include both DraftKings Showdown DSTs derived from simulated sacks/turnovers/points allowed
    sim_base = simulate_pure_coach_first_matchup(v61_tensor, n_sims=5000, seed=20261127)["vectors"]
    for def_tm, opp_side in (("DEN DST", "home"), ("PIT DST", "away")):
        tm_code = def_tm.split()[0]
        sacks_v = np.asarray(sim_base[f"{opp_side}_sacks"], dtype=np.float64)
        ints_v = np.asarray(sim_base[f"{opp_side}_ints"], dtype=np.float64)
        pa_v = np.asarray(sim_base[f"{opp_side}_score"], dtype=np.float64)
        pa_pts = np.where(pa_v == 0, 10.0, np.where(pa_v <= 6, 7.0, np.where(pa_v <= 13, 4.0, np.where(pa_v <= 20, 1.0, np.where(pa_v <= 27, 0.0, -1.0)))))
        dst_v = sacks_v * 1.0 + ints_v * 2.0 + pa_pts + 0.55
        pool.append({
            "name": def_tm,
            "team": tm_code,
            "pos": "DST",
            "salary": SYNTHETIC_SALARIES[(tm_code, "DST")],
            "median_fpts": round(float(np.mean(dst_v)), 2),
            "p25_floor_fpts": round(float(np.percentile(dst_v, 25)), 2),
            "p90_ceiling_fpts": round(float(np.percentile(dst_v, 90)), 2),
            "ownership": SYNTHETIC_OWNERSHIP[def_tm],
            "is_decoy_trap": False,
            "block_cash_dfs": False,
        })

    cash_opt = solve_dk_showdown_milp(pool, mode="cash", salary_cap=50000, min_salary=42000)
    gpp_port = solve_dk_showdown_portfolio_milp(
        pool,
        n_lineups=20,
        mode="gpp",
        min_uniques=2,
        max_exposure=0.55,
        salary_cap=50000,
        min_salary=42000,
        player_max_exposures={"Pat Bryant": 0.30, "Tyler Badie": 0.20},
    )

    excl_map = {
        str(x.get("name") or ""): 0.0
        for x in (dossier.get("stage0_roster_and_board_allowlist", {}).get("excluded_players") or [])
        if str(x.get("team") or "").upper() in {"DEN", "PIT"}
    }

    showdown_doc = {
        "schema": "gse_dk_showdown_optimal_v1",
        "contest_draftgroup": "157076_synthetic_active_dossier_pool",
        "salary_provenance": {
            "source": "synthetic_dk_showdown_157076_estimated_model_salaries",
            "contest_draftgroup": "157076_synthetic_active_dossier_pool",
            "dst_included": True,
            "day_to_day_cap_enforced": {"Pat Bryant": 0.30, "Tyler Badie": 0.20},
            "note": "Synthetic DraftKings Showdown salaries calibrated to modeled median FPTS; replace with live DK CSV export when imported.",
        },
        "matchup": "DEN @ PIT",
        "week": 12,
        "excluded_players_exposure_pct": excl_map,
        "pool_size": len(pool),
        "cash_optimal": cash_opt,
        "gpp_20max_portfolio": gpp_port,
    }
    SHOWDOWN_OUT.write_text(json.dumps(showdown_doc, indent=2) + "\n", encoding="utf-8")
    print(
        f"[DEN@PIT SHOWDOWN + STRESS BUILT] pool={len(pool)} "
        f"cash={cash_opt['selected_players']} gpp_lineups={gpp_port['generated_lineups']} "
        f"stress_base_total={scenarios['baseline_live']['total_mean']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
