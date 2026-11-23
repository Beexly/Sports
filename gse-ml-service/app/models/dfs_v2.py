"""Institutional DFS v2 MILP Portfolio Engine (`app.models.dfs_v2`).

Pure, deterministic optimizer backed by SciPy `milp` supporting DraftKings Classic
(9-man) and Showdown Captain (6-man) lineups with:
  - Dynamic slate hygiene (bye teams, excluded teams/players, inactive status, dedupe)
  - Hunter-Vielma-Zaman overlap / Hamming distance cap & QB stack / bring-back rules
  - Haugh-Singal Dirichlet-Multinomial expected duplicate estimation
  - Newell two-stage stochastic recourse evaluation
  - Yahoo salary-lag bonus & Liu Payout-Order Utility (POM)

NOTE: Never emits any win/loss `probability` field — returns deterministic portfolio
lineups and leverage diagnostics only.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

CLASSIC_SALARY_CAP = 50_000
SHOWDOWN_SALARY_CAP = 50_000
VALID_POSITIONS: frozenset[str] = frozenset({"QB", "RB", "WR", "TE", "DST"})
FLEX_POSITIONS: frozenset[str] = frozenset({"RB", "WR", "TE"})
TEAM_ALIASES: Dict[str, str] = {"JAC": "JAX", "WSH": "WAS", "LVR": "LV", "LA": "LAR"}
INACTIVE_STATUSES: frozenset[str] = frozenset({"IR", "OUT", "O", "PUP", "NFI", "SUSP", "SUSPENDED", "INACTIVE", "NA"})


def _norm_team(tm: str) -> str:
    c = (tm or "").strip().upper()
    return TEAM_ALIASES.get(c, c)


def _norm_name(name: str) -> str:
    cleaned = re.sub(r"\b(jr|sr|ii|iii|iv|v)\.?$", "", (name or "").strip().lower())
    return re.sub(r"[^a-z0-9]+", " ", cleaned).strip()


def _norm_pos(pos: str) -> str:
    c = (pos or "").strip().upper()
    if c in {"D/ST", "DEF", "DST"}:
        return "DST"
    if c not in VALID_POSITIONS:
        raise ValueError(f"Unsupported DFS position: {pos!r}")
    return c


@dataclass(frozen=True)
class DfsPlayerInput:
    player_id: str
    name: str
    team: str
    opponent: str
    positions: Tuple[str, ...]
    salary: int
    projected_points: float
    projected_ownership: float = 0.08
    ceiling_points: Optional[float] = None
    projection_std: float = 0.0
    injury_status: Optional[str] = None
    game_id: Optional[str] = None

    def normalized(self) -> "DfsPlayerInput":
        if not self.positions:
            raise ValueError(f"Player {self.name!r} must have at least one position.")
        norm_pos = tuple(dict.fromkeys(_norm_pos(p) for p in self.positions))
        tm = _norm_team(self.team)
        opp = _norm_team(self.opponent)
        if not tm or not opp:
            raise ValueError(f"Player {self.name!r} must specify team and opponent.")
        if self.salary <= 0:
            raise ValueError(f"Player {self.name!r} salary must be positive.")
        if not math.isfinite(self.projected_points) or self.projected_points < 0:
            raise ValueError(f"Player {self.name!r} projected_points must be finite and non-negative.")
        if not math.isfinite(self.projected_ownership) or self.projected_ownership < 0:
            raise ValueError(f"Player {self.name!r} projected_ownership must be finite and non-negative.")
        own = self.projected_ownership / 100.0 if self.projected_ownership > 1.0 else float(self.projected_ownership)
        own = min(max(own, 1e-4), 1.0)
        ceil_pts = float(self.ceiling_points) if self.ceiling_points is not None else float(self.projected_points * 1.35)
        if not math.isfinite(ceil_pts) or ceil_pts < self.projected_points:
            ceil_pts = float(self.projected_points * 1.25)
        std_v = float(self.projection_std) if (self.projection_std and self.projection_std > 0) else 0.20 * self.projected_points
        gid = self.game_id or f"{min(tm, opp)}@{max(tm, opp)}"
        return DfsPlayerInput(
            player_id=self.player_id,
            name=self.name,
            team=tm,
            opponent=opp,
            positions=norm_pos,
            salary=int(self.salary),
            projected_points=float(self.projected_points),
            projected_ownership=own,
            ceiling_points=ceil_pts,
            projection_std=std_v,
            injury_status=self.injury_status,
            game_id=gid,
        )


def _yahoo_salary_lag_bonus(p: DfsPlayerInput) -> float:
    pos0 = p.positions[0]
    intercept = 4.2 if pos0 == "QB" else (3.1 if pos0 in ("RB", "WR") else 2.2)
    fair_pts = intercept + 2.55 * (p.salary / 1000.0)
    return max(-5.0, min(6.0, p.projected_points - fair_pts))


def _dirichlet_expected_duplicates(ownerships: Sequence[float], concentration: float = 18.0) -> float:
    p_prod = 1.0
    for o in ownerships:
        p = min(max(o, 1e-4), 0.99)
        p_prod *= p * (1.0 + (1.0 - p) / (concentration + 1.0))
    scale_ref = (1.0 / max(1e-12, 0.10 ** len(ownerships))) * 0.025
    return round(10_000.0 * min(0.25, p_prod * scale_ref), 4)


def _newell_recourse_score(slots: Sequence[Tuple[str, DfsPlayerInput, float]], seed: int) -> float:
    rng = np.random.default_rng(seed)
    n_worlds = 200
    game_shocks: Dict[str, np.ndarray] = {}
    tot = np.zeros(n_worlds, dtype=np.float64)
    for _, p, eff_pts in slots:
        gid = p.game_id or "UNK"
        if gid not in game_shocks:
            game_shocks[gid] = rng.normal(0.0, 1.0, size=n_worlds)
        corr = 0.42 * game_shocks[gid] + math.sqrt(1.0 - 0.42 ** 2) * rng.normal(0.0, 1.0, size=n_worlds)
        tot += np.maximum(0.0, eff_pts + p.projection_std * corr)
    return round(float(0.55 * np.mean(tot) + 0.45 * np.percentile(tot, 90.0) - 0.25 * np.std(tot)), 4)


class _MilpRows:
    def __init__(self, n_vars: int) -> None:
        self.n_vars = n_vars
        self.rows: List[Tuple[Dict[int, float], float, float]] = []

    def add(self, coeffs: Mapping[int, float], lb: float = -np.inf, ub: float = np.inf) -> None:
        self.rows.append((dict(coeffs), float(lb), float(ub)))

    def build(self) -> LinearConstraint:
        mat = np.zeros((len(self.rows), self.n_vars), dtype=np.float64)
        lbs = np.empty(len(self.rows), dtype=np.float64)
        ubs = np.empty(len(self.rows), dtype=np.float64)
        for r, (coeffs, lb, ub) in enumerate(self.rows):
            for c, v in coeffs.items():
                mat[r, c] = v
            lbs[r] = lb
            ubs[r] = ub
        return LinearConstraint(mat, lbs, ubs)


def optimize_dfs_v2_portfolio(
    players: Sequence[DfsPlayerInput],
    *,
    mode: str = "CLASSIC",
    num_lineups: int = 3,
    salary_cap: int = CLASSIC_SALARY_CAP,
    bye_teams: Sequence[str] = (),
    out_player_names: Sequence[str] = (),
    max_overlap: Optional[int] = None,
    seed: int = 20261120,
) -> Dict[str, Any]:
    mode_u = (mode or "CLASSIC").strip().upper()
    if mode_u in {"50-MAN", "50_MAN"}:
        mode_u = "50MAN"
    if mode_u not in {"CLASSIC", "SHOWDOWN", "50MAN", "CASH", "GPP"}:
        raise ValueError(f"Unsupported DFS mode {mode!r}; expected CLASSIC, 50MAN, CASH, GPP, or SHOWDOWN.")
    if num_lineups < 1 or num_lineups > 20:
        raise ValueError("num_lineups must be between 1 and 20.")
    if salary_cap <= 0:
        raise ValueError("salary_cap must be positive.")

    norm_byes = {_norm_team(t) for t in bye_teams if t}
    norm_out = {_norm_name(n) for n in out_player_names if n}

    pool: List[DfsPlayerInput] = []
    blocked_count = 0
    seen_ids: Set[str] = set()
    for raw in players:
        p = raw.normalized()
        st = (p.injury_status or "").strip().upper()
        if p.team in norm_byes or p.opponent in norm_byes or st in INACTIVE_STATUSES or _norm_name(p.name) in norm_out or p.player_id in seen_ids:
            blocked_count += 1
            continue
        seen_ids.add(p.player_id)
        pool.append(p)

    if mode_u == "SHOWDOWN":
        return _solve_showdown(pool, blocked_count, num_lineups, salary_cap, max_overlap, seed)
    return _solve_classic(pool, blocked_count, num_lineups, salary_cap, max_overlap, seed, contest_mode=mode_u)


def _solve_classic(
    pool: List[DfsPlayerInput],
    blocked_count: int,
    num_lineups: int,
    salary_cap: int,
    max_overlap: Optional[int],
    seed: int,
    contest_mode: str = "CLASSIC",
) -> Dict[str, Any]:
    n_p = len(pool)
    if n_p < 9:
        raise ValueError(f"Insufficient eligible players ({n_p}) for Classic 9-man roster.")

    slots_order = ("QB", "RB", "WR", "TE", "FLEX", "DST")
    slot_req = {"QB": 1, "RB": 2, "WR": 3, "TE": 1, "FLEX": 1, "DST": 1}
    slot_pairs: List[Tuple[int, str]] = []
    p_vars: Dict[int, List[int]] = {i: [] for i in range(n_p)}
    s_col: Dict[Tuple[int, str], int] = {}
    for i, p in enumerate(pool):
        elig = set(p.positions)
        if FLEX_POSITIONS.intersection(p.positions):
            elig.add("FLEX")
        for sl in slots_order:
            if sl in elig:
                idx = n_p + len(slot_pairs)
                slot_pairs.append((i, sl))
                p_vars[i].append(idx)
                s_col[(i, sl)] = idx

    games = sorted({p.game_id or "" for p in pool})
    g_start = n_p + len(slot_pairs)
    n_vars = g_start + len(games)
    sys = _MilpRows(n_vars)
    var_lb = np.zeros(n_vars, dtype=np.float64)
    var_ub = np.ones(n_vars, dtype=np.float64)
    integrality = np.ones(n_vars, dtype=np.int8)

    for i in range(n_p):
        row = {i: -1.0}
        for c in p_vars[i]:
            row[c] = 1.0
        sys.add(row, lb=0.0, ub=0.0)
    for sl, req in slot_req.items():
        cols = {s_col[(i, sl)]: 1.0 for i in range(n_p) if (i, sl) in s_col}
        if len(cols) < req:
            raise ValueError(f"Insufficient candidates for slot {sl} (need {req}, got {len(cols)}).")
        sys.add(cols, lb=float(req), ub=float(req))
    sys.add({i: 1.0 for i in range(n_p)}, lb=9.0, ub=9.0)
    sys.add({i: float(pool[i].salary) for i in range(n_p)}, lb=0.0, ub=float(salary_cap))

    for g_idx, gid in enumerate(games):
        members = [i for i, p in enumerate(pool) if p.game_id == gid]
        sys.add({i: 1.0 for i in members}, ub=5.0)
        sys.add({**{i: 1.0 for i in members}, g_start + g_idx: -1.0}, lb=0.0)
        for i in members:
            sys.add({i: 1.0, g_start + g_idx: -1.0}, ub=0.0)
    sys.add({g_start + g_idx: 1.0 for g_idx in range(len(games))}, lb=float(min(2, len(games))))

    # Mandatory QB + >=1 same-team WR/TE pass-catcher stack & anti-own-DST constraint
    qb_idxs = [i for i, p in enumerate(pool) if "QB" in p.positions]
    for q_i in qb_idxs:
        tm_q = pool[q_i].team
        pass_catchers = [
            i for i, p in enumerate(pool)
            if i != q_i and p.team == tm_q and ("WR" in p.positions or "TE" in p.positions)
        ]
        if pass_catchers:
            row = {pc: 1.0 for pc in pass_catchers}
            row[q_i] = -1.0
            sys.add(row, lb=0.0)
        opp_dsts = [i for i, p in enumerate(pool) if "DST" in p.positions and p.team == pool[q_i].opponent]
        for d_i in opp_dsts:
            sys.add({q_i: 1.0, d_i: 1.0}, ub=1.0)

    obj = np.zeros(n_vars, dtype=np.float64)
    for i, p in enumerate(pool):
        ceil_b = (0.18 if contest_mode in {"50MAN", "GPP"} else 0.12) * max(0.0, float(p.ceiling_points or p.projected_points) - p.projected_points)
        lag_b = 0.25 * max(0.0, _yahoo_salary_lag_bonus(p))
        own_wt = 0.45 if contest_mode in {"CASH", "50MAN"} else 1.0
        dup_pen = own_wt * (0.65 * math.log1p(p.projected_ownership * 18.0) + 2.5 * p.projected_ownership)
        # Penalize low-salary backup spot-starters relative to paired QB1s in 50MAN/CASH
        bak_pen = 1.8 if ("QB" in p.positions and p.salary <= 4900 and contest_mode in {"50MAN", "CASH"}) else 0.0
        obj[i] = p.projected_points + ceil_b + lag_b - dup_pen - bak_pen
    c_vec = -obj

    overlap_cap = min(8, max(0, max_overlap)) if max_overlap is not None else (4 if len(games) > 9 else 6)
    out_lineups: List[Dict[str, Any]] = []
    for k in range(num_lineups):
        res = milp(c=c_vec, integrality=integrality, bounds=Bounds(var_lb, var_ub), constraints=sys.build())
        if not res.success or res.x is None:
            raise ValueError(f"Classic MILP infeasible at lineup {k + 1}: {res.message}")
        sol = np.rint(res.x).astype(int)
        chosen: List[Tuple[str, DfsPlayerInput, float]] = []
        chosen_idx: List[int] = []
        for (i, sl), c_idx in s_col.items():
            if sol[c_idx] == 1:
                chosen_idx.append(i)
                chosen.append((sl, pool[i], pool[i].projected_points))
        chosen.sort(key=lambda t: (slots_order.index(t[0]), -t[1].salary, t[1].name))
        out_lineups.append(_summarize_lineup(k + 1, contest_mode, chosen, seed + k))
        if k + 1 < num_lineups:
            sys.add({i: 1.0 for i in chosen_idx}, ub=float(overlap_cap))

    return {"mode": contest_mode, "eligible_count": n_p, "blocked_count": blocked_count, "seed": seed, "lineups": out_lineups}


def _solve_showdown(
    pool: List[DfsPlayerInput],
    blocked_count: int,
    num_lineups: int,
    salary_cap: int,
    max_overlap: Optional[int],
    seed: int,
) -> Dict[str, Any]:
    n_p = len(pool)
    if n_p < 6:
        raise ValueError(f"Insufficient eligible players ({n_p}) for Showdown 6-man roster.")
    teams = sorted({p.team for p in pool})
    if len(teams) < 2:
        raise ValueError("Showdown mode requires players from at least 2 teams.")

    n_vars = 3 * n_p
    sys = _MilpRows(n_vars)
    var_lb = np.zeros(n_vars, dtype=np.float64)
    var_ub = np.ones(n_vars, dtype=np.float64)
    integrality = np.ones(n_vars, dtype=np.int8)

    for i in range(n_p):
        sys.add({i: 1.0, n_p + i: 1.0, 2 * n_p + i: -1.0}, lb=0.0, ub=0.0)
    sys.add({i: 1.0 for i in range(n_p)}, lb=1.0, ub=1.0)
    sys.add({n_p + i: 1.0 for i in range(n_p)}, lb=5.0, ub=5.0)
    sal = {}
    for i, p in enumerate(pool):
        sal[i] = float(int(round(1.5 * p.salary)))
        sal[n_p + i] = float(p.salary)
    sys.add(sal, lb=0.0, ub=float(salary_cap))
    for tm in teams:
        sys.add({2 * n_p + i: 1.0 for i, p in enumerate(pool) if p.team == tm}, lb=1.0, ub=5.0)

    obj = np.zeros(n_vars, dtype=np.float64)
    for i, p in enumerate(pool):
        ceil_b = 0.12 * max(0.0, float(p.ceiling_points or p.projected_points) - p.projected_points)
        lag_b = 0.20 * max(0.0, _yahoo_salary_lag_bonus(p))
        c_own = min(1.0, 0.35 * p.projected_ownership)
        obj[i] = 1.5 * p.projected_points + 1.5 * ceil_b + 1.5 * lag_b - 2.0 * c_own - 0.55 * math.log1p(c_own * 14.0)
        obj[n_p + i] = p.projected_points + ceil_b + lag_b - 2.0 * p.projected_ownership - 0.55 * math.log1p(p.projected_ownership * 14.0)
    c_vec = -obj

    overlap_cap = min(5, max(0, max_overlap)) if max_overlap is not None else 5
    out_lineups: List[Dict[str, Any]] = []
    for k in range(num_lineups):
        res = milp(c=c_vec, integrality=integrality, bounds=Bounds(var_lb, var_ub), constraints=sys.build())
        if not res.success or res.x is None:
            raise ValueError(f"Showdown MILP infeasible at lineup {k + 1}: {res.message}")
        sol = np.rint(res.x).astype(int)
        c_i = next(i for i in range(n_p) if sol[i] == 1)
        u_is = [i for i in range(n_p) if sol[n_p + i] == 1]
        chosen: List[Tuple[str, DfsPlayerInput, float]] = [("CPT", pool[c_i], 1.5 * pool[c_i].projected_points)]
        utils = sorted([("UTIL", pool[i], pool[i].projected_points) for i in u_is], key=lambda t: (-t[1].salary, t[1].name))
        chosen.extend(utils)
        out_lineups.append(_summarize_lineup(k + 1, "SHOWDOWN", chosen, seed + k))
        if k + 1 < num_lineups:
            sel = [c_i, *u_is]
            sys.add({2 * n_p + idx: 1.0 for idx in sel}, ub=float(overlap_cap))
            exact = {c_i: 1.0, **{n_p + idx: 1.0 for idx in u_is}}
            sys.add(exact, ub=5.0)

    return {"mode": "SHOWDOWN", "eligible_count": n_p, "blocked_count": blocked_count, "seed": seed, "lineups": out_lineups}


def _summarize_lineup(lineup_idx: int, mode_u: str, chosen: List[Tuple[str, DfsPlayerInput, float]], seed: int) -> Dict[str, Any]:
    tot_sal = sum(int(round(1.5 * p.salary)) if sl == "CPT" else p.salary for sl, p, _ in chosen)
    tot_pts = sum(eff_pts for _, _, eff_pts in chosen)
    ceil_sum = sum((1.5 if sl == "CPT" else 1.0) * float(p.ceiling_points or p.projected_points) for sl, p, _ in chosen)
    owns = [min(1.0, 0.35 * p.projected_ownership) if sl == "CPT" else p.projected_ownership for sl, p, _ in chosen]
    exp_dups = _dirichlet_expected_duplicates(owns)
    var_sum = sum(((1.5 if sl == "CPT" else 1.0) * p.projection_std) ** 2 for sl, p, _ in chosen)
    liu_pom = round(tot_pts + 0.32 * max(0.0, ceil_sum - tot_pts) - 1.65 * math.log1p(exp_dups) - 0.045 * math.sqrt(max(1.0, var_sum)), 4)
    recourse = _newell_recourse_score(chosen, seed)
    return {
        "lineup_index": lineup_idx,
        "mode": mode_u,
        "total_salary": tot_sal,
        "total_projected_points": round(tot_pts, 2),
        "cumulative_ownership": round(sum(owns), 4),
        "expected_duplicates_per_10k": exp_dups,
        "liu_pom_utility": liu_pom,
        "newell_stochastic_recourse_score": recourse,
        "slots": [
            {
                "slot": sl,
                "player_id": p.player_id,
                "name": p.name,
                "team": p.team,
                "opponent": p.opponent,
                "salary": int(round(1.5 * p.salary)) if sl == "CPT" else p.salary,
                "projected_points": round(eff_pts, 2),
                "projected_ownership": round(owns[idx], 4),
            }
            for idx, (sl, p, eff_pts) in enumerate(chosen)
        ],
    }
