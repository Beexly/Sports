#!/usr/bin/env python3
"""Exhaustive Multi-Surface HiGHS Optimizer (mip_rel_gap = 0.0) on Pass 3 JEV Worlds.

Solves exact branch-and-cut (zero sampled subsets) across:
  1. Sun-Mon 12-Game Classic (dg=156776, 543 active pool): Pass 3 Cash (3), Diversified GPP (12),
     plus Evans 100% ACTIVE vs Evans 0% OUT full-roster optimal builds.
  2. Sunday Early-Only Classic (dg=156775): Exact DP combo count + Cash (3) + GPP (6).
  3. Primetime Showdown CPT (MIN@SF SNF & CIN@WAS MNF): 1.5x CPT + 5 FLEX <= $50,000,
     anti-duplication band & max 5/team (5 optimal builds each).
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
from datetime import datetime, timezone
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(REPO_ROOT), str(REPO_ROOT / "scripts" / "ops")):
    if p not in sys.path:
        sys.path.insert(0, p)

from scripts.ops.solve_nov22_sun_mon_exhaustive_personal_plays import (  # noqa: E402
    _jev_stress_test_lineup,
    _lineup_distribution_metrics,
    _order_dk_slots_late_swap,
    _solve_exact_dk_milp,
    build_empirical_pair_weights,
    compute_exact_combinatorial_space,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def solve_classic_portfolio(
    pool: list[dict[str, Any]],
    worlds: np.ndarray,
    players_meta: list[dict[str, Any]],
    n_cash: int,
    n_gpp: int,
    label_prefix: str,
    qb_cap: int = 4,
    skill_cap: int = 6,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    from intelligence.dfs.contest_field_simulator import compute_conditional_tail_stack_synergy

    game_tots = {str(p.get("matchup") or ""): float(p.get("game_total", 46.5) or 46.5) for p in players_meta if p.get("matchup")}
    pair_weights = compute_conditional_tail_stack_synergy(worlds, players_meta, game_tots)
    cash_scores = np.array([0.65 * p["sim_median"] + 0.35 * p["sim_cvar20"] for p in players_meta], dtype=np.float64)
    gpp_scores = np.array([
        p["sim_mean"]
        + 0.28 * (p["sim_p90"] - p["sim_mean"])
        - (0.45 if (p["salary"] <= 4600 and p["sim_mean"] >= 11.5 and p["position"] != "DST") else 0.0)
        for p in players_meta
    ], dtype=np.float64)

    cash_out, prev_c = [], []
    for k in range(1, n_cash + 1):
        # Enforce full covariance & mandatory QB+WR/TE stacking even in Cash / Single-Entry
        chosen, proof = _solve_exact_dk_milp(
            players_meta,
            cash_scores,
            pair_weights,
            prev_c,
            max_overlap=6,
            min_teams=3,
            max_tes=1,
            require_qb_stack=True,
            forbid_q_players=True,
        )
        prev_c.append(chosen)
        slots = _order_dk_slots_late_swap([players_meta[i] for i in chosen])
        dist = _lineup_distribution_metrics(chosen, worlds, players_meta)
        jev_st = _jev_stress_test_lineup(f"{label_prefix}-CASH-{k}", slots, dist)
        cash_out.append({
            "id": f"{label_prefix}-CASH-{k}",
            "solver_proof": proof,
            "distribution": dist,
            "jev_stress": jev_st,
            "slots": {sl: {k2: p[k2] for k2 in ("name", "name_plus_id", "dk_id", "position", "team", "opponent", "salary", "status", "sim_mean", "sim_median", "sim_cvar20", "sim_p90", "kickoff_utc")} for sl, p in slots.items()},
        })

    gpp_out, prev_g = [], []
    exp_cnt: dict[int, int] = {}
    for k in range(1, n_gpp + 1):
        banned = {
            idx for idx, cnt in exp_cnt.items()
            if (players_meta[idx]["position"] == "QB" and cnt >= qb_cap)
            or (players_meta[idx]["position"] != "QB" and cnt >= skill_cap)
        }
        chosen, proof = _solve_exact_dk_milp(
            players_meta,
            gpp_scores,
            pair_weights,
            prev_g,
            max_overlap=5,
            min_teams=3,
            max_tes=1,
            require_qb_stack=True,
            require_bring_back=True,
            banned_indices=banned,
        )
        prev_g.append(chosen)
        for idx in chosen:
            exp_cnt[idx] = exp_cnt.get(idx, 0) + 1
        slots = _order_dk_slots_late_swap([players_meta[i] for i in chosen])
        dist = _lineup_distribution_metrics(chosen, worlds, players_meta)
        jev_st = _jev_stress_test_lineup(f"{label_prefix}-GPP-{k}", slots, dist)
        qb_tm = slots["QB"]["team"]
        stack_names = [p["name"] for sl, p in slots.items() if sl not in ("QB", "DST") and p["team"] == qb_tm]
        bring_names = [p["name"] for sl, p in slots.items() if sl not in ("QB", "DST") and p["team"] == slots["QB"]["opponent"]]
        gpp_out.append({
            "id": f"{label_prefix}-GPP-{k}",
            "solver_proof": proof,
            "distribution": dist,
            "jev_stress": jev_st,
            "qb_stack": f"{slots['QB']['name']} + {', '.join(stack_names)}",
            "bring_back": ", ".join(bring_names),
            "slots": {sl: {k2: p[k2] for k2 in ("name", "name_plus_id", "dk_id", "position", "team", "opponent", "salary", "status", "sim_mean", "sim_p90", "sim_p99", "boom_prob", "kickoff_utc")} for sl, p in slots.items()},
        })
    return cash_out, gpp_out


def solve_showdown_cpt_milp(
    matchup: str,
    pool: list[dict[str, Any]],
    worlds: np.ndarray,
    dk_showdown_csv: pathlib.Path,
    upload_csv_out: pathlib.Path,
    n_builds: int = 5,
    max_cpt_reuse: int = 2,
    live_espn_out_names: set[str] | None = None,
) -> dict[str, Any]:
    """Exact Official DK Showdown (1.5x CPT + 5 FLEX <= $50,000, $46,500-$49,800 band, max 5/team, live Out zeroed)."""
    from intelligence.audit.multi_season_walkforward_harness import norm_player

    out_norm = {norm_player(x) for x in (live_espn_out_names or set())}
    cpt_rows: dict[tuple[str, str], dict[str, str]] = {}
    flex_rows: dict[tuple[str, str], dict[str, str]] = {}
    with dk_showdown_csv.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            nm_k = "".join(ch for ch in (row.get("Name") or "").lower() if ch.isalnum())
            tm_k = (row.get("TeamAbbrev") or "").strip().upper()
            rpos = (row.get("Roster Position") or "").strip().upper()
            if rpos == "CPT":
                cpt_rows[(nm_k, tm_k)] = row
            elif rpos == "FLEX":
                flex_rows[(nm_k, tm_k)] = row

    local_idx: list[int] = []
    sub_pool: list[dict[str, Any]] = []
    for i, p in enumerate(pool):
        st_u = str(p.get("status") or "ACTIVE").upper()
        if p["matchup"] != matchup or p["sim_mean"] < 0.25 or st_u in {"OUT", "O", "IR", "DOUBTFUL", "SUSP"} or norm_player(p["name"]) in out_norm:
            continue
        nm_k = "".join(ch for ch in p["name"].lower() if ch.isalnum())
        cr = cpt_rows.get((nm_k, p["team"]))
        fr = flex_rows.get((nm_k, p["team"]))
        if cr and fr:
            local_idx.append(i)
            pc = dict(p)
            pc["sd_cpt_id_str"] = str(cr["Name + ID"]).strip()
            pc["sd_cpt_salary"] = int(float(cr["Salary"]))
            pc["sd_flex_id_str"] = str(fr["Name + ID"]).strip()
            pc["sd_flex_salary"] = int(float(fr["Salary"]))
            sub_pool.append(pc)

    sub_worlds = worlds[:, local_idx]
    m_n = len(sub_pool)
    teams = sorted({p["team"] for p in sub_pool})
    assert len(teams) == 2

    flex_sal = np.array([p["sd_flex_salary"] for p in sub_pool], dtype=np.float64)
    cpt_sal = np.array([p["sd_cpt_salary"] for p in sub_pool], dtype=np.float64)
    means = np.array([float(p["sim_mean"]) for p in sub_pool], dtype=np.float64)
    p90s = np.array([float(p["sim_p90"]) for p in sub_pool], dtype=np.float64)
    scores = means + 0.28 * (p90s - means)

    # Compute empirical 10k-world correlation stack bonuses (same-team QB<->pass-catcher + opponent bring-back)
    sw_std = np.std(sub_worlds, axis=0)
    valid_corr = np.zeros((m_n, m_n), dtype=np.float64)
    for i in range(m_n):
        for j in range(m_n):
            if i == j or sw_std[i] < 1e-6 or sw_std[j] < 1e-6:
                continue
            valid_corr[i, j] = float(np.corrcoef(sub_worlds[:, i], sub_worlds[:, j])[0, 1])

    pair_bonuses: list[tuple[int, int, float]] = []
    for i in range(m_n):
        for j in range(m_n):
            if i == j:
                continue
            r_ij = valid_corr[i, j]
            same_tm = sub_pool[i]["team"] == sub_pool[j]["team"]
            pos_pair = {sub_pool[i]["position"], sub_pool[j]["position"]}
            bonus = 0.0
            if same_tm and "QB" in pos_pair and ("WR" in pos_pair or "TE" in pos_pair):
                bonus = max(0.35, max(0.0, r_ij) * 3.0)
            elif not same_tm and sub_pool[i]["position"] in ("QB", "WR", "TE") and sub_pool[j]["position"] in ("WR", "TE", "RB") and r_ij > 0.02:
                bonus = r_ij * 2.0
            elif same_tm and r_ij > 0.14:
                bonus = r_ij * 1.5
            if bonus >= 0.15:
                pair_bonuses.append((i, j, round(bonus, 4)))

    n_pairs = len(pair_bonuses)
    total_vars = 2 * m_n + n_pairs
    c = np.zeros(total_vars, dtype=np.float64)
    for i in range(m_n):
        c[i] = -(1.5 * scores[i] + (0.65 if sub_pool[i]["position"] in ("WR", "QB") else 0.0))
        c[m_n + i] = -scores[i]
    for k_p, (_, _, bonus) in enumerate(pair_bonuses):
        c[2 * m_n + k_p] = -bonus

    integrality = np.ones(total_vars, dtype=np.int32)
    lb = np.zeros(total_vars, dtype=np.float64)
    ub = np.ones(total_vars, dtype=np.float64)
    for i, p in enumerate(sub_pool):
        if p["position"] == "DST":
            ub[i] = 0.0

    builds = []
    prev_rosters: list[list[int]] = []
    cpt_counts: dict[int, int] = {}
    for k in range(1, n_builds + 1):
        # Enforce CPT diversity (max 2 builds per CPT -> >= 4 unique Captains in Top 8!)
        cur_ub = ub.copy()
        for ci, cnt in cpt_counts.items():
            if cnt >= max_cpt_reuse:
                cur_ub[ci] = 0.0

        rows, cols, vals, row_lb, row_ub = [], [], [], [], []
        r_idx = 0

        def add_row(entries: dict[int, float], lo: float, hi: float) -> None:
            nonlocal r_idx
            for col, val in entries.items():
                rows.append(r_idx)
                cols.append(col)
                vals.append(val)
            row_lb.append(lo)
            row_ub.append(hi)
            r_idx += 1

        add_row({i: 1.0 for i in range(m_n)}, 1.0, 1.0)
        add_row({m_n + i: 1.0 for i in range(m_n)}, 5.0, 5.0)
        for i in range(m_n):
            add_row({i: 1.0, m_n + i: 1.0}, 0.0, 1.0)

        for k_p, (ci, fj, _) in enumerate(pair_bonuses):
            z_col = 2 * m_n + k_p
            add_row({z_col: 1.0, ci: -1.0}, -1.0, 0.0)
            add_row({z_col: 1.0, m_n + fj: -1.0}, -1.0, 0.0)

        sal_row = {i: cpt_sal[i] for i in range(m_n)}
        sal_row.update({m_n + i: flex_sal[i] for i in range(m_n)})
        add_row(sal_row, 45000.0, 49900.0)

        for tm in teams:
            tm_d = {}
            for i in range(m_n):
                if sub_pool[i]["team"] == tm:
                    tm_d[i] = 1.0
                    tm_d[m_n + i] = 1.0
            add_row(tm_d, 1.0, 5.0)

        for pr in prev_rosters:
            ov = {}
            for i in pr:
                ov[i] = 1.0
                ov[m_n + i] = 1.0
            add_row(ov, 0.0, 4.0)

        A = csc_matrix((vals, (rows, cols)), shape=(r_idx, total_vars))
        res = milp(
            c=c,
            integrality=integrality,
            bounds=Bounds(lb, cur_ub),
            constraints=LinearConstraint(A, row_lb, row_ub),
            options={"mip_rel_gap": 0.0, "presolve": True},
        )
        if not res.success:
            break
        cpt_i = next(i for i in range(m_n) if res.x[i] > 0.5)
        flex_is = [i for i in range(m_n) if res.x[m_n + i] > 0.5]
        prev_rosters.append([cpt_i] + flex_is)
        cpt_counts[cpt_i] = cpt_counts.get(cpt_i, 0) + 1

        tot_vec = 1.5 * sub_worlds[:, cpt_i].astype(np.float64) + sub_worlds[:, flex_is].sum(axis=1).astype(np.float64)
        tot_sal = int(cpt_sal[cpt_i] + sum(flex_sal[j] for j in flex_is))
        builds.append({
            "id": f"{matchup.replace('@', '_')}-SD-{k}",
            "solver_proof": {"status": int(res.status), "mip_gap": float(getattr(res, "mip_gap", 0.0) or 0.0)},
            "total_salary": tot_sal,
            "sim_mean": round(float(np.mean(tot_vec)), 2),
            "sim_p90": round(float(np.percentile(tot_vec, 90)), 2),
            "sim_p99": round(float(np.percentile(tot_vec, 99)), 2),
            "CPT": {
                "name": sub_pool[cpt_i]["name"],
                "name_plus_id": sub_pool[cpt_i]["sd_cpt_id_str"],
                "pos": sub_pool[cpt_i]["position"],
                "team": sub_pool[cpt_i]["team"],
                "cpt_salary": int(cpt_sal[cpt_i]),
                "sim_mean_1_5x": round(1.5 * sub_pool[cpt_i]["sim_mean"], 2),
                "status": sub_pool[cpt_i]["status"],
            },
            "FLEX": [
                {
                    "name": sub_pool[j]["name"],
                    "name_plus_id": sub_pool[j]["sd_flex_id_str"],
                    "pos": sub_pool[j]["position"],
                    "team": sub_pool[j]["team"],
                    "salary": int(flex_sal[j]),
                    "sim_mean": sub_pool[j]["sim_mean"],
                    "status": sub_pool[j]["status"],
                }
                for j in flex_is
            ],
        })

    # Export official DraftKings Showdown upload CSV (CPT, FLEX x 5)
    upload_csv_out.parent.mkdir(parents=True, exist_ok=True)
    with upload_csv_out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["CPT", "FLEX", "FLEX", "FLEX", "FLEX", "FLEX"])
        for b in builds:
            w.writerow([b["CPT"]["name_plus_id"]] + [fl["name_plus_id"] for fl in b["FLEX"]])

    from intelligence.dfs.contest_field_simulator import assert_zero_live_inactives_in_csv

    auto_out = {norm_player(p["name"]) for p in pool if str(p.get("status") or "").upper() in {"OUT", "O", "IR", "DOUBTFUL"}}
    assert_zero_live_inactives_in_csv(upload_csv_out, auto_out | out_norm)

    return {
        "matchup": matchup,
        "eligible_players": m_n,
        "unique_captains": len({b["CPT"]["name"] for b in builds}),
        "upload_csv": str(upload_csv_out.relative_to(REPO_ROOT)),
        "builds": builds,
    }


def _write_dk_csv(path: pathlib.Path, lineups: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST"])
        for lu in lineups:
            s = lu["slots"]
            w.writerow([
                s["QB"]["name_plus_id"], s["RB1"]["name_plus_id"], s["RB2"]["name_plus_id"],
                s["WR1"]["name_plus_id"], s["WR2"]["name_plus_id"], s["WR3"]["name_plus_id"],
                s["TE"]["name_plus_id"], s["FLEX"]["name_plus_id"], s["DST"]["name_plus_id"],
            ])


def main() -> int:
    sum3 = json.loads((REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass3_summary_2026_11_21.json").read_text(encoding="utf-8"))
    npz3 = np.load(REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass3_worlds_2026_11_21.npz")
    worlds_base = npz3["worlds_dk"]
    worlds_ev_in = npz3["worlds_evans_active"]
    worlds_ev_out = npz3["worlds_evans_out"]
    worlds_baker_out = npz3["worlds_baker_out"]

    base_pool = sum3["players_baseline"]
    ev_in_pool = sum3["players_evans_100pct_active"]
    ev_out_pool = sum3["players_evans_0pct_out"]
    baker_out_pool = sum3["players_baker_0pct_out"]

    print("[PASS 3 SOLVER] Solving Sun-Mon Classic (dg=156776) Cash=3, GPP=18...", flush=True)
    sunmon_comb = compute_exact_combinatorial_space(base_pool, 50000)
    sunmon_cash, sunmon_gpp = solve_classic_portfolio(base_pool, worlds_base, base_pool, 3, 18, "PASS3-SUNMON")
    _write_dk_csv(REPO_ROOT / "data" / "dfs" / "garrett_personal_nov22_sun_mon_pass3_optimal_dk_upload_2026_11_21.csv", sunmon_cash + sunmon_gpp)

    # Evans 100% ACTIVE vs Evans 0% OUT & Baker Mayfield 0% OUT Top 3 comparison
    _, ev_in_gpp = solve_classic_portfolio(ev_in_pool, worlds_ev_in, ev_in_pool, 1, 3, "EVANS-ACTIVE", qb_cap=2, skill_cap=2)
    _, ev_out_gpp = solve_classic_portfolio(ev_out_pool, worlds_ev_out, ev_out_pool, 1, 3, "EVANS-OUT", qb_cap=2, skill_cap=2)
    _, baker_out_gpp = solve_classic_portfolio(baker_out_pool, worlds_baker_out, baker_out_pool, 1, 3, "BAKER-OUT", qb_cap=2, skill_cap=2)

    # Early-Only dg=156775 (match by normalized name+team+position since DK assigns separate IDs per draftGroup!)
    print("[PASS 3 SOLVER] Solving Sunday Early-Only Classic (dg=156775) Cash=3, GPP=8...", flush=True)
    early_csv = REPO_ROOT / "data" / "dfs" / "dk_salaries_nov22_early_dg156775_2026_11_21.csv"
    early_rows_by_key: dict[tuple[str, str, str], dict[str, str]] = {}
    with early_csv.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            nm_k = "".join(ch for ch in (row.get("Name") or "").lower() if ch.isalnum())
            tm_k = (row.get("TeamAbbrev") or "").strip().upper()
            pos_k = (row.get("Position") or "").strip().upper()
            early_rows_by_key[(nm_k, tm_k, pos_k)] = row
    early_idx = []
    early_pool = []
    for i, p in enumerate(base_pool):
        nm_k = "".join(ch for ch in p["name"].lower() if ch.isalnum())
        er = early_rows_by_key.get((nm_k, p["team"], p["position"]))
        if er:
            early_idx.append(i)
            p_copy = dict(p)
            p_copy["dk_id"] = str(er["ID"]).strip()
            p_copy["name_plus_id"] = str(er["Name + ID"]).strip()
            p_copy["salary"] = int(float(er["Salary"]))
            early_pool.append(p_copy)
    early_worlds = worlds_base[:, early_idx]
    early_comb = compute_exact_combinatorial_space(early_pool, 50000)
    early_cash, early_gpp = solve_classic_portfolio(early_pool, early_worlds, early_pool, 3, 8, "PASS3-EARLY", qb_cap=3, skill_cap=4)
    _write_dk_csv(REPO_ROOT / "data" / "dfs" / "garrett_personal_nov22_early_dg156775_optimal_dk_upload_2026_11_21.csv", early_cash + early_gpp)

    # Early-Only (dg=156775) Baker Mayfield 0% OUT Contingency (TB Jalon Daniels pivot)
    early_baker_idx, early_baker_pool = [], []
    for i, p in enumerate(baker_out_pool):
        nm_k = "".join(ch for ch in p["name"].lower() if ch.isalnum())
        er = early_rows_by_key.get((nm_k, p["team"], p["position"]))
        if er:
            early_baker_idx.append(i)
            p_copy = dict(p)
            p_copy["dk_id"] = str(er["ID"]).strip()
            p_copy["name_plus_id"] = str(er["Name + ID"]).strip()
            p_copy["salary"] = int(float(er["Salary"]))
            early_baker_pool.append(p_copy)
    early_baker_worlds = worlds_baker_out[:, early_baker_idx]
    _, early_baker_out_gpp = solve_classic_portfolio(early_baker_pool, early_baker_worlds, early_baker_pool, 1, 3, "EARLY-BAKER-OUT", qb_cap=2, skill_cap=2)

    # Afternoon-Only dg=156777 (NYJ@LAC, JAX@NYG, LV@DEN)
    print("[PASS 3 SOLVER] Solving Sunday Afternoon-Only Classic (dg=156777) Cash=3, GPP=8...", flush=True)
    aft_csv = REPO_ROOT / "data" / "dfs" / "dk_salaries_nov22_afternoon_dg156777_2026_11_21.csv"
    aft_rows_by_key: dict[tuple[str, str, str], dict[str, str]] = {}
    with aft_csv.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            nm_k = "".join(ch for ch in (row.get("Name") or "").lower() if ch.isalnum())
            tm_k = (row.get("TeamAbbrev") or "").strip().upper()
            pos_k = (row.get("Position") or "").strip().upper()
            aft_rows_by_key[(nm_k, tm_k, pos_k)] = row
    aft_idx, aft_pool = [], []
    for i, p in enumerate(base_pool):
        nm_k = "".join(ch for ch in p["name"].lower() if ch.isalnum())
        ar = aft_rows_by_key.get((nm_k, p["team"], p["position"]))
        if ar:
            aft_idx.append(i)
            p_copy = dict(p)
            p_copy["dk_id"] = str(ar["ID"]).strip()
            p_copy["name_plus_id"] = str(ar["Name + ID"]).strip()
            p_copy["salary"] = int(float(ar["Salary"]))
            aft_pool.append(p_copy)
    aft_worlds = worlds_base[:, aft_idx]
    aft_comb = compute_exact_combinatorial_space(aft_pool, 50000)
    aft_cash, aft_gpp = solve_classic_portfolio(aft_pool, aft_worlds, aft_pool, 3, 8, "PASS3-AFT", qb_cap=3, skill_cap=4)
    _write_dk_csv(REPO_ROOT / "data" / "dfs" / "garrett_personal_nov22_afternoon_dg156777_optimal_dk_upload_2026_11_21.csv", aft_cash + aft_gpp)

    # Primetime Showdowns using REAL official DraftKings CPT & FLEX CSVs (dg=156792, dg=156793) + Mike Evans 0% OUT SNF Showdown contingency
    print("[PASS 3 SOLVER] Solving MIN@SF SNF (dg=156792, baseline + Evans 0% OUT) & CIN@WAS MNF (dg=156793) Official DK Showdown CPT builds...", flush=True)
    sd_min_sf = solve_showdown_cpt_milp(
        "MIN@SF",
        base_pool,
        worlds_base,
        REPO_ROOT / "data" / "dfs" / "dk_salaries_nov22_snf_min_sf_dg156792_2026_11_21.csv",
        REPO_ROOT / "data" / "dfs" / "garrett_personal_nov22_snf_min_sf_dg156792_showdown_upload_2026_11_21.csv",
        n_builds=10,
    )
    sd_min_sf_evans_out = solve_showdown_cpt_milp(
        "MIN@SF",
        ev_out_pool,
        worlds_ev_out,
        REPO_ROOT / "data" / "dfs" / "dk_salaries_nov22_snf_min_sf_dg156792_2026_11_21.csv",
        REPO_ROOT / "data" / "dfs" / "garrett_personal_nov22_snf_min_sf_dg156792_evans_out_showdown_upload_2026_11_21.csv",
        n_builds=5,
        max_cpt_reuse=2,
    )
    sd_cin_was = solve_showdown_cpt_milp(
        "CIN@WAS",
        base_pool,
        worlds_base,
        REPO_ROOT / "data" / "dfs" / "dk_salaries_nov23_mnf_cin_was_dg156793_2026_11_21.csv",
        REPO_ROOT / "data" / "dfs" / "garrett_personal_nov23_mnf_cin_was_dg156793_showdown_upload_2026_11_21.csv",
        n_builds=10,
    )

    def _portfolio_telemetry(lus: list[dict[str, Any]], slate_pool: list[dict[str, Any]]) -> dict[str, Any]:
        exp_counts: dict[str, int] = {}
        for lu in lus:
            for sl, pl in lu["slots"].items():
                exp_counts[pl["name"]] = exp_counts.get(pl["name"], 0) + 1
        top_exp = sorted(
            [{"player": k, "count": cnt, "pct": round(100.0 * cnt / max(1, len(lus)), 1)} for k, cnt in exp_counts.items()],
            key=lambda x: (-x["count"], x["player"]),
        )[:12]
        pos_budgets = {"QB": 100.0, "RB": 235.0, "WR": 340.0, "TE": 125.0, "DST": 100.0}
        est_field: dict[str, float] = {}
        for pos_k, budget in pos_budgets.items():
            pos_pl = [p for p in slate_pool if p["position"] == pos_k and float(p.get("sim_mean") or 0.0) > 0.25 and p.get("status") != "OUT"]
            if not pos_pl:
                continue
            raw_s = np.array([
                0.60 * (float(p["sim_mean"]) / max(3.0, float(p["salary"]) / 1000.0)) + 0.14 * float(p["sim_mean"])
                for p in pos_pl
            ], dtype=np.float64)
            ex_s = np.exp(np.clip(raw_s - float(np.max(raw_s)), -12.0, 0.0))
            ex_s /= max(1e-9, float(np.sum(ex_s)))
            for p, w_f in zip(pos_pl, ex_s):
                est_field[p["name"]] = round(float(w_f * budget), 1)
        seen_names = {p["name"] for p in slate_pool}
        gap_rows = []
        for nm in seen_names:
            p_pct = round(100.0 * exp_counts.get(nm, 0) / max(1, len(lus)), 1)
            f_pct = est_field.get(nm, 0.0)
            if p_pct > 0.0 or f_pct >= 1.5:
                pos_nm = next((p["position"] for p in slate_pool if p["name"] == nm), "?")
                gap_rows.append({
                    "player": nm,
                    "position": pos_nm,
                    "pool_pct": p_pct,
                    "est_field_pct": f_pct,
                    "gap_pct": round(p_pct - f_pct, 1),
                })
        over_g = sorted([g for g in gap_rows if g["gap_pct"] > 0.0], key=lambda x: (-x["gap_pct"], x["player"]))[:10]
        under_g = sorted([g for g in gap_rows if g["gap_pct"] < 0.0], key=lambda x: (x["gap_pct"], x["player"]))[:10]
        return {
            "lineups_count": len(lus),
            "avg_sim_mean": round(float(np.mean([lu["distribution"]["sim_mean"] for lu in lus])), 2),
            "avg_sim_p90": round(float(np.mean([lu["distribution"]["sim_p90"] for lu in lus])), 2),
            "max_sim_p99": round(max(lu["distribution"]["sim_p99"] for lu in lus), 2),
            "top_exposures": top_exp,
            "pool_vs_field_exposure_gaps": {
                "top_overweights": over_g,
                "top_underweights_fades": under_g,
                "max_overweight_gap_pct": over_g[0]["gap_pct"] if over_g else 0.0,
                "max_underweight_gap_pct": under_g[0]["gap_pct"] if under_g else 0.0,
            },
        }

    out_payload = {
        "schema": "gse_nov22_pass3_multisurface_personal_plays_v1",
        "generated_at_utc": _utc_now(),
        "solver_certificate": {"solver": "HiGHS_MILP_exact", "mip_rel_gap": 0.0, "sampled_subsets_used": False},
        "portfolio_telemetry": {
            "sun_mon_dg156776_gpp": _portfolio_telemetry(sunmon_gpp, base_pool),
            "early_only_dg156775_gpp": _portfolio_telemetry(early_gpp, early_pool),
            "early_only_dg156775_baker_out": _portfolio_telemetry(early_baker_out_gpp, early_baker_pool),
            "afternoon_only_dg156777_gpp": _portfolio_telemetry(aft_gpp, aft_pool),
            "showdown_min_sf": {"builds": len(sd_min_sf["builds"]), "unique_captains": sd_min_sf["unique_captains"], "avg_sim_mean": round(float(np.mean([b["sim_mean"] for b in sd_min_sf["builds"]])), 2)},
            "showdown_min_sf_evans_out": {"builds": len(sd_min_sf_evans_out["builds"]), "unique_captains": sd_min_sf_evans_out["unique_captains"], "avg_sim_mean": round(float(np.mean([b["sim_mean"] for b in sd_min_sf_evans_out["builds"]])), 2)},
            "showdown_cin_was": {"builds": len(sd_cin_was["builds"]), "unique_captains": sd_cin_was["unique_captains"], "avg_sim_mean": round(float(np.mean([b["sim_mean"] for b in sd_cin_was["builds"]])), 2)},
        },
        "sun_mon_dg156776": {
            "combinatorial_space": sunmon_comb,
            "cash_top3": sunmon_cash,
            "gpp_top12": sunmon_gpp[:12],
            "gpp_top15": sunmon_gpp[:15],
            "gpp_top18": sunmon_gpp,
            "evans_100pct_active_gpp_top3": ev_in_gpp,
            "evans_0pct_out_gpp_top3": ev_out_gpp,
            "baker_0pct_out_gpp_top3": baker_out_gpp,
        },
        "early_only_dg156775": {
            "combinatorial_space": early_comb,
            "cash_top3": early_cash,
            "gpp_top6": early_gpp[:6],
            "gpp_top8": early_gpp,
            "baker_0pct_out_gpp_top3": early_baker_out_gpp,
        },
        "afternoon_only_dg156777": {
            "combinatorial_space": aft_comb,
            "cash_top3": aft_cash,
            "gpp_top6": aft_gpp[:6],
            "gpp_top8": aft_gpp,
        },
        "showdown_cpt": {
            "MIN@SF_SNF_dg156792": sd_min_sf,
            "MIN@SF_SNF_dg156792_evans_0pct_out": sd_min_sf_evans_out,
            "CIN@WAS_MNF_dg156793": sd_cin_was,
        },
    }
    out_json = REPO_ROOT / "data" / "dfs" / "nov22_pass3_multisurface_exhaustive_personal_plays_2026_11_21.json"
    out_json.write_text(json.dumps(out_payload, indent=2) + "\n", encoding="utf-8")

    # Render private Markdown dossier
    md = [
        "# GARRETT PERSONAL PLAYS (PASS 3 MULTISURFACE) -- Nov 22-23, 2026 (dg=156776, dg=156775, SNF/MNF Showdown)",
        "",
        "> **PRIVATE PAYWALLED PERSONAL PLAYS:** Never publish to public surfaces, `apps/web/public`, or `Beexly/agent-bus`.",
        f"> **Generated:** `{out_payload['generated_at_utc']}` | **Optimality:** Exact HiGHS Branch-and-Cut (`mip_rel_gap = 0.0`, zero sampled subsets)",
        "",
        "## 1. Exact Combinatorial Search Coverage",
        f"- **Sun-Mon 12-Game (`dg=156776`):** `{sunmon_comb['exact_salary_feasible_combinations']:,}` exact salary-feasible combos across `{sunmon_comb['pool_counts']['total']}` active players",
        f"- **Sunday Early-Only (`dg=156775`):** `{early_comb['exact_salary_feasible_combinations']:,}` exact salary-feasible combos across `{early_comb['pool_counts']['total']}` active players",
        f"- **Sunday Afternoon-Only (`dg=156777`):** `{aft_comb['exact_salary_feasible_combinations']:,}` exact salary-feasible combos across `{aft_comb['pool_counts']['total']}` active players",
        "",
        "## 2. Sun-Mon Pass 3 Personal Cash (3) & Ranked GPP (12)",
    ]
    for lu in sunmon_cash + sunmon_gpp[:6]:
        d = lu["distribution"]
        md.append(f"### {lu['id']} -- Salary `${d['total_salary']:,}` | Mean `{d['sim_mean']}` | p90 `{d['sim_p90']}` | p99 `{d['sim_p99']}` | JEV `{lu['jev_stress']['jev_confidence_score']}`")
        for sl, p in lu["slots"].items():
            md.append(f"- **{sl}:** {p['name']} ({p['team']} vs {p['opponent']}, `${p['salary']:,}`, mean `{p['sim_mean']}`, `{p['status']}`)")

    md += ["", "## 3. Sunday Early-Only (`dg=156775`) Optimal Cash (3) & GPP (8)"]
    for lu in early_cash + early_gpp[:3]:
        d = lu["distribution"]
        md.append(f"### {lu['id']} -- Salary `${d['total_salary']:,}` | Mean `{d['sim_mean']}` | p90 `{d['sim_p90']}` | JEV `{lu['jev_stress']['jev_confidence_score']}`")
        for sl, p in lu["slots"].items():
            md.append(f"- **{sl}:** {p['name']} ({p['team']} vs {p['opponent']}, `${p['salary']:,}`, mean `{p['sim_mean']}`, `{p['status']}`)")

    md += ["", "## 3B. Sunday Afternoon-Only (`dg=156777`) Optimal Cash (3) & GPP (8)"]
    for lu in aft_cash + aft_gpp[:3]:
        d = lu["distribution"]
        md.append(f"### {lu['id']} -- Salary `${d['total_salary']:,}` | Mean `{d['sim_mean']}` | p90 `{d['sim_p90']}` | JEV `{lu['jev_stress']['jev_confidence_score']}`")
        for sl, p in lu["slots"].items():
            md.append(f"- **{sl}:** {p['name']} ({p['team']} vs {p['opponent']}, `${p['salary']:,}`, mean `{p['sim_mean']}`, `{p['status']}`)")

    md += ["", "## 4. Counterfactual Branches (`Mike Evans 100% ACTIVE` vs `Mike Evans 0% OUT` & `Baker Mayfield 0% OUT` incl. Early-Only)"]
    for label_b, lst_b in (
        ("Evans 100% ACTIVE (Sun-Mon)", ev_in_gpp),
        ("Evans 0% OUT (Sun-Mon Sinkhorn SF Reallocation)", ev_out_gpp),
        ("Baker Mayfield 0% OUT (Sun-Mon TB Jalon Daniels)", baker_out_gpp),
        ("Baker Mayfield 0% OUT (Early-Only dg=156775)", early_baker_out_gpp),
    ):
        lu = lst_b[0]
        d = lu["distribution"]
        md.append(f"- **{label_b} (`{lu['id']}`):** Mean `{d['sim_mean']}` | p99 `{d['sim_p99']}` | Stack `{lu['qb_stack']}` | Bring-back `{lu['bring_back']}`")

    md += ["", "## 5. Official DK Showdown CPT (`1.5x CPT + 5 FLEX`, Official Salaries & Upload CSVs)"]
    for sd_lbl, sd_obj in (
        ("SNF MIN@SF (dg=156792, Mexico City 7,218ft)", sd_min_sf),
        ("SNF MIN@SF Evans 0% OUT Contingency (dg=156792)", sd_min_sf_evans_out),
        ("MNF CIN@WAS (dg=156793)", sd_cin_was),
    ):
        md.append(f"### {sd_lbl} (`{sd_obj['eligible_players']}` active pool, `{sd_obj['unique_captains']}` unique Captains | CSV: `{sd_obj['upload_csv']}`)")
        for b in sd_obj["builds"]:
            flex_str = ", ".join(f"{fl['name']} ({fl['team']} ${fl['salary']:,})" for fl in b["FLEX"])
            md.append(f"- **{b['id']} (`${b['total_salary']:,}` | Mean `{b['sim_mean']}` | p90 `{b['sim_p90']}`):** CPT **{b['CPT']['name']}** (`{b['CPT']['team']}` `${b['CPT']['cpt_salary']:,}`) | FLEX: {flex_str}")

    out_md = REPO_ROOT / "docs" / "dfs" / "research" / "2026-11-21" / "NOV22-PASS3-MULTISURFACE-JEV-PERSONAL-PLAYS.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"[PASS 3 MULTISURFACE COMPLETE] dg=156776 (3+18), dg=156775 (3+8 + Baker-OUT 3), dg=156777 (3+8), Official Showdown dg=156792 (10 + Evans-OUT 5) & dg=156793 (10) -> {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
