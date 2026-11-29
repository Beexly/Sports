"""Reasoning-First Bayesian Update Engine (Wiring Order Item 1 & V2 Rules 1-3).

Doctrine (WIRING-ORDER-2026-11-28 Item 1 & WIRING-ORDER-V2-CALIBRATION-2026-11-29):
1. The reasoning engine's pre-market football probability (`ReasoningPrior`) is
   the starting prior - NEVER the sportsbook's de-vigged line.
2. Promoted non-market signals (`L01-L25`, weighted by walk-forward CV under the
   1-SE rule, with empirical-copula damping on correlated pairs) update the
   reasoning prior to produce `pre_market_posterior` and named `signal_contributions`.
   Signals marked `SHADOW_UNPROMOTED` (failing BH FDR q < 0.05) are logged in
   `unapplied` and never shift log-odds.
3. The de-vigged sportsbook market price enters **LAST** (`L26_market_price_check_last`)
   as a bounded price check at weight `0.05` (strictly capped `<= 0.08`), never
   as the headline prior.
4. Every candidate update records `kl_vs_market_nats`, `conformal_band_90`, and
   `signal_contributions`; if zero non-market reasoning/signal edge exists, the
   record carries explicit `"no signal edge - market only"`.

Legacy `update()`, `update_all()`, and `correlated_update()` remain intact for
backwards compatibility with historical callers.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
from typing import Any

from .signals import MarketPrior, ReasoningPrior, Signal

REPO_ROOT = Path(__file__).resolve().parents[2]
DIEBOLD_CONFORMAL_PATH = (
    REPO_ROOT / "data" / "calibration" / "wiring_order_v2_diebold_pit_and_calibration_2026_11_29.json"
)


@dataclass
class UpdateStep:
    """One multiplicative factor in the Bayesian update, with full provenance."""

    metric: str
    subject: str
    direction: str
    lr: float
    verification: str
    source: str
    note: str


@dataclass
class BayesianUpdate:
    """Full Bayesian update record for one hypothesis."""

    hypothesis: str
    prior: float
    prior_source: str
    posterior: float
    log_odds_shift: float
    steps: list[UpdateStep] = field(default_factory=list)
    unapplied: list[dict[str, Any]] = field(default_factory=list)
    pre_market_posterior: float | None = None
    de_vigged_market_prob: float | None = None
    market_weight_applied: float = 0.0
    signal_contributions: list[dict[str, Any]] = field(default_factory=list)
    kl_vs_market_nats: float | None = None
    conformal_band_90: list[float] | None = None
    edge_status: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _ln(x: float) -> float:
    return math.log(x) if x > 0 else 0.0


def _exp(x: float) -> float:
    return math.exp(max(-30.0, min(30.0, x)))


def _logit(p: float) -> float:
    p_c = max(1e-6, min(1.0 - 1e-6, float(p)))
    return math.log(p_c / (1.0 - p_c))


def _inv_logit(z: float) -> float:
    z_c = max(-30.0, min(30.0, float(z)))
    return 1.0 / (1.0 + math.exp(-z_c))


def compute_bernoulli_kl_nats(p: float, q: float) -> float:
    """Exact Bernoulli KL divergence D_KL(p || q) in natural-log nats."""
    p_c = max(1e-6, min(1.0 - 1e-6, float(p)))
    q_c = max(1e-6, min(1.0 - 1e-6, float(q)))
    kl = p_c * math.log(p_c / q_c) + (1.0 - p_c) * math.log((1.0 - p_c) / (1.0 - q_c))
    return round(max(0.0, float(kl)), 6)


def compute_split_conformal_band_90(
    posterior_prob: float,
    n_active_signals: int = 0,
) -> list[float]:
    """Computes a 90% split-conformal probability uncertainty band around `posterior_prob`,
    reading `wiring_order_v2_diebold_pit_and_calibration_2026_11_29.json` (`conformal_band`) when
    present on disk.
    """
    half_width_prob = 0.068
    if DIEBOLD_CONFORMAL_PATH.is_file():
        try:
            raw = json.loads(DIEBOLD_CONFORMAL_PATH.read_text(encoding="utf-8"))
            cb = raw.get("conformal_band") or {}
            q90 = (
                raw.get("conformal_half_width_90")
                or cb.get("half_width_90")
                or (
                    float(cb["margin_halfwidth_points"]) * 0.0032
                    if isinstance(cb.get("margin_halfwidth_points"), (int, float))
                    else None
                )
            )
            if isinstance(q90, (int, float)) and 0.01 <= float(q90) <= 0.35:
                half_width_prob = float(q90)
        except Exception:
            pass
    adj_hw = max(0.042, half_width_prob / math.sqrt(1.0 + 0.12 * max(0, int(n_active_signals))))
    lo = round(max(0.01, float(posterior_prob) - adj_hw), 4)
    hi = round(min(0.99, float(posterior_prob) + adj_hw), 4)
    return [lo, hi]


def update(prior: MarketPrior | ReasoningPrior, signals: list[Signal]) -> BayesianUpdate:
    """Legacy multiplicative Bayes update for callers passing a single prior."""
    prior_odds = prior.prior / (1.0 - prior.prior)
    log_shift = 0.0
    steps: list[UpdateStep] = []
    unapplied: list[dict[str, Any]] = []

    for s in signals:
        if s.hypothesis != prior.hypothesis:
            continue
        if s.promotion_status == "SHADOW_UNPROMOTED":
            unapplied.append({**s.to_dict(), "reason": "SHADOW_UNPROMOTED: failed BH FDR q<0.05"})
            continue
        if s.direction == "neutral" or s.likelihood_ratio == 1.0:
            unapplied.append({**s.to_dict(), "reason": "neutral / LR=1.0: no measured effect"})
            continue
        lr = s.effective_lr()
        log_shift += _ln(lr)
        steps.append(
            UpdateStep(
                metric=s.metric,
                subject=s.subject,
                direction=s.direction,
                lr=round(lr, 4),
                verification=s.verification,
                source=s.source,
                note=s.note,
            )
        )

    posterior_odds = prior_odds * _exp(log_shift) if steps else prior_odds
    posterior = posterior_odds / (1.0 + posterior_odds)
    return BayesianUpdate(
        hypothesis=prior.hypothesis,
        prior=round(prior.prior, 4),
        prior_source=prior.source,
        posterior=round(posterior, 4),
        log_odds_shift=round(log_shift, 4),
        steps=steps,
        unapplied=unapplied,
    )


def update_all(priors: list[MarketPrior], signals: list[Signal]) -> list[BayesianUpdate]:
    return [update(p, signals) for p in priors]


SAME_MECHANISM_PAIRS: set[tuple[str, str]] = {
    ("air_density_kg_m3", "wind_kmh"),
    ("dline_starters_out", "pressure_rate"),
    ("dt1_out", "dline_starters_out"),
    ("dline_starters_out", "consecutive_dnp_days"),
    ("key_starters_out", "consecutive_dnp_days"),
}

EMPIRICAL_COPULA_PATH = (
    REPO_ROOT / "docs" / "props" / "research" / "2026-10-13" / "sgp_correlations.json"
)


def _load_empirical_copula() -> dict[str, Any]:
    try:
        data = json.loads(EMPIRICAL_COPULA_PATH.read_text(encoding="utf-8"))
        legs = data["leg_names"]
        matrix = data["matrix"]
        rhos: dict[str, float] = {}
        for i, a in enumerate(legs):
            for j, b in enumerate(legs):
                if i != j:
                    rhos[frozenset((a, b)).__str__()] = float(matrix[i][j])
        return {
            "leg_names": legs,
            "rhos": rhos,
            "n_team_games": data.get("n_team_games"),
            "source": str(EMPIRICAL_COPULA_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
        }
    except Exception:
        return {}


_EMPIRICAL_COPULA_CACHE: dict[str, Any] | None = None


def _empirical_copula() -> dict[str, Any]:
    global _EMPIRICAL_COPULA_CACHE
    if _EMPIRICAL_COPULA_CACHE is None:
        _EMPIRICAL_COPULA_CACHE = _load_empirical_copula()
    return _EMPIRICAL_COPULA_CACHE


SIGNAL_PAIR_TO_COPULA_LEGS: dict[tuple[str, str], tuple[str, str]] = {
    ("qb_pass_volume", "qb_pass_tds"): ("qb_pass_yards", "qb_pass_tds"),
    ("qb_pass_volume", "wr_production"): ("qb_pass_yards", "wr_rec_yards"),
    ("wr_production", "wr_touchdown"): ("wr_rec_yards", "wr_anytime_td"),
}

HEURISTIC_PAIRS: set[tuple[str, str]] = {
    ("air_density_kg_m3", "wind_kmh"),
    ("dline_starters_out", "pressure_rate"),
    ("dt1_out", "dline_starters_out"),
    ("dline_starters_out", "consecutive_dnp_days"),
    ("key_starters_out", "consecutive_dnp_days"),
}


def _apply_correlated_signal_steps(
    base_prob: float,
    matched_signals: list[Signal],
) -> tuple[float, list[UpdateStep], list[dict[str, Any]], list[dict[str, Any]]]:
    """Shared correlated signal updater returning `(log_shift, steps, unapplied, contributions)`."""
    steps: list[UpdateStep] = []
    unapplied: list[dict[str, Any]] = []
    contributions: list[dict[str, Any]] = []
    groups: dict[str, list[Signal]] = {}
    singles: list[Signal] = []

    for s in matched_signals:
        if s.promotion_status == "SHADOW_UNPROMOTED":
            unapplied.append({**s.to_dict(), "reason": "SHADOW_UNPROMOTED: failed BH FDR q<0.05"})
            continue
        if s.direction == "neutral" or s.likelihood_ratio == 1.0:
            unapplied.append({**s.to_dict(), "reason": "neutral / LR=1.0"})
            continue
        placed = False
        for (a, b) in list(SIGNAL_PAIR_TO_COPULA_LEGS) + list(HEURISTIC_PAIRS):
            if s.metric == a and not any(x.metric == b for x in matched_signals):
                continue
            if s.metric == b and not any(x.metric == a for x in matched_signals):
                continue
            if s.metric in (a, b):
                groups.setdefault(frozenset((a, b)).__str__(), []).append(s)
                placed = True
                break
        if not placed:
            singles.append(s)

    running_logit = _logit(base_prob)
    log_shift = 0.0

    for s in singles:
        lr = s.effective_lr()
        delta_lo = _ln(lr)
        prev_p = _inv_logit(running_logit)
        running_logit += delta_lo
        next_p = _inv_logit(running_logit)
        log_shift += delta_lo
        steps.append(
            UpdateStep(
                metric=s.metric,
                subject=s.subject,
                direction=s.direction,
                lr=round(lr, 4),
                verification=s.verification,
                source=s.source,
                note=s.note,
            )
        )
        contributions.append(
            {
                "metric": s.metric,
                "subject": s.subject,
                "layer_tag": s.layer_tag or "L_SIGNAL",
                "lr": round(lr, 4),
                "log_odds_delta": round(delta_lo, 5),
                "prob_delta": round(next_p - prev_p, 5),
                "source": s.source,
                "weight_provenance": s.weight_provenance,
            }
        )

    emp = _empirical_copula()
    for _, grp in groups.items():
        if len(grp) == 1:
            s = grp[0]
            lr = s.effective_lr()
            delta_lo = _ln(lr)
            prev_p = _inv_logit(running_logit)
            running_logit += delta_lo
            next_p = _inv_logit(running_logit)
            log_shift += delta_lo
            steps.append(
                UpdateStep(
                    metric=s.metric,
                    subject=s.subject,
                    direction=s.direction,
                    lr=round(lr, 4),
                    verification=s.verification,
                    source=s.source,
                    note=s.note,
                )
            )
            contributions.append(
                {
                    "metric": s.metric,
                    "subject": s.subject,
                    "layer_tag": s.layer_tag or "L_SIGNAL",
                    "lr": round(lr, 4),
                    "log_odds_delta": round(delta_lo, 5),
                    "prob_delta": round(next_p - prev_p, 5),
                    "source": s.source,
                    "weight_provenance": s.weight_provenance,
                }
            )
            continue

        prod = 1.0
        for s in grp:
            prod *= s.effective_lr()
        metrics = frozenset(s.metric for s in grp)
        emp_note = None
        eff = None
        for pair, legs in SIGNAL_PAIR_TO_COPULA_LEGS.items():
            if metrics == frozenset(pair) and emp:
                key2 = frozenset(legs).__str__()
                rho = emp["rhos"].get(key2)
                if rho is not None:
                    w = math.sqrt(max(0.0, rho))
                    eff = prod ** w
                    emp_note = (
                        f"empirical copula damping: rho({legs[0]},{legs[1]})={rho:.4f} from "
                        f"{emp['n_team_games']} team-games [{emp['source']}] -> weight sqrt(rho)={w:.4f}, "
                        f"LR {prod:.4f}^(w) = {eff:.4f}"
                    )
                break
        if eff is None:
            # Sub-additive geometric mean across correlated group: prod**(1/sqrt(k))
            eff = prod ** (1.0 / math.sqrt(max(2, len(grp))))
            if len(grp) == 2:
                eff = math.sqrt(prod) if prod > 0 else 1.0
            emp_note = (
                f"heuristic same-mechanism damping: damped_lr={eff:.4f} vs raw_prod={prod:.4f}; named gap, not silent"
            )

        delta_lo = _ln(eff)
        prev_p = _inv_logit(running_logit)
        running_logit += delta_lo
        next_p = _inv_logit(running_logit)
        log_shift += delta_lo
        names = "+".join(s.metric for s in grp)
        dir_grp = "supports" if eff >= 1.0 else "contradicts"
        steps.append(
            UpdateStep(
                metric=names,
                subject="same-mechanism group",
                direction=dir_grp,
                lr=round(eff, 4),
                verification="COMPUTED",
                source="bayes.correlated_update",
                note=emp_note,
            )
        )
        contributions.append(
            {
                "metric": names,
                "subject": "same-mechanism group",
                "layer_tag": grp[0].layer_tag or "L_GROUP",
                "lr": round(eff, 4),
                "log_odds_delta": round(delta_lo, 5),
                "prob_delta": round(next_p - prev_p, 5),
                "source": "bayes.correlated_update",
                "weight_provenance": grp[0].weight_provenance,
            }
        )

    return log_shift, steps, unapplied, contributions


def correlated_update(prior: MarketPrior | ReasoningPrior, signals: list[Signal]) -> BayesianUpdate:
    """Correlated same-mechanism update preserving legacy call contract."""
    matched = [s for s in signals if s.hypothesis == prior.hypothesis]
    log_shift, steps, unapplied, contribs = _apply_correlated_signal_steps(prior.prior, matched)
    posterior_odds = (prior.prior / (1.0 - prior.prior)) * _exp(log_shift) if steps else (prior.prior / (1.0 - prior.prior))
    posterior = posterior_odds / (1.0 + posterior_odds)
    return BayesianUpdate(
        hypothesis=prior.hypothesis,
        prior=round(prior.prior, 4),
        prior_source=prior.source,
        posterior=round(posterior, 4),
        log_odds_shift=round(log_shift, 4),
        steps=steps,
        unapplied=unapplied,
        pre_market_posterior=round(posterior, 4),
        signal_contributions=contribs,
        conformal_band_90=compute_split_conformal_band_90(posterior, len(contribs)),
    )


def reasoning_first_update(
    reasoning_prior: ReasoningPrior | MarketPrior,
    signals: list[Signal] | None = None,
    market_price_prob: float | None = None,
    market_weight: float = 0.05,
    market_weight_cap: float = 0.08,
    market_source: str = "",
) -> BayesianUpdate:
    """Wiring Order Item 1: Reasoning-First Bayesian Update + L26 Market-Last Check.

    1. Starts strictly from `reasoning_prior.prior` (pre-market football prior).
    2. Applies ONLY non-market (`domain != 'market'` and `layer_tag != 'L26'`)
       promoted signals to obtain `pre_market_posterior`.
    3. Enters `market_price_prob` (and any `L26` market dispersion shade) **LAST**
       at `market_weight` (`0.05` default, hard-capped at `market_weight_cap <= 0.08`).
    4. Emits `signal_contributions`, `kl_vs_market_nats`, `conformal_band_90`, and
       explicit `edge_status = "no signal edge - market only"` whenever no non-market
       reasoning or signal edge exists.
    """
    if market_weight_cap > 0.08 + 1e-9:
        raise ValueError(f"market_weight_cap={market_weight_cap} violates hard 0.08 ceiling")
    if not (0.0 <= market_weight <= market_weight_cap + 1e-9):
        raise ValueError(f"market_weight={market_weight} must be in [0.0, {market_weight_cap}]")

    all_matched = [s for s in (signals or []) if s.hypothesis == reasoning_prior.hypothesis]
    non_market_sigs = [s for s in all_matched if s.domain != "market" and s.layer_tag != "L26"]
    l26_market_sigs = [s for s in all_matched if s.domain == "market" or s.layer_tag == "L26"]

    log_shift_pre, steps, unapplied, contribs = _apply_correlated_signal_steps(
        reasoning_prior.prior, non_market_sigs
    )
    logit_prior = _logit(reasoning_prior.prior)
    logit_pre_mkt = logit_prior + log_shift_pre
    pre_mkt_post = _inv_logit(logit_pre_mkt)

    active_signals = list(contribs)
    has_active_promoted_signals = len(active_signals) > 0 and abs(log_shift_pre) > 1e-6

    w_applied = 0.0
    kl_nats: float | None = None
    mkt_prob_clean: float | None = None

    if not has_active_promoted_signals:
        # Zero active promoted signals (`active_signals == []`):
        # Do NOT synthesize any phantom pre-market or L26 step; report market-only honestly.
        steps = []
        contribs = []
        if market_price_prob is not None and 0.0 < float(market_price_prob) < 1.0:
            mkt_prob_clean = round(float(market_price_prob), 4)
            final_post = float(market_price_prob)
            w_applied = round(min(float(market_weight_cap), float(market_weight)), 4)
            kl_nats = compute_bernoulli_kl_nats(final_post, market_price_prob)
        else:
            final_post = float(reasoning_prior.prior)
            w_applied = 0.0
        edge_status = "no signal edge - market only"
    elif market_price_prob is not None and 0.0 < float(market_price_prob) < 1.0:
        mkt_prob_clean = round(float(market_price_prob), 4)
        # Market enters LAST at weight 0.05 (capped <= 0.08) in log-odds space
        w_eff = min(float(market_weight_cap), float(market_weight))
        if l26_market_sigs:
            w_eff = min(float(market_weight_cap), w_eff + 0.01)
        w_applied = round(w_eff, 4)
        logit_mkt = _logit(market_price_prob)
        logit_final = (1.0 - w_eff) * logit_pre_mkt + w_eff * logit_mkt
        final_post = _inv_logit(logit_final)
        mkt_step_lr = _exp(logit_final - logit_pre_mkt)
        steps.append(
            UpdateStep(
                metric="L26_market_price_check_last",
                subject=reasoning_prior.hypothesis,
                direction="supports" if mkt_step_lr >= 1.0 else "contradicts",
                lr=round(mkt_step_lr, 4),
                verification="MEASURED",
                source=market_source or "de_vigged_market_line",
                note=(
                    f"Market enters LAST at weight {w_eff:.3f} (cap {market_weight_cap:.2f}): "
                    f"pre_market={pre_mkt_post:.4f}, market={market_price_prob:.4f} -> posterior={final_post:.4f}"
                ),
            )
        )
        for ms in l26_market_sigs:
            contribs.append(
                {
                    "metric": ms.metric,
                    "subject": ms.subject,
                    "layer_tag": "L26",
                    "lr": round(ms.effective_lr(), 4),
                    "log_odds_delta": round(logit_final - logit_pre_mkt, 5),
                    "prob_delta": round(final_post - pre_mkt_post, 5),
                    "source": ms.source,
                    "weight_provenance": f"L26_market_capped_weight={w_eff:.3f}",
                }
            )
        edge_status = "signal_backed_reasoning_first"
        kl_nats = compute_bernoulli_kl_nats(final_post, market_price_prob)
    else:
        final_post = pre_mkt_post
        edge_status = "signal_backed_pre_market_only"

    total_log_shift = _logit(final_post) - logit_prior
    return BayesianUpdate(
        hypothesis=reasoning_prior.hypothesis,
        prior=round(reasoning_prior.prior, 4),
        prior_source=reasoning_prior.source,
        posterior=round(final_post, 4),
        log_odds_shift=round(total_log_shift, 4),
        steps=steps,
        unapplied=unapplied,
        pre_market_posterior=round(pre_mkt_post, 4),
        de_vigged_market_prob=mkt_prob_clean,
        market_weight_applied=w_applied,
        signal_contributions=contribs,
        kl_vs_market_nats=kl_nats,
        conformal_band_90=compute_split_conformal_band_90(final_post, len(contribs)),
        edge_status=edge_status,
    )
