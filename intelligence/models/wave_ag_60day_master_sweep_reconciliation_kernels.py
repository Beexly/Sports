"""Wave AG / Sovereign V52 Clean-Room Kernels from the 60-Day Master Sweep (BK-393..BK-402).

Synthesizes verified mathematical, statistical, governance, and provenance kernels surfaced
across the 60-day master sweep (2026-09-25..2026-11-24):
  - BK-393: 60-Day Sweep 6-Spelling Lane Normalizer, 14,438->14,437 Dedupe & Season-Footer Superseder
  - BK-394: nflfastR PR #618 Net-of-Next-Possession Dynamic Kickoff Expected Points (Line-Free)
  - BK-395: 553-Repo Deduplicated Provenance, Broken-404, Gist & Copyleft Quarantine Firewall
  - BK-396: Skillware (2611.07652) 0/1 Utility Selector, MCPHallu (2611.07689) & WikiTrace Guard
  - BK-397: Flow-Matching Uncached 2-Step Heun Trajectory Integrator vs Stale Cache (2611.19709)
  - BK-398: Reliance Representation Drift Monitor (2611.07071) & EvolvingInfra Tier Governor (2611.12304)
  - BK-399: Dixon-Coles (1997) Low-Score Tau Dependence & Exponential Time-Decay Weighting
  - BK-400: Thorp (2006) Track-2 Continuous Simultaneous Kelly & Diffusion Drawdown Cap
  - BK-401: Line-Free Brownian Terminal WP, Anisotropic Pitch-Control Covariance & Gust Hazard
  - BK-402: 72-Item Gap Audit Partition & Foundry Tier-B 21-Refusal Non-Fabrication Gate

All Track-1 kernels are strictly line-free (zero bookmaker inputs). Pure 7-bit ASCII float64.
"""
from __future__ import annotations

from math import lgamma
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy.special import erf

CANONICAL_LANE_MAP: Dict[str, str] = {
    "ig_for_you": "ig-for-you",
    "ig-for-you": "ig-for-you",
    "x_for_you": "x-for-you",
    "x-for-you": "x-for-you",
    "x_analytics": "x-analytics",
    "x-analytics": "x-analytics",
}

KNOWN_NON_REPO_HOSTS: Tuple[str, ...] = (
    "boxscorescout.com/",
    "courtsketch.com/",
    "houstonstressans.com/",
    "lineofevidence.com/",
    "nfl.com/",
    "platform.claude.com/",
    "statyx.io/",
    "sticktothemodel.com/",
)

KNOWN_404_REDIRECT_MAP: Dict[str, str] = {
    "yhilpisch/py4f": "UNRESOLVED_HTTP_404",
    "anthropics/mcp-adapter": "ANTHROPIC_ENGINEERING_POST_NOT_REPO_HTTP_404",
    "anomalyco/rune-runtime": "anomalyco/rune",
    "swirl-ai/ai-engineers-handbook": "UNRESOLVED_SWIRL_NOTEBOOKS_HTTP_404",
}

HARD_CAUTION_SLUGS: Tuple[str, ...] = ("itbrowser-net/undetectable-fingerprint-browser",)

COPYLEFT_OR_RESTRICTED_LICENSES: Tuple[str, ...] = (
    "GPL-2.0",
    "GPL-3.0",
    "AGPL-3.0",
    "CC-BY-NC-4.0",
    "POLYFORM-SHIELD",
    "NOASSERTION",
)

RESTRICTED_LEARN_ONLY_SLUGS: Tuple[str, ...] = (
    "projectphysx/fluidx3d",
    "nflverse/nflverse-pfr",
    "qwertygc/sonalpi",
    "google-deepmind/lab",
)

SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
HEX_GIST_RE = re.compile(r"^[0-9a-f]{16,}$", re.I)


def _norm_cdf(z: np.ndarray | float) -> np.ndarray | float:
    return 0.5 * (1.0 + erf(np.asarray(z, dtype=np.float64) / np.sqrt(2.0)))


