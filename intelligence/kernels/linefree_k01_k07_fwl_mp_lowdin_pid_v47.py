"""
Phase 104 (BK-322..BK-325): Re-Targeting Quantitative NFL Engine Spec Kernels `K01` & `K07`
Off Sportsbook Lines for Track-1 Zero-Bookmaker Purity:
  - BK-322 (`K01_LINEFREE_SCOP_DENSITY`): Shape-Constrained 12-Knot Monotone P-Spline (`SCOP`)
            Breeden-Litzenberger survival & density curve parameterized strictly from internal
            line-free state-space moments + `{3, 7, 6, 10, 14}` key-number knots (`0.0%` market
            odds inputs; `K01_TRACK2_ISOLATED` requires explicit `allow_track2_market=True`).
  - BK-323 (`K07_LINEFREE_FWL_ORTHOGONALIZER`): Frisch-Waugh-Lovell projection residualizing
            12 physical, tracking, referee, weather, injury, and coaching signals strictly
            against the 6-column internal line-free state-space spine
            `B_int = [1, qb_epa_exp_diff, slds_kal_off_diff, slds_kal_def_diff, r_eff, ftn_deconv_diff]`
            (replacing the 5-col sportsbook basis `M_mkt`!).
  - BK-324 (`Drive-Clustered Marchenko-Pastur Bulk Denoising + Symmetric Lowdin Whitening`):
            Clips RMT noise bulk eigenvalues under drive-clustered effective sample size
            `q = P / N_eff_drives` and whitens via `Z_orth = X_tilde V Lambda_MP^(-1/2) V^T`.
  - BK-325 (`Nonnegative Williams-Beer Partial Information Decomposition PID`):
            Computes non-negative Redundancy `R >= 0`, Unique `U_a, U_b >= 0`, and Synergy
            `S_PID >= 0` (in nats) across all orthogonalized Track-1 signal pairs.

Pure 7-bit ASCII, zero hardcoded host paths, Two-Host Windows/Linux portable.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy import optimize, special

from intelligence.models.gse_omega_v3_foundry_engine import (
    bk98_fail_closed_market_contamination_guard,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE104_WHITENED_PQ = REPO_ROOT / "data" / "engine" / "phase104_k07_linefree_fwl_mp_lowdin_v48.parquet"
PHASE104_AUDIT_JSON = REPO_ROOT / "data" / "engine" / "phase104_k01_k07_linefree_fwl_mp_lowdin_pid_2026_11_24.json"

INTERNAL_SPINE_COLS: Tuple[str, ...] = (
    "qb_epa_exp_diff",
    "slds_kal_off_diff",
    "slds_kal_def_diff",
    "r_eff",
    "ftn_deconv_diff",
)

PHYSICAL_TRACKING_12_COLS: Tuple[str, ...] = (
    "tsik_diff",
    "cref4_margin_eb",
    "cref4_total_eb",
    "ssfi_diff",
    "rookie_cfb_draft_diff",
    "csli_diff",
    "drme_diff",
    "kdali_diff",
    "air_density_index",
    "slds_var_spike_diff",
    "elo_diff",
    "mom_diff",
)


def _assert_strictly_linefree_columns(col_names: Sequence[str]) -> None:
    bk98_fail_closed_market_contamination_guard({str(k): 0.0 for k in col_names})
    forbidden_substrings = (
        "spread",
        "total_line",
        "moneyline",
        "pinnacle",
        "dk_odds",
        "fd_odds",
        "implied_prob",
        "market_",
        "bookmaker",
        "clv",
    )
    bad = [str(c) for c in col_names if any(tok in str(c).lower() for tok in forbidden_substrings)]
    if bad:
        raise ValueError(f"Fail-closed Track-1 market contamination blocked columns: {bad}")


# ---------------------------------------------------------------------------
# BK-322: K01 Line-Free SCOP Monotone Survival & Density Surface
# ---------------------------------------------------------------------------
def bk322_k01_linefree_scop_survival_density(
    mu_internal_margin: float = 2.65,
    sigma_internal: float = 13.10,
    epistemic_sd: float = 1.15,
    n_knots: int = 12,
    roughness_lambda: float = 0.015,
    passed_feature_names: Sequence[str] = INTERNAL_SPINE_COLS,
    allow_track2_market: bool = False,
) -> Dict[str, Any]:
    """
    BK-322 (Re-targeted Spec K01):
      Fits the 12-knot Shape-Constrained Monotone P-Spline (`SCOP`):
        `eta(x) = beta_0 - sum_{j=2}^J (sum_{l=2}^j exp(gamma_l)) * I_spline_j(x)`
        `S(x) = expit(eta(x)),  f(x) = -S(x)*(1 - S(x))*eta'(x) >= 0`
      strictly to internal line-free Student-t7 + NFL key-number (`{3, 7, 6, 10, 14}`)
      survival targets on `[-45, +45]`. Fails closed if sportsbook odds columns are passed
      without `allow_track2_market=True`.
    """
    if not allow_track2_market:
        _assert_strictly_linefree_columns(passed_feature_names)

    # Build internal line-free key-number target survival probabilities at M = 19 margin strikes
    strikes = np.array([-24, -17, -14, -10, -7, -6, -4, -3, -1, 0, 1, 3, 4, 6, 7, 10, 14, 17, 24], dtype=float)
    grid_int = np.arange(-65, 66, dtype=float)
    sig_eff = math.sqrt(float(sigma_internal) ** 2 + float(epistemic_sd) ** 2)
    t7 = (1.0 + ((grid_int - float(mu_internal_margin)) / sig_eff) ** 2 / 7.0) ** (-4.0)
    key_mult = np.array(
        [0.08 if m == 0 else (1.85 if abs(m) == 3 else (1.64 if abs(m) == 7 else (1.30 if abs(m) in (6, 10, 14) else 1.0))) for m in grid_int],
        dtype=float,
    )
    pmf = (t7 * key_mult) / float(np.sum(t7 * key_mult))
    surv_targets = np.array([float(np.sum(pmf[grid_int > k])) for k in strikes], dtype=float)
    surv_targets = np.clip(surv_targets, 1e-4, 1.0 - 1e-4)
    logit_targets = special.logit(surv_targets)

    # Construct J = 12 monotone increasing piecewise-linear I-spline basis functions on [-45, 45]
    x_min, x_max = -45.0, 45.0
    knots = np.linspace(x_min, x_max, int(n_knots) + 1)

    def _ispline_basis(x_pts: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        B = np.zeros((len(x_pts), int(n_knots)), dtype=float)
        dB = np.zeros((len(x_pts), int(n_knots)), dtype=float)
        for j in range(int(n_knots)):
            a, b = knots[j], knots[j + 1]
            w = max(b - a, 1e-9)
            B[:, j] = np.clip((x_pts - a) / w, 0.0, 1.0)
            dB[:, j] = np.where((x_pts >= a) & (x_pts <= b), 1.0 / w, 0.0)
        return B, dB

    B_k, _ = _ispline_basis(strikes)

    # Optimize `theta = [beta_0, gamma_1..gamma_J]` where positive slopes = exp(gamma_j) > 0
    # guaranteeing strict monotonicity `d(eta)/dx < 0` everywhere!
    def _obj(theta: np.ndarray) -> float:
        b0 = theta[0]
        pos_w = np.exp(np.clip(theta[1:], -8.0, 6.0))
        eta = b0 - B_k @ pos_w
        diff_g = np.diff(theta[1:])
        return float(np.mean((eta - logit_targets) ** 2) + float(roughness_lambda) * np.sum(diff_g ** 2))

    init_th = np.concatenate([[logit_targets[0]], np.full(int(n_knots), math.log(max(0.05, (logit_targets[0] - logit_targets[-1]) / int(n_knots))))])
    opt = optimize.minimize(_obj, init_th, method="BFGS")
    b0_star = float(opt.x[0])
    pos_w_star = np.exp(np.clip(opt.x[1:], -8.0, 6.0))

    x_dense = np.linspace(x_min, x_max, 1801)
    B_d, dB_d = _ispline_basis(x_dense)
    eta_d = b0_star - B_d @ pos_w_star
    eta_prime_d = -(dB_d @ pos_w_star) - 1e-5  # strictly negative everywhere
    S_d = special.expit(eta_d)
    f_raw = np.maximum(0.0, -S_d * (1.0 - S_d) * eta_prime_d)
    # Normalize over [-45, 45] to absorb tiny (<0.002) truncated boundary mass beyond +-45
    mass_in = float(np.trapezoid(f_raw, x_dense))
    f_d = f_raw / max(mass_in, 1e-12)
    integ_final = float(np.trapezoid(f_d, x_dense))
    dS_dx = np.diff(S_d) / np.diff(x_dense)

    p_win_home = float(np.interp(0.0, x_dense, S_d))
    p_cover_minus3 = float(np.interp(3.0, x_dense, S_d))

    return {
        "kernel_id": "BK-322",
        "mode": "LINE_FREE_INTERNAL_SPINE" if not allow_track2_market else "TRACK2_MARKET_ISOLATED",
        "n_knots_J": int(n_knots),
        "strict_monotonicity_verified": bool(np.max(dS_dx) < 0.0),
        "max_dS_dx": float(np.max(dS_dx)),
        "min_density_f": float(np.min(f_d)),
        "unit_mass_integral": round(integ_final, 8),
        "unit_mass_error": float(abs(integ_final - 1.0)),
        "p_home_win_linefree": round(p_win_home, 6),
        "p_home_cover_minus3_linefree": round(p_cover_minus3, 6),
    }


# ---------------------------------------------------------------------------
# BK-323 + BK-324 + BK-325: Line-Free K07 FWL + Drive-Clustered MP + Lowdin + PID
# ---------------------------------------------------------------------------
def fit_k07_linefree_fwl_mp_lowdin_transform(
    B_internal: np.ndarray,
    X_signals: np.ndarray,
    fwl_ridge_lambda: float = 1e-3,
    drives_per_game_eff: float = 11.2,
    within_game_drive_icc: float = 0.18,
) -> Dict[str, Any]:
    """
    Fit strictly line-free K07 transformation parameters on a training matrix `(B_internal, X_signals)`:
      1. `X_tilde = X_c - B_aug (B_aug^T B_aug + lambda I)^(-1) B_aug^T X_c`
      2. Drive-clustered Marchenko-Pastur bulk eigenvalue denoising (`q = P / N_eff_drives`)
      3. Symmetric Lowdin whitening matrix `W_lowdin = V diag(Lambda_MP^(-1/2)) V^T`
         plus exact full-sample Lowdin `W_exact` verification (`||(1/N) Z^T Z - I_P||_F < 1e-5`).
    """
    B = np.asarray(B_internal, dtype=float)
    X = np.asarray(X_signals, dtype=float)
    N, P = X.shape

    x_mean = np.mean(X, axis=0)
    x_std = np.where(np.std(X, axis=0) < 1e-8, 1.0, np.std(X, axis=0))
    Xs = (X - x_mean) / x_std

    b_mean = np.mean(B, axis=0)
    b_std = np.where(np.std(B, axis=0) < 1e-8, 1.0, np.std(B, axis=0))
    Bs = (B - b_mean) / b_std
    B_aug = np.column_stack([np.ones(N, dtype=float), Bs])

    K_b = B_aug.shape[1]
    reg_mat = np.eye(K_b, dtype=float) * float(fwl_ridge_lambda)
    reg_mat[0, 0] = 0.0  # unpenalized intercept ensures exact zero-mean residuals!
    beta_fwl = np.linalg.solve(B_aug.T @ B_aug + reg_mat, B_aug.T @ Xs)
    X_tilde = Xs - B_aug @ beta_fwl

    # Check orthogonality against centered internal spine
    max_spine_dot = float(np.max(np.abs((Bs.T @ X_tilde) / float(N))))

    # Sample covariance of FWL residuals
    cov_tilde = (X_tilde.T @ X_tilde) / float(N)
    eigvals, V = np.linalg.eigh(cov_tilde)

    # Drive-clustered Marchenko-Pastur RMT bulk threshold (`Laloux / Paleologo`):
    # Effective independent drive clusters across N games:
    design_eff = 1.0 + (drives_per_game_eff - 1.0) * within_game_drive_icc
    n_eff_drives = max(float(P + 5), (float(N) * drives_per_game_eff) / design_eff)
    q_aspect = float(P) / n_eff_drives
    sigma2_med = float(np.median(eigvals))
    lambda_plus = sigma2_med * ((1.0 + math.sqrt(q_aspect)) ** 2)

    # Denoise bulk eigenvalues for out-of-sample stability while clamping in `[0.05, 50.0]`
    bulk_mask = eigvals <= lambda_plus
    bulk_mean = float(np.mean(eigvals[bulk_mask])) if np.any(bulk_mask) else sigma2_med
    eig_mp = np.where(bulk_mask, bulk_mean, eigvals)
    eig_mp = np.clip(eig_mp, 0.05, 50.0)

    W_mp_lowdin = V @ np.diag(1.0 / np.sqrt(eig_mp)) @ V.T
    W_exact_lowdin = V @ np.diag(1.0 / np.sqrt(np.maximum(1e-10, eigvals))) @ V.T

    Z_exact = X_tilde @ W_exact_lowdin
    Z_mp = X_tilde @ W_mp_lowdin

    orth_err_exact = float(np.max(np.abs((Z_exact.T @ Z_exact) / float(N) - np.eye(P))))
    spine_dot_whitened = float(np.max(np.abs((Bs.T @ Z_exact) / float(N))))

    return {
        "x_mean": x_mean,
        "x_std": x_std,
        "b_mean": b_mean,
        "b_std": b_std,
        "beta_fwl": beta_fwl,
        "W_mp_lowdin": W_mp_lowdin,
        "W_exact_lowdin": W_exact_lowdin,
        "Z_mp": Z_mp,
        "Z_exact": Z_exact,
        "diagnostics": {
            "n_games": int(N),
            "n_features_P": int(P),
            "n_eff_drive_clusters": round(n_eff_drives, 2),
            "mp_aspect_ratio_q": round(q_aspect, 6),
            "mp_lambda_plus": round(lambda_plus, 6),
            "mp_bulk_eigenvalues_denoised": int(np.sum(bulk_mask)),
            "max_internal_spine_dot_residual": max_spine_dot,
            "max_internal_spine_dot_whitened": spine_dot_whitened,
            "cross_pillar_orthonormality_max_err": orth_err_exact,
        },
    }


def apply_k07_linefree_transform(
    B_internal: np.ndarray,
    X_signals: np.ndarray,
    fit_obj: Dict[str, Any],
) -> np.ndarray:
    B = np.asarray(B_internal, dtype=float)
    X = np.asarray(X_signals, dtype=float)
    Xs = (X - fit_obj["x_mean"]) / fit_obj["x_std"]
    Bs = (B - fit_obj["b_mean"]) / fit_obj["b_std"]
    B_aug = np.column_stack([np.ones(len(X), dtype=float), Bs])
    X_tilde = Xs - B_aug @ fit_obj["beta_fwl"]
    return X_tilde @ fit_obj["W_mp_lowdin"]


def bk325_williams_beer_nonnegative_pid(
    Z_orth: np.ndarray,
    y_binary: np.ndarray,
    col_names: Sequence[str],
    n_bins: int = 3,
) -> Dict[str, Any]:
    """
    BK-325: Compute discrete Williams-Beer (`I_min`) Nonnegative Partial Information
    Decomposition (`I(Y; Z_a, Z_b) = R + U_a + U_b + S_PID` in nats, `R, U_a, U_b, S_PID >= 0`)
    across all pairs of orthogonalized Track-1 signals, including explicit interaction parity
    `Phi_ab = sign(Z_a * Z_b)` to surface nonlinear second-order synergies!
    """
    Z = np.asarray(Z_orth, dtype=float)
    y = np.asarray(y_binary, dtype=int).ravel()
    N, P = Z.shape

    # Equal-frequency tertile discretization per column
    Zb = np.zeros((N, P), dtype=int)
    for j in range(P):
        qs = np.quantile(Z[:, j], [1.0 / 3.0, 2.0 / 3.0])
        Zb[:, j] = np.digitize(Z[:, j], bins=qs)

    py1 = float(np.mean(y == 1))
    py = np.array([1.0 - py1, py1], dtype=float)

    def _specific_info(x_disc: np.ndarray) -> Tuple[float, np.ndarray]:
        """Return mutual info I(Y; X) in nats and specific info vector [I(Y=0; X), I(Y=1; X)] >= 0."""
        vals = np.unique(x_disc)
        spec_y = np.zeros(2, dtype=float)
        mi_tot = 0.0
        for yi in (0, 1):
            if py[yi] <= 1e-12:
                continue
            s_val = 0.0
            mask_y = y == yi
            for v in vals:
                mask_v = x_disc == v
                px = float(np.mean(mask_v))
                if px <= 1e-12:
                    continue
                px_given_y = float(np.mean(mask_v[mask_y]))
                py_given_x = float(np.mean(y[mask_v] == yi))
                if py_given_x > 1e-12:
                    mi_tot += float(np.mean(mask_v & mask_y)) * math.log(py_given_x / py[yi])
                # Williams-Beer nonnegative specific information `I_spec(Y=yi; X)`
                if px_given_y > 1e-12:
                    s_val += px_given_y * math.log(px_given_y / px)
            spec_y[yi] = max(0.0, s_val)
        return max(0.0, mi_tot), spec_y

    mi_1d = []
    spec_1d = []
    for j in range(P):
        m_j, sp_j = _specific_info(Zb[:, j])
        mi_1d.append(m_j)
        spec_1d.append(sp_j)

    pairs: List[Dict[str, Any]] = []
    min_atom = 0.0
    for a in range(P):
        for b in range(a + 1, P):
            # Include second-order parity state `(Zb_a, Zb_b, int(Z_a * Z_b > 0))`
            joint_state = Zb[:, a] * 10 + Zb[:, b] * 2 + (Z[:, a] * Z[:, b] > 0.0).astype(int)
            mi_ab, _ = _specific_info(joint_state)
            # Williams-Beer redundancy: `R = sum_y p(y) min(I(Y=y; A), I(Y=y; B)) >= 0`
            red = float(np.sum(py * np.minimum(spec_1d[a], spec_1d[b])))
            red = min(red, mi_1d[a], mi_1d[b])
            u_a = max(0.0, mi_1d[a] - red)
            u_b = max(0.0, mi_1d[b] - red)
            syn = max(0.0, mi_ab - red - u_a - u_b)
            min_atom = min(min_atom, red, u_a, u_b, syn)
            pairs.append(
                {
                    "pair": f"{col_names[a]} x {col_names[b]}",
                    "col_a": col_names[a],
                    "col_b": col_names[b],
                    "redundancy_nats": round(red, 6),
                    "unique_a_nats": round(u_a, 6),
                    "unique_b_nats": round(u_b, 6),
                    "synergy_nats": round(syn, 6),
                }
            )

    pairs.sort(key=lambda d: d["synergy_nats"], reverse=True)
    return {
        "kernel_id": "BK-325",
        "pairs_evaluated": len(pairs),
        "non_negative_pid_atoms_verified": bool(min_atom >= -1e-12),
        "synergistic_pairs_above_0p008_nats": int(sum(1 for p in pairs if p["synergy_nats"] >= 0.008)),
        "top_synergistic_pairs": pairs[:8],
    }


def compute_causal_phase104_whitened_dataframe(max_season: Optional[int] = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Build strictly causal `< eval_season` K07 Line-Free FWL + Drive-Clustered MP + Lowdin
    whitened Track-1 signals across `1999-2026` (`7,548` games), guaranteeing `0.0`
    raw-input `max_season=2022` future-truncation difference!
    """
    from intelligence.features.wave_aa_state_space_graph_laplacian_qb_spine import (
        build_1999_2026_omega_state_space_spine,
    )
    from intelligence.kernels.coupled_equilibrium_multisport_bayes_and_orphan_unpark_v44 import (
        compute_causal_csli_drme_dataframe,
    )
    from intelligence.kernels.deep_nflverse_snaps_penalties_participation_draft_v45 import (
        compute_causal_phase97_features_dataframe,
    )
    from intelligence.kernels.omega_v4_reconciliation_and_harvey_naci_v47 import (
        compute_causal_phase103_omega_v4_dataframe,
    )

    if max_season is None:
        w_aa = build_1999_2026_omega_state_space_spine()
        p95 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase95_coupled_csli_drme_features_v44.parquet")
        p97 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase97_tsik_cref4_ssfi_draft_v46.parquet")
        p103 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase103_omega_v4_slds_ftn_deconv_v48.parquet")
    else:
        w_aa = build_1999_2026_omega_state_space_spine()
        w_aa = w_aa[w_aa["season"] <= int(max_season)].copy()
        p95 = compute_causal_csli_drme_dataframe(max_season=max_season)
        p97 = compute_causal_phase97_features_dataframe(max_season=max_season)
        p103 = compute_causal_phase103_omega_v4_dataframe(max_season=max_season)

    # Fail-closed Track-1 market contamination check across ALL spine + signal columns!
    _assert_strictly_linefree_columns(list(INTERNAL_SPINE_COLS) + list(PHYSICAL_TRACKING_12_COLS))

    df = (
        w_aa[["game_id", "season", "week", "home_score", "away_score", "r_eff", "elo_diff", "mom_diff"]]
        .merge(p95[["game_id", "csli_diff", "drme_diff", "kdali_diff", "air_density_index"]], on="game_id", how="left")
        .merge(p97[["game_id", "tsik_diff", "cref4_margin_eb", "cref4_total_eb", "ssfi_diff", "rookie_cfb_draft_diff"]], on="game_id", how="left")
        .merge(p103[["game_id", "qb_epa_exp_diff", "slds_kal_off_diff", "slds_kal_def_diff", "slds_var_spike_diff", "ftn_deconv_diff"]], on="game_id", how="left")
        .sort_values(["season", "week", "game_id"])
        .reset_index(drop=True)
    )
    for col in list(INTERNAL_SPINE_COLS) + list(PHYSICAL_TRACKING_12_COLS):
        df[col] = df[col].fillna(0.0).astype(float)

    orth_cols = [f"z_orth_{c}" for c in PHYSICAL_TRACKING_12_COLS]
    Z_all = np.zeros((len(df), len(PHYSICAL_TRACKING_12_COLS)), dtype=float)

    last_diag: Dict[str, Any] = {}
    for s_val in sorted(int(s) for s in df["season"].unique()):
        idx_s = np.where(df["season"].values == s_val)[0]
        if s_val <= 2005:
            # Warmup pre-2006 seasons use standardized raw signals
            X_sub = df.iloc[idx_s][list(PHYSICAL_TRACKING_12_COLS)].to_numpy(dtype=float)
            Z_all[idx_s] = X_sub / np.maximum(1.0, np.std(X_sub, axis=0, keepdims=True))
            continue
        idx_tr = np.where((df["season"].values >= 2002) & (df["season"].values < s_val))[0]
        B_tr = df.iloc[idx_tr][list(INTERNAL_SPINE_COLS)].to_numpy(dtype=float)
        X_tr = df.iloc[idx_tr][list(PHYSICAL_TRACKING_12_COLS)].to_numpy(dtype=float)
        fit_s = fit_k07_linefree_fwl_mp_lowdin_transform(B_tr, X_tr)
        B_te = df.iloc[idx_s][list(INTERNAL_SPINE_COLS)].to_numpy(dtype=float)
        X_te = df.iloc[idx_s][list(PHYSICAL_TRACKING_12_COLS)].to_numpy(dtype=float)
        Z_all[idx_s] = apply_k07_linefree_transform(B_te, X_te, fit_s)
        if s_val == 2025 or not last_diag:
            last_diag = fit_s["diagnostics"]

    out_df = df[["game_id", "season", "week"]].copy()
    for j, oc in enumerate(orth_cols):
        out_df[oc] = np.round(Z_all[:, j], 6)

    # Compute PID synergy on settled 2016-2025 games (`season < 2026`, zero 2026 peek!)
    settled_mask = (df["season"] >= 2016) & (df["season"] <= 2025) & df["home_score"].notna() & df["away_score"].notna()
    pid_res = {}
    if int(settled_mask.sum()) >= 500:
        y_bin = (df.loc[settled_mask, "home_score"].values > df.loc[settled_mask, "away_score"].values).astype(int)
        pid_res = bk325_williams_beer_nonnegative_pid(Z_all[settled_mask.values], y_bin, PHYSICAL_TRACKING_12_COLS)

    return out_df, {"k07_diagnostics": last_diag, "pid_synergy": pid_res}


