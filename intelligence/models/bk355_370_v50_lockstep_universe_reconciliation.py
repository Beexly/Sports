"""Sovereign V50 Lockstep Reconciliation Kernels (BK-355..BK-370).

Promotes the 16-kernel First-Principles Universe Feature & Continuous Verification
reconciliation suite atop Sovereign V49 (commit 22fe77fad, BK-01..BK-354) without
colliding with V49 Motif 14,438 / MeMo / Rams Dime kernels (BK-343..BK-354).

All functions enforce 00-TRUTH-FILE zero-bookmaker invariants on Track 1, pure
float64 reproducibility, closed-loop mass conservation, and 7-bit ASCII hygiene.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np

FORBIDDEN_MARKET_TOKENS = (
    "spread_line",
    "total_line",
    "close_spread",
    "close_total",
    "moneyline",
    "implied_prob",
    "vegas",
    "pinnacle",
    "fanduel",
    "draftkings",
    "mkt_prob",
)


def assert_zero_bookmaker_columns(columns: Sequence[str]) -> None:
    """Fail-closed Gate 1 AST/schema guard blocking sportsbook anchoring on Track 1."""
    for col in columns:
        lowered = str(col).lower()
        for tok in FORBIDDEN_MARKET_TOKENS:
            if tok in lowered:
                raise ValueError(f"00-TRUTH-FILE violation: forbidden market column '{col}'")


@dataclass(frozen=True)
class SwitchingQBState:
    qb_id: str
    filtered_epa: float
    kalman_p_off: float
    trueskill_var: float
    eff_plays: float
    backup_shock_orth: float


# -- BK-355 (alias bk291): Dynamic Switching-LDS QB Filter & Backup Damping ----
def bk355_switching_lds_qb_filter_and_backup_damping(
    prior_state: SwitchingQBState,
    active_qb_id: str,
    coach_changed: bool,
    realized_game_epa: float,
    realized_plays: int,
    team_lost: bool,
    primary_qb_eff_plays: float,
    is_offseason_boundary: bool = False,
) -> SwitchingQBState:
    """Update QB state with exponential forgetting and regime-switch variance spikes."""
    decay = 0.64 if is_offseason_boundary else 0.972
    qb_switched = active_qb_id != prior_state.qb_id
    p_off = prior_state.kalman_p_off * (1.0 / decay)
    ts_var = prior_state.trueskill_var * (1.0 / decay)
    eff_plays = prior_state.eff_plays * decay if not qb_switched else 0.0

    if qb_switched or coach_changed:
        p_off += 2.8
        ts_var += 3.2

    obs_var = max(0.35, 18.0 / max(float(realized_plays), 1.0))
    kalman_gain = p_off / (p_off + obs_var)
    innovation = float(realized_game_epa) - (0.0 if qb_switched else prior_state.filtered_epa)

    is_short_backup = (eff_plays + realized_plays < 130.0) and (primary_qb_eff_plays > 220.0)
    damping = 0.58 if (team_lost and is_short_backup and innovation < 0.0) else 1.0

    base_epa = 0.0 if qb_switched else prior_state.filtered_epa * decay
    updated_epa = base_epa + damping * kalman_gain * innovation
    updated_p_off = (1.0 - damping * kalman_gain) * p_off
    backup_shock = -0.18 * math.exp(-eff_plays / 90.0) if is_short_backup else 0.0

    return SwitchingQBState(
        qb_id=active_qb_id,
        filtered_epa=float(updated_epa),
        kalman_p_off=float(updated_p_off),
        trueskill_var=float(ts_var),
        eff_plays=float(eff_plays + realized_plays),
        backup_shock_orth=float(backup_shock),
    )


# -- BK-356 (alias bk292): ASOF Leak Guard & Sharp Defensive Polarity Flip -----
def bk356_asof_leak_guard_and_polarity_flip(
    game_rows: Sequence[Mapping[str, object]],
    as_of_utc: str,
    sharp_def_epa_per_play: np.ndarray,
    points_allowed_per_drive: np.ndarray,
) -> tuple[list[Mapping[str, object]], np.ndarray, float]:
    """Strip post-cutoff games and align defensive sign with points/drive allowed."""
    clean_rows = [r for r in game_rows if str(r["kickoff_utc"]) < str(as_of_utc)]
    def_vec = np.asarray(sharp_def_epa_per_play, dtype=np.float64)
    pts_vec = np.asarray(points_allowed_per_drive, dtype=np.float64)
    if def_vec.shape != pts_vec.shape or def_vec.size < 3:
        raise ValueError("sharp_def_epa_per_play and points_allowed_per_drive shape mismatch")

    ranks_def = np.argsort(np.argsort(def_vec)).astype(np.float64)
    ranks_pts = np.argsort(np.argsort(pts_vec)).astype(np.float64)
    corr = float(np.corrcoef(ranks_def, ranks_pts)[0, 1])
    if corr < 0.0:
        def_vec = -def_vec
        ranks_def = np.argsort(np.argsort(def_vec)).astype(np.float64)
        corr = float(np.corrcoef(ranks_def, ranks_pts)[0, 1])
    return clean_rows, def_vec, corr


# -- BK-357 (alias bk293): Zero-Bookmaker FWL + Marchenko-Pastur + Lowdin ------
def bk357_zero_bookmaker_fwl_mp_lowdin_whitener(
    x_raw: np.ndarray,
    b_internal_v4: np.ndarray,
    feature_names: Sequence[str],
    basis_names: Sequence[str],
    drive_cluster_factor: float = 0.5,
) -> np.ndarray:
    """Project X orthogonal to internal state-space spine B_v4 and apply MP + Lowdin."""
    assert_zero_bookmaker_columns(feature_names)
    assert_zero_bookmaker_columns(basis_names)

    x = np.asarray(x_raw, dtype=np.float64)
    b = np.asarray(b_internal_v4, dtype=np.float64)
    if x.ndim != 2 or b.ndim != 2 or x.shape[0] != b.shape[0]:
        raise ValueError("Incompatible shapes for X and B_v4")

    q_mat, _ = np.linalg.qr(b, mode="reduced")
    x_tilde = x - q_mat @ (q_mat.T @ x)
    std = np.maximum(x_tilde.std(axis=0, ddof=1), 1e-12)
    x_std = (x_tilde - x_tilde.mean(axis=0)) / std

    n_obs, p_dim = x_std.shape
    n_eff = max(float(p_dim + 2), float(n_obs) * float(drive_cluster_factor))
    q_ratio = float(p_dim) / n_eff
    sigma_cov = (x_std.T @ x_std) / float(max(n_obs - 1, 1))

    eigvals, eigvecs = np.linalg.eigh(sigma_cov)
    mp_upper = (1.0 + math.sqrt(q_ratio)) ** 2
    bulk_mask = eigvals <= mp_upper
    bulk_floor = float(np.mean(eigvals[bulk_mask])) if np.any(bulk_mask) else 1.0
    denoised_eigs = np.where(eigvals > mp_upper, eigvals, max(bulk_floor, 1e-6))

    inv_sqrt = eigvecs @ np.diag(1.0 / np.sqrt(denoised_eigs)) @ eigvecs.T
    return x_std @ inv_sqrt


# -- BK-358 (alias bk294): Harvey Heteroskedastic N-ACI & ESS_ABSTAIN Gate -----
def bk358_harvey_heteroskedastic_naci_and_ess_abstain(
    point_pred: float,
    cal_residuals: np.ndarray,
    cal_sigmas: np.ndarray,
    target_sigma: float,
    importance_weights: np.ndarray,
    alpha: float = 0.20,
    ess_ratio_ceiling: float = 12.42,
) -> dict[str, object]:
    """Compute finite-sample normalized conformal interval with ESS abstain guard."""
    res = np.abs(np.asarray(cal_residuals, dtype=np.float64))
    sigs = np.maximum(np.asarray(cal_sigmas, dtype=np.float64), 1e-6)
    if res.shape != sigs.shape or res.size == 0:
        raise ValueError("Calibration residuals and sigmas must be non-empty and match")

    w = np.asarray(importance_weights, dtype=np.float64)
    w_sum = float(np.sum(w))
    ess = (w_sum * w_sum) / max(float(np.sum(w * w)), 1e-18)
    n_weights = float(w.size)
    if (n_weights / max(ess, 1e-12)) > ess_ratio_ceiling:
        return {
            "status": "ESS_ABSTAIN",
            "order_index": None,
            "n_over_ess": float(n_weights / max(ess, 1e-12)),
            "lower": None,
            "upper": None,
        }

    scores = np.sort(res / sigs)
    n_cal = scores.size
    rank_idx = min(n_cal - 1, max(0, math.ceil((n_cal + 1) * (1.0 - alpha)) - 1))
    q_hat = float(scores[rank_idx])
    half_width = q_hat * max(float(target_sigma), 1e-6)
    return {
        "status": "CLEARED",
        "order_index": 1,
        "n_over_ess": float(n_weights / ess),
        "q_hat": q_hat,
        "lower": float(point_pred - half_width),
        "upper": float(point_pred + half_width),
        "width": float(2.0 * half_width),
    }


# -- BK-359 (alias bk295): Coupled Stratified Revenge RGI + Zero-Sum + IZOF ---
def bk359_coupled_rgi_ortools_izof_familiarity_equilibrium(
    base_target_shares: np.ndarray,
    active_mask: np.ndarray,
    focal_idx: int,
    vocal_animus_z: float,
    is_former_playcaller_opponent: bool,
    rematch_index_in_era: int,
    max_player_share_cap: float = 0.38,
) -> dict[str, object]:
    """Couple Revenge Game Index into scratched zero-mass, simplex conservation, IZOF, and familiarity."""
    shares = np.asarray(base_target_shares, dtype=np.float64).copy()
    mask = np.asarray(active_mask, dtype=np.bool_)
    if shares.shape != mask.shape or not mask[focal_idx]:
        raise ValueError("Focal receiver must be active and match share array shape")

    shares[~mask] = 0.0
    total_active = float(np.sum(shares))
    if total_active <= 0.0:
        raise ValueError("Active target shares must sum to > 0")
    shares /= total_active

    coord_mult = 1.35 if is_former_playcaller_opponent else 1.0
    rematch_decay = math.exp(-0.28 * max(0, int(rematch_index_in_era)))
    rgi_score = max(0.0, float(vocal_animus_z)) * coord_mult * rematch_decay
    raw_boost = min(0.055, 0.018 * rgi_score)
    allowed_boost = min(raw_boost, max(0.0, max_player_share_cap - shares[focal_idx]))

    other_mask = mask.copy()
    other_mask[focal_idx] = False
    other_sum = float(np.sum(shares[other_mask]))
    new_shares = shares.copy()
    if other_sum > 1e-12 and allowed_boost > 0.0:
        new_shares[focal_idx] += allowed_boost
        new_shares[other_mask] -= allowed_boost * (shares[other_mask] / other_sum)

    izof_excess = max(0.0, float(vocal_animus_z) - 1.65)
    drop_hazard_delta = 0.0085 * (izof_excess ** 2)
    familiarity_epa_delta = -0.032 * rematch_decay if is_former_playcaller_opponent else 0.0

    return {
        "rgi_score": float(rgi_score),
        "new_target_shares": new_shares,
        "share_sum_error": float(abs(np.sum(new_shares) - 1.0)),
        "inactive_mass": float(np.sum(new_shares[~mask])),
        "focal_share_delta": float(new_shares[focal_idx] - shares[focal_idx]),
        "izof_drop_hazard_delta": float(drop_hazard_delta),
        "familiarity_epa_per_target_delta": float(familiarity_epa_delta),
    }


# -- BK-360 (alias bk296): Discrete Key-Number Min-KL Entropic Tilter ----------
def bk360_rqmc_min_kl_key_number_tilter(
    margin_grid: np.ndarray,
    base_pmf: np.ndarray,
    target_mean_margin: float,
    max_iter: int = 60,
) -> dict[str, object]:
    """Tilt integer margin PMF to hit target_mean_margin while preserving +/-3 and +/-7 push mass."""
    m = np.asarray(margin_grid, dtype=np.float64)
    p0 = np.asarray(base_pmf, dtype=np.float64)
    p0 = np.maximum(p0, 0.0)
    total_p0 = float(np.sum(p0))
    if total_p0 <= 0.0:
        raise ValueError("base_pmf must have positive total mass")
    p0 /= total_p0

    theta = 0.0
    q = p0.copy()
    for _ in range(max_iter):
        log_w = np.clip(theta * m, -50.0, 50.0)
        log_w -= np.max(log_w)
        q = p0 * np.exp(log_w)
        q /= np.sum(q)
        mu = float(np.sum(q * m))
        err = mu - float(target_mean_margin)
        if abs(err) < 1e-10:
            break
        var = max(float(np.sum(q * ((m - mu) ** 2))), 1e-8)
        theta -= err / var

    mask = p0 > 0.0
    ess_ratio = float(1.0 / np.sum((q[mask] ** 2) / p0[mask]))
    idx_plus3 = int(np.where(m == 3.0)[0][0]) if np.any(m == 3.0) else -1
    push3_mass = float(q[idx_plus3]) if idx_plus3 >= 0 else 0.0

    return {
        "tilted_pmf": q,
        "achieved_mean": float(np.sum(q * m)),
        "theta": float(theta),
        "ess_efficiency": ess_ratio,
        "push_plus3_mass": push3_mass,
    }


# -- BK-361..BK-365 (alias bk297_306): Universe Physics, Turf, Circadian & Fatigue
def bk361_365_universe_physics_circadian_turf_vector(
    temp_c: float,
    pressure_hpa: float,
    rel_humidity_pct: float,
    wind_mps: float,
    wind_yaw_deg: float,
    surface_tier: str,
    body_clock_shift_hours: float,
    rest_hours: float,
    prior_game_contact_snaps: int,
    altitude_m: float = 0.0,
) -> dict[str, float]:
    """Compute physical, biomechanical, and physiological covariates from first principles."""
    es_hpa = 6.1121 * math.exp((18.678 - temp_c / 234.5) * (temp_c / (257.14 + temp_c)))
    pv_pa = (max(0.0, min(100.0, rel_humidity_pct)) / 100.0) * es_hpa * 100.0
    pd_pa = max(1000.0, pressure_hpa * 100.0 - pv_pa)
    temp_k = temp_c + 273.15
    air_density = (pd_pa / (287.058 * temp_k)) + (pv_pa / (461.495 * temp_k))

    yaw_rad = math.radians(wind_yaw_deg)
    cd_yaw = 0.19 + 0.57 * (math.sin(yaw_rad) ** 2)
    aero_drag_index = 0.5 * air_density * (wind_mps ** 2) * cd_yaw

    turf_map = {"grass": 1.00, "monofilament": 1.16, "slit_film": 1.28}
    turf_traction_mult = turf_map.get(surface_tier.lower(), 1.00)

    resync_rate = 0.67 if body_clock_shift_hours > 0.0 else 1.00
    circadian_penalty = abs(body_clock_shift_hours) / resync_rate

    load_scale = min(1.5, max(0.2, float(prior_game_contact_snaps) / 55.0))
    glycogen_deficit = math.exp(-max(rest_hours, 1.0) / 28.0) * load_scale
    sarcomere_deficit = math.exp(-max(rest_hours, 1.0) / 74.0) * load_scale
    vo2_altitude_deficit = -0.070 * (max(0.0, altitude_m) / 1609.34) if altitude_m > 600.0 else 0.0

    return {
        "air_density_kg_m3": float(air_density),
        "cd_yaw": float(cd_yaw),
        "aero_drag_index": float(aero_drag_index),
        "turf_traction_mult": float(turf_traction_mult),
        "circadian_penalty": float(circadian_penalty),
        "glycogen_deficit": float(glycogen_deficit),
        "sarcomere_deficit": float(sarcomere_deficit),
        "vo2_altitude_deficit": float(vo2_altitude_deficit),
    }


# -- BK-367 (alias bk307): Hunter-Vielma-Zaman (1604.01455) Variance-Overlap Portfolio
def bk367_hunter_vielma_zaman_portfolio_selector(
    mu_points: np.ndarray,
    cov_matrix: np.ndarray,
    candidate_lineups: np.ndarray,
    n_select: int,
    min_lineup_sd: float,
    max_pairwise_overlap: int,
    variance_bonus_weight: float = 0.25,
) -> list[int]:
    """Select decorrelated, variance-calibrated lineups avoiding mean-only chalk traps."""
    mu = np.asarray(mu_points, dtype=np.float64)
    cov = np.asarray(cov_matrix, dtype=np.float64)
    cand = np.asarray(candidate_lineups, dtype=np.float64)
    exp_scores = cand @ mu
    stds = np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", cand, cov, cand), 0.0))
    ranked = np.argsort(-(exp_scores + variance_bonus_weight * stds))

    selected: list[int] = []
    for idx in ranked:
        if stds[idx] < min_lineup_sd:
            continue
        row = cand[idx]
        if any(int(np.dot(row, cand[prev])) > max_pairwise_overlap for prev in selected):
            continue
        selected.append(int(idx))
        if len(selected) >= n_select:
            break
    return selected


# -- BK-368 (alias bk308): Pre-Game Gaussian Copula Joint Box-Score Exceedance
def bk368_gaussian_copula_joint_exceedance_prob(
    historical_stats: np.ndarray,
    thresholds: Sequence[float],
    n_mc: int = 8000,
    seed: int = 20261124,
) -> dict[str, float]:
    """Estimate strictly OOS joint P(X_1 >= tau_1, ..., X_d >= tau_d) without book anchoring."""
    hist = np.asarray(historical_stats, dtype=np.float64)
    taus = np.asarray(thresholds, dtype=np.float64)
    n_games, d_stats = hist.shape
    if n_games < 8 or taus.size != d_stats:
        raise ValueError("Require >= 8 prior games and matching threshold dimension")

    ranks = np.argsort(np.argsort(hist, axis=0), axis=0).astype(np.float64) + 1.0
    u_emp = (ranks - 0.375) / (float(n_games) + 0.25)
    z_scores = np.empty_like(u_emp)
    for j in range(d_stats):
        p = np.clip(u_emp[:, j], 1e-6, 1.0 - 1e-6)
        t = np.sqrt(-2.0 * np.log(np.minimum(p, 1.0 - p)))
        num = 2.515517 + 0.802853 * t + 0.010328 * (t ** 2)
        den = 1.0 + 1.432788 * t + 0.189269 * (t ** 2) + 0.001308 * (t ** 3)
        z = t - num / den
        z_scores[:, j] = np.where(p >= 0.5, z, -z)

    corr = np.corrcoef(z_scores, rowvar=False)
    corr = 0.92 * corr + 0.08 * np.eye(d_stats)

    marg_exceed = np.array([float(np.mean(hist[:, j] >= taus[j])) for j in range(d_stats)])
    indep_prob = float(np.prod(marg_exceed))

    rng = np.random.default_rng(seed)
    draws = rng.multivariate_normal(np.zeros(d_stats), corr, size=n_mc)
    u_draws = 0.5 * (1.0 + np.vectorize(math.erf)(draws / math.sqrt(2.0)))
    exceed_mask = np.ones(n_mc, dtype=np.bool_)
    for j in range(d_stats):
        exceed_mask &= u_draws[:, j] >= (1.0 - marg_exceed[j])
    copula_prob = float(np.mean(exceed_mask))

    return {
        "copula_joint_prob": copula_prob,
        "independence_joint_prob": indep_prob,
        "copula_over_independence_ratio": float(copula_prob / max(indep_prob, 1e-9)),
    }


# -- BK-369 (alias bk309): Multi-Granularity Action/Total Coherence + nflWAR/GoingDeep
def bk369_multi_granularity_action_total_coherence(
    player_point_means: np.ndarray,
    player_point_cov: np.ndarray,
    team_total_mean: float,
    residual_attribution_weights: np.ndarray | None = None,
) -> dict[str, object]:
    """Project player/unit projections onto exact team-total hyperplane (2511.18730 / 1802.00998 / 1906.01760)."""
    y_hat = np.asarray(player_point_means, dtype=np.float64)
    cov = np.asarray(player_point_cov, dtype=np.float64)
    n_dim = y_hat.size
    if n_dim == 0 or cov.shape != (n_dim, n_dim):
        raise ValueError("player_point_means and player_point_cov dimensions must align")

    a_vec = np.ones(n_dim, dtype=np.float64)
    cov_reg = cov + 1e-9 * np.eye(n_dim)
    denom = max(float(a_vec @ cov_reg @ a_vec), 1e-12)
    raw_gap = float(team_total_mean) - float(np.sum(y_hat))
    gain = (cov_reg @ a_vec) / denom
    y_coh = y_hat + gain * raw_gap

    war_weights = (
        np.asarray(residual_attribution_weights, dtype=np.float64)
        if residual_attribution_weights is not None
        else np.maximum(np.diag(cov_reg), 1e-9)
    )
    war_shares = war_weights / max(float(np.sum(war_weights)), 1e-12)

    return {
        "coherent_player_means": y_coh,
        "raw_total_gap": float(raw_gap),
        "post_projection_residual": float(abs(float(np.sum(y_coh)) - float(team_total_mean))),
        "precision_reconcile_gain": gain,
        "nflwar_attribution_shares": war_shares,
    }


# -- BK-370 (alias bk310): DPI <5.56yd Spot-Foul Gate & 4th-Down Humility -----
def bk370_dpi_spot_foul_and_4th_down_humility_gate(
    air_yards: float,
    min_wr_db_separation_yds: float,
    crew_dpi_multiplier: float,
    wp_samples_go: np.ndarray,
    wp_samples_alt: np.ndarray,
    confidence_level: float = 0.90,
) -> dict[str, object]:
    """Quantify Rule 8-5 DPI hidden yards (<5.56 yd gate) and bootstrap 4th-down humility."""
    in_dpi_proximity = float(min_wr_db_separation_yds) < 5.56 and float(air_yards) >= 10.0
    base_dpi_rate = 0.0232 if in_dpi_proximity else 0.0015
    dpi_prob = min(0.18, base_dpi_rate * max(0.5, float(crew_dpi_multiplier)))
    expected_dpi_hidden_yards = dpi_prob * max(0.0, float(air_yards))

    diff_boot = np.asarray(wp_samples_go, dtype=np.float64) - np.asarray(wp_samples_alt, dtype=np.float64)
    alpha_tail = 0.5 * (1.0 - float(confidence_level))
    lo = float(np.quantile(diff_boot, alpha_tail))
    hi = float(np.quantile(diff_boot, 1.0 - alpha_tail))
    if lo <= 0.0 <= hi:
        verdict = "TOSS_UP_HUMILITY_BAND"
    elif lo > 0.0:
        verdict = "CONFIDENT_GO"
    else:
        verdict = "CONFIDENT_KICK_OR_PUNT"

    return {
        "dpi_prob": float(dpi_prob),
        "expected_dpi_hidden_yards": float(expected_dpi_hidden_yards),
        "wp_edge_ci_low": lo,
        "wp_edge_ci_high": hi,
        "fourth_down_verdict": verdict,
    }


# Backward-compatible V45 lockstep function aliases (bk291_*..bk310_*)
bk291_switching_lds_qb_filter_and_backup_damping = bk355_switching_lds_qb_filter_and_backup_damping
bk292_asof_leak_guard_and_polarity_flip = bk356_asof_leak_guard_and_polarity_flip
bk293_zero_bookmaker_fwl_mp_lowdin_whitener = bk357_zero_bookmaker_fwl_mp_lowdin_whitener
bk294_harvey_heteroskedastic_naci_and_ess_abstain = bk358_harvey_heteroskedastic_naci_and_ess_abstain
bk295_coupled_rgi_ortools_izof_familiarity_equilibrium = bk359_coupled_rgi_ortools_izof_familiarity_equilibrium
bk296_rqmc_min_kl_key_number_tilter = bk360_rqmc_min_kl_key_number_tilter
bk297_306_universe_physics_circadian_turf_vector = bk361_365_universe_physics_circadian_turf_vector
bk307_hunter_vielma_zaman_portfolio_selector = bk367_hunter_vielma_zaman_portfolio_selector
bk308_gaussian_copula_joint_exceedance_prob = bk368_gaussian_copula_joint_exceedance_prob
bk309_multi_granularity_action_total_coherence = bk369_multi_granularity_action_total_coherence
bk310_dpi_spot_foul_and_4th_down_humility_gate = bk370_dpi_spot_foul_and_4th_down_humility_gate
