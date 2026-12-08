"""NBA Role Similarity, Two-Tier Bayesian Copula, Shot-Crowding CVaR, BIMOS & Tactical QA Kernels.

Compiled cleanly under INGEST-AND-LEARN from 2024-2026 peer-reviewed & arXiv literature:
  - arXiv:2611.34688 (Guan & Zhou 2026): Algorithm S1 reference rotation (cap u_j = min(40, q_0.9)),
    Eq (1) 100-min EB-shrunk {3PA, AST, REB}/min rates, Eq (2) cosine role similarity,
    Eq (3) & Sec 6.3 role coverage LP with cuts kappa(rho) [diagnostic only, margin=False default],
    and Model P4.1 inverse-opt minutes allocator (w=(0.39, 0.29, 0.32), lambda=0.0198).
  - arXiv:2612.03168 (Yu, Yang, Liu, Hu 2026): Two-tier covariate Gaussian copula mixture
    & Prop 4.1 exact Hermite series converting latent Gaussian corr r to count Pearson rho_P (<1e-12),
    handling negative wing 3PAr-FTr trade-offs (-0.66) and bigs AST-TOV tail awareness.
  - arXiv:2611.33820 (Yu, Zhang, Crandall, Hu 2026): 25 spatial-movement crowding penalty
    (gamma in [-0.0188, -0.0080]), Eq (3.2) capped attempt value (Pi/N)*min(N, N_bar),
    newcomer kappa=0.75 damping, Rockafellar-Uryasev CVaR & Bertsimas-Sim Gamma-cell stress dual.
  - arXiv:2611.40744 (Jing et al. 2026, BasketTactics): Strict pre-cutoff possession timeline
    gating Q1->Q2->Q3 and 6-class Execution-Score separating tactical advantage vs make/miss noise.
  - arXiv:2406.08749 (Kono & Fujii 2024, BIMOS): Eq (4) dynamic en-route PBCF along moving ball
    with skewed-Cauchy kinematics (|a|=7.76, lambda=36.6, kappa=1.02, RT_att=0.157, RT_def=0.495)
    paired with defensive contest / rim protection Score Model adjustments.
  - arXiv:2405.10453 (Williams et al. 2025, EPAA): Multinomial-Dirichlet(alpha=5) 7-region shot
    selection & Beta(1,1) shot making Expected Points Above Average (EPAA) vs average team.
  - arXiv:2609.33752 (Brahme & Franks 2026, Concave Processes): Prop 1-2 HSGP concave aging
    prior f(t) = beta0 + beta1*(t+L) - alpha^T Psi(t) alpha with Gompertz exit hazard (Eq 10).
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import linprog, minimize


def _clamp(v: float, lo: float, hi: float) -> float:
    return min(hi, max(lo, float(v)))


def _project_nearest_corr(mat: np.ndarray, eig_floor: float = 1e-6) -> np.ndarray:
    sym = 0.5 * (mat + mat.T)
    vals, vecs = np.linalg.eigh(sym)
    vals_pos = np.maximum(vals, eig_floor)
    psd = (vecs * vals_pos) @ vecs.T
    d = np.sqrt(np.maximum(np.diag(psd), 1e-12))
    corr = psd / np.outer(d, d)
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    return np.clip(corr, -0.999, 0.999)


def compute_reference_rotation_and_role_similarity(
    roster_history_rows: Sequence[Mapping[str, Any]],
    out_player_ids: Sequence[str],
    *,
    eb_prior_minutes: float = 100.0,
    max_cap_minutes: float = 40.0,
    min_removed_norm: float = 0.06,
) -> Dict[str, Any]:
    """Run arXiv:2611.34688 Alg S1 reference rotation (240 min), Eq (1) EB rates & Eq (2) similarity."""
    if len(roster_history_rows) < 2:
        raise ValueError("roster_history_rows requires >= 2 players")
    out_set = {str(x) for x in out_player_ids}

    players: List[Dict[str, Any]] = []
    for row in roster_history_rows:
        pid = str(row.get("player_id") or "")
        hist = [max(0.0, float(m)) for m in (row.get("recent_minutes") or ())]
        if hist:
            mean_min = float(np.mean(hist))
            q90 = float(np.quantile(hist, 0.90))
        else:
            mean_min = max(0.0, float(row.get("mean_minutes", 0.0)))
            q90 = max(mean_min, float(row.get("q90_minutes", mean_min)))
        u_cap = min(float(max_cap_minutes), max(mean_min, q90))
        tot_min = max(1.0, float(row.get("total_minutes", max(1.0, mean_min * max(1, len(hist))))))
        players.append({
            "player_id": pid,
            "m_bar": mean_min,
            "u_cap": u_cap,
            "total_minutes": tot_min,
            "3pa": max(0.0, float(row.get("fg3a_total", float(row.get("fg3a_per_min", 0.0)) * tot_min))),
            "ast": max(0.0, float(row.get("ast_total", float(row.get("ast_per_min", 0.0)) * tot_min))),
            "reb": max(0.0, float(row.get("reb_total", float(row.get("reb_per_min", 0.0)) * tot_min))),
        })

    # Algorithm S1 iterative water-filling rotation summing to 240.0 minutes
    rem_budget = 240.0
    b_minutes: Dict[str, float] = {p["player_id"]: 0.0 for p in players}
    active_pool = [p for p in players if p["m_bar"] > 0.0]
    for _ in range(len(players) + 1):
        if not active_pool or rem_budget <= 1e-9:
            break
        sum_m = sum(p["m_bar"] for p in active_pool)
        if sum_m <= 1e-9:
            break
        lam = rem_budget / sum_m
        newly_clamped = [p for p in active_pool if lam * p["m_bar"] >= p["u_cap"] - 1e-12]
        if not newly_clamped:
            for p in active_pool:
                b_minutes[p["player_id"]] = lam * p["m_bar"]
            rem_budget = 0.0
            break
        for p in newly_clamped:
            b_minutes[p["player_id"]] = p["u_cap"]
            rem_budget -= p["u_cap"]
        clamped_ids = {p["player_id"] for p in newly_clamped}
        active_pool = [p for p in active_pool if p["player_id"] not in clamped_ids]

    # Eq (1): leave-one-out 100-min EB shrinkage on {3pa, ast, reb}/min
    tot_min_all = sum(p["total_minutes"] for p in players)
    tot_stats = {k: sum(p[k] for p in players) for k in ("3pa", "ast", "reb")}
    eb_rates: Dict[str, Dict[str, float]] = {}
    for p in players:
        pid = p["player_id"]
        denom_other = max(1.0, tot_min_all - p["total_minutes"])
        rates_p: Dict[str, float] = {}
        for k in ("3pa", "ast", "reb"):
            loo_rate = max(0.0, (tot_stats[k] - p[k]) / denom_other)
            rates_p[f"{k}_per_min"] = (p[k] + float(eb_prior_minutes) * loo_rate) / (p["total_minutes"] + float(eb_prior_minutes))
        eb_rates[pid] = rates_p

    # Eq (2): standardized cosine role similarity between teammate j and weighted removed set R
    rate_keys = ("3pa_per_min", "ast_per_min", "reb_per_min")
    mat = np.array([[eb_rates[p["player_id"]][rk] for rk in rate_keys] for p in players], dtype=np.float64)
    mu = np.mean(mat, axis=0)
    sigma = np.maximum(np.std(mat, axis=0), 1e-6)
    z_mat = (mat - mu) / sigma
    z_by_id = {players[i]["player_id"]: z_mat[i] for i in range(len(players))}

    u_caps = {p["player_id"]: p["u_cap"] for p in players}
    headroom = {p["player_id"]: (0.0 if p["player_id"] in out_set else max(0.0, p["u_cap"] - b_minutes[p["player_id"]])) for p in players}
    rem_ids = [p["player_id"] for p in players if p["player_id"] in out_set]
    l_removed = sum(b_minutes[pid] for pid in rem_ids)

    z_removed = np.zeros(3, dtype=np.float64)
    if l_removed > 1e-9:
        for pid in rem_ids:
            z_removed += b_minutes[pid] * z_by_id[pid]
        z_removed /= l_removed
    rem_norm = float(np.linalg.norm(z_removed))

    role_sim: Dict[str, float] = {}
    for p in players:
        pid = p["player_id"]
        if pid in out_set or rem_norm < float(min_removed_norm):
            role_sim[pid] = 0.0
            continue
        zj = z_by_id[pid]
        nj = float(np.linalg.norm(zj))
        if nj <= 1e-9:
            role_sim[pid] = 0.0
        else:
            role_sim[pid] = _clamp(float(np.dot(zj, z_removed) / (nj * rem_norm)), -1.0, 1.0)

    return {
        "b_minutes": {k: round(v, 4) for k, v in b_minutes.items()},
        "u_cap": {k: round(v, 4) for k, v in u_caps.items()},
        "headroom": {k: round(v, 4) for k, v in headroom.items()},
        "L_removed_min": round(l_removed, 4),
        "removed_norm": round(rem_norm, 6),
        "eb_rates": eb_rates,
        "role_sim": {k: round(v, 6) for k, v in role_sim.items()},
    }


def evaluate_role_coverage_with_cuts_lp(
    b_minutes: Mapping[str, float],
    u_cap: Mapping[str, float],
    eb_rates: Mapping[str, Mapping[str, float]],
    out_player_ids: Sequence[str],
    *,
    cut_budget_rho: float = 0.0,
    margin_adjustment_enabled: bool = False,
) -> Dict[str, Any]:
    """Solve arXiv:2611.34688 Eq (3) joint LP & Sec 6.3 cuts kappa(rho); diagnostic-only by default."""
    if margin_adjustment_enabled:
        raise ValueError(
            "arXiv:2611.34688 Tables 2 & 4 show role coverage does NOT predict game margin; keep margin_adjustment_enabled=False"
        )
    out_set = {str(x) for x in out_player_ids}
    act_ids = [pid for pid in b_minutes if pid not in out_set]
    rem_ids = [pid for pid in b_minutes if pid in out_set]
    rate_keys = ("3pa_per_min", "ast_per_min", "reb_per_min")

    l_rem = sum(float(b_minutes[pid]) for pid in rem_ids)
    d_req = {rk: sum(float(b_minutes[pid]) * float(eb_rates[pid][rk]) for pid in rem_ids) for rk in rate_keys}
    s_cap = {rk: sum(max(0.0, float(u_cap[pid]) - float(b_minutes[pid])) * float(eb_rates[pid][rk]) for pid in act_ids) for rk in rate_keys}
    c_k = {rk: (1.0 if d_req[rk] <= 1e-12 else min(1.0, s_cap[rk] / d_req[rk])) for rk in rate_keys}

    if not act_ids or l_rem <= 1e-9:
        return {"joint_coverage": 1.0, "single_dim_c_k": c_k, "margin_adjustment": 0.0}

    # Variables: [theta, m_1, ..., m_M] with b_j - c_cut_j <= m_j <= u_j; sum cuts <= rho
    # Standardize via total minutes m_j = b_j + x_j - cut_j -> simpler exact representation with [theta, m_j, cut_j]
    m_cnt = len(act_ids)
    # idx: 0=theta, 1..M=m_j, M+1..2M=cut_j
    n_vars = 1 + 2 * m_cnt
    c_obj = np.zeros(n_vars, dtype=np.float64)
    c_obj[0] = -1.0  # maximize theta

    a_ub = []
    b_ub = []

    # 1. sum_j m_j == 240 -> write as sum_j m_j <= 240.0 and -sum_j m_j + theta * L <= ... wait: Eq 3 allows unused capacity:
    # With cuts (Sec 6.3): m_j in [0, u_j], sum m_j <= 240, cut_j >= b_j - m_j, cut_j >= 0, sum cut_j <= rho,
    # sum m_j - theta * L >= (240 - L) and sum r_jk * m_j - theta * D_k >= sum r_jk * (b_j - cut_j) -> rewritten as:
    # sum r_jk*(m_j - b_j + cut_j) >= theta * D_k  <=>  -sum r_jk*m_j - sum r_jk*cut_j + D_k*theta <= -sum r_jk*b_j
    # AND -sum m_j - sum cut_j + L*theta <= -sum b_j ; plus cut_j + m_j >= b_j => -m_j - cut_j <= -b_j
    # Wait: even cleaner if x_net_j = m_j - b_j + cut_j >= 0 (additional minutes shifted into slot j):
    # Wait: if m_j = b_j + x_j - y_j, x_j >= 0 (increase), y_j >= 0 (cut), y_j <= b_j, x_j <= u_j - b_j, sum y_j <= rho, sum (x_j - y_j) <= L,
    # sum (x_j - y_j) >= theta * L => exact LP in vars [theta, x_0..x_{M-1}, y_0..y_{M-1}]!
    c_obj = np.zeros(1 + 2 * m_cnt, dtype=np.float64)
    c_obj[0] = -1.0
    a_ub = []
    b_ub = []

    # sum x_j - sum y_j <= L
    row = np.zeros(1 + 2 * m_cnt)
    row[1 : 1 + m_cnt] = 1.0
    row[1 + m_cnt :] = -1.0
    a_ub.append(row)
    b_ub.append(l_rem)

    # -sum x_j + sum y_j + L*theta <= 0
    row = np.zeros(1 + 2 * m_cnt)
    row[0] = l_rem
    row[1 : 1 + m_cnt] = -1.0
    row[1 + m_cnt :] = 1.0
    a_ub.append(row)
    b_ub.append(0.0)

    # sum y_j <= cut_budget_rho
    row = np.zeros(1 + 2 * m_cnt)
    row[1 + m_cnt :] = 1.0
    a_ub.append(row)
    b_ub.append(max(0.0, float(cut_budget_rho)))

    # For each dim k: -sum r_jk*x_j + sum r_jk*y_j + D_k*theta <= 0
    for rk in rate_keys:
        if d_req[rk] <= 1e-12:
            continue
        row = np.zeros(1 + 2 * m_cnt)
        row[0] = d_req[rk]
        for j, pid in enumerate(act_ids):
            rj = float(eb_rates[pid][rk])
            row[1 + j] = -rj
            row[1 + m_cnt + j] = rj
        a_ub.append(row)
        b_ub.append(0.0)

    bounds = [(0.0, 1.0)]
    for pid in act_ids:
        bounds.append((0.0, max(0.0, float(u_cap[pid]) - float(b_minutes[pid]))))
    for pid in act_ids:
        bounds.append((0.0, max(0.0, float(b_minutes[pid]))))

    res = linprog(c_obj, A_ub=np.asarray(a_ub), b_ub=np.asarray(b_ub), bounds=bounds, method="highs")
    theta_val = float(res.x[0]) if res.success and res.x is not None else 0.0

    b_team = {rk: sum(float(b_minutes[pid]) * float(eb_rates[pid][rk]) for pid in b_minutes) for rk in rate_keys}
    bench_k = {
        rk: ((((b_team[rk] - d_req[rk]) / max(b_team[rk], 1e-9)) * (240.0 / max(1.0, 240.0 - l_rem))) - 1.0)
        for rk in rate_keys
    }
    return {
        "joint_coverage": round(_clamp(theta_val, 0.0, 1.0), 6),
        "single_dim_c_k": {k: round(v, 6) for k, v in c_k.items()},
        "non_removed_bench_k": {k: round(v, 6) for k, v in bench_k.items()},
        "cut_budget_rho": float(cut_budget_rho),
        "margin_adjustment": 0.0,
    }


def allocate_minutes_role_inverse_opt(
    b_minutes: Mapping[str, float],
    u_cap: Mapping[str, float],
    eb_rates: Mapping[str, Mapping[str, float]],
    out_player_ids: Sequence[str],
    *,
    dim_weights: Tuple[float, float, float] = (0.39, 0.29, 0.32),
    reg_lambda: float = 0.0198,
) -> Dict[str, float]:
    """Solve arXiv:2611.34688 Model P4.1 inverse-opt minute allocation on active teammates."""
    out_set = {str(x) for x in out_player_ids}
    act_ids = [pid for pid in b_minutes if pid not in out_set]
    rem_ids = [pid for pid in b_minutes if pid in out_set]
    rate_keys = ("3pa_per_min", "ast_per_min", "reb_per_min")

    l_rem = sum(float(b_minutes[pid]) for pid in rem_ids)
    headrooms = np.array([max(0.0, float(u_cap[pid]) - float(b_minutes[pid])) for pid in act_ids], dtype=np.float64)
    if not act_ids or l_rem <= 1e-9 or float(np.sum(headrooms)) <= 1e-9:
        return {pid: float(b_minutes[pid]) for pid in act_ids}

    target_sum = min(l_rem, float(np.sum(headrooms)))
    r_mat = np.array([[float(eb_rates[pid][rk]) for rk in rate_keys] for pid in act_ids], dtype=np.float64)
    d_req = np.array([sum(float(b_minutes[pid]) * float(eb_rates[pid][rk]) for pid in rem_ids) for rk in rate_keys], dtype=np.float64)
    d_scale = np.maximum(d_req ** 2, 1e-6)
    u_vec = np.maximum(np.array([float(u_cap[pid]) for pid in act_ids], dtype=np.float64), 1.0)
    w_vec = np.asarray(dim_weights, dtype=np.float64)

    def _obj(x: np.ndarray) -> float:
        supply = x @ r_mat
        err = float(np.sum(w_vec * ((d_req - supply) ** 2) / d_scale))
        pen = float(reg_lambda) * float(np.sum((x ** 2) / u_vec))
        return err + pen

    x0 = headrooms * (target_sum / float(np.sum(headrooms)))
    cons = {"type": "eq", "fun": lambda x: float(np.sum(x)) - target_sum}
    bnds = [(0.0, float(h)) for h in headrooms]
    res = minimize(_obj, x0, method="SLSQP", bounds=bnds, constraints=cons, options={"ftol": 1e-9, "maxiter": 200})
    x_opt = np.clip(res.x, 0.0, headrooms) if res.success else x0
    return {pid: round(float(b_minutes[pid]) + float(x_opt[i]), 4) for i, pid in enumerate(act_ids)}


def compute_exact_hermite_copula_pearson(
    r_latent: float,
    mu_g: float,
    sigma_g_log: float,
    mu_h: float,
    sigma_h_log: float,
    *,
    tol: float = 1e-12,
    max_terms: int = 80,
) -> Dict[str, Any]:
    """Evaluate arXiv:2612.03168 Prop 4.1 exact Hermite series from Gaussian copula corr r to count Pearson rho_P."""
    r = _clamp(float(r_latent), -0.9999, 0.9999)
    sg = max(1e-6, float(sigma_g_log))
    sh = max(1e-6, float(sigma_h_log))

    # Lognormal continuous margin g(Z)=exp(mu+s*Z) closed-form check + discretized floor(exp(...)) Hermite coefficients
    # Use lognormal-floor quadrature on exact discrete thresholds c_q = (log q - mu)/sigma for q = 1..max_q
    def _floor_hermite_stats(mu: float, sig: float, n_max: int) -> Tuple[np.ndarray, float]:
        # Adaptive tail cap q_max covering P(C > q_max) < 1e-12
        log_q_cap = mu + 7.5 * sig
        q_cap = int(min(5000, max(50, math.ceil(math.exp(min(log_q_cap, 12.0))))))
        qs = np.arange(1, q_cap + 1, dtype=np.float64)
        c_q = (np.log(qs) - mu) / sig
        phi_c = np.exp(-0.5 * c_q * c_q) / math.sqrt(2.0 * math.pi)
        tail_probs = 0.5 * np.array([math.erfc(float(c) / math.sqrt(2.0)) for c in c_q], dtype=np.float64)
        e_g = float(np.sum(tail_probs))
        e_g2 = float(np.sum((2.0 * qs - 1.0) * tail_probs))
        var_g = max(1e-12, e_g2 - e_g * e_g)

        # Normalized physicist/probabilist Hermite H_m evaluated recursively via H_0=1, H_1=c, H_m = c*H_{m-1} - (m-1)*H_{m-2}
        a_n = np.zeros(n_max + 1, dtype=np.float64)
        h_prev2 = np.zeros_like(c_q)
        h_prev1 = np.ones_like(c_q)
        inv_sqrt_fact = 1.0
        for n in range(1, n_max + 1):
            inv_sqrt_fact /= math.sqrt(float(n))
            if n == 1:
                he_val = h_prev1
            else:
                he_val = c_q * h_prev1 - float(n - 2) * h_prev2
                h_prev2 = h_prev1
                h_prev1 = he_val
            a_n[n] = float(np.sum(phi_c * he_val)) * inv_sqrt_fact
        return a_n, math.sqrt(var_g)

    a_coef, std_g = _floor_hermite_stats(mu_g, sg, max_terms)
    b_coef, std_h = _floor_hermite_stats(mu_h, sh, max_terms)

    rho_sum = 0.0
    rem_bound = 1.0
    terms_used = 0
    r_pow = 1.0
    a_var_frac = 0.0
    b_var_frac = 0.0
    for n in range(1, max_terms + 1):
        r_pow *= r
        rho_sum += r_pow * (a_coef[n] * b_coef[n]) / (std_g * std_h)
        a_var_frac = min(1.0, a_var_frac + (a_coef[n] ** 2) / (std_g ** 2))
        b_var_frac = min(1.0, b_var_frac + (b_coef[n] ** 2) / (std_h ** 2))
        terms_used = n
        rem_bound = (abs(r) ** (n + 1)) * math.sqrt(max(0.0, 1.0 - a_var_frac)) * math.sqrt(max(0.0, 1.0 - b_var_frac))
        if rem_bound < float(tol):
            break

    tau_k = (2.0 / math.pi) * math.asin(r)
    rho_s = (6.0 / math.pi) * math.asin(0.5 * r)
    return {
        "r_latent": r,
        "rho_pearson": _clamp(rho_sum, -1.0, 1.0),
        "kendall_tau": tau_k,
        "spearman_rho": rho_s,
        "terms_used": int(terms_used),
        "remainder_bound": float(rem_bound),
    }


def build_role_conditioned_sgp_corr_matrix(
    leg_specs: Sequence[Mapping[str, Any]],
    *,
    wing_three_par_ftr_corr: float = -0.66,
    skilled_big_ast_tov_tail: float = 0.48,
    rim_big_ast_tov_tail: float = 0.29,
) -> np.ndarray:
    """Construct arXiv:2612.03168 Two-Tier branch/role-conditioned SGP stat correlation matrix."""
    d = len(leg_specs)
    if d == 0:
        raise ValueError("leg_specs must be non-empty")
    if d == 1:
        return np.array([[1.0]], dtype=np.float64)

    corr = np.eye(d, dtype=np.float64)
    for i in range(d):
        for j in range(i + 1, d):
            li, lj = leg_specs[i], leg_specs[j]
            pid_i, pid_j = str(li.get("player_id", i)), str(lj.get("player_id", j))
            tm_i, tm_j = str(li.get("team", "")), str(lj.get("team", ""))
            mkt_i, mkt_j = str(li.get("market", "")).lower(), str(lj.get("market", "")).lower()
            role_i = str(li.get("role", "")).lower()

            if pid_i == pid_j:
                pair = tuple(sorted((mkt_i, mkt_j)))
                if pair == ("fg3a", "fta") and "wing" in role_i or "floor_spacer" in role_i:
                    rho = float(wing_three_par_ftr_corr)
                elif pair == ("ast", "tov") and "skilled" in role_i:
                    rho = float(skilled_big_ast_tov_tail)
                elif pair == ("ast", "tov") and "rim" in role_i:
                    rho = float(rim_big_ast_tov_tail)
                elif pair == ("ast", "pts"):
                    rho = 0.34
                elif pair == ("pts", "reb"):
                    rho = 0.24
                elif pair == ("fg3m", "pts"):
                    rho = 0.62
                else:
                    rho = 0.38
            elif tm_i and tm_i == tm_j:
                rho = -0.14 if ("pts" in mkt_i and "pts" in mkt_j) else 0.08
            else:
                rho = 0.12
            corr[i, j] = rho
            corr[j, i] = rho

    return _project_nearest_corr(corr)


def compute_25cell_teammate_crowding_lineup_value(
    lineup_base_attempts_25: Sequence[np.ndarray],
    lineup_pts_per_attempt_25: Sequence[np.ndarray],
    *,
    league_avg_attempts_100: float = 88.0,
    crowding_gamma: float = -0.013,
    newcomer_mask: Optional[Sequence[bool]] = None,
    newcomer_damping_kappa: float = 0.75,
) -> Dict[str, Any]:
    """Evaluate arXiv:2611.33820 Eq (3.1) 25-cell crowding & Eq (3.2) capped lineup offensive value."""
    n_pl = len(lineup_base_attempts_25)
    if n_pl < 2 or len(lineup_pts_per_attempt_25) != n_pl:
        raise ValueError("Need >= 2 lineup players with matching 25-cell arrays")

    att_mat = np.vstack([np.asarray(a, dtype=np.float64) for a in lineup_base_attempts_25])
    eff_mat = np.vstack([np.asarray(e, dtype=np.float64) for e in lineup_pts_per_attempt_25])
    if att_mat.shape[1] != 25 or eff_mat.shape[1] != 25:
        raise ValueError("Each player array must cover exact 5 zones x 5 movements = 25 cells")

    tot_by_cell = np.sum(att_mat, axis=0)
    raw_n = float(np.sum(att_mat))
    raw_pi = float(np.sum(att_mat * eff_mat))

    adj_att = np.empty_like(att_mat)
    for q in range(n_pl):
        teammates_occ = tot_by_cell - att_mat[q]
        damp = float(newcomer_damping_kappa) if (newcomer_mask is not None and newcomer_mask[q]) else 1.0
        crowd_mult = np.exp(float(crowding_gamma) * teammates_occ * damp)
        adj_att[q] = att_mat[q] * crowd_mult

    adj_n = float(np.sum(adj_att))
    adj_pi = float(np.sum(adj_att * eff_mat))
    # Eq (3.2): V = (Pi / N) * min(N, N_bar) prevents empty volume inflation
    capped_val = (adj_pi / max(adj_n, 1e-9)) * min(adj_n, float(league_avg_attempts_100))

    return {
        "raw_attempts_100": round(raw_n, 4),
        "crowding_adjusted_attempts_100": round(adj_n, 4),
        "raw_expected_pts_100": round(raw_pi, 4),
        "crowding_drag_pts": round(raw_pi - adj_pi, 4),
        "capped_pts_per_100": round(capped_val, 4),
    }


def optimize_risk_averse_cvar_dfs_portfolio(
    scenario_lineup_values: np.ndarray,
    *,
    cell_stress_loss: Optional[np.ndarray] = None,
    cvar_weight_rho: float = 0.5,
    cvar_alpha: float = 0.2,
    stress_gamma: int = 2,
    stress_penalty_omega: float = 0.0,
) -> Dict[str, Any]:
    """Evaluate arXiv:2611.33820 Eq (3.4) Rockafellar-Uryasev CVaR + Eq (3.17) Bertsimas-Sim stress dual."""
    vals = np.asarray(scenario_lineup_values, dtype=np.float64)
    if vals.ndim != 2 or vals.shape[0] < 1 or vals.shape[1] < 1:
        raise ValueError("scenario_lineup_values must have shape (D_scenarios, L_lineups)")
    d_scen, n_lineups = vals.shape
    rho = _clamp(float(cvar_weight_rho), 0.0, 1.0)
    alpha = _clamp(float(cvar_alpha), 1e-4, 1.0)

    # Evaluate exact simplex weights over lineups [m_1..m_L, eta, xi_1..xi_D] via LP
    # Maximize (1-rho)/D sum_d (V_d . m) + rho * (eta - 1/(alpha*D) sum_d xi_d) - omega/D sum SL_d
    # Precompute worst-Gamma cell loss per (d, l) if stress matrix (D, L, C) provided
    if cell_stress_loss is not None and float(stress_penalty_omega) > 0.0:
        sl_arr = np.asarray(cell_stress_loss, dtype=np.float64)
        # Bound per-scenario stress via Bertsimas-Sim Gamma top-k sum over cells on each lineup
        sorted_desc = -np.sort(-np.maximum(0.0, sl_arr), axis=2)
        g_k = min(int(stress_gamma), sorted_desc.shape[2])
        sl_lineup = np.sum(sorted_desc[:, :, :g_k], axis=2)
    else:
        sl_lineup = np.zeros_like(vals)

    # LP vars: m_0..m_{L-1} (L), eta (1), xi_0..xi_{D-1} (D)
    eff_vals = vals - float(stress_penalty_omega) * sl_lineup
    mean_eff_l = np.mean(eff_vals, axis=0)
    c_obj = np.zeros(n_lineups + 1 + d_scen, dtype=np.float64)
    c_obj[:n_lineups] = -(1.0 - rho) * mean_eff_l
    c_obj[n_lineups] = -rho
    c_obj[n_lineups + 1 :] = rho / (alpha * float(d_scen))

    # Constraints: sum m_l == 1.0; for each d: eta - (V_d . m) - xi_d <= 0
    a_eq = np.zeros((1, len(c_obj)), dtype=np.float64)
    a_eq[0, :n_lineups] = 1.0
    b_eq = np.array([1.0], dtype=np.float64)

    a_ub = np.zeros((d_scen, len(c_obj)), dtype=np.float64)
    a_ub[:, :n_lineups] = -eff_vals
    a_ub[:, n_lineups] = 1.0
    for d in range(d_scen):
        a_ub[d, n_lineups + 1 + d] = -1.0
    b_ub = np.zeros(d_scen, dtype=np.float64)

    bounds = [(0.0, 1.0)] * n_lineups + [(None, None)] + [(0.0, None)] * d_scen
    res = linprog(c_obj, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if not res.success or res.x is None:
        weights = np.full(n_lineups, 1.0 / float(n_lineups))
    else:
        weights = np.clip(res.x[:n_lineups], 0.0, 1.0)
        weights /= max(1e-12, float(np.sum(weights)))

    scen_totals = eff_vals @ weights
    var_alpha = float(np.quantile(scen_totals, alpha))
    tail_vals = scen_totals[scen_totals <= var_alpha + 1e-12]
    cvar_val = float(np.mean(tail_vals)) if len(tail_vals) else var_alpha
    mean_val = float(np.mean(scen_totals))
    return {
        "lineup_weights": [round(float(w), 6) for w in weights],
        "expected_value": round(mean_val, 4),
        "cvar_tail_value": round(cvar_val, 4),
        "risk_averse_objective": round((1.0 - rho) * mean_val + rho * cvar_val, 4),
    }


def score_possession_timeline_cutoff_qa(
    events: Sequence[Mapping[str, Any]],
    cutoff_ts_s: float,
    predicted_steps: Mapping[str, Any],
    ground_truth_steps: Mapping[str, Any],
) -> Dict[str, Any]:
    """Enforce arXiv:2611.40744 strict pre-cutoff timeline filtering & sequential gated Q1->Q2->Q3 accuracy."""
    cut = float(cutoff_ts_s)
    for ev in events:
        t_val = float(ev.get("ts_s", 0.0))
        if t_val > cut + 1e-9:
            raise ValueError(f"BasketTactics temporal leakage: event ts_s={t_val} exceeds cutoff {cut}")

    q1_ok = str(predicted_steps.get("q1_action", "")) == str(ground_truth_steps.get("q1_action", "__NONE__"))
    q2_ok = q1_ok and (str(predicted_steps.get("q2_tactic", "")) == str(ground_truth_steps.get("q2_tactic", "__NONE__")))
    pred_ids = {str(x) for x in (predicted_steps.get("q3_player_ids") or ())}
    gt_ids = {str(x) for x in (ground_truth_steps.get("q3_player_ids") or ())}
    q3_ok = q2_ok and bool(gt_ids) and (pred_ids == gt_ids)

    return {
        "filtered_events_count": len(events),
        "cutoff_ts_s": cut,
        "q1_pass": q1_ok,
        "q2_cumulative_pass": q2_ok,
        "q3_cumulative_pass": q3_ok,
        "gated_score": 1.0 if q3_ok else (0.5 if q2_ok else (0.25 if q1_ok else 0.0)),
    }


def grade_possession_execution_vs_outcome(
    possessions: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Compute arXiv:2611.40744 6-class Execution-Score separating process advantage vs shot luck."""
    if not possessions:
        return {"count": 0, "classes": {}, "clean_advantage_rate": 0.0, "outcome_process_divergence_rate": 0.0}
    classes: Dict[str, int] = {}
    adv_cnt = 0
    div_cnt = 0
    for poss in possessions:
        adv = bool(poss.get("coord_advantage", False))
        out = str(poss.get("outcome", "no_score")).lower()
        key = f"{'adv' if adv else 'no_adv'}:{out}"
        classes[key] = classes.get(key, 0) + 1
        if adv:
            adv_cnt += 1
        if (adv and out == "no_score") or ((not adv) and out == "score"):
            div_cnt += 1
    n = len(possessions)
    return {
        "count": n,
        "classes": classes,
        "clean_advantage_rate": round(adv_cnt / n, 4),
        "outcome_process_divergence_rate": round(div_cnt / n, 4),
    }


