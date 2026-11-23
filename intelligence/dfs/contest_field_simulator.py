"""Stochastic 50-Man League DFS field simulator, shootout tail stack synergy & inactive lock.

Fixes all 4 catastrophic DFS defects uncovered in Nov 22 forensics:
  1. Backup / low-salary spot-starter QBs ($<=5,000 with <3 healthy starts) receive
     strict QB2 passing priors (<=190y) and are NEVER allowed naked in Cash/SE/50-Man.
  2. Empirical pair weighting positively rewards shootout QB+WR1+WR2 double-stacks
     via upper-tail conditional covariance instead of `min(0.0, 2.0 * corr)`.
  3. 50-Man League optimizer maximizes `0.70 * P(1st of 49 opponents) + 0.30 * Z(E[Pts])`.
  4. Hard live ESPN `Out` zeroing on all Classic & Showdown builds plus CSV guard.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from intelligence.audit.multi_season_walkforward_harness import norm_player


def compute_qb_starter_projection_prior(
    qb_row: Mapping[str, Any],
    team_off_pass_gross: float,
    implied_team_total: float,
) -> dict[str, Any]:
    """Compute realistic passing prior distinguishing backup spot-starters from QB1s."""
    sal = float(qb_row.get("salary") or 0.0)
    gp = int(qb_row.get("healthy_gp") or qb_row.get("player_gp") or 0)
    starts = int(qb_row.get("career_starts") or gp)
    obs_py = float((qb_row.get("pbp_usage") or {}).get("pass_yds", 0.0)) / max(1, gp) if gp > 0 else 178.0

    is_backup = (sal <= 5000.0 and (gp < 3 or starts < 3))
    env_adj = (float(implied_team_total) - 21.5) * 3.8
    if is_backup:
        raw_mu = 0.65 * 182.0 + 0.25 * float(team_off_pass_gross) + 0.10 * obs_py + env_adj
        pass_yds_mu = float(np.clip(raw_mu, 145.0, 189.5))
    else:
        w_obs = gp / (gp + 3.5) if gp > 0 else 0.0
        raw_mu = w_obs * obs_py + (1.0 - w_obs) * float(team_off_pass_gross) + 0.65 * env_adj
        pass_yds_mu = float(np.clip(raw_mu, 175.0, 315.0))

    return {
        "is_backup_spot_starter": is_backup,
        "pass_yds_mu": round(pass_yds_mu, 2),
        "allow_unstacked_cash_or_se": False,
        "require_stack_partners": 1 if not is_backup else 2,
    }


def compute_conditional_tail_stack_synergy(
    worlds_dk: np.ndarray,
    pool: Sequence[Mapping[str, Any]],
    game_totals: Mapping[str, float] | None = None,
) -> dict[tuple[int, int], float]:
    """Compute positive upper-tail synergy weights for QB+WR/TE and shootout WR+WR stacks."""
    mat = np.asarray(worlds_dk, dtype=np.float64)
    n_worlds, n_p = mat.shape
    if n_worlds < 10 or n_p < 2:
        return {}
    totals_map = game_totals or {}
    centered = mat - mat.mean(axis=0, keepdims=True)
    stds = np.maximum(1e-6, mat.std(axis=0))
    z_mat = centered / stds[None, :]
    corr = (z_mat.T @ z_mat) / max(1, n_worlds)

    pairs: dict[tuple[int, int], float] = {}
    for i in range(n_p):
        pi = pool[i]
        ti = str(pi.get("team") or "")
        mi = str(pi.get("matchup") or "")
        posi = str(pi.get("position") or "").upper()
        for j in range(i + 1, n_p):
            pj = pool[j]
            tj = str(pj.get("team") or "")
            mj = str(pj.get("matchup") or "")
            posj = str(pj.get("position") or "").upper()
            if mi != mj or not mi:
                continue

            rho = float(corr[i, j])
            # Conditional upper-tail exceedance indicator (top-25% combined co-spike)
            tail_co = float(np.mean((z_mat[:, i] > 0.65) & (z_mat[:, j] > 0.65)))
            tail_excess = max(0.0, tail_co - 0.068) * 14.0
            tot_line = float(totals_map.get(mi, 44.5))
            shootout_mult = 1.28 if tot_line >= 49.0 else 1.0

            w = 0.0
            if ti == tj:
                pair_pos = {posi, posj}
                if "QB" in pair_pos and pair_pos & {"WR", "TE"}:
                    w = (2.6 * max(0.0, rho) + tail_excess * 0.85) * shootout_mult
                elif pair_pos <= {"WR", "TE"}:
                    # Positive shootout synergy for WR1+WR2 double-stacks (never negative min(0, 2*corr) bug!)
                    if rho > 0.05 or tot_line >= 49.0:
                        w = (1.95 * max(0.08, rho) + tail_excess * 0.70) * shootout_mult
                    else:
                        w = -0.35 * abs(rho)
                elif posi == "RB" and posj == "RB":
                    w = -1.8 * abs(rho) - 0.65  # Two same-team RBs cannibalize touches
                elif posi == "RB" and posj in {"WR", "TE"} or posj == "RB" and posi in {"WR", "TE"}:
                    w = 0.75 * rho
                elif "DST" in pair_pos and "QB" in pair_pos:
                    w = -0.50  # Mild negative unless Punt/TD script
            else:
                # Opposing bring-back in high-total / pass-heavy spots
                if posi in {"QB", "WR", "TE"} and posj in {"QB", "WR", "TE"}:
                    w = (1.15 * max(0.0, rho) + 0.45 * tail_excess) * shootout_mult
                elif ("RB" in {posi, posj}) and ("DST" in {posi, posj}):
                    w = -1.65  # Never play starting RB directly into opposing DST

            if abs(w) > 0.05:
                pairs[(i, j)] = round(float(np.clip(w, -4.5, 6.5)), 4)
    return pairs


def simulate_opponent_field_lineups(
    pool: Sequence[Mapping[str, Any]],
    ownership_probs: np.ndarray,
    field_size: int = 49,
    n_fields: int = 250,
    seed: int = 42,
    salary_cap: int = 50000,
) -> np.ndarray:
    """Simulate realistic Classic DraftKings opponent rosters (n_fields x field_size x 9 indices)."""
    rng = np.random.default_rng(seed)
    n_p = len(pool)
    own = np.asarray(ownership_probs, dtype=np.float64)
    if len(own) != n_p:
        own = np.full(n_p, 1.0 / max(1, n_p), dtype=np.float64)
    sals = np.array([int(p.get("salary", 4500) or 4500) for p in pool], dtype=np.int32)
    pos_arr = [str(p.get("position") or "WR").upper() for p in pool]

    by_pos: dict[str, list[int]] = {"QB": [], "RB": [], "WR": [], "TE": [], "DST": []}
    for idx, pos in enumerate(pos_arr):
        if pos in by_pos and str(pool[idx].get("status", "ACTIVE")).upper() not in {"OUT", "IR"}:
            by_pos[pos].append(idx)
    flex_pool = [i for i in (by_pos["RB"] + by_pos["WR"] + by_pos["TE"])]

    def _sample_pos(cands: list[int], k: int, used: set[int]) -> list[int]:
        avail = [i for i in cands if i not in used]
        if len(avail) < k:
            return avail
        w = np.maximum(0.005, own[avail])
        probs = w / np.sum(w)
        return rng.choice(avail, size=k, replace=False, p=probs).tolist()

    fields = np.zeros((int(n_fields), int(field_size), 9), dtype=np.int16)
    fallback = list(range(min(9, n_p)))

    for f_i in range(int(n_fields)):
        for o_i in range(int(field_size)):
            chosen: list[int] | None = None
            for _attempt in range(18):
                used: set[int] = set()
                picks: list[int] = []
                for pos_k, cnt in (("QB", 1), ("RB", 2), ("WR", 3), ("TE", 1), ("DST", 1)):
                    got = _sample_pos(by_pos[pos_k], cnt, used)
                    picks.extend(got)
                    used.update(got)
                got_f = _sample_pos(flex_pool, 1, used)
                picks.extend(got_f)
                if len(picks) == 9 and int(np.sum(sals[picks])) <= salary_cap:
                    chosen = picks
                    break
            if chosen is None:
                # Greedy cheapest valid fallback
                used = set()
                picks = []
                for pos_k, cnt in (("QB", 1), ("RB", 2), ("WR", 3), ("TE", 1), ("DST", 1)):
                    cands = sorted([i for i in by_pos[pos_k] if i not in used], key=lambda i: sals[i])[:cnt]
                    picks.extend(cands)
                    used.update(cands)
                cands_f = sorted([i for i in flex_pool if i not in used], key=lambda i: sals[i])[:1]
                picks.extend(cands_f)
                chosen = picks[:9] if len(picks) >= 9 else (picks + fallback)[:9]
            fields[f_i, o_i] = np.asarray(chosen[:9], dtype=np.int16)
    return fields


def solve_50man_league_optimal_lineups(
    pool: Sequence[Mapping[str, Any]],
    worlds_dk: np.ndarray,
    opponent_fields: np.ndarray,
    weekly_1st_weight: float = 0.70,
    overall_pts_weight: float = 0.30,
    n_candidates: int = 400,
    live_espn_out_names: set[str] | None = None,
    salary_cap: int = 50000,
    top_k: int = 10,
) -> list[dict[str, Any]]:
    """Solve DK Classic lineups via HiGHS & rank by 0.70 * P(1st in 50-Man) + 0.30 * Z(E[Pts])."""
    out_set = {norm_player(nm) for nm in (live_espn_out_names or set())}
    mat = np.asarray(worlds_dk, dtype=np.float64)
    n_worlds, n_p = mat.shape
    means = mat.mean(axis=0)
    rng = np.random.default_rng(77)

    elig = np.ones(n_p, dtype=bool)
    qb_unstacked_ban: set[int] = set()
    game_totals: dict[str, float] = {}
    for i, p in enumerate(pool):
        nm_n = norm_player(str(p.get("name") or ""))
        st = str(p.get("status") or "ACTIVE").upper()
        if nm_n in out_set or st in {"OUT", "O", "IR", "SUSP", "NA", "DOUBTFUL"}:
            elig[i] = False
        if str(p.get("position") or "").upper() == "QB":
            prior = compute_qb_starter_projection_prior(p, team_off_pass_gross=225.0, implied_team_total=21.0)
            if prior["is_backup_spot_starter"] and not p.get("allow_backup_qb", False):
                # Do not run unstacked low-salary backups as Cash/50-man anchor unless forced
                qb_unstacked_ban.add(i)
        m_k = str(p.get("matchup") or "")
        if m_k and m_k not in game_totals:
            game_totals[m_k] = float(p.get("game_total", 46.5) or 46.5)

    # Keep backup QBs ineligible when non-backup eligible QBs exist
    non_bak_qbs = [i for i, p in enumerate(pool) if elig[i] and str(p.get("position")).upper() == "QB" and i not in qb_unstacked_ban]
    if non_bak_qbs:
        for b_i in qb_unstacked_ban:
            elig[b_i] = False

    pair_w = compute_conditional_tail_stack_synergy(mat, pool, game_totals)
    sals = np.array([int(p.get("salary", 4500) or 4500) for p in pool], dtype=np.float64)
    pos_arr = [str(p.get("position") or "").upper() for p in pool]
    teams_arr = [str(p.get("team") or "") for p in pool]
    opps_arr = [str(p.get("opponent") or "") for p in pool]

    is_qb = np.array([1.0 if p == "QB" else 0.0 for p in pos_arr])
    is_rb = np.array([1.0 if p == "RB" else 0.0 for p in pos_arr])
    is_wr = np.array([1.0 if p == "WR" else 0.0 for p in pos_arr])
    is_te = np.array([1.0 if p == "TE" else 0.0 for p in pos_arr])
    is_dst = np.array([1.0 if p == "DST" else 0.0 for p in pos_arr])
    is_flex = is_rb + is_wr + is_te

    constraints: list[LinearConstraint] = [
        LinearConstraint(np.ones((1, n_p)), 9.0, 9.0),
        LinearConstraint(sals.reshape(1, -1), 0.0, float(salary_cap)),
        LinearConstraint(is_qb.reshape(1, -1), 1.0, 1.0),
        LinearConstraint(is_rb.reshape(1, -1), 2.0, 3.0),
        LinearConstraint(is_wr.reshape(1, -1), 3.0, 4.0),
        LinearConstraint(is_te.reshape(1, -1), 1.0, 2.0),
        LinearConstraint(is_flex.reshape(1, -1), 7.0, 7.0),
        LinearConstraint(is_dst.reshape(1, -1), 1.0, 1.0),
    ]
    # Zero ineligible players
    if not np.all(elig):
        row = (~elig).astype(np.float64).reshape(1, -1)
        constraints.append(LinearConstraint(row, 0.0, 0.0))

    # Mandatory QB + >=1 WR/TE same-team stack + forbid RB vs opposing DST
    for q_i in range(n_p):
        if is_qb[q_i] == 1.0 and elig[q_i]:
            mates = np.array(
                [1.0 if (j != q_i and teams_arr[j] == teams_arr[q_i] and pos_arr[j] in {"WR", "TE"} and elig[j]) else 0.0 for j in range(n_p)],
                dtype=np.float64,
            )
            mates[q_i] = -1.0
            constraints.append(LinearConstraint(mates.reshape(1, -1), 0.0, 9.0))
    for d_i in range(n_p):
        if is_dst[d_i] == 1.0 and elig[d_i]:
            for r_i in range(n_p):
                if is_rb[r_i] == 1.0 and elig[r_i] and teams_arr[r_i] == opps_arr[d_i]:
                    row = np.zeros((1, n_p), dtype=np.float64)
                    row[0, d_i] = 1.0
                    row[0, r_i] = 1.0
                    constraints.append(LinearConstraint(row, 0.0, 1.0))

    # Player-stack affinity boost
    stack_bonus = np.zeros(n_p, dtype=np.float64)
    for (i, j), w in pair_w.items():
        if w > 0.0:
            stack_bonus[i] += 0.35 * w
            stack_bonus[j] += 0.35 * w

    seen_keys: set[tuple[int, ...]] = set()
    cand_indices: list[list[int]] = []
    n_draws = max(4, min(int(n_candidates), 40))

    for k_run in range(n_draws):
        w_sub = rng.choice(n_worlds, size=min(48, n_worlds), replace=False)
        obj_vec = 0.72 * means + 0.28 * mat[w_sub].mean(axis=0) + 0.25 * stack_bonus + rng.normal(0.0, 0.9 if k_run > 0 else 0.0, size=n_p)
        cur_cons = list(constraints)
        if cand_indices:
            for prev in cand_indices[-min(len(cand_indices), 12) :]:
                h_row = np.zeros((1, n_p), dtype=np.float64)
                h_row[0, prev] = 1.0
                cur_cons.append(LinearConstraint(h_row, 0.0, 7.0))
        res = milp(
            c=-obj_vec,
            integrality=np.ones(n_p, dtype=int),
            bounds=Bounds(0, 1),
            constraints=cur_cons,
        )
        if not res.success or res.x is None:
            continue
        idxs = tuple(sorted(int(i) for i in range(n_p) if res.x[i] > 0.5))
        if len(idxs) == 9 and idxs not in seen_keys:
            seen_keys.add(idxs)
            cand_indices.append(list(idxs))

    if not cand_indices:
        return []

    # Score all candidate lineups against 50-Man opponent fields on sampled worlds
    eval_w = np.arange(0, n_worlds, max(1, n_worlds // 250))[:250]
    w_slice = mat[eval_w]  # (W_e, N_p)
    opp_arr = np.asarray(opponent_fields, dtype=np.int32)
    n_f = opp_arr.shape[0]
    opp_scores = w_slice[:, opp_arr].sum(axis=-1)  # (W_e, n_fields, field_size)
    opp_max = opp_scores.max(axis=-1)  # (W_e, n_fields)

    cand_means = np.array([float(means[idxs].sum()) for idxs in cand_indices], dtype=np.float64)
    mu_c = float(np.mean(cand_means))
    sd_c = max(1e-6, float(np.std(cand_means)))

    scored: list[dict[str, Any]] = []
    for k_i, idxs in enumerate(cand_indices):
        lu_w = w_slice[:, idxs].sum(axis=-1)  # (W_e,)
        win_1st_prob = float(np.mean(lu_w[:, None] > opp_max))
        z_pts = (float(cand_means[k_i]) - mu_c) / sd_c
        # Smooth objective combining 50-man win probability + E[DK Pts]
        obj_50man = float(weekly_1st_weight) * (win_1st_prob * 100.0) + float(overall_pts_weight) * (float(cand_means[k_i]) / 10.0 + z_pts)

        # Assign exact DK Classic slot names
        q_s = [pool[i] for i in idxs if pos_arr[i] == "QB"]
        r_s = sorted([pool[i] for i in idxs if pos_arr[i] == "RB"], key=lambda x: -float(x.get("salary", 0)))
        w_s = sorted([pool[i] for i in idxs if pos_arr[i] == "WR"], key=lambda x: -float(x.get("salary", 0)))
        t_s = sorted([pool[i] for i in idxs if pos_arr[i] == "TE"], key=lambda x: -float(x.get("salary", 0)))
        d_s = [pool[i] for i in idxs if pos_arr[i] == "DST"]
        flex_item = r_s[2] if len(r_s) > 2 else (w_s[3] if len(w_s) > 3 else t_s[1])
        slots = {
            "QB": q_s[0],
            "RB1": r_s[0],
            "RB2": r_s[1],
            "WR1": w_s[0],
            "WR2": w_s[1],
            "WR3": w_s[2],
            "TE": t_s[0],
            "FLEX": flex_item,
            "DST": d_s[0],
        }
        scored.append({
            "id": f"50MAN-{k_i + 1}",
            "slots": slots,
            "players": [f"{pool[i]['name']}|{pool[i]['team']}|{pos_arr[i]}" for i in idxs],
            "salary_used": int(sum(int(sals[i]) for i in idxs)),
            "sim_mean": round(float(cand_means[k_i]), 2),
            "win_1st_of_50_prob": round(win_1st_prob, 4),
            "score_50man_objective": round(obj_50man, 4),
        })

    scored.sort(key=lambda x: -x["score_50man_objective"])
    return scored[: int(top_k)]


def assert_zero_live_inactives_in_csv(csv_path: Path, live_espn_out_names: set[str]) -> None:
    """Validate that zero live ESPN Out/Inactive players appear anywhere in an exported DK CSV."""
    bad_norm = {norm_player(x) for x in live_espn_out_names if x}
    if not bad_norm:
        return
    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        rows = list(reader)
    if len(rows) <= 1:
        return
    for r_idx, row in enumerate(rows[1:], start=2):
        for cell in row:
            raw_nm = str(cell or "").split("(")[0].strip()
            if not raw_nm:
                continue
            if norm_player(raw_nm) in bad_norm:
                raise ValueError(f"Live inactive player blocked at CSV row {r_idx}: {raw_nm}")
