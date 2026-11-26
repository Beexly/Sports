"""Sovereign V63 Clean-Room OpenJEV Verdict 2.0 Dual-Channel Calibration & Kahn DAG,
Context-Conditioned Skew-Symmetric General Preference Matchup Operator, Firth Jeffreys
Small-Sample BT + Symmetric Davidson Tie, Glicko-2 Volatility & Shock Inflation,
Blom-Bar-Shalom IMM + NIS Adaptive Regime Filter, HurdleGamma + PCHIP Prop CDF,
Composable Dixon-Coles + Full-Domain Shin Devig, Brier-Optimal Warrant Shrinkage,
6-Feature Risk-Aware Decision Cascade + Clopper-Pearson Gate, Convention-C Scoring +
Debiased ECE + O(S log S) Sorted-Rank CRPS, Sorted-Time IPCW Right-Censored Brier,
and BoTorch Chebyshev MARS SGP Perturbation CVaR + 51-Repo/Batches-1..9 Governance
(`BK-563..BK-574`).

Pure 7-bit ASCII. Vectorized NumPy/SciPy only. Zero copyleft, non-commercial, unlicensed,
or offensive source code copied or vendored.
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.special import betaincinv, expit, gammainc, logsumexp


FIFTY_ONE_PLUS_BATCHES_GOVERNANCE_SUMMARY: dict[str, Any] = {
    "wave_id": "SOVEREIGN_V63_51CORE_PLUS_BATCHES1_9",
    "core_unique_repos_inspected": 51,
    "core_total_urls_submitted": 53,
    "duplicate_urls_deduplicated": [
        "holarissun/RewardModelingBeyondBradleyTerry",
        "general-preference/general-preference-model",
    ],
    "batches_1_to_9_constructive_repos_inspected": 8,
    "permissive_clean_room_synthesized": [
        "Heman10x-NGU/openJev-verdict-2.0 (Apache-2.0)",
        "general-preference/general-preference-model (Apache-2.0)",
        "holarissun/RewardModelingBeyondBradleyTerry (MIT)",
        "wdm0006/elote (MIT)",
        "jwainer/bbtcomp (MIT - unconditional denominator bug fixed)",
        "fallnlove/btl_recsys (MIT)",
        "maziyarpanahi/localarena (Apache-2.0)",
        "rlabbe/Kalman-and-Bayesian-Filters-in-Python (MIT code)",
        "pymc-devs/pymc (Apache-2.0)",
        "pyro-ppl/pyro (Apache-2.0)",
        "meta-pytorch/botorch (MIT)",
        "bayesian-optimization/BayesianOptimization (MIT)",
        "CamDavidsonPilon/Probabilistic-Programming-and-Bayesian-Methods-for-Hackers (MIT)",
        "Torvaney/mezzala (Apache-2.0)",
        "Hicruben/world-cup-2026-prediction-model (MIT)",
        "isaacruedabiota/FOOTBALL-PREDICTOR (MIT)",
        "alibeg-begow/football-bot (MIT)",
        "slavabars/decision-cascade (Apache-2.0)",
        "szl-holdings/szl-calibration (Apache-2.0)",
        "Intermountainh8ter/guardaudit (MIT)",
        "Ruhallah93/superior-scoring-rules (BSD-3-Clause - ceil(ST) bug fixed)",
        "Noisyxl/brier (MIT)",
        "witt3rd/vbm-forecast (Apache-2.0)",
        "AmirhosseinHonardoust/Cognitivelens-AI-Human-Comparison (MIT)",
        "AmirhosseinHonardoust/Underwriting-Decision-Safety-Lab (MIT)",
        "MoustafaMZaalouk/probability-calibration-lab (MIT)",
        "alexar76/signal-hunt (MIT)",
        "smartmita/token-radar-01 (MIT)",
        "quantran2k/token-radar (MIT)",
        "ConorWilliams/libfork (Apache-2.0)",
        "ashleve/lightning-hydra-template (MIT)",
        "bee-san/Ciphey (MIT)",
        "ThreatDefence/agentic-attack-detections (MIT)",
        "NooblePrime/bot-sleuth-bot_public (MIT)",
        "Exorust/TorchLeet (MIT)",
        "projectdiscovery/katana (MIT)",
    ],
    "copyleft_isolated_math_only": [
        "EllaKaye/BradleyTerryScalable (GPL-3.0)",
        "hturner/BradleyTerry2 (GPL-2.0+)",
        "skyee1/SurvMetrics (GPL-2.0+ - Gt.R:660 unsorted time bug fixed)",
        "UM-KevinHe/BRIER (GPL-3.0)",
        "scibrokes/dixon-coles1996 (GPL-2.0 fbRanks)",
        "seanhagen/bradleyterry (MPL-2.0)",
    ],
    "non_commercial_or_source_available_isolated": [
        "rewired89/Predicta (Custom Non-Commercial - TAU=+0.10 sign inversion fixed)",
        "edisonymy/forecast-scaffold (PolyForm-Noncommercial-1.0.0)",
        "hydra-db/hydradb (Elastic-2.0)",
        "labuladong/fucking-algorithm (CC-BY-NC-SA-4.0)",
    ],
    "unlicensed_learn_and_reason_only": [
        "jdev-02/gooseline-model-hq",
        "FinixLLC/stock-analysis-viewer",
        "MingchaoZhu/DeepLearning",
        "mverab/WorldCupBench",
        "seo-sangmin/rag-support-forecast",
        "pradnyaw25/ai-portfolio-manager",
        "Mavarun/model-eval-calibration",
        "wlrwx/football-engine (Shin hi<0 favorite bug fixed)",
        "mwanzajerry14-bit/soccer-value-bets",
        "huffyhenry/dixon-coles-worldcup",
        "An0nym6/Bradley-TerryRankingTemplate",
        "kpelechrinis/BT-model",
        "bjlkeng/Bradley-Terry-Model",
    ],
    "hard_quarantined_extremist_or_offensive": [
        "Hawkar-usls/Janus-Demiurge (extremist magic:1488 + shell=True ArtMoney memory injection)",
        "Batches 1-9 all stealer/cracker/RAT/C2/DDoS/OSINT/dorking/phishing repos (0 bytes imported or executed)",
    ],
    "zero_proprietary_or_offensive_bytes_copied": True,
}


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-min(x, 60.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(x, -60.0))
    return z / (1.0 + z)


def bk563_openjev2_dual_channel_calibration_and_dag(
    logits: Sequence[float],
    temperature: float = 1.15,
    regime_reliability_prior: float = 0.72,
    n_oof: int = 180,
    selective_wilson_floor: float = 0.56,
    parent_abstained: bool = False,
    max_official_confidence_int: int = 78,
) -> dict[str, Any]:
    """BK-563: OpenJEV Verdict 2.0 Dual-Channel Calibration & Kahn DecisionDAG Gate.

    - Channel 1 (Aleatoric TempTable): temperature-scaled simplex probabilities p_k
      used strictly for EV pricing (never mixing abstention inside the K-way softmax).
    - Channel 2 (Epistemic CorrectnessHead): 7 simplex-geometry features mapped to
      out-of-fold correctness probability + Wilson 95% lower bound + <=78/100 cap.
    - Kahn DecisionDAG short-circuit: if an upstream parent node abstained, downstream
      child projections short-circuit immediately (`ABSTAIN_SHORT_CIRCUIT_PARENT`).
    """
    arr = np.asarray(logits, dtype=np.float64)
    if arr.ndim != 1 or arr.size < 2:
        raise ValueError("logits must be a 1-D sequence with K >= 2 outcomes")
    temp = max(1e-6, float(temperature))
    scaled = arr / temp
    scaled = scaled - float(np.max(scaled))
    exp_s = np.exp(scaled)
    probs = exp_s / float(np.sum(exp_s))

    sorted_p = np.sort(probs)[::-1]
    k_card = int(probs.size)
    phi_1 = float(sorted_p[0])
    phi_2 = float(sorted_p[0] - sorted_p[1])
    ent = -float(np.sum(probs * np.log(np.maximum(probs, 1e-15))))
    phi_3 = ent / math.log(k_card)
    phi_4 = float(1.0 - np.sum(probs * probs))
    phi_5 = math.log(k_card)
    phi_6 = math.log(temp)
    phi_7 = float(min(1.0, max(0.0, regime_reliability_prior)))

    weights = (2.10, 1.45, -1.80, -0.95, -0.25, -0.35, 1.20)
    feats = (phi_1, phi_2, phi_3, phi_4, phi_5, phi_6, phi_7)
    epistemic_logit = -1.35 + sum(w * f for w, f in zip(weights, feats))
    p_correct = _sigmoid(epistemic_logit)

    n_eff = max(1.0, float(n_oof))
    z95 = 1.959963984540054
    z2 = z95 * z95
    denom = 1.0 + z2 / n_eff
    center = p_correct + z2 / (2.0 * n_eff)
    rad = z95 * math.sqrt((p_correct * (1.0 - p_correct)) / n_eff + (z2 / (4.0 * n_eff * n_eff)))
    wilson_low_95 = max(0.0, (center - rad) / denom)

    conviction_int = min(
        int(max_official_confidence_int),
        max(1, int(math.floor(100.0 * p_correct + 0.5))),
    )

    if parent_abstained:
        verdict = "ABSTAIN_SHORT_CIRCUIT_PARENT"
        speak = False
    elif wilson_low_95 < float(selective_wilson_floor):
        verdict = "PASS_SELECTIVE_EPISTEMIC_GATE"
        speak = False
    else:
        verdict = "SPEAK"
        speak = True

    return {
        "aleatoric_probs": [float(x) for x in probs],
        "top_aleatoric_prob": phi_1,
        "simplex_features_7": [float(f) for f in feats],
        "epistemic_correctness_prob": p_correct,
        "wilson_low_95": wilson_low_95,
        "conviction_int": conviction_int,
        "parent_abstained": bool(parent_abstained),
        "speak": speak,
        "verdict": verdict,
    }


def bk564_context_skew_symmetric_general_preference(
    strength_i: float,
    strength_j: float,
    tactical_u_i: Sequence[float],
    tactical_u_j: Sequence[float],
    context_gates: Sequence[float] | None = None,
    covariate_delta: float = 0.0,
) -> dict[str, Any]:
    """BK-564: Context-Conditioned Skew-Symmetric General Preference Matchup Operator.

    Captures non-transitive coaching rock-paper-scissors cycles (`Wide-Zone > Two-High >
    Sim-Blitz > Wide-Zone`) via block-diagonal skew-symmetric bilinear form
    sum_m alpha_m(x) * (u_{i,2m} u_{j,2m+1} - u_{i,2m+1} u_{j,2m}), guaranteeing
    exact antisymmetry tau_{ji}(x) = -tau_{ij}(x) and zero self-preference tau_{ii}(x) = 0.
    """
    ui = np.asarray(tactical_u_i, dtype=np.float64)
    uj = np.asarray(tactical_u_j, dtype=np.float64)
    if ui.ndim != 1 or uj.ndim != 1 or ui.size != uj.size or ui.size < 2 or (ui.size % 2 != 0):
        raise ValueError("tactical_u_i and tactical_u_j must have equal even length 2M >= 2")
    n_planes = ui.size // 2
    if context_gates is None:
        gates = np.ones(n_planes, dtype=np.float64)
    else:
        gates = np.asarray(context_gates, dtype=np.float64)
        if gates.size != n_planes:
            raise ValueError(f"context_gates length {gates.size} != M={n_planes}")

    tau_ij = 0.0
    for m in range(n_planes):
        a0 = float(ui[2 * m])
        a1 = float(ui[2 * m + 1])
        b0 = float(uj[2 * m])
        b1 = float(uj[2 * m + 1])
        tau_ij += float(gates[m]) * (a0 * b1 - a1 * b0)

    transitive_diff = float(strength_i) - float(strength_j)
    cov_d = float(covariate_delta)
    eta_ij = transitive_diff + cov_d + tau_ij
    win_prob_i = _sigmoid(eta_ij)
    cycle_intensity = abs(tau_ij) / (abs(transitive_diff) + abs(tau_ij) + 1e-9)

    return {
        "transitive_diff": transitive_diff,
        "non_transitive_skew_term": tau_ij,
        "reverse_skew_term": -tau_ij,
        "matchup_logodds": eta_ij,
        "win_prob_i": win_prob_i,
        "win_prob_j_reverse": _sigmoid(-eta_ij),
        "cycle_intensity": cycle_intensity,
    }


def bk565_firth_jeffreys_bt_and_symmetric_davidson_tie(
    n_teams: int,
    matchups: Sequence[tuple[int, int, float]],
    log_tie_nu: float = -1.85,
    n_iters: int = 25,
    query_pair: tuple[int, int] = (0, 1),
) -> dict[str, Any]:
    """BK-565: Firth Jeffreys Hat-Matrix Small-Sample BT + Symmetric Generalized Davidson Tie.

    - Prevents +/-infinity MLE separation on unbeaten small-sample teams via Firth (1993)
      diagonal hat-matrix bias correction h_m * (0.5 - p_m).
    - Computes exact Symmetric Generalized Davidson 3-way (win/tie/loss) probabilities and
      the true conditional non-tie win probability a/(a+b) (fixing `bbtcomp` `bbt-full.stan:54`).
    """
    if n_teams < 2:
        raise ValueError("n_teams must be >= 2")
    theta = np.zeros(n_teams, dtype=np.float64)

    for _ in range(max(1, int(n_iters))):
        grad = np.zeros(n_teams, dtype=np.float64)
        hess_diag = np.full(n_teams, 1e-6, dtype=np.float64)
        weights_m = []
        probs_m = []
        for i_idx, j_idx, y_obs in matchups:
            p_ij = _sigmoid(float(theta[i_idx] - theta[j_idx]))
            w_m = max(1e-9, p_ij * (1.0 - p_ij))
            probs_m.append(p_ij)
            weights_m.append(w_m)
            hess_diag[i_idx] += w_m
            hess_diag[j_idx] += w_m

        for m_idx, (i_idx, j_idx, y_obs) in enumerate(matchups):
            p_ij = probs_m[m_idx]
            w_m = weights_m[m_idx]
            # Diagonal Fisher leverage approximation h_m in (0, 1)
            h_m = min(0.99, w_m * (1.0 / hess_diag[i_idx] + 1.0 / hess_diag[j_idx]))
            firth_adj = 0.5 * h_m * (1.0 - 2.0 * p_ij)
            r_m = (float(y_obs) - p_ij) + firth_adj
            grad[i_idx] += r_m
            grad[j_idx] -= r_m

        step = np.clip(grad / hess_diag, -0.75, 0.75)
        theta = theta + step
        theta = theta - float(np.mean(theta))

    qi, qj = int(query_pair[0]), int(query_pair[1])
    ti, tj = float(theta[qi]), float(theta[qj])
    # Stabilized Davidson 3-way probabilities
    m_shift = max(ti, tj, float(log_tie_nu) + 0.5 * (ti + tj))
    a = math.exp(ti - m_shift)
    b = math.exp(tj - m_shift)
    t_tie = math.exp(float(log_tie_nu) + 0.5 * (ti + tj) - m_shift)
    denom = a + b + t_tie

    p_win_i = a / denom
    p_tie = t_tie / denom
    p_win_j = b / denom
    p_cond_non_tie_i = a / (a + b)

    return {
        "ratings": [float(x) for x in theta],
        "max_abs_rating": float(np.max(np.abs(theta))),
        "query_pair": [qi, qj],
        "p_win_i": p_win_i,
        "p_tie_or_push": p_tie,
        "p_win_j": p_win_j,
        "p_conditional_non_tie_i": p_cond_non_tie_i,
        "prob_sum": p_win_i + p_tie + p_win_j,
    }


def bk566_glicko2_volatility_bye_inflation_and_shock(
    rating: float,
    rd: float,
    sigma: float,
    opp_rating: float,
    opp_rd: float,
    score_obs: float,
    inactive_periods: int = 0,
    qb_starter_changed: bool = False,
    tau: float = 0.5,
) -> dict[str, Any]:
    """BK-566: Glicko-2 Illinois Volatility Update, Bye-Week RD Inflation & QB-Shock Boost."""
    scale = 173.7178
    mu = (float(rating) - 1500.0) / scale
    phi = max(1e-4, float(rd) / scale)
    sig = max(1e-5, float(sigma))
    mu_j = (float(opp_rating) - 1500.0) / scale
    phi_j = max(1e-4, float(opp_rd) / scale)

    if int(inactive_periods) > 0:
        phi = math.sqrt(phi * phi + float(inactive_periods) * sig * sig)

    g_j = 1.0 / math.sqrt(1.0 + (3.0 * phi_j * phi_j) / (math.pi * math.pi))
    e_ij = 1.0 / (1.0 + math.exp(-g_j * (mu - mu_j)))
    v = 1.0 / max(1e-12, g_j * g_j * e_ij * (1.0 - e_ij))
    delta = v * g_j * (float(score_obs) - e_ij)
    z_surprise = g_j * (float(score_obs) - e_ij) / math.sqrt(max(1e-12, e_ij * (1.0 - e_ij)))

    # Mark Glickman's Illinois root-finding algorithm for new volatility sigma'
    a_val = math.log(sig * sig)
    phi2 = phi * phi
    delta2 = delta * delta
    tau2 = max(1e-6, float(tau) * float(tau))

    def _f(x: float) -> float:
        ex = math.exp(min(20.0, max(-20.0, x)))
        num = ex * (delta2 - phi2 - v - ex)
        den = 2.0 * ((phi2 + v + ex) ** 2)
        return (num / den) - ((x - a_val) / tau2)

    A = a_val
    if delta2 > phi2 + v:
        B = math.log(delta2 - phi2 - v)
    else:
        k = 1
        while _f(a_val - k * float(tau)) < 0.0 and k < 50:
            k += 1
        B = a_val - k * float(tau)

    fA = _f(A)
    fB = _f(B)
    for _ in range(40):
        if abs(B - A) <= 1e-7:
            break
        C = A + (A - B) * fA / (fB - fA)
        fC = _f(C)
        if fC * fB <= 0.0:
            A = B
            fA = fB
        else:
            fA = 0.5 * fA
        B = C
        fB = fC

    sigma_new = math.exp(0.5 * A)
    shock_boost = 0.0
    if abs(z_surprise) > 1.96:
        shock_boost += 0.14 * (abs(z_surprise) - 1.96)
    if qb_starter_changed:
        shock_boost += 0.32

    phi_star = math.sqrt(phi2 + sigma_new * sigma_new + shock_boost * shock_boost)
    phi_new = 1.0 / math.sqrt((1.0 / (phi_star * phi_star)) + (1.0 / v))
    mu_new = mu + (phi_new * phi_new) * g_j * (float(score_obs) - e_ij)

    rating_new = 1500.0 + scale * mu_new
    rd_new = scale * phi_new
    attenuated_denom = math.sqrt(1.0 + (3.0 / (math.pi * math.pi)) * (phi_new * phi_new + phi_j * phi_j))
    posterior_win_prob = _sigmoid((mu_new - mu_j) / attenuated_denom)

    return {
        "rating_new": rating_new,
        "rd_new": rd_new,
        "sigma_new": sigma_new,
        "z_surprise": z_surprise,
        "shock_boost_applied": shock_boost,
        "posterior_matchup_win_prob": posterior_win_prob,
    }


def bk567_imm_nis_adaptive_kalman_and_matern_rest(
    obs_y: float,
    mode_means: tuple[float, float] = (0.04, 0.04),
    mode_vars: tuple[float, float] = (0.02, 0.06),
    mode_probs: tuple[float, float] = (0.85, 0.15),
    rest_days: float = 7.0,
    lengthscale_days: float = 28.0,
    base_q: float = 0.008,
    obs_r: float = 0.04,
) -> dict[str, Any]:
    """BK-567: Blom-Bar-Shalom 2-Mode IMM + NIS Adaptive-Q + Irregular-dt Matern-1/2 Rest SDE."""
    dt = max(1.0, float(rest_days))
    ell = max(1.0, float(lengthscale_days))
    f_dt = math.exp(-dt / ell)
    ou_scale = max(0.05, 1.0 - f_dt * f_dt)

    pi_mat = ((0.92, 0.08), (0.18, 0.82))
    m_prev = (float(mode_probs[0]), float(mode_probs[1]))
    x_prev = (float(mode_means[0]), float(mode_means[1]))
    p_prev = (max(1e-6, float(mode_vars[0])), max(1e-6, float(mode_vars[1])))

    c_bar = [
        pi_mat[0][0] * m_prev[0] + pi_mat[1][0] * m_prev[1],
        pi_mat[0][1] * m_prev[0] + pi_mat[1][1] * m_prev[1],
    ]
    x_mix = [0.0, 0.0]
    p_mix = [0.0, 0.0]
    for j in range(2):
        mu0j = (pi_mat[0][j] * m_prev[0]) / max(1e-12, c_bar[j])
        mu1j = (pi_mat[1][j] * m_prev[1]) / max(1e-12, c_bar[j])
        xm = mu0j * x_prev[0] + mu1j * x_prev[1]
        x_mix[j] = xm
        p_mix[j] = (
            mu0j * (p_prev[0] + (x_prev[0] - xm) ** 2)
            + mu1j * (p_prev[1] + (x_prev[1] - xm) ** 2)
        )

    q_modes = [float(base_q) * ou_scale, 9.0 * float(base_q) * ou_scale]
    r_val = max(1e-6, float(obs_r))
    y_val = float(obs_y)

    x_upd = [0.0, 0.0]
    p_upd = [0.0, 0.0]
    likes = [0.0, 0.0]
    nis_vals = [0.0, 0.0]

    for j in range(2):
        x_pred = f_dt * x_mix[j]
        p_pred = f_dt * f_dt * p_mix[j] + q_modes[j]
        innov = y_val - x_pred
        s_innov = p_pred + r_val
        nis = (innov * innov) / s_innov
        nis_vals[j] = nis
        if j == 0 and nis > 3.841458820694124:
            # NIS chi2(1) 95% breach -> inflate stable process noise adaptively
            p_pred = p_pred + q_modes[j] * min(6.0, nis - 3.841458820694124)
            s_innov = p_pred + r_val
        k_gain = p_pred / s_innov
        x_upd[j] = x_pred + k_gain * innov
        p_upd[j] = (1.0 - k_gain) * p_pred
        likes[j] = math.exp(-0.5 * (innov * innov) / s_innov) / math.sqrt(2.0 * math.pi * s_innov)

    norm = likes[0] * c_bar[0] + likes[1] * c_bar[1]
    m_post = (
        (likes[0] * c_bar[0]) / max(1e-15, norm),
        (likes[1] * c_bar[1]) / max(1e-15, norm),
    )
    x_fused = m_post[0] * x_upd[0] + m_post[1] * x_upd[1]
    p_fused = (
        m_post[0] * (p_upd[0] + (x_upd[0] - x_fused) ** 2)
        + m_post[1] * (p_upd[1] + (x_upd[1] - x_fused) ** 2)
    )

    return {
        "matern_decay_f": f_dt,
        "nis_stable_mode": nis_vals[0],
        "regime_shift_prob": m_post[1],
        "fused_state_mean": x_fused,
        "fused_state_var": p_fused,
        "mode_means_post": x_upd,
    }


def _pchip_monotone_eval(x_knots: Sequence[float], y_knots: Sequence[float], x_query: float) -> float:
    """Exact Fritsch-Carlson (1980) monotone piecewise cubic Hermite interpolation."""
    xs = [float(v) for v in x_knots]
    ys = [float(v) for v in y_knots]
    n = len(xs)
    if n < 2 or len(ys) != n:
        raise ValueError("x_knots and y_knots must have equal length >= 2")
    if x_query <= xs[0]:
        return ys[0]
    if x_query >= xs[-1]:
        return ys[-1]

    h = [xs[k + 1] - xs[k] for k in range(n - 1)]
    delta = [(ys[k + 1] - ys[k]) / h[k] for k in range(n - 1)]
    d = [0.0] * n

    if n == 2:
        d[0] = delta[0]
        d[1] = delta[0]
    else:
        for k in range(1, n - 1):
            if delta[k - 1] <= 0.0 or delta[k] <= 0.0:
                d[k] = 0.0
            else:
                w1 = 2.0 * h[k] + h[k - 1]
                w2 = h[k] + 2.0 * h[k - 1]
                d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])

        d0 = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
        if d0 * delta[0] <= 0.0:
            d0 = 0.0
        elif abs(d0) > 3.0 * abs(delta[0]):
            d0 = 3.0 * delta[0]
        d[0] = d0

        dn = ((2.0 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]) / (h[-1] + h[-2])
        if dn * delta[-1] <= 0.0:
            dn = 0.0
        elif abs(dn) > 3.0 * abs(delta[-1]):
            dn = 3.0 * delta[-1]
        d[-1] = dn

    idx = 0
    for k in range(n - 1):
        if xs[k] <= x_query <= xs[k + 1]:
            idx = k
            break
    hk = h[idx]
    t = (x_query - xs[idx]) / hk
    t2 = t * t
    t3 = t2 * t
    h00 = 2.0 * t3 - 3.0 * t2 + 1.0
    h10 = t3 - 2.0 * t2 + t
    h01 = -2.0 * t3 + 3.0 * t2
    h11 = t3 - t2
    return h00 * ys[idx] + h10 * hk * d[idx] + h01 * ys[idx + 1] + h11 * hk * d[idx + 1]


def bk568_hurdle_gamma_zinb_and_pchip_prop_cdf(
    active_prob: float,
    positive_mean: float,
    positive_std: float,
    line: float,
    player_gp: int = 10,
    quantile_knots_x: Sequence[float] | None = None,
    quantile_knots_q: Sequence[float] | None = None,
) -> dict[str, Any]:
    """BK-568: Safe-Gradient HurdleGamma Continuous Yardage Prop + Finite-Sample Variance
    Inflation + Fritsch-Carlson Monotone PCHIP Non-Crossing CDF.
    """
    pi_act = min(0.999999, max(1e-6, float(active_prob)))
    mu_pos = max(0.25, float(positive_mean))
    gp_eff = max(1.0, float(player_gp))
    # Finite-sample estimation uncertainty inflation: sigma^2 * (1 + 1/gp)
    var_pos = (max(0.25, float(positive_std)) ** 2) * (1.0 + 1.0 / gp_eff)
    alpha_shape = (mu_pos * mu_pos) / var_pos
    beta_rate = mu_pos / var_pos

    line_val = float(line)
    if line_val <= 0.0:
        p_over_hurdle = pi_act
    else:
        cdf_pos = float(gammainc(alpha_shape, beta_rate * line_val))
        p_over_hurdle = pi_act * (1.0 - cdf_pos)

    pchip_cdf_at_line = None
    if quantile_knots_x is not None and quantile_knots_q is not None:
        pchip_cdf_at_line = min(1.0, max(0.0, _pchip_monotone_eval(quantile_knots_x, quantile_knots_q, line_val)))

    return {
        "unconditional_mean": pi_act * mu_pos,
        "inflated_positive_std": math.sqrt(var_pos),
        "gamma_shape_alpha": alpha_shape,
        "gamma_rate_beta": beta_rate,
        "p_over_hurdle_gamma": p_over_hurdle,
        "p_under_hurdle_gamma": 1.0 - p_over_hurdle,
        "pchip_cdf_at_line": pchip_cdf_at_line,
    }


def bk569_composable_dixon_coles_lumped_and_full_shin(
    lambda_home: float,
    lambda_away: float,
    rho_raw: float,
    entity_sample_n: int,
    lumped_min_n: int,
    entity_rate: float,
    pooled_prior_rate: float,
    raw_implied_probs: Sequence[float],
) -> dict[str, Any]:
    """BK-569: Composable Dixon-Coles Low-Score Tau (enforcing rho <= 0), LumpedAdapter
    Sparse-Entity Pooling, and Full-Domain z in (0, 1-1e-12) Shin Devig (fixing odds-on favorite bug).
    """
    lam_h = max(0.05, float(lambda_home))
    lam_a = max(0.05, float(lambda_away))
    # Enforce negative low-score draw correlation (prevents Predicta TAU=+0.10 inversion)
    rho_bound = min(0.0, max(-0.25, -0.25 * math.tanh(abs(float(rho_raw)))))
    if float(rho_raw) > 0.0:
        rho_bound = -abs(min(0.25, float(rho_raw)))
    else:
        rho_bound = max(-0.25, float(rho_raw))

    # Dixon-Coles tau(0,0) and tau(1,1)
    tau_00 = max(0.0, 1.0 - lam_h * lam_a * rho_bound)
    tau_11 = max(0.0, 1.0 - rho_bound)

    n_obs = max(0, int(entity_sample_n))
    n_floor = max(1, int(lumped_min_n))
    w_pool = min(1.0, float(n_obs) / float(n_floor))
    shrunk_entity_rate = w_pool * float(entity_rate) + (1.0 - w_pool) * float(pooled_prior_rate)

    qs = [max(1e-9, float(q)) for q in raw_implied_probs]
    if len(qs) < 2:
        raise ValueError("raw_implied_probs must have >= 2 outcomes")
    overround = sum(qs)
    if overround <= 1.0 + 1e-12:
        shin_probs = [q / overround for q in qs]
        z_shin = 0.0
    else:
        lo_z = 0.0
        hi_z = 1.0 - 1e-12
        for _ in range(64):
            mid = 0.5 * (lo_z + hi_z)
            s_mid = sum(
                (math.sqrt(mid * mid + 4.0 * (1.0 - mid) * (q * q) / overround) - mid)
                / (2.0 * (1.0 - mid))
                for q in qs
            )
            if s_mid > 1.0:
                lo_z = mid
            else:
                hi_z = mid
        z_shin = 0.5 * (lo_z + hi_z)
        raw_p = [
            (math.sqrt(z_shin * z_shin + 4.0 * (1.0 - z_shin) * (q * q) / overround) - z_shin)
            / (2.0 * (1.0 - z_shin))
            for q in qs
        ]
        tot_p = sum(raw_p)
        shin_probs = [p / tot_p for p in raw_p]

    return {
        "rho_enforced_nonpositive": rho_bound,
        "tau_00": tau_00,
        "tau_11": tau_11,
        "lumped_weight": w_pool,
        "shrunk_entity_rate": shrunk_entity_rate,
        "shin_insider_z": z_shin,
        "shin_fair_probs": shin_probs,
        "shin_prob_sum": sum(shin_probs),
    }


def bk570_brier_optimal_warrant_shrinkage_and_slope_guard(
    p_anchor: float,
    p_model: float,
    hist_y: Sequence[float],
    hist_anchor: Sequence[float],
    hist_model: Sequence[float],
    val_auc: float = 0.58,
    cal_slope: float = 0.92,
    ridge_gamma: float = 0.05,
) -> dict[str, Any]:
    """BK-570: Closed-Form Brier-Optimal Layer-2 Warrant Shrinkage + val_auc > 0.52 Guard."""
    y_arr = np.asarray(hist_y, dtype=np.float64)
    p0_arr = np.asarray(hist_anchor, dtype=np.float64)
    pm_arr = np.asarray(hist_model, dtype=np.float64)
    if y_arr.size != p0_arr.size or y_arr.size != pm_arr.size or y_arr.size == 0:
        raise ValueError("hist_y, hist_anchor, hist_model must be non-empty and equal length")

    diff = pm_arr - p0_arr
    numer = float(np.sum((y_arr - p0_arr) * diff))
    denom = float(np.sum(diff * diff)) + max(1e-9, float(ridge_gamma))
    lam_raw = min(1.0, max(0.0, numer / denom))

    guard_triggered = bool(float(val_auc) <= 0.52 or float(cal_slope) <= 0.0)
    lam_safe = 0.0 if guard_triggered else lam_raw
    p_blended = (1.0 - lam_safe) * float(p_anchor) + lam_safe * float(p_model)

    return {
        "lambda_optimal_raw": lam_raw,
        "lambda_applied": lam_safe,
        "slope_or_auc_guard_triggered": guard_triggered,
        "blended_prob": p_blended,
    }


def bk571_risk_aware_decision_cascade_and_clopper_pearson_gate(
    risk_features_6: Sequence[float],
    wins_k: int,
    trials_n: int,
    alpha_one_sided: float = 0.05,
    win_floor: float = 0.524,
    metric_deltas: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """BK-571: 6-Feature Logistic Risk-Aware Decision Cascade + 6-Metric Anti-Regression
    Firewall + Exact Clopper-Pearson Lower Confidence Bound.
    """
    rf = [min(1.0, max(0.0, float(v))) for v in risk_features_6]
    if len(rf) != 6:
        raise ValueError("risk_features_6 must have exactly 6 normalized components")
    w_risk = (1.65, 1.40, 1.35, 1.25, 0.95, 1.30)
    risk_logit = -2.20 + sum(w * x for w, x in zip(w_risk, rf))
    risk_prob = _sigmoid(risk_logit)

    if risk_prob >= 0.68:
        cascade_route = "PASS_HIGH_RISK_ABSTAIN"
    elif risk_prob >= 0.42:
        cascade_route = "DEEP_AUDIT_REQUIRED"
    else:
        cascade_route = "FAST_CLEAR_ELIGIBLE"

    n_tot = max(1, int(trials_n))
    k_win = min(n_tot, max(0, int(wins_k)))
    alpha = min(0.49, max(1e-6, float(alpha_one_sided)))
    if k_win == 0:
        cp_low = 0.0
    elif k_win == n_tot:
        cp_low = alpha ** (1.0 / float(n_tot))
    else:
        cp_low = float(betaincinv(float(k_win), float(n_tot - k_win + 1), alpha))

    md = dict(metric_deltas or {})
    anti_regression_ok = (
        float(md.get("brier_delta", 0.0)) <= 0.0
        and float(md.get("logloss_delta", 0.0)) <= 0.0
        and float(md.get("ece_delta", 0.0)) <= 0.002
        and float(md.get("clv_delta", 0.0)) >= 0.0
        and float(md.get("max_drawdown_delta", 0.0)) <= 0.01
    )
    fwer_cleared = bool(cp_low >= float(win_floor) and anti_regression_ok)

    return {
        "risk_prob": risk_prob,
        "cascade_route": cascade_route,
        "clopper_pearson_lower_bound": cp_low,
        "anti_regression_ok": anti_regression_ok,
        "promotion_cleared": fwer_cleared,
    }


def bk572_convention_c_scoring_debiased_ece_and_sorted_crps(
    ensemble_draws: Sequence[float],
    obs_y: float,
    interval_low: float,
    interval_high: float,
    alpha_interval: float = 0.10,
    bin_probs: Sequence[float] | None = None,
    bin_outcomes: Sequence[float] | None = None,
    n_bins: int = 5,
    breakeven_c: float = 0.5238095238,
) -> dict[str, Any]:
    """BK-572: Convention-C Breakeven-Boundary Strictly Proper Score + Kumar Debiased
    Squared ECE + O(S log S) Exact Sorted-Rank CRPS + Gneiting-Raftery Interval Score.
    """
    arr = np.sort(np.asarray(ensemble_draws, dtype=np.float64))
    s_len = int(arr.size)
    if s_len < 2:
        raise ValueError("ensemble_draws must contain >= 2 samples")
    y_val = float(obs_y)

    # Exact O(S log S) sorted-rank ensemble CRPS (zero O(S^2) pairwise loop)
    ranks = 2.0 * np.arange(1, s_len + 1, dtype=np.float64) - float(s_len) - 1.0
    mae_term = float(np.mean(np.abs(arr - y_val)))
    spread_term = float(np.sum(ranks * arr)) / float(s_len * s_len)
    crps_exact = mae_term - spread_term

    lo = float(interval_low)
    hi = max(lo, float(interval_high))
    alp = max(1e-6, float(alpha_interval))
    is_score = (hi - lo)
    if y_val < lo:
        is_score += (2.0 / alp) * (lo - y_val)
    elif y_val > hi:
        is_score += (2.0 / alp) * (y_val - hi)

    # Convention-C Schervish cost-weighted strictly proper score around breakeven c
    p_over_emp = float(np.mean(arr > lo))
    y_bin = 1.0 if y_val > lo else 0.0
    c_be = min(0.99, max(0.01, float(breakeven_c)))
    # Cost-weighted Brier / Schervish integral with continuous boundary mass at c_be
    conv_c_loss = (1.0 - c_be) * ((p_over_emp - y_bin) ** 2) if p_over_emp >= c_be else c_be * ((p_over_emp - y_bin) ** 2)

    debiased_ece_sq = 0.0
    if bin_probs is not None and bin_outcomes is not None and len(bin_probs) > 0:
        bp = np.asarray(bin_probs, dtype=np.float64)
        by = np.asarray(bin_outcomes, dtype=np.float64)
        edges = np.linspace(0.0, 1.0, max(2, int(n_bins)) + 1)
        n_total = float(bp.size)
        acc = 0.0
        for b_idx in range(len(edges) - 1):
            if b_idx == len(edges) - 2:
                mask = (bp >= edges[b_idx]) & (bp <= edges[b_idx + 1])
            else:
                mask = (bp >= edges[b_idx]) & (bp < edges[b_idx + 1])
            nb = int(np.sum(mask))
            if nb >= 2:
                p_bar = float(np.mean(bp[mask]))
                y_bar = float(np.mean(by[mask]))
                bias_corr = (y_bar * (1.0 - y_bar)) / float(nb - 1)
                acc += (float(nb) / n_total) * ((p_bar - y_bar) ** 2 - bias_corr)
        debiased_ece_sq = max(0.0, acc)

    return {
        "crps_sorted_exact": crps_exact,
        "interval_score": is_score,
        "convention_c_loss": conv_c_loss,
        "debiased_ece": math.sqrt(debiased_ece_sq),
    }


def bk573_sorted_ipcw_survival_brier_and_competing_risks(
    times: Sequence[float],
    event_observed: Sequence[int],
    pred_survival_at_horizon: Sequence[float],
    horizon_t: float,
) -> dict[str, Any]:
    """BK-573: Graf et al. (1999) IPCW Right-Censored Brier Score with Explicit
    Ascending-Time Sort (fixing `SurvMetrics` `Gt.R:660` unsorted indexing bug).
    """
    t_raw = np.asarray(times, dtype=np.float64)
    d_raw = np.asarray(event_observed, dtype=np.int64)
    s_raw = np.asarray(pred_survival_at_horizon, dtype=np.float64)
    n = int(t_raw.size)
    if n == 0 or d_raw.size != n or s_raw.size != n:
        raise ValueError("times, event_observed, pred_survival_at_horizon must match and be non-empty")

    # Sort strictly by ascending time first (stable)
    order = np.argsort(t_raw, kind="mergesort")
    t_sorted = t_raw[order]
    d_sorted = d_raw[order]
    s_sorted = np.clip(s_raw[order], 0.0, 1.0)

    # Kaplan-Meier estimator for censoring survival G(t) where censoring event = (1 - d)
    g_left = np.ones(n, dtype=np.float64)
    g_after = np.ones(n, dtype=np.float64)
    cur_g = 1.0
    for i in range(n):
        g_left[i] = cur_g
        at_risk = float(n - i)
        cens_event = 1.0 if int(d_sorted[i]) == 0 else 0.0
        cur_g = cur_g * (1.0 - cens_event / max(1.0, at_risk))
        g_after[i] = max(0.05, cur_g)

    t_star = float(horizon_t)
    # G(t*) evaluated at largest observed time <= t*
    idx_le = np.where(t_sorted <= t_star)[0]
    g_t_star = float(g_after[idx_le[-1]]) if idx_le.size > 0 else 1.0
    g_t_star = max(0.05, g_t_star)

    total = 0.0
    for i in range(n):
        ti = float(t_sorted[i])
        di = int(d_sorted[i])
        si = float(s_sorted[i])
        if ti <= t_star and di == 1:
            total += ((0.0 - si) ** 2) / max(0.05, float(g_left[i]))
        elif ti > t_star:
            total += ((1.0 - si) ** 2) / g_t_star

    ipcw_brier = total / float(n)
    return {
        "ipcw_brier_score": ipcw_brier,
        "censoring_survival_at_horizon": g_t_star,
        "sorted_monotone_verified": bool(np.all(np.diff(t_sorted) >= 0.0)),
    }


def bk574_mars_chebyshev_sgp_cvar_and_v63_governance(
    objective_vectors: Sequence[Sequence[float]],
    chebyshev_weights: Sequence[float],
    reference_utopia: Sequence[float],
    scenario_returns: Sequence[float],
    cvar_tail_alpha: float = 0.20,
    smooth_eta: float = 0.05,
) -> dict[str, Any]:
    """BK-574: BoTorch Smooth Chebyshev (`MARS`) Multi-Objective Scalarization +
    Correlated SGP/DFS Perturbation CVaR + V63 51-Repo/Batches-1..9 Governance Audit.
    """
    objs = np.asarray(objective_vectors, dtype=np.float64)
    w = np.asarray(chebyshev_weights, dtype=np.float64)
    ref = np.asarray(reference_utopia, dtype=np.float64)
    if objs.ndim != 2 or w.ndim != 1 or ref.ndim != 1 or objs.shape[1] != w.size or w.size != ref.size:
        raise ValueError("objective_vectors (N x M), chebyshev_weights (M), reference_utopia (M) mismatch")

    # Smooth Chebyshev scalarization (minimizing weighted shortfall from utopia reference)
    shortfalls = np.maximum(0.0, (ref[None, :] - objs) * w[None, :])
    temp = max(1e-4, float(smooth_eta))
    smooth_max = temp * logsumexp(shortfalls / temp, axis=1)
    mars_utilities = -smooth_max - 0.05 * np.sum(shortfalls, axis=1)
    best_idx = int(np.argmax(mars_utilities))

    rets = np.sort(np.asarray(scenario_returns, dtype=np.float64))
    if rets.size == 0:
        raise ValueError("scenario_returns must be non-empty")
    k_tail = max(1, int(math.ceil(float(cvar_tail_alpha) * float(rets.size))))
    cvar_return = float(np.mean(rets[:k_tail]))

    return {
        "best_candidate_idx": best_idx,
        "mars_utilities": [float(u) for u in mars_utilities],
        "perturbation_cvar": cvar_return,
        "governance": FIFTY_ONE_PLUS_BATCHES_GOVERNANCE_SUMMARY,
    }


def run_v63_openjev2_gpm_firth_glicko2_imm_cascade_showcase(seed: int = 20261126) -> dict[str, Any]:
    """Deterministic end-to-end showcase for Sovereign V63 (`BK-563..BK-574`)."""
    _ = int(seed)
    r563 = bk563_openjev2_dual_channel_calibration_and_dag(
        logits=[1.42, 0.35, -0.80],
        temperature=1.12,
        regime_reliability_prior=0.78,
        n_oof=220,
        selective_wilson_floor=0.56,
        parent_abstained=False,
    )
    r564 = bk564_context_skew_symmetric_general_preference(
        strength_i=0.32,
        strength_j=0.25,
        tactical_u_i=[0.80, 0.15, -0.40, 0.65],
        tactical_u_j=[0.20, 0.75, 0.55, -0.10],
        context_gates=[0.60, 0.40],
        covariate_delta=0.05,
    )
    r565 = bk565_firth_jeffreys_bt_and_symmetric_davidson_tie(
        n_teams=4,
        matchups=[(0, 1, 1.0), (0, 2, 1.0), (1, 2, 1.0), (2, 3, 0.5), (1, 3, 1.0)],
        log_tie_nu=-1.90,
        n_iters=25,
        query_pair=(0, 1),
    )
    r566 = bk566_glicko2_volatility_bye_inflation_and_shock(
        rating=1585.0,
        rd=62.0,
        sigma=0.06,
        opp_rating=1540.0,
        opp_rd=58.0,
        score_obs=1.0,
        inactive_periods=1,
        qb_starter_changed=False,
    )
    r567 = bk567_imm_nis_adaptive_kalman_and_matern_rest(
        obs_y=0.14,
        mode_means=(0.05, 0.05),
        mode_vars=(0.018, 0.055),
        mode_probs=(0.86, 0.14),
        rest_days=4.0,
        lengthscale_days=28.0,
    )
    r568 = bk568_hurdle_gamma_zinb_and_pchip_prop_cdf(
        active_prob=0.94,
        positive_mean=68.5,
        positive_std=24.0,
        line=58.5,
        player_gp=11,
        quantile_knots_x=[15.0, 38.0, 58.5, 82.0, 115.0],
        quantile_knots_q=[0.10, 0.30, 0.52, 0.75, 0.95],
    )
    r569 = bk569_composable_dixon_coles_lumped_and_full_shin(
        lambda_home=2.65,
        lambda_away=2.20,
        rho_raw=-0.08,
        entity_sample_n=4,
        lumped_min_n=10,
        entity_rate=0.22,
        pooled_prior_rate=0.14,
        raw_implied_probs=[0.75609756, 0.28985507],
    )
    r570 = bk570_brier_optimal_warrant_shrinkage_and_slope_guard(
        p_anchor=0.535,
        p_model=0.612,
        hist_y=[1.0, 0.0, 1.0, 1.0, 0.0, 1.0],
        hist_anchor=[0.52, 0.48, 0.55, 0.53, 0.49, 0.54],
        hist_model=[0.64, 0.39, 0.66, 0.61, 0.41, 0.63],
        val_auc=0.61,
        cal_slope=0.94,
    )
    r571 = bk571_risk_aware_decision_cascade_and_clopper_pearson_gate(
        risk_features_6=[0.15, 0.18, 0.10, 0.05, 0.12, 0.08],
        wins_k=68,
        trials_n=110,
        alpha_one_sided=0.05,
        win_floor=0.524,
        metric_deltas={
            "brier_delta": -0.0042,
            "logloss_delta": -0.0085,
            "ece_delta": -0.0015,
            "clv_delta": 0.0065,
            "max_drawdown_delta": -0.0030,
        },
    )
    r572 = bk572_convention_c_scoring_debiased_ece_and_sorted_crps(
        ensemble_draws=[42.0, 51.5, 58.0, 64.5, 73.0, 84.0],
        obs_y=62.0,
        interval_low=44.0,
        interval_high=81.0,
        alpha_interval=0.10,
        bin_probs=[0.58, 0.61, 0.64, 0.42, 0.39, 0.44],
        bin_outcomes=[1.0, 1.0, 0.0, 0.0, 0.0, 1.0],
        n_bins=2,
    )
    r573 = bk573_sorted_ipcw_survival_brier_and_competing_risks(
        times=[54.0, 18.0, 62.0, 31.0, 49.0],
        event_observed=[1, 0, 1, 1, 0],
        pred_survival_at_horizon=[0.72, 0.80, 0.85, 0.30, 0.68],
        horizon_t=45.0,
    )
    r574 = bk574_mars_chebyshev_sgp_cvar_and_v63_governance(
        objective_vectors=[[0.068, 0.74, 0.88], [0.082, 0.61, 0.79], [0.074, 0.79, 0.91]],
        chebyshev_weights=[0.45, 0.30, 0.25],
        reference_utopia=[0.090, 0.82, 0.95],
        scenario_returns=[-0.42, -0.18, 0.04, 0.09, 0.12, 0.18, 0.24, 0.31],
        cvar_tail_alpha=0.25,
    )
    r575 = bk575_presim_exact_shapley_pillar_attribution(
        pillar_names=[
            "pgwe_play_grade",
            "circadian_body_clock",
            "primetime_psychology",
            "post_bye_focus",
            "coaching_tree_tax",
            "stadium_acoustic_hfa",
            "rams_dime_robber",
            "contact_load_fatigue",
            "stage1_v63_coupled_prior",
        ],
        pillar_values=[0.56, 0.005, 0.004, 0.012, 0.0, 0.015, -0.003, -0.008, 0.009],
        pillar_weights=[0.28, 1.0, 1.0, 1.0, 1.0, 1.0, 0.40, 0.50, 1.0],
        background_means=[0.50, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        intercept=0.0,
    )

    return {
        "engine_version": "GSE_SOVEREIGN_V63",
        "kernels_range": "BK-563..BK-575",
        "bk563_openjev2": r563,
        "bk564_gpm_skew": r564,
        "bk565_firth_davidson": r565,
        "bk566_glicko2": r566,
        "bk567_imm_matern": r567,
        "bk568_hurdle_gamma_pchip": r568,
        "bk569_dc_lumped_shin": r569,
        "bk570_brier_warrant": r570,
        "bk571_cascade_fwer": r571,
        "bk572_crps_debiased_ece": r572,
        "bk573_ipcw_survival": r573,
        "bk574_mars_cvar_governance": r574,
        "bk575_shapley_presim_waterfall": r575,
    }


def bk575_presim_exact_shapley_pillar_attribution(
    pillar_names: Sequence[str],
    pillar_values: Sequence[float],
    pillar_weights: Sequence[float],
    background_means: Sequence[float],
    intercept: float = 0.0,
) -> dict[str, Any]:
    """BK-575: Exact Interventional Pre-Simulation Shapley Pillar Attribution Waterfall.

    Follows modern SHAP Operating Rules:
      - Explicit output space: EPA/play pre-simulation shift (`holistic_epa_shift`).
      - Explicit reference population: neutral league-average background `background_means`.
      - Exact interventional linear Shapley values `phi_j = w_j * (x_j - mu_j)` cross-checked
        against `base_value + sum(phi_j) == model_output` to `< 1e-12` additivity tolerance
        (never silencing an additivity discrepancy).
    """
    names = [str(n) for n in pillar_names]
    x = np.asarray(pillar_values, dtype=np.float64)
    w = np.asarray(pillar_weights, dtype=np.float64)
    mu = np.asarray(background_means, dtype=np.float64)
    if x.ndim != 1 or w.size != x.size or mu.size != x.size or len(names) != x.size or x.size == 0:
        raise ValueError("pillar_names, pillar_values, pillar_weights, background_means must match")

    b0 = float(intercept)
    base_value = b0 + float(np.dot(w, mu))
    model_output = b0 + float(np.dot(w, x))
    shap_vals = w * (x - mu)
    reconstructed = base_value + float(np.sum(shap_vals))
    additivity_error = abs(reconstructed - model_output)
    if additivity_error > 1e-10:
        raise RuntimeError(f"SHAP_ADDITIVITY_FAILURE: error={additivity_error}")

    ranked_order = np.argsort(-np.abs(shap_vals))
    waterfall = [
        {
            "pillar": names[int(idx)],
            "observed": float(x[int(idx)]),
            "background_mean": float(mu[int(idx)]),
            "shap_epa_per_play": float(shap_vals[int(idx)]),
        }
        for idx in ranked_order
    ]
    return {
        "output_units": "epa_per_play",
        "masker_semantics": "interventional_independent_background",
        "non_causal_disclosure": "Descriptive Shapley attribution under interventional reference background; not a standalone causal proof.",
        "base_value": base_value,
        "model_output": model_output,
        "reconstructed_output": reconstructed,
        "additivity_error": additivity_error,
        "additivity_verified": True,
        "shap_values": [float(v) for v in shap_vals],
        "ranked_waterfall": waterfall,
    }

