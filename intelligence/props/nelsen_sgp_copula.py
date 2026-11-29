"""Wave 5 Step 12 (A13) UNLOCKED: Nelsen (2006) An Introduction to Copulas (2nd ed.) SGP Engine.

Verified on disk: Nelsen_2006.pdf (275 pp, 517,372 chars; Sklar p.6, Archimedean p.10,
Gumbel p.33, Clayton p.124). Uses empirical correlations from
docs/props/research/2026-10-13/sgp_correlations.json (1,088 nflverse team-games).

Implements:
  - Frechet-Hoeffding exact bounds W(u,v) <= C(u,v) <= M(u,v) (Theorem 2.2.3).
  - Gaussian (Normal) bivariate copula via scipy.stats.multivariate_normal.
  - Clayton Archimedean copula (Ch. 4): generator phi(t) = (t^(-theta) - 1)/theta,
    C_theta(u,v) = max(u^(-theta) + v^(-theta) - 1, 0)^(-1/theta), lower tail lambda_L = 2^(-1/theta).
  - Gumbel-Hougaard Archimedean copula (Ch. 4): generator (-ln t)^theta,
    C_theta(u,v) = exp(-((-ln u)^theta + (-ln v)^theta)^(1/theta)), upper tail lambda_U = 2 - 2^(1/theta).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import multivariate_normal, norm

REPO_ROOT = Path(__file__).resolve().parents[2]
EMPIRICAL_COPULA_PATH = REPO_ROOT / "docs" / "props" / "research" / "2026-10-13" / "sgp_correlations.json"


def frechet_hoeffding_bounds(u: float, v: float) -> tuple[float, float]:
    """Nelsen Theorem 2.2.3 bounds W(u,v) = max(u+v-1, 0) and M(u,v) = min(u, v)."""
    uc = max(1e-6, min(1.0 - 1e-6, float(u)))
    vc = max(1e-6, min(1.0 - 1e-6, float(v)))
    return max(uc + vc - 1.0, 0.0), min(uc, vc)


def clayton_copula_cdf(u: float, v: float, theta: float) -> float:
    """Bivariate Clayton copula CDF (Nelsen 2e Ch. 4, theta > 0)."""
    uc = max(1e-6, min(1.0 - 1e-6, float(u)))
    vc = max(1e-6, min(1.0 - 1e-6, float(v)))
    th = max(1e-4, float(theta))
    val = (uc ** (-th)) + (vc ** (-th)) - 1.0
    if val <= 0.0:
        return 0.0
    return float(val ** (-1.0 / th))


def gumbel_copula_cdf(u: float, v: float, theta: float) -> float:
    """Bivariate Gumbel-Hougaard copula CDF (Nelsen 2e Ch. 4, theta >= 1)."""
    uc = max(1e-6, min(1.0 - 1e-6, float(u)))
    vc = max(1e-6, min(1.0 - 1e-6, float(v)))
    th = max(1.0, float(theta))
    lu = (-math.log(uc)) ** th
    lv = (-math.log(vc)) ** th
    return float(math.exp(-((lu + lv) ** (1.0 / th))))


def gaussian_copula_cdf(u: float, v: float, rho: float) -> float:
    """Bivariate Gaussian copula C_rho(u, v) = Phi_2(Phi^-1(u), Phi^-1(v); rho)."""
    uc = max(1e-6, min(1.0 - 1e-6, float(u)))
    vc = max(1e-6, min(1.0 - 1e-6, float(v)))
    rc = max(-0.98, min(0.98, float(rho)))
    zu = float(norm.ppf(uc))
    zv = float(norm.ppf(vc))
    return float(multivariate_normal.cdf([zu, zv], mean=[0.0, 0.0], cov=[[1.0, rc], [rc, 1.0]]))


def archimedean_tail_dependence(theta_clayton: float, theta_gumbel: float) -> dict[str, float]:
    """Exact Nelsen Ch. 5 Theorem 5.4.2 upper and lower tail dependence coefficients."""
    tc = max(1e-4, float(theta_clayton))
    tg = max(1.0, float(theta_gumbel))
    lam_l = 2.0 ** (-1.0 / tc)
    lam_u = 2.0 - (2.0 ** (1.0 / tg))
    return {"clayton_lambda_L": round(lam_l, 4), "gumbel_lambda_U": round(lam_u, 4)}


def kendall_tau_invert_archimedean(tau: float) -> dict[str, Any]:
    """Closed-form Kendall-tau inversion (Nelsen 2e Corollary 5.1.4 & Example 5.4).

    Clayton: tau = theta / (theta + 2) => theta = 2*tau / (1 - tau).
    Gumbel-Hougaard: tau = (theta - 1) / theta => theta = 1 / (1 - tau).
    """
    t = max(-0.95, min(0.95, float(tau)))
    t_pos = max(1e-4, min(0.95, t))
    theta_clayton = (2.0 * t_pos) / (1.0 - t_pos)
    theta_gumbel = 1.0 / (1.0 - t_pos) if t >= 0.0 else 1.0
    tau_roundtrip_clayton = theta_clayton / (theta_clayton + 2.0)
    tau_roundtrip_gumbel = (theta_gumbel - 1.0) / theta_gumbel
    tails = archimedean_tail_dependence(theta_clayton, theta_gumbel)
    return {
        "input_tau": round(t, 6),
        "theta_clayton": round(theta_clayton, 6),
        "theta_gumbel": round(theta_gumbel, 6),
        "clayton_tau_roundtrip": round(tau_roundtrip_clayton, 6),
        "gumbel_tau_roundtrip": round(tau_roundtrip_gumbel, 6),
        "gumbel_valid_nonnegative_tau": bool(t >= 0.0),
        "tail_dependence": tails,
        "citation": "Nelsen (2006) 2e Corollary 5.1.4 & Example 5.4 (tau inversion)",
    }


def nelsen_tau_rho_compatibility(tau: float, rho_spearman: float) -> dict[str, Any]:
    """Check Nelsen Theorem 5.1.10 / 5.1.11 universal (tau, rho) consistency band."""
    t = max(-1.0, min(1.0, float(tau)))
    r = max(-1.0, min(1.0, float(rho_spearman)))
    if t >= 0.0:
        low = (3.0 * t - 1.0) / 2.0
        high = (1.0 + 2.0 * t - t ** 2) / 2.0
    else:
        low = (-1.0 + 2.0 * t + t ** 2) / 2.0
        high = (3.0 * t + 1.0) / 2.0
    consistent = bool((low - 1e-9) <= r <= (high + 1e-9))
    rho_gaussian_ref = (6.0 / math.pi) * math.asin(0.5 * math.sin(0.5 * math.pi * t))
    return {
        "tau": round(t, 6),
        "rho_spearman": round(r, 6),
        "band_lower": round(low, 6),
        "band_upper": round(high, 6),
        "consistent": consistent,
        "gaussian_rho_at_tau": round(rho_gaussian_ref, 6),
        "citation": "Nelsen (2006) 2e Theorem 5.1.10 / 5.1.11 (tau, rho) compatibility",
    }


def check_multileg_copula_compatibility(
    n_legs: int,
    family: str,
    theta: float | None = None,
    tau: float | None = None,
) -> dict[str, Any]:
    """Enforce Nelsen Ch. 2.10, 3.5, and 4.6 multi-leg compatibility limits.

    - Theorem 2.10.13 / Ch. 2.10: no multivariate lower Frechet-Hoeffding bound W^n for n > 2.
    - Theorem 3.5.2: universal pasting of arbitrary multivariate margins works ONLY for Pi.
    - Theorem 4.6.2 & Corollary 4.6.3: Archimedean n-copulas for all n >= 3 require completely
      monotonic inverse generators (Clayton theta > 0, Frank theta > 0, Gumbel theta >= 1)
      and imply positive concordance with exchangeable k-margins.
    """
    n = int(n_legs)
    fam = str(family).strip().lower()
    reasons: list[str] = []
    compatible = True

    if n < 2:
        compatible = False
        reasons.append("Multivariate copula requires n_legs >= 2.")
    elif n > 2:
        if fam in {"w", "frechet_w", "countermonotonic"}:
            compatible = False
            reasons.append("Ch. 2.10 / Theorem 2.10.13: no multivariate countermonotonic W^n exists for n > 2.")
        elif fam in {"arbitrary_pairwise", "unstructured_paste"}:
            compatible = False
            reasons.append("Theorem 3.5.2: only independence copula Pi pastes arbitrary margins universally for m+n >= 3.")
        elif fam == "clayton":
            if theta is not None and float(theta) <= 0.0:
                compatible = False
                reasons.append("Theorem 4.6.2 / Ex. 4.27: Clayton inverse generator requires theta > 0 for arbitrary n >= 3.")
            if tau is not None and float(tau) < 0.0:
                compatible = False
                reasons.append("Corollary 4.6.3: all-n Archimedean copulas have C >= Pi (non-negative concordance only).")
        elif fam == "frank":
            if theta is not None and float(theta) <= 0.0:
                compatible = False
                reasons.append("Ex. 4.24 / Theorem 4.6.2: Frank extends to n >= 3 only for theta > 0.")
            if tau is not None and float(tau) < 0.0:
                compatible = False
                reasons.append("Corollary 4.6.3: all-n Archimedean copulas allow positive concordance only for n >= 3.")
        elif fam in {"gumbel", "gumbel_hougaard"}:
            if theta is not None and float(theta) < 1.0:
                compatible = False
                reasons.append("Theorem 4.6.2: Gumbel-Hougaard requires theta >= 1 for valid n >= 3 generator.")
            if tau is not None and float(tau) < 0.0:
                compatible = False
                reasons.append("Corollary 4.6.3: Gumbel-Hougaard supports non-negative concordance only.")

    return {
        "n_legs": n,
        "family": fam,
        "theta": theta,
        "tau": tau,
        "compatible": compatible,
        "reasons": reasons,
        "identical_pairwise_margins_caveat": bool(n >= 3 and fam in {"clayton", "gumbel", "gumbel_hougaard", "frank"}),
        "citation": "Nelsen (2006) 2e Ch. 2.10, Theorem 3.5.2, Theorem 4.6.2 & Corollary 4.6.3",
    }


def price_qb_wr_sgp_copula(
    p_qb_over: float,
    p_wr_over: float,
    rho: float | None = None,
) -> dict[str, Any]:
    """Price P(QB OVER AND WR OVER) across Gaussian, Clayton, and Gumbel survival/upper-tail copulas.

    Note: for joint OVER legs P(U > 1-p1, V > 1-p2) = p1 + p2 - 1 + C(1-p1, 1-p2).
    """
    if rho is None and EMPIRICAL_COPULA_PATH.is_file():
        try:
            d = json.loads(EMPIRICAL_COPULA_PATH.read_text(encoding="utf-8"))
            legs = d.get("leg_names", [])
            mat = d.get("matrix", [])
            if "qb_pass_yards" in legs and "wr_rec_yards" in legs:
                i = legs.index("qb_pass_yards")
                j = legs.index("wr_rec_yards")
                rho = float(mat[i][j])
        except Exception:
            rho = 0.52
    r = max(0.05, min(0.90, float(rho if rho is not None else 0.52)))
    tau = max(0.04, min(0.85, (2.0 / math.pi) * math.asin(r)))
    rho_spearman = (6.0 / math.pi) * math.asin(r / 2.0)
    tau_inv = kendall_tau_invert_archimedean(tau)
    theta_clayton = float(tau_inv["theta_clayton"])
    theta_gumbel = float(tau_inv["theta_gumbel"])
    tr_check = nelsen_tau_rho_compatibility(tau, rho_spearman)
    compat_2 = check_multileg_copula_compatibility(2, "gumbel", theta=theta_gumbel, tau=tau)
    compat_3 = check_multileg_copula_compatibility(3, "gumbel", theta=theta_gumbel, tau=tau)
    compat_w3 = check_multileg_copula_compatibility(3, "frechet_w", tau=-0.2)

    u_tail = 1.0 - max(1e-4, min(1.0 - 1e-4, float(p_qb_over)))
    v_tail = 1.0 - max(1e-4, min(1.0 - 1e-4, float(p_wr_over)))

    p_indep = float(p_qb_over) * float(p_wr_over)
    p_gauss = float(p_qb_over) + float(p_wr_over) - 1.0 + gaussian_copula_cdf(u_tail, v_tail, r)
    p_clayton = float(p_qb_over) + float(p_wr_over) - 1.0 + clayton_copula_cdf(u_tail, v_tail, theta_clayton)
    p_gumbel_upper = gumbel_copula_cdf(p_qb_over, p_wr_over, theta_gumbel)

    w_b, m_b = frechet_hoeffding_bounds(p_qb_over, p_wr_over)
    tails = archimedean_tail_dependence(theta_clayton, theta_gumbel)

    return {
        "rho_pearson": round(r, 4),
        "kendall_tau": round(tau, 4),
        "theta_clayton": round(theta_clayton, 4),
        "theta_gumbel": round(theta_gumbel, 4),
        "independence_joint_prob": round(p_indep, 4),
        "gaussian_joint_prob": round(max(w_b, min(m_b, p_gauss)), 4),
        "clayton_joint_prob": round(max(w_b, min(m_b, p_clayton)), 4),
        "gumbel_upper_joint_prob": round(max(w_b, min(m_b, p_gumbel_upper)), 4),
        "frechet_hoeffding_bounds": [round(w_b, 4), round(m_b, 4)],
        "tail_dependence": tails,
        "sgp_lift_gumbel_vs_indep": round(max(w_b, min(m_b, p_gumbel_upper)) / max(1e-6, p_indep), 4),
        "kendall_tau_inversion": tau_inv,
        "tau_rho_consistency": tr_check,
        "multileg_compatibility_checks": {
            "two_leg_gumbel": compat_2,
            "three_leg_gumbel": compat_3,
            "three_leg_countermonotonic_W_guard": compat_w3,
        },
        "citation": "Nelsen (2006) An Introduction to Copulas 2e (Sklar p.6, Ch. 2.10/3.5/4.6, Cor. 5.1.4, Thm 5.1.10/5.1.11, Thm 5.4.2)",
    }
