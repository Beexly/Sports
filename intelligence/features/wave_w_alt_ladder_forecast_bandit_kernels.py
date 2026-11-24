"""Wave W mathematical kernels extracted clean-room from the 96 Google Drive quantitative links
(engine_reverse.py, Armstrong Principles of Forecasting, Levitin Field Guide to Lies,
Lattimore-Szepesvari Bandit Algorithms, Hazan Online Convex Optimization, louaih_bonus-hedge.json,
Majors Observability Engineering 2e, and HF Ultra-Scale Playbook).

All 7 kernels are deterministic, pure NumPy/SciPy/Python math with strict 7-bit ASCII
compliance and zero external binary unpickling.
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple
import math
import numpy as np
from scipy import optimize, special, stats


def _american_to_implied(american_odds: float) -> float:
    a = float(american_odds)
    if a > 0.0:
        return 100.0 / (a + 100.0)
    return (-a) / ((-a) + 100.0)


def reverse_engineer_alt_ladder_pricing_kernel(
    rungs: Sequence[Tuple[float, float, float]],
) -> Dict[str, Any]:
    """Archive/Downloads/engine_reverse.py clean-room kernel:
    Recover implied fair mean mu and dispersion sigma from a sportsbook alternate ladder
    [(line, side_a_american_odds, side_b_american_odds), ...].

    Convention: side_a is Over/Underdog cover probability decreasing as line rises OR
    increasing CDF probability P(outcome <= line). Using standard American spread CDF
    convention where `line` = home handicap threshold (-10.5 .. +3.5) and home cover prob
    is monotonically increasing with `line` (or automatically flipped if decreasing):
    we orient points so CDF is non-decreasing in `line`.
    """
    pts: List[Tuple[float, float]] = []
    for line, odds_a, odds_b in rungs:
        pa = _american_to_implied(odds_a)
        pb = _american_to_implied(odds_b)
        tot = pa + pb
        if tot <= 0.0:
            continue
        p_fair = pa / tot
        pts.append((float(line), float(p_fair)))

    if len(pts) < 3:
        raise ValueError("Need at least 3 valid ladder rungs to reverse-engineer pricing kernel")

    pts.sort(key=lambda t: t[0])
    xs = np.array([t[0] for t in pts], dtype=np.float64)
    ys = np.array([t[1] for t in pts], dtype=np.float64)

    # Orient so CDF ys increases monotonically with xs
    if ys[-1] < ys[0]:
        ys_cdf = 1.0 - ys
        oriented_flipped = True
    else:
        ys_cdf = ys
        oriented_flipped = False

    # (a) Local slope fit around central rungs closest to 0.5
    central_mask = (ys_cdf >= 0.15) & (ys_cdf <= 0.85)
    if int(np.sum(central_mask)) >= 3:
        xc, yc = xs[central_mask], ys_cdf[central_mask]
    else:
        xc, yc = xs, ys_cdf

    mx = float(np.mean(xc))
    my = float(np.mean(yc))
    den = float(np.sum((xc - mx) ** 2)) or 1e-12
    slope = float(np.sum((xc - mx) * (yc - my)) / den)
    if slope > 1e-9:
        mu_local = float(mx + (0.5 - my) / slope)
        sigma_local = float(1.0 / (math.sqrt(2.0 * math.pi) * slope))
        local_rmse = float(np.sqrt(np.mean((yc - (my + slope * (xc - mx))) ** 2)))
    else:
        mu_local, sigma_local, local_rmse = float(mx), 13.5, 1.0

    # (b) Global Gaussian CDF fit via Nelder-Mead
    init_mu = float(mu_local)
    init_sig = float(np.clip(sigma_local, 1.0, 40.0))

    def _gauss_loss(params: np.ndarray) -> float:
        m, s = float(params[0]), max(float(params[1]), 0.5)
        pred = 0.5 * (1.0 + special.erf((xs - m) / (s * math.sqrt(2.0))))
        return float(np.mean((pred - ys_cdf) ** 2))

    res_g = optimize.minimize(_gauss_loss, x0=np.array([init_mu, init_sig]), method="Nelder-Mead")
    mu_gauss = float(res_g.x[0])
    sigma_gauss = float(max(res_g.x[1], 0.5))
    pred_gauss = 0.5 * (1.0 + special.erf((xs - mu_gauss) / (sigma_gauss * math.sqrt(2.0))))
    gauss_rmse = float(np.sqrt(np.mean((pred_gauss - ys_cdf) ** 2)))

    # (c) Student-t (df=5) CDF fit for fat-tail / blowouts comparison
    def _t_loss(params: np.ndarray) -> float:
        m, s = float(params[0]), max(float(params[1]), 0.5)
        pred = stats.t.cdf((xs - m) / s, df=5)
        return float(np.mean((pred - ys_cdf) ** 2))

    res_t = optimize.minimize(_t_loss, x0=np.array([mu_gauss, sigma_gauss * 0.85]), method="Nelder-Mead")
    mu_t = float(res_t.x[0])
    sigma_t = float(max(res_t.x[1], 0.5))
    pred_t = stats.t.cdf((xs - mu_t) / sigma_t, df=5)
    t_rmse = float(np.sqrt(np.mean((pred_t - ys_cdf) ** 2)))

    residuals = ys_cdf - pred_gauss
    key_nums = {-7.0, -3.0, 3.0, 7.0}
    rung_diagnostics: List[Dict[str, Any]] = []
    for x_val, p_act, p_fit, resid in zip(xs, ys_cdf, pred_gauss, residuals):
        rung_diagnostics.append(
            {
                "line": float(x_val),
                "devig_prob": float(1.0 - p_act if oriented_flipped else p_act),
                "cdf_prob": float(p_act),
                "gauss_fit_prob": float(p_fit),
                "residual": float(resid),
                "abs_residual": float(abs(resid)),
                "is_nfl_key_number": bool(any(abs(abs(x_val) - abs(k)) <= 0.6 for k in key_nums)),
            }
        )

    best_rung = max(rung_diagnostics, key=lambda r: r["abs_residual"])
    return {
        "n_rungs": len(rung_diagnostics),
        "oriented_flipped": oriented_flipped,
        "mu_local": mu_local,
        "sigma_local": sigma_local,
        "local_rmse": local_rmse,
        "mu_gauss": mu_gauss,
        "sigma_gauss": sigma_gauss,
        "gauss_rmse": gauss_rmse,
        "mu_student_t5": mu_t,
        "sigma_student_t5": sigma_t,
        "student_t5_rmse": t_rmse,
        "better_global_kernel": "student_t5" if t_rmse < gauss_rmse else "gaussian",
        "best_mispriced_rung": best_rung,
        "rungs": rung_diagnostics,
    }


def compute_armstrong_damped_forecast_combination(
    forecasts: Sequence[float],
    historical_mse: Sequence[float] | None = None,
    trend_slope: float = 0.0,
    horizon: int = 1,
    damping_phi: float = 0.85,
) -> Dict[str, float]:
    """Armstrong ('Principles of Forecasting', 2001):
    Robust combination across diverse models + Gardner-McKenzie damped trend adjustment
    plus Krogh-Vedelsby ensemble diversity ambiguity term.
    """
    f = np.asarray(forecasts, dtype=np.float64)
    if f.size == 0:
        raise ValueError("forecasts must be non-empty")

    eq_mean = float(np.mean(f))
    n = int(f.size)
    k_trim = max(0, int(math.floor(0.2 * n)))
    if 2 * k_trim < n and n >= 5:
        f_sorted = np.sort(f)
        trimmed_mean = float(np.mean(f_sorted[k_trim : n - k_trim]))
    else:
        trimmed_mean = float(np.median(f)) if n >= 3 else eq_mean

    if historical_mse is not None and len(historical_mse) == n:
        mse = np.maximum(np.asarray(historical_mse, dtype=np.float64), 1e-6)
        inv = 1.0 / mse
        w = inv / np.sum(inv)
        inv_mse_mean = float(np.sum(w * f))
    else:
        w = np.full(n, 1.0 / n, dtype=np.float64)
        inv_mse_mean = eq_mean

    phi = float(np.clip(damping_phi, 0.0, 1.0))
    h_steps = max(1, int(horizon))
    damped_delta = float(sum((phi ** h) * float(trend_slope) for h in range(1, h_steps + 1)))
    diversity_ambiguity = float(np.sum(w * ((f - inv_mse_mean) ** 2)))
    combined = 0.5 * trimmed_mean + 0.5 * inv_mse_mean + damped_delta
    return {
        "equal_weight_mean": eq_mean,
        "trimmed_mean": trimmed_mean,
        "inverse_mse_mean": inv_mse_mean,
        "damped_trend_delta": damped_delta,
        "diversity_ambiguity": diversity_ambiguity,
        "combined_forecast": float(combined),
    }


def compute_levitin_bayes_base_rate_audit(
    prior_base_rate: float,
    sensitivity_p_sig_given_event: float,
    false_positive_p_sig_given_no_event: float,
) -> Dict[str, float]:
    """Daniel Levitin ('A Field Guide to Lies') + Foundations of Probabilistic Programming:
    Exact Bayes base-rate firewall against small-sample narrative splits.
    """
    p_e = float(np.clip(prior_base_rate, 1e-6, 1.0 - 1e-6))
    p_s_e = float(np.clip(sensitivity_p_sig_given_event, 1e-6, 1.0 - 1e-6))
    p_s_ne = float(np.clip(false_positive_p_sig_given_no_event, 1e-6, 1.0 - 1e-6))
    p_sig = p_e * p_s_e + (1.0 - p_e) * p_s_ne
    post = (p_e * p_s_e) / max(p_sig, 1e-12)
    lr = p_s_e / max(p_s_ne, 1e-12)
    return {
        "prior_base_rate": p_e,
        "posterior_prob": float(post),
        "likelihood_ratio": float(lr),
        "marginal_signal_rate": float(p_sig),
        "base_rate_fallacy_gap": float(p_s_e - post),
    }


def compute_hedge_and_ucb_ensemble_weights(
    cumulative_losses: Sequence[float],
    pulls: Sequence[int] | None = None,
    eta: float = 0.25,
    total_rounds: int = 100,
) -> Dict[str, Any]:
    """Hazan ('Introduction to Online Convex Optimization') + Lattimore-Szepesvari ('Bandit Algorithms'):
    Multiplicative Weights / Hedge softmax simplex + UCB1 exploration bonus.
    """
    losses = np.asarray(cumulative_losses, dtype=np.float64)
    k = int(losses.size)
    if k == 0:
        raise ValueError("cumulative_losses must be non-empty")
    lr = max(float(eta), 1e-4)
    scaled = -lr * (losses - np.min(losses))
    probs = np.exp(scaled)
    hedge_w = probs / np.sum(probs)

    t_tot = max(2, int(total_rounds))
    if pulls is not None and len(pulls) == k:
        n_pulls = np.maximum(np.asarray(pulls, dtype=np.float64), 1.0)
    else:
        n_pulls = np.full(k, float(max(1, t_tot // k)), dtype=np.float64)
    ucb_bonus = np.sqrt(2.0 * math.log(t_tot) / n_pulls)
    regret_bound = math.sqrt(0.5 * t_tot * math.log(max(k, 2)))
    return {
        "hedge_weights": [float(x) for x in hedge_w],
        "ucb_exploration_bonus": [float(x) for x in ucb_bonus],
        "hedge_regret_bound": float(regret_bound),
        "best_expert_idx": int(np.argmax(hedge_w)),
    }


def compute_bonus_hedge_and_freebet_ev(
    back_decimal_odds: float,
    lay_decimal_odds: float,
    stake: float = 100.0,
    stake_returned: bool = False,
    lay_commission: float = 0.0,
) -> Dict[str, float]:
    """louaih_bonus-hedge.json + JacobiusMakes_parlay-api-js.json:
    Exact hedge / free-bet conversion ratio and locked arbitrage expectation.
    """
    ob = max(float(back_decimal_odds), 1.01)
    ol = max(float(lay_decimal_odds), 1.01)
    s = max(float(stake), 1.0)
    comm = float(np.clip(lay_commission, 0.0, 0.25))

    payout_if_back_wins = s * ob if stake_returned else s * (ob - 1.0)
    # Optimal hedge stake: back wins -> payout_if_back_wins - hedge * (ol - 1); back loses -> hedge*(1 - comm)
    denom = max(ol - comm, 1.01)
    hedge_stake = payout_if_back_wins / denom
    profit_back_wins = payout_if_back_wins - hedge_stake * (ol - 1.0)
    profit_lay_wins = hedge_stake * (1.0 - comm)
    if stake_returned:
        profit_back_wins -= s
        profit_lay_wins -= s
    locked_profit = 0.5 * (profit_back_wins + profit_lay_wins)
    return {
        "optimal_hedge_stake": float(hedge_stake),
        "profit_if_back_wins": float(profit_back_wins),
        "profit_if_lay_wins": float(profit_lay_wins),
        "locked_profit": float(locked_profit),
        "conversion_ratio": float(locked_profit / s),
    }


def compute_slo_multiwindow_burn_rate(
    error_rate_short: float,
    error_rate_long: float,
    slo_target: float = 0.995,
    short_threshold: float = 14.4,
    long_threshold: float = 6.0,
) -> Dict[str, Any]:
    """Charity Majors et al. ('Observability Engineering', 2e) + Ben Stopford ('Designing Event-Driven Systems'):
    Google SRE multi-window, multi-burn-rate SLO alert policy for settlement/ingest pipelines.
    """
    budget = max(1.0 - float(slo_target), 1e-6)
    burn_short = max(0.0, float(error_rate_short)) / budget
    burn_long = max(0.0, float(error_rate_long)) / budget
    page = bool(burn_short >= float(short_threshold) and burn_long >= float(long_threshold))
    return {
        "error_budget": float(budget),
        "burn_rate_short": float(burn_short),
        "burn_rate_long": float(burn_long),
        "page_alert": page,
        "status": "PAGE_CRITICAL" if page else ("WARN_ELEVATED" if burn_short >= short_threshold else "HEALTHY"),
    }


def compute_4d_training_memory_budget(
    params_billions: float,
    seq_len: int,
    micro_batch: int,
    hidden_size: int = 4096,
    num_layers: int = 32,
    dp: int = 1,
    tp: int = 1,
    pp: int = 1,
    zero_stage: int = 2,
    activation_checkpointing: bool = True,
) -> Dict[str, float]:
    """HuggingFace ('HF_ULTRASCALE_PLAYBOOK.pdf') + Fleuret ('Little Book of Deep Learning'):
    Analytical 4D parallelism (DP + TP + PP + ZeRO-0/1/2/3) per-GPU GB memory budget.
    """
    p_bytes_total = max(0.05, float(params_billions)) * 1e9
    tp_n = max(1, int(tp))
    pp_n = max(1, int(pp))
    dp_n = max(1, int(dp))
    model_shard = tp_n * pp_n

    # Mixed precision bf16 weights (2B), bf16 grads (2B), AdamW fp32 master+m+v (12B)
    w_shard = dp_n if int(zero_stage) >= 3 else 1
    g_shard = dp_n if int(zero_stage) >= 2 else 1
    o_shard = dp_n if int(zero_stage) >= 1 else 1

    gb = 1024.0 ** 3
    weights_gb = (2.0 * p_bytes_total / (model_shard * w_shard)) / gb
    grads_gb = (2.0 * p_bytes_total / (model_shard * g_shard)) / gb
    optim_gb = (12.0 * p_bytes_total / (model_shard * o_shard)) / gb

    # Transformer activation footprint approximation across micro-batch * seq_len * hidden * layers
    b_val = max(1, int(micro_batch))
    s_val = max(64, int(seq_len))
    h_val = max(256, int(hidden_size))
    l_val = max(1, int(num_layers)) / pp_n
    bytes_per_token_layer = 2.0 * h_val * (1.5 if activation_checkpointing else 10.0)
    act_gb = (b_val * s_val * l_val * bytes_per_token_layer / tp_n) / gb
    total_gb = weights_gb + grads_gb + optim_gb + act_gb
    return {
        "weights_gb": float(weights_gb),
        "grads_gb": float(grads_gb),
        "optimizer_gb": float(optim_gb),
        "activations_gb": float(act_gb),
        "total_per_gpu_gb": float(total_gb),
    }


__all__ = [
    "reverse_engineer_alt_ladder_pricing_kernel",
    "compute_armstrong_damped_forecast_combination",
    "compute_levitin_bayes_base_rate_audit",
    "compute_hedge_and_ucb_ensemble_weights",
    "compute_bonus_hedge_and_freebet_ev",
    "compute_slo_multiwindow_burn_rate",
    "compute_4d_training_memory_budget",
]
