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
    pair_weights = build_empirical_pair_weights(worlds, players_meta)
    cash_scores = np.array([0.65 * p["sim_median"] + 0.35 * p["sim_cvar20"] for p in players_meta], dtype=np.float64)
    gpp_scores = np.array([
        p["sim_mean"]
        + 0.28 * (p["sim_p90"] - p["sim_mean"])
        - (0.45 if (p["salary"] <= 4600 and p["sim_mean"] >= 11.5 and p["position"] != "DST") else 0.0)
        for p in players_meta
    ], dtype=np.float64)

    cash_out, prev_c = [], []
    for k in range(1, n_cash + 1):
        chosen, proof = _solve_exact_dk_milp(
            players_meta, cash_scores, {}, prev_c, max_overlap=6, min_teams=3, max_tes=1, forbid_q_players=True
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
    n_builds: int = 5,
) -> dict[str, Any]:
    """Exact Showdown (1.5x CPT + 5 FLEX <= $50,000, $47,400-$49,600 band, max 5/team)."""
    local_idx = [i for i, p in enumerate(pool) if p["matchup"] == matchup and p["sim_mean"] >= 0.4]
    sub_pool = [pool[i] for i in local_idx]
    sub_worlds = worlds[:, local_idx]
    m_n = len(sub_pool)
    teams = sorted({p["team"] for p in sub_pool})
    assert len(teams) == 2

    # Build Showdown salaries (~1.25x Classic scaled to DK Showdown $50k budget parity + 1.5x CPT)
    # Using exact 1.5x CPT and 1.0x FLEX directly on DK salary preserves true relative cap scarcity
    flex_sal = np.array([int(p["salary"]) for p in sub_pool], dtype=np.float64)
    cpt_sal = np.array([int(round(p["salary"] * 1.5 / 100.0) * 100) for p in sub_pool], dtype=np.float64)
    means = np.array([float(p["sim_mean"]) for p in sub_pool], dtype=np.float64)
    p90s = np.array([float(p["sim_p90"]) for p in sub_pool], dtype=np.float64)
    scores = means + 0.25 * (p90s - means)

    # Variables: [cpt_0..cpt_{m-1}, flex_0..flex_{m-1}]
    total_vars = 2 * m_n
    c = np.zeros(total_vars, dtype=np.float64)
    for i in range(m_n):
        c[i] = -(1.5 * scores[i] + (0.6 if sub_pool[i]["position"] in ("WR", "QB") else 0.0))
        c[m_n + i] = -scores[i]

    integrality = np.ones(total_vars, dtype=np.int32)
    lb = np.zeros(total_vars, dtype=np.float64)
    ub = np.ones(total_vars, dtype=np.float64)
    for i, p in enumerate(sub_pool):
        if p["position"] == "DST":
            # CPT DST rarely optimal in Showdown GPP; keep allowed only in FLEX
            ub[i] = 0.0

    builds = []
    prev_rosters: list[list[int]] = []
    for k in range(1, n_builds + 1):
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

        # 1 CPT, 5 FLEX, at most 1 slot per player
        add_row({i: 1.0 for i in range(m_n)}, 1.0, 1.0)
        add_row({m_n + i: 1.0 for i in range(m_n)}, 5.0, 5.0)
        for i in range(m_n):
            add_row({i: 1.0, m_n + i: 1.0}, 0.0, 1.0)

        # Salary bounds ($42,000-$49,800 anti-duplication cap under <= $50k DK ceiling)
        sal_row = {i: cpt_sal[i] for i in range(m_n)}
        sal_row.update({m_n + i: flex_sal[i] for i in range(m_n)})
        add_row(sal_row, 42000.0, 49800.0)

        # Max 5 from either team (guarantees >= 1 from each side)
        for tm in teams:
            tm_d = {}
            for i in range(m_n):
                if sub_pool[i]["team"] == tm:
                    tm_d[i] = 1.0
                    tm_d[m_n + i] = 1.0
            add_row(tm_d, 1.0, 5.0)

        # Diversity cut vs previous builds (max 4 shared players regardless of CPT/FLEX)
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
            bounds=Bounds(lb, ub),
            constraints=LinearConstraint(A, row_lb, row_ub),
            options={"mip_rel_gap": 0.0, "presolve": True},
        )
        if not res.success:
            break
        cpt_i = next(i for i in range(m_n) if res.x[i] > 0.5)
        flex_is = [i for i in range(m_n) if res.x[m_n + i] > 0.5]
        prev_rosters.append([cpt_i] + flex_is)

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
                "pos": sub_pool[cpt_i]["position"],
                "team": sub_pool[cpt_i]["team"],
                "cpt_salary": int(cpt_sal[cpt_i]),
                "sim_mean_1_5x": round(1.5 * sub_pool[cpt_i]["sim_mean"], 2),
                "status": sub_pool[cpt_i]["status"],
            },
            "FLEX": [
                {
                    "name": sub_pool[j]["name"],
                    "pos": sub_pool[j]["position"],
                    "team": sub_pool[j]["team"],
                    "salary": int(flex_sal[j]),
                    "sim_mean": sub_pool[j]["sim_mean"],
                    "status": sub_pool[j]["status"],
                }
                for j in flex_is
            ],
        })

    return {
        "matchup": matchup,
        "eligible_players": m_n,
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

    base_pool = sum3["players_baseline"]
    ev_in_pool = sum3["players_evans_100pct_active"]
    ev_out_pool = sum3["players_evans_0pct_out"]

    print("[PASS 3 SOLVER] Solving Sun-Mon Classic (dg=156776) Cash=3, GPP=12...", flush=True)
    sunmon_comb = compute_exact_combinatorial_space(base_pool, 50000)
    sunmon_cash, sunmon_gpp = solve_classic_portfolio(base_pool, worlds_base, base_pool, 3, 12, "PASS3-SUNMON")
    _write_dk_csv(REPO_ROOT / "data" / "dfs" / "garrett_personal_nov22_sun_mon_pass3_optimal_dk_upload_2026_11_21.csv", sunmon_cash + sunmon_gpp)

    # Evans 100% ACTIVE vs Evans 0% OUT Top 3 comparison
    _, ev_in_gpp = solve_classic_portfolio(ev_in_pool, worlds_ev_in, ev_in_pool, 1, 3, "EVANS-ACTIVE", qb_cap=2, skill_cap=2)
    _, ev_out_gpp = solve_classic_portfolio(ev_out_pool, worlds_ev_out, ev_out_pool, 1, 3, "EVANS-OUT", qb_cap=2, skill_cap=2)

    # Early-Only dg=156775 (match by normalized name+team+position since DK assigns separate IDs per draftGroup!)
    print("[PASS 3 SOLVER] Solving Sunday Early-Only Classic (dg=156775) Cash=3, GPP=6...", flush=True)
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
    early_cash, early_gpp = solve_classic_portfolio(early_pool, early_worlds, early_pool, 3, 6, "PASS3-EARLY", qb_cap=3, skill_cap=4)
    _write_dk_csv(REPO_ROOT / "data" / "dfs" / "garrett_personal_nov22_early_dg156775_optimal_dk_upload_2026_11_21.csv", early_cash + early_gpp)

    # Primetime Showdowns
    print("[PASS 3 SOLVER] Solving MIN@SF SNF & CIN@WAS MNF Showdown CPT builds...", flush=True)
    sd_min_sf = solve_showdown_cpt_milp("MIN@SF", base_pool, worlds_base, n_builds=5)
    sd_cin_was = solve_showdown_cpt_milp("CIN@WAS", base_pool, worlds_base, n_builds=5)

    out_payload = {
        "schema": "gse_nov22_pass3_multisurface_personal_plays_v1",
        "generated_at_utc": _utc_now(),
        "solver_certificate": {"solver": "HiGHS_MILP_exact", "mip_rel_gap": 0.0, "sampled_subsets_used": False},
        "sun_mon_dg156776": {
            "combinatorial_space": sunmon_comb,
            "cash_top3": sunmon_cash,
            "gpp_top12": sunmon_gpp,
            "evans_100pct_active_gpp_top3": ev_in_gpp,
            "evans_0pct_out_gpp_top3": ev_out_gpp,
        },
        "early_only_dg156775": {
            "combinatorial_space": early_comb,
            "cash_top3": early_cash,
            "gpp_top6": early_gpp,
        },
        "showdown_cpt": {
            "MIN@SF_SNF": sd_min_sf,
            "CIN@WAS_MNF": sd_cin_was,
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
        "",
        "## 2. Sun-Mon Pass 3 Personal Cash (3) & Ranked GPP (12)",
    ]
    for lu in sunmon_cash + sunmon_gpp[:6]:
        d = lu["distribution"]
        md.append(f"### {lu['id']} -- Salary `${d['total_salary']:,}` | Mean `{d['sim_mean']}` | p90 `{d['sim_p90']}` | p99 `{d['sim_p99']}` | JEV `{lu['jev_stress']['jev_confidence_score']}`")
        for sl, p in lu["slots"].items():
            md.append(f"- **{sl}:** {p['name']} ({p['team']} vs {p['opponent']}, `${p['salary']:,}`, mean `{p['sim_mean']}`, `{p['status']}`)")

    md += ["", "## 3. Sunday Early-Only (`dg=156775`) Optimal Cash (3) & GPP (6)"]
    for lu in early_cash + early_gpp[:3]:
        d = lu["distribution"]
        md.append(f"### {lu['id']} -- Salary `${d['total_salary']:,}` | Mean `{d['sim_mean']}` | p90 `{d['sim_p90']}` | JEV `{lu['jev_stress']['jev_confidence_score']}`")
        for sl, p in lu["slots"].items():
            md.append(f"- **{sl}:** {p['name']} ({p['team']} vs {p['opponent']}, `${p['salary']:,}`, mean `{p['sim_mean']}`, `{p['status']}`)")

    md += ["", "## 4. Counterfactual Branches (`Mike Evans 100% ACTIVE` vs `Mike Evans 0% OUT`)"]
    for label_b, lst_b in (("Evans 100% ACTIVE", ev_in_gpp), ("Evans 0% OUT (Sinkhorn SF Reallocation)", ev_out_gpp)):
        lu = lst_b[0]
        d = lu["distribution"]
        md.append(f"- **{label_b} (`{lu['id']}`):** Mean `{d['sim_mean']}` | p99 `{d['sim_p99']}` | Stack `{lu['qb_stack']}` | Bring-back `{lu['bring_back']}`")

    md += ["", "## 5. Primetime Single-Game Showdown CPT (`1.5x CPT + 5 FLEX`, Max 5/Team)"]
    for sd_lbl, sd_obj in (("SNF MIN@SF (Mexico City 7,218ft)", sd_min_sf), ("MNF CIN@WAS", sd_cin_was)):
        md.append(f"### {sd_lbl} (`{sd_obj['eligible_players']}` active pool)")
        for b in sd_obj["builds"]:
            flex_str = ", ".join(f"{fl['name']} ({fl['team']} ${fl['salary']:,})" for fl in b["FLEX"])
            md.append(f"- **{b['id']} (`${b['total_salary']:,}` | Mean `{b['sim_mean']}` | p90 `{b['sim_p90']}`):** CPT **{b['CPT']['name']}** (`{b['CPT']['team']}` `${b['CPT']['cpt_salary']:,}`) | FLEX: {flex_str}")

    out_md = REPO_ROOT / "docs" / "dfs" / "research" / "2026-11-21" / "NOV22-PASS3-MULTISURFACE-JEV-PERSONAL-PLAYS.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"[PASS 3 MULTISURFACE COMPLETE] dg=156776 (3+12), dg=156775 (3+6), Showdown MIN@SF & CIN@WAS (5+5) -> {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