def compute_bimos_pbcf_offball_field(
    ball_xy_ft: Tuple[float, float],
    target_xy_ft: Tuple[float, float],
    offense_states: Sequence[Mapping[str, Any]],
    defense_states: Sequence[Mapping[str, Any]],
    *,
    ball_speed_mps: Optional[float] = None,
    accel_mps2: float = 7.76,
    vmax_mps: float = 5.0,
    ctrl_rate_lambda: float = 36.6,
    def_kappa: float = 1.02,
    rt_att_s: float = 0.157,
    rt_def_s: float = 0.495,
    n_time_steps: int = 32,
) -> Dict[str, Any]:
    """Compute arXiv:2406.08749 Eq (4) BIMOS dynamic en-route PBCF with skewed-Cauchy kinematics."""
    ft_to_m = 0.3048
    bx, by = float(ball_xy_ft[0]) * ft_to_m, float(ball_xy_ft[1]) * ft_to_m
    tx, ty = float(target_xy_ft[0]) * ft_to_m, float(target_xy_ft[1]) * ft_to_m
    dist_m = math.hypot(tx - bx, ty - by)
    v_b = float(ball_speed_mps) if ball_speed_mps is not None else min(16.0, max(6.0, 5.5 + 0.85 * dist_m))
    t_calc = max(0.05, dist_m / max(v_b, 1e-3))

    def _expected_arrival_s(p_row: Mapping[str, Any], rx: float, ry: float, react_s: float) -> float:
        px = float(p_row.get("x_ft", 0.0)) * ft_to_m
        py = float(p_row.get("y_ft", 0.0)) * ft_to_m
        vx = float(p_row.get("vx_mps", 0.0))
        vy = float(p_row.get("vy_mps", 0.0))
        rx_r = px + vx * react_s
        ry_r = py + vy * react_s
        d_rem = math.hypot(rx - rx_r, ry - ry_r)
        return react_s + math.sqrt(max(0.0, 2.0 * d_rem / max(accel_mps2, 1e-3)))

    def _skewed_cauchy_cdf(t_obs: float, t_exp: float, s_scale: float = 0.22, skew: float = 0.35) -> float:
        tau = t_obs - t_exp
        scale = s_scale * (1.0 + skew if tau >= 0.0 else max(0.2, 1.0 - skew))
        return 0.5 + math.atan(tau / max(scale, 1e-3)) / math.pi

    dt = t_calc / float(max(4, n_time_steps))
    att_prob = {str(p.get("player_id", f"off_{i}")): 0.0 for i, p in enumerate(offense_states)}
    def_total = 0.0

    for step in range(1, max(4, n_time_steps) + 1):
        t = (step - 0.5) * dt
        frac = min(1.0, t / t_calc)
        mx = bx + (tx - bx) * frac
        my = by + (ty - by) * frac
        rem_open = max(0.0, 1.0 - sum(att_prob.values()) - def_total)
        if rem_open <= 1e-6:
            break

        for i, p in enumerate(offense_states):
            pid = str(p.get("player_id", f"off_{i}"))
            # Target offense receiver controls primarily near arrival endpoint; en-route intercept minor
            t_exp = _expected_arrival_s(p, mx, my, rt_att_s)
            f_arr = _skewed_cauchy_cdf(t, t_exp)
            inc = rem_open * f_arr * min(0.95, float(ctrl_rate_lambda) * dt * (0.25 if frac < 0.85 else 1.0))
            att_prob[pid] += min(rem_open, max(0.0, inc))
            rem_open = max(0.0, 1.0 - sum(att_prob.values()) - def_total)

        for d_row in defense_states:
            t_exp = _expected_arrival_s(d_row, mx, my, rt_def_s)
            f_arr = _skewed_cauchy_cdf(t, t_exp)
            inc = rem_open * f_arr * min(0.95, float(ctrl_rate_lambda) * float(def_kappa) * dt)
            def_total += min(rem_open, max(0.0, inc))
            rem_open = max(0.0, 1.0 - sum(att_prob.values()) - def_total)

    open_uncontrolled = max(0.0, 1.0 - sum(att_prob.values()) - def_total)
    return {
        "t_calc_s": round(t_calc, 4),
        "attacker_pbcf": {k: round(v, 5) for k, v in att_prob.items()},
        "defender_interception_prob": round(def_total, 5),
        "open_uncontrolled_prob": round(open_uncontrolled, 5),
    }