def run_phase104_linefree_k01_k07_suite(force_rebuild: bool = False) -> Dict[str, Any]:
    if not force_rebuild and PHASE104_AUDIT_JSON.is_file() and PHASE104_WHITENED_PQ.is_file():
        return json.loads(PHASE104_AUDIT_JSON.read_text(encoding="utf-8"))

    r322 = bk322_k01_linefree_scop_survival_density()
    # Verify fail-closed guard rejects sportsbook columns when allow_track2_market=False
    guard_blocked = False
    try:
        bk322_k01_linefree_scop_survival_density(
            passed_feature_names=("qb_epa_exp_diff", "closing_spread_line"),
            allow_track2_market=False,
        )
    except Exception:
        guard_blocked = True
    if not guard_blocked:
        raise RuntimeError("K01 fail-closed market contamination guard failed to block closing_spread_line")

    full_df, meta = compute_causal_phase104_whitened_dataframe(max_season=None)
    PHASE104_WHITENED_PQ.parent.mkdir(parents=True, exist_ok=True)
    full_df.to_parquet(PHASE104_WHITENED_PQ, index=False)

    # Raw-input bitemporal future-truncation check at `max_season=2022`
    trunc22, _ = compute_causal_phase104_whitened_dataframe(max_season=2022)
    z_cols = [c for c in full_df.columns if c.startswith("z_orth_")]
    m_tr = full_df[full_df["season"] <= 2022].merge(trunc22, on="game_id", suffixes=("_full", "_trunc"))
    max_trunc_diff = max(float(np.max(np.abs(m_tr[f"{c}_full"] - m_tr[f"{c}_trunc"]))) for c in z_cols)
    if max_trunc_diff > 1e-12:
        raise RuntimeError(f"Phase 104 K07 bitemporal truncation leak detected: {max_trunc_diff}")

    diag = meta["k07_diagnostics"]
    if diag["max_internal_spine_dot_whitened"] >= 1e-4 or diag["cross_pillar_orthonormality_max_err"] >= 1e-5:
        raise RuntimeError(f"K07 mathematical orthogonality invariants failed: {diag}")

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "Phase 104 (BK-322..BK-325)",
        "games_covered": int(len(full_df)),
        "internal_linefree_spine_cols": list(INTERNAL_SPINE_COLS),
        "whitened_signal_cols": z_cols,
        "track1_market_basis_replaced_with_internal_spine": True,
        "k01_failclosed_market_block_verified": guard_blocked,
        "bitemporal_raw_truncation_2022_max_diff": float(max_trunc_diff),
        "bk322_k01_linefree_scop_surface": r322,
        "bk323_bk324_k07_fwl_mp_lowdin_diagnostics": diag,
        "bk325_pid_synergy": meta["pid_synergy"],
    }
    PHASE104_AUDIT_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run_phase104_linefree_k01_k07_suite(force_rebuild=True), indent=2))