def bk393_corpus_lane_normalizer_and_superseding_reconciler(
    records: Sequence[Mapping[str, Any]],
    analytics_snapshots: Optional[Sequence[Mapping[str, Any]]] = None,
    active_season: int = 2026,
) -> Dict[str, Any]:
    """BK-393: Normalize 6 lane spellings, dedupe (lane, item_key), & supersede stale season footers.

    Resolves the 14,438 MANIFEST -> 14,437 deduplicated (lane, item_key) reconciliation
    (e.g. duplicate @IGN NO-ID landing) and supersedes stale prior-season x-analytics captures.
    """
    raw_count = len(records)
    deduped: Dict[Tuple[str, str], Dict[str, Any]] = {}
    duplicate_keys: List[str] = []

    for rec in records:
        raw_lane = str(rec.get("lane", "")).strip()
        lane = CANONICAL_LANE_MAP.get(raw_lane, raw_lane.replace("_", "-"))
        item_key = str(rec.get("item_key", "")).strip()
        if not item_key:
            continue
        pair = (lane, item_key)
        verdict = str(rec.get("verdict") or "").strip()
        run_date = str(rec.get("run_date") or "").strip()

        if pair not in deduped:
            deduped[pair] = {
                "lane": lane,
                "item_key": item_key,
                "verdict": verdict,
                "run_date": run_date,
                "source_count": 1,
            }
        else:
            duplicate_keys.append(item_key)
            existing = deduped[pair]
            existing["source_count"] = int(existing["source_count"]) + 1
            if not existing["verdict"] and verdict:
                existing["verdict"] = verdict
            if run_date and (not existing["run_date"] or run_date < existing["run_date"]):
                existing["run_date"] = run_date

    per_lane: Dict[str, int] = {"ig-for-you": 0, "x-for-you": 0, "x-analytics": 0}
    lane_keys: Dict[str, set[str]] = {"ig-for-you": set(), "x-for-you": set(), "x-analytics": set()}
    all_keys: set[str] = set()
    for (lane, item_key) in deduped:
        per_lane[lane] = per_lane.get(lane, 0) + 1
        lane_keys.setdefault(lane, set()).add(item_key)
        all_keys.add(item_key)

    cross_lane_shared = len(lane_keys["x-for-you"] & lane_keys["x-analytics"])

    superseded_items: List[Dict[str, Any]] = []
    active_items: List[Dict[str, Any]] = []
    if analytics_snapshots:
        grouped: Dict[str, List[Mapping[str, Any]]] = {}
        for snap in analytics_snapshots:
            fam = str(snap.get("metric_family", "default"))
            grouped.setdefault(fam, []).append(snap)
        for fam, group in grouped.items():
            ordered = sorted(
                group,
                key=lambda s: (int(s.get("footer_season", 0)), str(s.get("captured_date", ""))),
                reverse=True,
            )
            winner = ordered[0]
            active_items.append(
                {
                    "metric_family": fam,
                    "footer_season": int(winner.get("footer_season", 0)),
                    "captured_date": str(winner.get("captured_date", "")),
                    "row_count": int(winner.get("row_count", 0)),
                }
            )
            for loser in ordered[1:]:
                if int(loser.get("footer_season", 0)) < int(winner.get("footer_season", 0)):
                    superseded_items.append(
                        {
                            "metric_family": fam,
                            "stale_footer_season": int(loser.get("footer_season", 0)),
                            "superseded_by_season": int(winner.get("footer_season", 0)),
                            "stale_date": str(loser.get("captured_date", "")),
                        }
                    )

    return {
        "kernel": "BK-393",
        "raw_record_count": int(raw_count),
        "unique_lane_item_count": len(deduped),
        "duplicate_in_lane_count": len(duplicate_keys),
        "duplicate_keys_resolved": sorted(set(duplicate_keys)),
        "per_lane_counts": per_lane,
        "globally_distinct_item_keys": len(all_keys),
        "x_cross_lane_shared_keys": int(cross_lane_shared),
        "active_analytics_snapshots": active_items,
        "superseded_analytics_snapshots": superseded_items,
        "reconciled_records": list(deduped.values()),
    }


