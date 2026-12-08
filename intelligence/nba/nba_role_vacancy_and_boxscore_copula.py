"""
Pillar B: NBA Vacated-Minutes Role Similarity Redistribution, Causal Box-Score Gaussian Copula & Workload Separation.

Primary arXiv sources wired:
  - 2611.34688v1 (Guan & Zhou): Who Fills the Gap? Role Similarity and Teammates' Minutes When NBA Players Are Ruled Out
  - 2611.10152v2 (Watts): Modeling the Joint Distribution of Box Score Statistics: A Gaussian Copula Approach
  - 2608.11228v6 (Within- vs Between-Player Load Injury Decomposition)
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Sequence, Tuple, Union

import numpy as np
from scipy.stats import norm, rankdata

BIB87_PILLAR_B_NEW_IDS: Tuple[str, ...] = (
    "2611.34688v1",
    "2611.10152v2",
    "2608.11228v6",
)


def _extract_role_vector(item: Union[Mapping[str, Any], Sequence[float]]) -> np.ndarray:
    if isinstance(item, Mapping):
        if "role_vector" in item:
            vec = item["role_vector"]
        elif "role" in item:
            vec = item["role"]
        else:
            vec = [
                item.get("tpa_per_min", item.get("3pa_per_min", 0.0)),
                item.get("ast_per_min", 0.0),
                item.get("reb_per_min", 0.0),
            ]
    else:
        vec = item
    arr = np.asarray(vec, dtype=np.float64)
    if arr.ndim != 1 or arr.size != 3 or not np.all(np.isfinite(arr)):
        raise ValueError("Role vector must contain 3 finite rates: (3PA/min, AST/min, REB/min)")
    return arr


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na <= 1e-12 or nb <= 1e-12:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def redistribute_vacated_minutes_by_role_similarity(
    absent_profile: Union[Mapping[str, Any], Sequence[float]],
    teammates: Sequence[Mapping[str, Any]],
    sd_similarity: float = 0.58,
    slope_min_per_sd: float = 0.63,
    max_minute_cap: float = 40.0,
) -> Dict[str, Any]:
    """
    2611.34688v1 (Guan & Zhou):
      - Role profile is standardized per-minute (3PA/min, AST/min, REB/min).
      - Holding reference minutes and headroom fixed, 1 within-case SD (0.58) higher cosine
        similarity corresponds to +0.63 minutes (p < 0.0001).
      - No teammate may exceed min(p90_minutes, 40.0).
      - Team role-output / final-margin coverage test failed significance (p = 0.070),
        so team_margin_signal_active MUST remain False.
    """
    if len(teammates) == 0:
        raise ValueError("teammates must be non-empty")
    if sd_similarity <= 0.0 or max_minute_cap <= 0.0:
        raise ValueError("sd_similarity and max_minute_cap must be positive")

    abs_vec = _extract_role_vector(absent_profile)
    vacated_minutes: float = 0.0
    if isinstance(absent_profile, Mapping):
        vacated_minutes = max(0.0, float(absent_profile.get("vacated_minutes", absent_profile.get("minutes", 0.0))))

    sims: List[float] = []
    ref_mins: List[float] = []
    headrooms: List[float] = []
    player_ids: List[str] = []

    for idx, tm in enumerate(teammates):
        pid = str(tm.get("player_id", tm.get("name", f"player_{idx}")))
        vec = _extract_role_vector(tm)
        ref_m = float(tm.get("ref_minutes", 0.0))
        p90_m = float(tm.get("p90_minutes", max_minute_cap))
        if ref_m < 0.0 or p90_m < 0.0:
            raise ValueError(f"Negative minutes for {pid}")
        cap_m = min(p90_m, float(max_minute_cap))
        hr = max(0.0, cap_m - ref_m)
        sims.append(_cosine_similarity(vec, abs_vec))
        ref_mins.append(ref_m)
        headrooms.append(hr)
        player_ids.append(pid)

    sim_arr = np.asarray(sims, dtype=np.float64)
    mean_sim = float(np.mean(sim_arr))
    sample_sd = float(np.std(sim_arr, ddof=0))
    denom_sd = sample_sd if sample_sd > 1e-6 else float(sd_similarity)
    z_sims = (sim_arr - mean_sim) / denom_sd
    raw_tilts = float(slope_min_per_sd) * z_sims

    total_headroom = float(sum(headrooms))
    target_vacated = min(vacated_minutes, total_headroom) if vacated_minutes > 0.0 else total_headroom

    # Convert relative similarity tilts into non-negative extra minute allocations capped by headroom
    weights = np.maximum(0.0, 1.0 + raw_tilts)
    if float(np.sum(weights)) <= 1e-12:
        weights = np.ones_like(weights)

    alloc = np.zeros(len(teammates), dtype=np.float64)
    if vacated_minutes > 0.0 and total_headroom > 0.0:
        remaining = target_vacated
        active = [True if h > 1e-12 else False for h in headrooms]
        for _ in range(len(teammates) + 2):
            if remaining <= 1e-9 or not any(active):
                break
            w_act = np.array([weights[i] if active[i] else 0.0 for i in range(len(teammates))], dtype=np.float64)
            w_sum = float(np.sum(w_act))
            if w_sum <= 1e-12:
                break
            step_add = remaining * (w_act / w_sum)
            consumed = 0.0
            for i in range(len(teammates)):
                if not active[i]:
                    continue
                room_left = headrooms[i] - alloc[i]
                if step_add[i] >= room_left - 1e-12:
                    alloc[i] += room_left
                    consumed += room_left
                    active[i] = False
                else:
                    alloc[i] += float(step_add[i])
                    consumed += float(step_add[i])
            remaining = max(0.0, remaining - consumed)
    else:
        for i in range(len(teammates)):
            alloc[i] = min(headrooms[i], max(0.0, float(raw_tilts[i])))

    rows: List[Dict[str, Any]] = []
    for i, pid in enumerate(player_ids):
        proj_m = ref_mins[i] + float(alloc[i])
        cap_m = ref_mins[i] + headrooms[i]
        rows.append(
            {
                "player_id": pid,
                "cosine_similarity": float(sim_arr[i]),
                "within_case_z_sim": float(z_sims[i]),
                "raw_similarity_tilt_min": float(raw_tilts[i]),
                "ref_minutes": float(ref_mins[i]),
                "headroom_minutes": float(headrooms[i]),
                "added_minutes": float(alloc[i]),
                "projected_minutes": float(proj_m),
                "hard_cap_minutes": float(cap_m),
            }
        )

    return {
        "arxiv_id": "2611.34688v1",
        "teammates": rows,
        "total_added_minutes": float(np.sum(alloc)),
        "vacated_minutes_requested": float(vacated_minutes),
        "team_margin_signal_active": False,
        "team_role_output_p_value_ref": 0.070,
    }


def _nearest_pd_correlation(mat: np.ndarray, min_eig: float = 1e-6) -> np.ndarray:
    sym = 0.5 * (mat + mat.T)
    eigvals, eigvecs = np.linalg.eigh(sym)
    eigvals_clipped = np.maximum(eigvals, min_eig)
    pd_mat = (eigvecs * eigvals_clipped) @ eigvecs.T
    pd_mat = 0.5 * (pd_mat + pd_mat.T)
    d = np.sqrt(np.maximum(np.diag(pd_mat), 1e-12))
    corr = pd_mat / np.outer(d, d)
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    return corr


def fit_and_sample_boxscore_gaussian_copula(
    history_pts_reb_ast: Sequence[Sequence[float]],
    thresholds: Tuple[float, float, float],
    n_sims: int = 4000,
    seed: int = 42,
    min_history_games: int = 20,
) -> Dict[str, Any]:
    """
    2611.10152v2 (Watts) Equations 3-6:
      - Strictly causal pre-game fit over >=20 prior player games (t >= 21, n = t - 1).
      - Average-tie rank pseudo-observations u_{s,j} = r_{s,j} / (n + 1).
      - Normal scores z_{s,j} = Phi^{-1}(u_{s,j}), correlation R_hat projected to nearest PD unit-diag.
      - Seeded Monte Carlo sampling mapped back through empirical quantile functions Q_hat_j.
    """
    arr = np.asarray(history_pts_reb_ast, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] != 3:
        raise ValueError("history_pts_reb_ast must have shape (n_games, 3) for (PTS, REB, AST)")
    if not np.all(np.isfinite(arr)):
        raise ValueError("history_pts_reb_ast contains non-finite values")
    n_games = int(arr.shape[0])
    if n_games < int(min_history_games):
        raise ValueError(
            f"CAUSAL_MIN_HISTORY_GUARD: need at least {min_history_games} prior games, got {n_games}"
        )
    if len(thresholds) != 3 or not all(math.isfinite(float(t)) for t in thresholds):
        raise ValueError("thresholds must be 3 finite floats (tau_pts, tau_reb, tau_ast)")
    if n_sims <= 0:
        raise ValueError("n_sims must be positive")

    n = float(n_games)
    u_obs = np.column_stack([rankdata(arr[:, j], method="average") / (n + 1.0) for j in range(3)])
    z_obs = norm.ppf(np.clip(u_obs, 1e-6, 1.0 - 1e-6))

    # Guard degenerate constant columns cleanly before corrcoef
    stds = np.std(z_obs, axis=0)
    r_raw = np.eye(3, dtype=np.float64)
    for i in range(3):
        for j in range(i + 1, 3):
            if stds[i] > 1e-12 and stds[j] > 1e-12:
                c = float(np.corrcoef(z_obs[:, i], z_obs[:, j])[0, 1])
                r_raw[i, j] = r_raw[j, i] = c if math.isfinite(c) else 0.0
    r_hat = _nearest_pd_correlation(r_raw, min_eig=1e-6)

    rng = np.random.default_rng(int(seed))
    z_sim = rng.multivariate_normal(mean=np.zeros(3, dtype=np.float64), cov=r_hat, size=int(n_sims))
    u_sim = np.clip(norm.cdf(z_sim), 1e-6, 1.0 - 1e-6)
    x_sim = np.column_stack([np.quantile(arr[:, j], u_sim[:, j], method="linear") for j in range(3)])

    tau_pts, tau_reb, tau_ast = [float(t) for t in thresholds]
    hit_pts = x_sim[:, 0] >= tau_pts
    hit_reb = x_sim[:, 1] >= tau_reb
    hit_ast = x_sim[:, 2] >= tau_ast
    joint_prob = float(np.mean(hit_pts & hit_reb & hit_ast))

    marg_pts = float(np.mean(arr[:, 0] >= tau_pts))
    marg_reb = float(np.mean(arr[:, 1] >= tau_reb))
    marg_ast = float(np.mean(arr[:, 2] >= tau_ast))
    indep_prob = float(marg_pts * marg_reb * marg_ast)
    lift_ratio = float(joint_prob / indep_prob) if indep_prob > 1e-9 else (1.0 if joint_prob == 0.0 else float("inf"))

    eigvals = np.linalg.eigvalsh(r_hat)
    return {
        "arxiv_id": "2611.10152v2",
        "n_history_games": n_games,
        "n_sims": int(n_sims),
        "correlation_matrix": [[float(v) for v in row] for row in r_hat],
        "min_eigenvalue": float(np.min(eigvals)),
        "thresholds": [tau_pts, tau_reb, tau_ast],
        "marginal_exceedance_probs": {
            "pts": marg_pts,
            "reb": marg_reb,
            "ast": marg_ast,
        },
        "independence_exceedance_prob": indep_prob,
        "joint_exceedance_prob": joint_prob,
        "copula_lift_ratio": lift_ratio,
    }


def decompose_between_vs_within_player_injury_load(
    player_game_loads: Sequence[float],
    player_career_means: Sequence[float],
) -> Dict[str, Any]:
    """
    2608.11228v6:
      Separates between-player baseline frailty (career/season mean workload) from
      within-player acute deviation (game_load_t - player_mean) to prevent cross-player
      durability confounding in workload hazard estimation.
    """
    loads = np.asarray(player_game_loads, dtype=np.float64)
    means = np.asarray(player_career_means, dtype=np.float64)
    if loads.ndim != 1 or loads.size == 0 or means.shape != loads.shape:
        raise ValueError("player_game_loads and player_career_means must be equal-length non-empty 1D vectors")
    if not (np.all(np.isfinite(loads)) and np.all(np.isfinite(means))):
        raise ValueError("Load inputs must be finite")

    within_dev = loads - means
    between_var = float(np.var(means, ddof=0))
    within_var = float(np.var(within_dev, ddof=0))
    total_var = float(np.var(loads, ddof=0))
    within_share = float(within_var / max(1e-12, between_var + within_var))

    return {
        "arxiv_id": "2608.11228v6",
        "n_obs": int(loads.size),
        "between_player_frailty": [float(v) for v in means],
        "within_player_acute_deviation": [float(v) for v in within_dev],
        "between_variance": between_var,
        "within_variance": within_var,
        "total_variance": total_var,
        "within_variance_share": within_share,
    }