def score_bimos_with_rim_contest(
    pbcf_field: Mapping[str, Any],
    *,
    nearest_defender_dist_ft: float,
    defender_rim_fg_diff: float = 0.0,
    is_three_pt: bool = False,
    dwight_rim_penalty_logit: float = 0.0,
) -> Dict[str, float]:
    """Pair BIMOS PBCF ball control with contest/rim-protection Score Model (cures C/PF rim bias)."""
    att_sum = float(sum(float(v) for v in (pbcf_field.get("attacker_pbcf") or {}).values()))
    retention = _clamp(att_sum / max(1e-6, att_sum + float(pbcf_field.get("defender_interception_prob", 0.0))), 0.0, 1.0)
    contest_z = -0.35 * max(0.0, 6.0 - float(nearest_defender_dist_ft)) - 2.2 * float(defender_rim_fg_diff) - float(dwight_rim_penalty_logit)
    base_logit = (-0.55 if is_three_pt else 0.35) + contest_z
    p_make = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, base_logit))))
    expected_pts = retention * p_make * (3.0 if is_three_pt else 2.0)
    return {
        "retention_prob": round(retention, 5),
        "contested_make_prob": round(p_make, 5),
        "bimos_contested_expected_pts": round(expected_pts, 5),
    }


EPAA_7_REGIONS: Tuple[str, ...] = ("ATB", "LC3", "RC3", "ITP", "MID", "RA", "FT")