def bk394_nflfastr_pr618_net_next_possession_ep_kernel(
    raw_score_pts: float,
    pre_snap_ep: float,
    opp_touchback_30_ep: float = 1.18,
    opp_return_avg_ep: float = 1.04,
    touchback_rate: float = 0.68,
    xp_expected_pts: float = 0.94,
    fg_make_prob: float = 1.0,
    opp_missed_fg_ep: float = 1.65,
    opp_legacy_25_ep: float = 0.82,
) -> Dict[str, Any]:
    """BK-394: Clean-room nflfastR PR #618 scoring play EP net of opponent next-possession kickoff EP."""
    tb = float(np.clip(touchback_rate, 0.0, 1.0))
    opp_post_kickoff_ep = tb * float(opp_touchback_30_ep) + (1.0 - tb) * float(opp_return_avg_ep)
    opp_leg = float(opp_legacy_25_ep)

    score_kind = int(round(raw_score_pts))
    if score_kind == 6:
        gross_ep = 6.0 + float(xp_expected_pts)
        net_score_ep = gross_ep - opp_post_kickoff_ep
        legacy_net_ep = gross_ep - opp_leg
    elif score_kind == 3:
        p_fg = float(np.clip(fg_make_prob, 0.0, 1.0))
        gross_ep = 3.0 * p_fg
        net_score_ep = p_fg * (3.0 - opp_post_kickoff_ep) - (1.0 - p_fg) * float(opp_missed_fg_ep)
        legacy_net_ep = p_fg * (3.0 - opp_leg) - (1.0 - p_fg) * float(opp_missed_fg_ep)
    else:
        gross_ep = float(raw_score_pts)
        net_score_ep = gross_ep - opp_post_kickoff_ep
        legacy_net_ep = gross_ep - opp_leg

    net_epa_delta = net_score_ep - float(pre_snap_ep)
    dynamic_kickoff_compression = legacy_net_ep - net_score_ep
    return {
        "kernel": "BK-394",
        "line_free": True,
        "gross_expected_pts": float(gross_ep),
        "opp_post_kickoff_ep": float(opp_post_kickoff_ep),
        "net_next_possession_ep": float(net_score_ep),
        "legacy_25yd_net_ep": float(legacy_net_ep),
        "dynamic_kickoff_ep_compression": float(dynamic_kickoff_compression),
        "net_epa_delta": float(net_epa_delta),
    }


def bk395_github_553_repo_provenance_and_404_gist_firewall(
    candidate_slug: str,
    license_spdx: str = "MIT",
    commercial_runtime_requested: bool = False,
) -> Dict[str, Any]:
    """BK-395: Enforce 553-repo clean provenance, rejecting 404/gist/Pages/domain/copyleft leaks."""
    slug = str(candidate_slug or "").strip()
    if slug.lower().endswith(".git"):
        slug = slug[:-4]
    low = slug.lower()
    lic = str(license_spdx or "UNKNOWN").strip().upper()

    if ".github.io/" in low:
        return {"kernel": "BK-395", "allowed": False, "status": "REJECTED_GITHUB_PAGES_HOST", "canonical_slug": slug}

    for host in KNOWN_NON_REPO_HOSTS:
        if low.startswith(host) or f"/{host}" in low:
            return {"kernel": "BK-395", "allowed": False, "status": "REJECTED_NON_REPO_WEB_DOMAIN", "canonical_slug": slug}

    if not SLUG_RE.match(slug):
        return {"kernel": "BK-395", "allowed": False, "status": "REJECTED_MALFORMED_FRAGMENT", "canonical_slug": slug}

    owner, repo = low.split("/", 1)
    if "." in owner or HEX_GIST_RE.match(repo) or (owner == "karpathy" and repo.startswith("442a6")):
        kind = "REJECTED_GIST_NOT_REPO" if (HEX_GIST_RE.match(repo) or repo.startswith("442a6")) else "REJECTED_NON_REPO_WEB_DOMAIN"
        return {"kernel": "BK-395", "allowed": False, "status": kind, "canonical_slug": slug}

    if low in KNOWN_404_REDIRECT_MAP:
        target = KNOWN_404_REDIRECT_MAP[low]
        return {
            "kernel": "BK-395",
            "allowed": False,
            "status": "BLOCKED_HTTP_404_BROKEN_SOURCE",
            "canonical_slug": target if "/" in target else slug,
            "resolution_note": target,
        }

    if low in HARD_CAUTION_SLUGS:
        return {"kernel": "BK-395", "allowed": False, "status": "QUARANTINED_HARD_CAUTION", "canonical_slug": slug}

    is_restricted_license = any(tok in lic for tok in COPYLEFT_OR_RESTRICTED_LICENSES) or low in RESTRICTED_LEARN_ONLY_SLUGS
    if is_restricted_license and commercial_runtime_requested:
        return {
            "kernel": "BK-395",
            "allowed": False,
            "status": "QUARANTINED_NON_COMMERCIAL_OR_COPYLEFT",
            "license_spdx": lic,
            "canonical_slug": slug,
        }

    status = "LEARN_ONLY_CLEAN_ROOM_ALLOWED" if is_restricted_license else "COMMERCIAL_CLEAN_ROOM_ELIGIBLE"
    return {
        "kernel": "BK-395",
        "allowed": True,
        "status": status,
        "license_spdx": lic,
        "canonical_slug": slug,
    }