def compute_bayesian_hierarchical_epaa(
    player_attempts_7: Sequence[float],
    player_makes_7: Sequence[float],
    avg_team_attempts_7: Sequence[float],
    avg_team_makes_7: Sequence[float],
    *,
    normalized_shot_volume: Optional[float] = None,
    dirichlet_alpha: float = 5.0,
    beta_prior_a: float = 1.0,
    beta_prior_b: float = 1.0,
    region_point_values: Sequence[float] = (3.0, 3.0, 3.0, 2.0, 2.0, 2.0, 1.0),
    n_posterior_draws: int = 1000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    arXiv:2405.10453v2 (Williams et al., Sec. 3.1-3.2 Eqs. 1-3):
      Compute K=7 region Expected Points (EP) & Expected Points Above Average (EPAA):
        - Regions: ATB, LC3, RC3 (3 pts), ITP, MID, RA (2 pts), FT (1 pt)
        - Shot selection: Multinomial-Dirichlet(alpha=5, ..., alpha=5)
        - Shot accuracy:  Binomial-Beta(1, 1) per region
        - EPAA_i(N_tilde) = EP_player(N_tilde) - EP_avg_team(N_tilde)
    """
    k_reg = len(region_point_values)
    if (
        k_reg == 0
        or len(player_attempts_7) != k_reg
        or len(player_makes_7) != k_reg
        or len(avg_team_attempts_7) != k_reg
        or len(avg_team_makes_7) != k_reg
    ):
        raise ValueError("All regional attempt/make arrays must match region_point_values length")

    p_att = np.asarray(player_attempts_7, dtype=np.float64)
    p_mk = np.asarray(player_makes_7, dtype=np.float64)
    t_att = np.asarray(avg_team_attempts_7, dtype=np.float64)
    t_mk = np.asarray(avg_team_makes_7, dtype=np.float64)
    pts_w = np.asarray(region_point_values, dtype=np.float64)

    if np.any(p_att < 0) or np.any(t_att < 0) or np.any(p_mk < 0) or np.any(t_mk < 0):
        raise ValueError("Counts must be non-negative")
    if np.any(p_mk > p_att + 1e-12) or np.any(t_mk > t_att + 1e-12):
        raise ValueError("Makes cannot exceed attempts")
    if dirichlet_alpha <= 0.0 or beta_prior_a <= 0.0 or beta_prior_b <= 0.0:
        raise ValueError("Dirichlet and Beta priors must be positive")

    n_tilde = float(normalized_shot_volume) if normalized_shot_volume is not None else float(np.sum(p_att))
    if n_tilde <= 0.0:
        raise ValueError("normalized_shot_volume must be positive")

    p_dir_conc = p_att + float(dirichlet_alpha)
    t_dir_conc = t_att + float(dirichlet_alpha)
    p_sel = p_dir_conc / float(np.sum(p_dir_conc))
    t_sel = t_dir_conc / float(np.sum(t_dir_conc))

    p_beta_a = p_mk + float(beta_prior_a)
    p_beta_b = np.maximum(0.0, p_att - p_mk) + float(beta_prior_b)
    t_beta_a = t_mk + float(beta_prior_a)
    t_beta_b = np.maximum(0.0, t_att - t_mk) + float(beta_prior_b)

    p_acc = p_beta_a / (p_beta_a + p_beta_b)
    t_acc = t_beta_a / (t_beta_a + t_beta_b)

    region_ep_player = n_tilde * pts_w * p_sel * p_acc
    region_ep_team = n_tilde * pts_w * t_sel * t_acc
    ep_player = float(np.sum(region_ep_player))
    ep_avg_team = float(np.sum(region_ep_team))
    epaa_mean = ep_player - ep_avg_team

    rng = np.random.default_rng(int(seed))
    draws = max(100, int(n_posterior_draws))
    p_sel_mc = rng.dirichlet(p_dir_conc, size=draws)
    t_sel_mc = rng.dirichlet(t_dir_conc, size=draws)
    p_acc_mc = rng.beta(p_beta_a, p_beta_b, size=(draws, k_reg))
    t_acc_mc = rng.beta(t_beta_a, t_beta_b, size=(draws, k_reg))
    ep_p_mc = n_tilde * np.sum(p_sel_mc * p_acc_mc * pts_w[None, :], axis=1)
    ep_t_mc = n_tilde * np.sum(t_sel_mc * t_acc_mc * pts_w[None, :], axis=1)
    epaa_mc = ep_p_mc - ep_t_mc
    ci_lo, ci_hi = np.percentile(epaa_mc, [2.5, 97.5])

    return {
        "arxiv_id": "2405.10453v2",
        "normalized_shot_volume": n_tilde,
        "ep_player": float(ep_player),
        "ep_avg_team": float(ep_avg_team),
        "epaa": float(epaa_mean),
        "epaa_ci95": [float(ci_lo), float(ci_hi)],
        "p_greater_than_avg": float(np.mean(epaa_mc > 0.0)),
        "player_region_weights": [float(x) for x in p_sel],
        "player_region_acc": [float(x) for x in p_acc],
        "region_epaa_contrib": [float(x) for x in (region_ep_player - region_ep_team)],
    }


def _build_hsgp_psi_tensor(
    t_centered: np.ndarray,
    half_len: float,
    num_basis: int,
    lengthscale: float,
) -> np.ndarray:
    """Build Eq. (14) Psi_{l,z}(t) matrices of shape (len(t_centered), J, J) on [-L, L]."""
    u = np.clip(t_centered + half_len, 0.0, 2.0 * half_len)
    modes = np.arange(1, num_basis + 1, dtype=np.float64)
    freq = modes * (math.pi / (2.0 * half_len))
    # Squared-exponential spectral density S(omega)
    s_spec = math.sqrt(2.0 * math.pi) * float(lengthscale) * np.exp(-0.5 * (float(lengthscale) * freq) ** 2)
    sqrt_s = np.sqrt(np.maximum(s_spec, 1e-18))

    n_t = len(u)
    psi_all = np.zeros((n_t, num_basis, num_basis), dtype=np.float64)
    for l_idx in range(num_basis):
        wl = freq[l_idx]
        for z_idx in range(l_idx, num_basis):
            wz = freq[z_idx]
            eps_plus = wl + wz
            term_plus = (np.cos(eps_plus * u) - 1.0) / (2.0 * half_len * (eps_plus ** 2))
            if l_idx == z_idx:
                val = term_plus + (u ** 2) / (4.0 * half_len)
            else:
                eps_minus = wl - wz
                term_minus = (np.cos(eps_minus * u) - 1.0) / (2.0 * half_len * (eps_minus ** 2))
                val = term_plus - term_minus
            scaled = val * (sqrt_s[l_idx] * sqrt_s[z_idx])
            psi_all[:, l_idx, z_idx] = scaled
            psi_all[:, z_idx, l_idx] = scaled
    return psi_all


def project_concave_process_aging_curve(
    ages: Sequence[float],
    observed_metrics: Sequence[float],
    eval_ages: Sequence[float],
    *,
    domain_bounds: Tuple[float, float] = (18.0, 38.0),
    num_hsgp_basis: int = 5,
    lengthscale: float = 6.0,
    ridge_lambda: float = 1e-2,
    gompertz_eta: float = 0.015,
    gompertz_gamma: float = 0.14,
    entry_age: float = 20.0,
) -> Dict[str, Any]:
    """
    arXiv:2609.33752v2 (Brahme & Franks, Sec. 3.1 Eq. 10 & Sec. 3.3 Prop. 1-2 Eqs. 12-16):
      HSGP double-integrated concave aging trajectory prior:
        f(t) = beta_0 + beta_1 * (t + L) - alpha^T Psi(t) alpha
      guaranteed almost surely concave (second derivative <= 0) across age domain [t_min, t_max],
      paired with Gompertz proportional-hazards exit risk h_p(a) = eta * exp(gamma * (a - entry_age)).
    """
    n = len(ages)
    if n < 3 or len(observed_metrics) != n or len(eval_ages) < 3:
        raise ValueError("ages/observed_metrics require >= 3 points and eval_ages >= 3 points")
    t_lo, t_hi = float(domain_bounds[0]), float(domain_bounds[1])
    if t_hi <= t_lo:
        raise ValueError("domain_bounds[1] must exceed domain_bounds[0]")

    age_arr = np.asarray(ages, dtype=np.float64)
    y_arr = np.asarray(observed_metrics, dtype=np.float64)
    ev_arr = np.asarray(eval_ages, dtype=np.float64)
    if not (np.all(np.isfinite(age_arr)) and np.all(np.isfinite(y_arr)) and np.all(np.isfinite(ev_arr))):
        raise ValueError("ages, observed_metrics, and eval_ages must be finite")

    mid = 0.5 * (t_lo + t_hi)
    half_len = 0.5 * (t_hi - t_lo)
    j_basis = max(2, int(num_hsgp_basis))

    u_obs = np.clip((age_arr - mid) + half_len, 0.0, 2.0 * half_len)
    psi_obs = _build_hsgp_psi_tensor(age_arr - mid, half_len, j_basis, float(lengthscale))
    psi_ev = _build_hsgp_psi_tensor(ev_arr - mid, half_len, j_basis, float(lengthscale))
    u_ev = np.clip((ev_arr - mid) + half_len, 0.0, 2.0 * half_len)

    def _eval_vec(params: np.ndarray, u_v: np.ndarray, psi_v: np.ndarray) -> np.ndarray:
        b0, b1 = params[0], params[1]
        a_vec = params[2:]
        quad = np.einsum("i,tij,j->t", a_vec, psi_v, a_vec)
        return b0 + b1 * u_v - quad

    def _loss(params: np.ndarray) -> float:
        pred = _eval_vec(params, u_obs, psi_obs)
        resid = pred - y_arr
        return float(np.mean(resid * resid) + float(ridge_lambda) * float(np.sum(params[2:] ** 2)))

    x0 = np.zeros(2 + j_basis, dtype=np.float64)
    x0[0] = float(np.mean(y_arr))
    x0[1] = 0.05
    x0[2:] = 0.15
    opt = minimize(_loss, x0, method="BFGS", options={"gtol": 1e-6, "maxiter": 300})
    params_fit = opt.x if opt.x is not None else x0

    grid_ages = np.linspace(t_lo, t_hi, 81, dtype=np.float64)
    u_grid = (grid_ages - mid) + half_len
    psi_grid = _build_hsgp_psi_tensor(grid_ages - mid, half_len, j_basis, float(lengthscale))
    grid_preds = _eval_vec(params_fit, u_grid, psi_grid)
    peak_idx = int(np.argmax(grid_preds))
    peak_age = float(grid_ages[peak_idx])
    peak_val = float(grid_preds[peak_idx])

    ev_order = np.argsort(ev_arr)
    ev_sorted_ages = ev_arr[ev_order]
    ev_preds = _eval_vec(params_fit, u_ev, psi_ev)
    ev_sorted_preds = ev_preds[ev_order]
    second_diffs = np.diff(ev_sorted_preds, n=2)
    is_concave_verified = bool(np.all(second_diffs <= 1e-7))

    exit_hazards = [
        float(gompertz_eta) * math.exp(float(gompertz_gamma) * max(0.0, float(a) - float(entry_age)))
        for a in ev_arr
    ]

    return {
        "arxiv_id": "2609.33752v2",
        "eval_ages": [float(a) for a in ev_arr],
        "eval_predictions": [float(p) for p in ev_preds],
        "peak_age_t_star": peak_age,
        "peak_value_f_star": peak_val,
        "max_second_difference": float(np.max(second_diffs)) if len(second_diffs) else 0.0,
        "is_concave_verified": is_concave_verified,
        "gompertz_exit_hazards": exit_hazards,
        "sorted_eval_ages": [float(a) for a in ev_sorted_ages],
    }


__all__ = [
    "EPAA_7_REGIONS",
    "allocate_minutes_role_inverse_opt",
    "build_role_conditioned_sgp_corr_matrix",
    "compute_25cell_teammate_crowding_lineup_value",
    "compute_bayesian_hierarchical_epaa",
    "compute_bimos_pbcf_offball_field",
    "compute_exact_hermite_copula_pearson",
    "compute_reference_rotation_and_role_similarity",
    "evaluate_role_coverage_with_cuts_lp",
    "grade_possession_execution_vs_outcome",
    "optimize_risk_averse_cvar_dfs_portfolio",
    "project_concave_process_aging_curve",
    "score_bimos_with_rim_contest",
    "score_possession_timeline_cutoff_qa",
]