def bk396_skillware_capability_selector_and_mcphallu_guard(
    module_utilities: Sequence[float],
    module_token_costs: Sequence[float],
    token_budget: float,
    reasoning_consistency: float,
    schema_param_fidelity: float,
    memory_trace_linked: bool,
) -> Dict[str, Any]:
    """BK-396: Exact 0/1 Skillware capability selection within token budget + MCPHallu/WikiTrace guard."""
    utils = np.asarray(module_utilities, dtype=np.float64)
    costs = np.asarray(module_token_costs, dtype=np.float64)
    if utils.shape != costs.shape or utils.ndim != 1:
        raise ValueError("module_utilities and module_token_costs must have equal 1D shape")
    n = len(utils)
    budget = max(0.0, float(token_budget))

    selected_indices: List[int] = []
    if n <= 18:
        best_val = -1.0
        best_cost = 0.0
        best_mask = 0
        for mask in range(1 << n):
            bit_arr = np.array([(mask >> i) & 1 for i in range(n)], dtype=np.float64)
            tot_cost = float(np.dot(bit_arr, costs))
            if tot_cost <= budget + 1e-12:
                tot_util = float(np.dot(bit_arr, utils))
                if tot_util > best_val + 1e-12 or (abs(tot_util - best_val) <= 1e-12 and tot_cost < best_cost):
                    best_val = tot_util
                    best_cost = tot_cost
                    best_mask = mask
        selected_indices = [i for i in range(n) if (best_mask >> i) & 1]
    else:
        density = utils / np.maximum(costs, 1.0)
        order = np.argsort(-density)
        rem = budget
        for i in order:
            c_i = float(costs[i])
            if c_i <= rem + 1e-12 and float(utils[i]) > 0.0:
                selected_indices.append(int(i))
                rem -= c_i

    r = float(np.clip(reasoning_consistency, 0.0, 1.0))
    s = float(np.clip(schema_param_fidelity, 0.0, 1.0))
    m = 1.0 if memory_trace_linked else 0.0
    mcphallu_risk = 1.0 - r * s * m

    return {
        "kernel": "BK-396",
        "selected_indices": selected_indices,
        "selected_utility": float(np.sum(utils[selected_indices])) if selected_indices else 0.0,
        "selected_token_cost": float(np.sum(costs[selected_indices])) if selected_indices else 0.0,
        "token_budget": budget,
        "mcphallu_joint_risk": float(mcphallu_risk),
        "wikitrace_lesson_allowed": bool(memory_trace_linked),
    }


def bk397_flow_matching_uncached_2step_trajectory_integrator(
    x0: Sequence[float] | float,
    a_decay: float = -0.35,
    b_drive: float = 1.25,
    omega: float = 1.75,
    dt: float = 0.5,
    n_steps: int = 2,
) -> Dict[str, Any]:
    """BK-397: Uncached 2-step Heun ODE integrator vs stale cached feature drift (arXiv:2611.19709)."""
    x_init = np.atleast_1d(np.asarray(x0, dtype=np.float64)).copy()

    def f_drift(t_val: float, state: np.ndarray) -> np.ndarray:
        return float(a_decay) * state + float(b_drive) * np.cos(float(omega) * float(t_val))

    total_t = float(dt) * int(n_steps)
    fine_steps = 400
    h_fine = total_t / fine_steps
    x_exact = x_init.copy()
    t_cur = 0.0
    for _ in range(fine_steps):
        k1 = f_drift(t_cur, x_exact)
        k2 = f_drift(t_cur + 0.5 * h_fine, x_exact + 0.5 * h_fine * k1)
        k3 = f_drift(t_cur + 0.5 * h_fine, x_exact + 0.5 * h_fine * k2)
        k4 = f_drift(t_cur + h_fine, x_exact + h_fine * k3)
        x_exact = x_exact + (h_fine / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        t_cur += h_fine

    x_heun = x_init.copy()
    t_cur = 0.0
    for _ in range(int(n_steps)):
        k1 = f_drift(t_cur, x_heun)
        x_pred = x_heun + float(dt) * k1
        k2 = f_drift(t_cur + float(dt), x_pred)
        x_heun = x_heun + 0.5 * float(dt) * (k1 + k2)
        t_cur += float(dt)

    cached_v = f_drift(0.0, x_init)
    x_cached = x_init + total_t * cached_v

    heun_err = float(np.linalg.norm(x_heun - x_exact))
    cached_err = float(np.linalg.norm(x_cached - x_exact))
    return {
        "kernel": "BK-397",
        "line_free": True,
        "uncached_heun_state": [float(v) for v in x_heun],
        "cached_stale_state": [float(v) for v in x_cached],
        "exact_rk4_state": [float(v) for v in x_exact],
        "heun_l2_error": heun_err,
        "cached_l2_error": cached_err,
        "heun_beats_stale_cache": bool(heun_err < cached_err),
    }


def bk398_reliance_representation_drift_and_evolvinginfra_governor(
    ref_activations: Sequence[Sequence[float]],
    live_activations: Sequence[Sequence[float]],
    queue_depth: int,
    reasoning_complexity: float,
    drift_threshold: float = 0.45,
) -> Dict[str, Any]:
    """BK-398: Mechanistic activation-space drift monitor (2611.07071) & tier routing (2611.12304)."""
    ref = np.asarray(ref_activations, dtype=np.float64)
    live = np.asarray(live_activations, dtype=np.float64)
    if ref.ndim != 2 or live.ndim != 2 or ref.shape[1] != live.shape[1]:
        raise ValueError("ref_activations and live_activations must be 2D arrays with matching latent dim")

    d = ref.shape[1]
    mu_ref = np.mean(ref, axis=0)
    mu_live = np.mean(live, axis=0)
    var_ref = float(np.mean(np.var(ref, axis=0)) + 1e-8)
    var_live = float(np.mean(np.var(live, axis=0)) + 1e-8)

    mean_shift_norm = float(np.linalg.norm(mu_live - mu_ref) / np.sqrt(d * var_ref))
    cov_trace_log_ratio = abs(float(np.log(var_live / var_ref)))
    denom = float(np.linalg.norm(mu_ref) * np.linalg.norm(mu_live))
    cos_sim = float(np.dot(mu_ref, mu_live) / denom) if denom > 1e-12 else 1.0
    cos_sim = float(np.clip(cos_sim, -1.0, 1.0))

    composite_drift = mean_shift_norm + 0.35 * cov_trace_log_ratio + 0.5 * (1.0 - cos_sim)
    drift_alert = bool(composite_drift > float(drift_threshold))

    cx = float(np.clip(reasoning_complexity, 0.0, 1.0))
    if drift_alert or cx >= 0.75:
        route_tier = "FRONTIER_REASONING"
    elif cx >= 0.35 or int(queue_depth) <= 4:
        route_tier = "LOCAL_FLASH"
    else:
        route_tier = "FREE_WORKHORSE"

    return {
        "kernel": "BK-398",
        "mean_shift_norm": mean_shift_norm,
        "cov_trace_log_ratio": cov_trace_log_ratio,
        "mean_cosine_similarity": cos_sim,
        "representation_drift_score": float(composite_drift),
        "drift_alert": drift_alert,
        "evolving_infra_tier": route_tier,
    }


def _poisson_pmf(lam: float, k_max: int) -> np.ndarray:
    ks = np.arange(k_max + 1, dtype=np.float64)
    log_p = ks * np.log(max(lam, 1e-12)) - float(lam) - np.array([lgamma(float(k) + 1.0) for k in ks])
    return np.exp(log_p)


def bk399_dixon_coles_low_score_tau_and_exponential_time_decay(
    lam_home: float,
    lam_away: float,
    rho_dc: float = -0.08,
    days_ago: Optional[Sequence[float]] = None,
    xi_decay: float = 0.0065,
    max_goals: int = 20,
) -> Dict[str, Any]:
    """BK-399: Exact Dixon-Coles (1997) low-score tau dependence preserving Poisson marginals."""
    lh = max(1e-6, float(lam_home))
    la = max(1e-6, float(lam_away))
    rho_min = -min(1.0, 1.0 / (lh * la))
    rho_max = min(1.0 / lh, 1.0 / la)
    rho = float(np.clip(rho_dc, rho_min + 1e-9, rho_max - 1e-9))

    p_h = _poisson_pmf(lh, max_goals)
    p_a = _poisson_pmf(la, max_goals)
    joint = np.outer(p_h, p_a)

    tau = np.ones_like(joint)
    tau[0, 0] = 1.0 - lh * la * rho
    tau[0, 1] = 1.0 + lh * rho
    tau[1, 0] = 1.0 + la * rho
    tau[1, 1] = 1.0 - rho
    joint = joint * tau

    total_mass = float(np.sum(joint))
    row_marginal_err = float(np.max(np.abs(np.sum(joint, axis=1) - p_h)))
    col_marginal_err = float(np.max(np.abs(np.sum(joint, axis=0) - p_a)))

    pmf = joint / total_mass
    p_home_win = float(np.sum(np.tril(pmf, k=-1)))
    p_draw = float(np.trace(pmf))
    p_away_win = float(np.sum(np.triu(pmf, k=1)))

    decay_weights: Optional[List[float]] = None
    if days_ago is not None:
        dt_arr = np.maximum(0.0, np.asarray(days_ago, dtype=np.float64))
        w = np.exp(-float(xi_decay) * dt_arr)
        decay_weights = [float(v) for v in w]

    return {
        "kernel": "BK-399",
        "line_free": True,
        "rho_clipped": rho,
        "min_tau_factor": float(np.min(tau)),
        "raw_pmf_mass_error": abs(total_mass - 1.0),
        "row_marginal_max_error": row_marginal_err,
        "col_marginal_max_error": col_marginal_err,
        "p_home_win": p_home_win,
        "p_draw": p_draw,
        "p_away_win": p_away_win,
        "time_decay_weights": decay_weights,
    }


def bk400_thorp_continuous_simultaneous_kelly_and_drawdown_cap(
    edge_vec: Sequence[float],
    cov_matrix: Sequence[Sequence[float]],
    max_drawdown_prob: float = 0.05,
    drawdown_limit: float = 0.20,
    fractional_cap: float = 0.25,
    ridge_reg: float = 1e-4,
) -> Dict[str, Any]:
    """BK-400: Track-2 Thorp (2006) simultaneous Kelly solver with diffusion drawdown scaling."""
    mu = np.asarray(edge_vec, dtype=np.float64)
    cov = np.asarray(cov_matrix, dtype=np.float64)
    if cov.shape != (len(mu), len(mu)):
        raise ValueError("cov_matrix must be square matching edge_vec")

    cov_reg = cov + float(ridge_reg) * np.eye(len(mu))
    w_raw = np.clip(np.linalg.solve(cov_reg, mu), 0.0, None)

    beta = float(np.clip(max_drawdown_prob, 1e-6, 0.99))
    dd_lim = float(np.clip(drawdown_limit, 1e-4, 0.95))
    c_drawdown = 2.0 / (1.0 + np.log(beta) / np.log(1.0 - dd_lim))
    c_star = min(float(fractional_cap), float(c_drawdown))

    w_scaled = c_star * w_raw
    port_mu = float(np.dot(w_scaled, mu))
    port_var = float(w_scaled @ cov_reg @ w_scaled)
    port_growth = port_mu - 0.5 * port_var
    exponent = max(0.0, (2.0 / max(c_star, 1e-9)) - 1.0)
    realized_dd_prob = float((1.0 - dd_lim) ** exponent)

    return {
        "kernel": "BK-400",
        "track": "TRACK_2_EXECUTION_ONLY",
        "track1_contamination": 0.0,
        "full_kelly_weights": [float(v) for v in w_raw],
        "fractional_multiplier": float(c_star),
        "recommended_weights": [float(v) for v in w_scaled],
        "portfolio_expected_growth": float(port_growth),
        "continuous_drawdown_prob": realized_dd_prob,
        "drawdown_bound_satisfied": bool(realized_dd_prob <= beta + 1e-12),
    }


def bk401_spatial_weather_hazard_and_winprob_patent_cleanroom_kernel(
    score_diff: float,
    seconds_remaining: float,
    sigma_per_sqrt_sec: float = 0.22,
    player_speed_mps: float = 7.5,
    heading_rad: float = 0.0,
    wind_gust_samples_mph: Optional[Sequence[float]] = None,
    gust_threshold_mph: float = 20.0,
) -> Dict[str, Any]:
    """BK-401: Track-1 boundary-consistent Brownian WP, velocity pitch ellipse & gust hazard."""
    tau = max(0.0, float(seconds_remaining))
    ds = float(score_diff)
    if tau <= 1e-9:
        wp = 1.0 if ds > 0.0 else (0.0 if ds < 0.0 else 0.5)
    else:
        wp = float(_norm_cdf(ds / (max(1e-6, float(sigma_per_sqrt_sec)) * np.sqrt(tau))))

    spd = max(0.0, float(player_speed_mps))
    r_base = 4.0
    kappa = 0.14
    a = r_base * (1.0 + kappa * spd)
    b = r_base / np.sqrt(1.0 + kappa * spd)
    c_th, s_th = np.cos(float(heading_rad)), np.sin(float(heading_rad))
    rot = np.array([[c_th, -s_th], [s_th, c_th]], dtype=np.float64)
    cov_spatial = rot @ np.diag([a * a, b * b]) @ rot.T
    eigvals = np.linalg.eigvalsh(cov_spatial)

    if wind_gust_samples_mph:
        gusts = np.asarray(wind_gust_samples_mph, dtype=np.float64)
        emp_exceed = float(np.mean(gusts > float(gust_threshold_mph)))
    else:
        emp_exceed = 0.0

    return {
        "kernel": "BK-401",
        "line_free": True,
        "terminal_consistent_win_prob": float(wp),
        "pitch_control_cov_matrix": [[float(x) for x in row] for row in cov_spatial],
        "pitch_control_min_eigval": float(np.min(eigvals)),
        "pitch_control_spd": bool(np.min(eigvals) > 0.0),
        "gust_exceedance_prob": float(emp_exceed),
    }


def bk402_gap72_triage_and_foundry_21refusal_honesty_gate(
    ocr_quality_tier: str = "CLEAN",
    source_accessible: bool = True,
    gap_counts: Optional[Mapping[str, int]] = None,
) -> Dict[str, Any]:
    """BK-402: Enforce 72-item Gap Audit partition & Foundry 21-Refusal anti-fabrication law."""
    counts = dict(
        gap_counts
        or {
            "authorized_closable": 41,
            "founder_gated": 7,
            "hermes_lane": 3,
            "closed_by_design_or_source_loss": 21,
        }
    )
    total_gaps = sum(int(v) for v in counts.values())
    tier = str(ocr_quality_tier or "CLEAN").strip().upper()
    refuse = (tier == "DAMAGED") or (not bool(source_accessible))
    return {
        "kernel": "BK-402",
        "gap_counts": counts,
        "gap_total_verified": total_gaps == 72,
        "ocr_quality_tier": tier,
        "source_accessible": bool(source_accessible),
        "refuse_primitive_fabrication": refuse,
        "disposition": "UNTESTED_QUEUED_FOR_EVALUATION" if refuse else "EXTRACTION_ELIGIBLE",
    }
