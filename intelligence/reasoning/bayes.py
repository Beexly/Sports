"""L4 — Bayesian update of the reasoning engine's matchup prior by ingested signals.

Doctrine (2026-10-29 / WIRING-ORDER Item 1):
1. Start with the reasoning engine's OWN matchup estimate (or explicit prior).
2. Apply every ingested signal multiplicatively (dampened for same-mechanism correlation).
3. Enter the market de-vigged line LAST as a small price-check (default weight 0.05,
   hard cap 0.08). Never treat the market line as the engine's unchallenged prior.
4. Show per-signal contributions and explicitly stamp "no signal edge — market only"
   when a candidate has no signal edge beyond the de-vigged line.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

from dataclasses import dataclass, field, asdict
from typing import Any

from .signals import MarketPrior, Signal

MARKET_CHECK_WEIGHT_DEFAULT = 0.05
MARKET_CHECK_WEIGHT_CAP = 0.08


def market_price_check(
    engine_posterior: float,
    market_devig_prob: float,
    weight: float = MARKET_CHECK_WEIGHT_DEFAULT,
    cap: float = MARKET_CHECK_WEIGHT_CAP,
) -> dict[str, Any]:
    """Apply de-vigged market price LAST as a bounded sanity check (weight <= 0.08)."""
    eff_cap = max(0.0, min(0.08, float(cap)))
    eff_w = max(0.0, min(eff_cap, float(weight)))
    p_eng = max(1e-4, min(1.0 - 1e-4, float(engine_posterior)))
    p_mkt = max(1e-4, min(1.0 - 1e-4, float(market_devig_prob)))
    logit_eng = math.log(p_eng / (1.0 - p_eng))
    logit_mkt = math.log(p_mkt / (1.0 - p_mkt))
    blended_logit = (1.0 - eff_w) * logit_eng + eff_w * logit_mkt
    post_mkt = 1.0 / (1.0 + math.exp(-blended_logit))
    return {
        "entered_last": True,
        "market_devig_prob": round(p_mkt, 4),
        "weight_requested": round(float(weight), 4),
        "weight_applied": round(eff_w, 4),
        "weight_cap": round(eff_cap, 4),
        "pre_market_posterior": round(p_eng, 4),
        "post_market_posterior": round(post_mkt, 4),
        "edge_vs_market": round(p_eng - p_mkt, 4),
        "equals_market_devig": abs(post_mkt - p_mkt) < 1e-4,
    }


@dataclass
class UpdateStep:
    """One multiplicative factor in the L4 update, with its provenance."""

    metric: str
    subject: str
    direction: str
    lr: float
    verification: str
    source: str
    note: str
    log_odds_shift: float = 0.0


@dataclass
class BayesianUpdate:
    """The full L4 record for one hypothesis."""

    hypothesis: str
    prior: float
    prior_source: str
    posterior: float
    log_odds_shift: float            # natural log of the total LR product
    steps: list[UpdateStep] = field(default_factory=list)
    unapplied: list[dict[str, Any]] = field(default_factory=list)  # neutral/unverifiable signals
    prior_origin: str = "engine_matchup"
    pre_market_posterior: float | None = None
    market_check: dict[str, Any] | None = None
    signal_contributions: list[dict[str, Any]] = field(default_factory=list)
    edge_label: str = ""
    kl_vs_market_nats: float | None = None
    bayesian_information_reward: dict[str, Any] | None = None
    online_weights_meta: dict[str, Any] | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _load_online_hedge_weights() -> dict[str, Any] | None:
    p = REPO_ROOT / "data" / "calibration" / "online_signal_weights_2026_11_29.json"
    if not p.is_file():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(d, dict) and isinstance(d.get("signal_lr_multipliers"), dict):
            return d
    except Exception:
        return None
    return None


def _hedge_multiplier_for_metric(metric: str, weights_doc: dict[str, Any] | None) -> float:
    if not weights_doc:
        return 1.0
    mults = weights_doc.get("signal_lr_multipliers") or {}
    ml = metric.lower()
    if "rest" in ml or "div" in ml or "travel" in ml or "rivalry" in ml:
        raw = float(mults.get("rest_divisional_prior", 1.0))
    elif "epa" in ml or "sr" in ml or "ryoe" in ml or "sep" in ml or "soe" in ml:
        raw = float(mults.get("spread_implied_matchup", 1.0))
    elif "book" in ml or "market" in ml:
        raw = float(mults.get("market_price_capped_check", 1.0))
    else:
        raw = float(mults.get("contrarian_underdog_blend", 1.0))
    return max(0.65, min(1.35, raw))


def _finalize_update(
    prior: Any,
    steps: list[UpdateStep],
    unapplied: list[dict[str, Any]],
    log_shift: float,
    online_weights_meta: dict[str, Any] | None = None,
) -> BayesianUpdate:
    prior_odds = prior.prior / (1.0 - prior.prior)
    posterior_odds = prior_odds * _exp(log_shift) if steps else prior_odds
    pre_market = posterior_odds / (1.0 + posterior_odds)

    prior_origin = getattr(prior, "prior_origin", None)
    if not prior_origin:
        src_l = str(getattr(prior, "source", "")).lower()
        prior_origin = "engine_matchup" if "engine" in src_l or "matchup" in src_l else "market_devig"

    market_devig = getattr(prior, "market_devig_prob", None)
    market_weight = float(getattr(prior, "market_weight", MARKET_CHECK_WEIGHT_DEFAULT))
    mc: dict[str, Any] | None = None
    final_posterior = pre_market
    if market_devig is not None and 0.0 < float(market_devig) < 1.0:
        mc = market_price_check(
            pre_market,
            float(market_devig),
            weight=market_weight,
            cap=MARKET_CHECK_WEIGHT_CAP,
        )
        mc["market_source"] = getattr(prior, "market_source", "") or getattr(prior, "source", "")
        final_posterior = mc["post_market_posterior"]
    elif prior_origin == "market_devig":
        mc = {
            "entered_last": False,
            "market_devig_prob": round(float(prior.prior), 4),
            "weight_requested": 1.0,
            "weight_applied": 1.0,
            "weight_cap": MARKET_CHECK_WEIGHT_CAP,
            "pre_market_posterior": round(pre_market, 4),
            "post_market_posterior": round(final_posterior, 4),
            "edge_vs_market": round(pre_market - float(prior.prior), 4),
            "equals_market_devig": abs(final_posterior - float(prior.prior)) < 1e-4,
            "market_source": getattr(prior, "source", ""),
        }

    equals_market = bool(mc and mc.get("equals_market_devig"))
    if (not steps and prior_origin != "engine_matchup") or equals_market:
        edge_label = "no signal edge \u2014 market only"
    elif steps:
        edge_label = "signal_backed"
    else:
        edge_label = "matchup_prior_only"

    contribs = [
        {
            "metric": st.metric,
            "subject": st.subject,
            "direction": st.direction,
            "lr": st.lr,
            "log_odds_shift": st.log_odds_shift,
            "verification": st.verification,
            "source": st.source,
            "note": st.note,
        }
        for st in steps
    ]

    kl_nats: float | None = None
    bir_doc: dict[str, Any] | None = None
    try:
        from .wave5_information_and_monitoring import (
            bayesian_information_reward as _bir,
            kl_divergence_bernoulli_nats as _kl,
        )

        ref_mkt = mc.get("market_devig_prob") if isinstance(mc, dict) else None
        if ref_mkt is not None:
            kl_nats = _kl(float(final_posterior), float(ref_mkt))
        else:
            kl_nats = 0.0
        bir_doc = _bir(float(final_posterior), float(prior.prior))
    except Exception:
        pass

    return BayesianUpdate(
        hypothesis=prior.hypothesis,
        prior=round(float(prior.prior), 4),
        prior_source=prior.source,
        posterior=round(float(final_posterior), 4),
        log_odds_shift=round(log_shift, 4),
        steps=steps,
        unapplied=unapplied,
        prior_origin=prior_origin,
        pre_market_posterior=round(pre_market, 4),
        market_check=mc,
        signal_contributions=contribs,
        edge_label=edge_label,
        kl_vs_market_nats=kl_nats,
        bayesian_information_reward=bir_doc,
        online_weights_meta=online_weights_meta or {"mode": "fallback_static_lr"},
    )


def update(prior: MarketPrior, signals: list[Signal]) -> BayesianUpdate:
    """Apply every signal whose hypothesis matches the prior's.

    Matching is by exact hypothesis string; signals for other hypotheses are
    ignored here (they belong to their own update). A CONTRADICTS signal with
    LR>1 applies its inverse. Signals with LR==1 or direction NEUTRAL are
    recorded as unapplied, never dropped silently.
    """
    log_shift = 0.0
    steps: list[UpdateStep] = []
    unapplied: list[dict[str, Any]] = []
    weights_doc = _load_online_hedge_weights()
    weights_meta = (
        {
            "mode": "online_hedge_weighted_plus_walkforward_cv_v2",
            "regret_bound_per_round": weights_doc.get("theoretical_regret_bound_per_round"),
            "training_window": weights_doc.get("training_window"),
            "n_updates": weights_doc.get("n_updates"),
            "learned_weights_v2_artifact": "data/calibration/walkforward_cv_learned_weights_2026_11_29.json",
            "refit_cadence": "weekly_tuesday_post_mnf_settlement",
        }
        if weights_doc
        else {
            "mode": "walkforward_cv_v2_only",
            "learned_weights_v2_artifact": "data/calibration/walkforward_cv_learned_weights_2026_11_29.json",
            "refit_cadence": "weekly_tuesday_post_mnf_settlement",
        }
    )

    for s in signals:
        if s.hypothesis != prior.hypothesis:
            continue
        if s.direction == "neutral" or s.likelihood_ratio == 1.0:
            unapplied.append({**s.to_dict(), "reason": "neutral / LR=1.0: no measured effect"})
            continue
        lr = s.effective_lr()
        hm = _hedge_multiplier_for_metric(s.metric, weights_doc)
        step_shift = _ln(lr) * hm
        lr_eff = math.exp(step_shift) if step_shift != 0.0 else 1.0
        log_shift += step_shift
        steps.append(UpdateStep(
            metric=s.metric, subject=s.subject, direction=s.direction,
            lr=round(lr_eff, 4), verification=s.verification, source=s.source,
            note=s.note, log_odds_shift=round(step_shift, 6),
        ))

    return _finalize_update(prior, steps, unapplied, log_shift, online_weights_meta=weights_meta)


def update_all(priors: list[MarketPrior], signals: list[Signal]) -> list[BayesianUpdate]:
    return [update(p, signals) for p in priors]


# --- math helpers (stdlib only; exact, no float tricks) -----------------------

def _ln(x: float) -> float:
    import math
    return math.log(x) if x > 0 else 0.0


def _exp(x: float) -> float:
    import math
    return math.exp(x)

# ---------------------------------------------------------------------------
# L2 cross-signal correlation: signals that MOVE TOGETHER on the same game
# (the doctrine's "biggest structural hole"). Two signals of the same direction
# sharing a mechanism class compound sub-additively (measured rule of thumb:
# sqrt(product) instead of product for same-mechanism stacks) - the SGP
# insight applied to the L4 update. Same-mechanism pairs are declared, not
# guessed, by the caller; the default pairs below are the documented ones.
# ---------------------------------------------------------------------------

SAME_MECHANISM_PAIRS: set[tuple[str, str]] = {
    ("air_density_kg_m3", "wind_kmh"),          # both ballistics
    ("dline_starters_out", "pressure_rate"),     # both pressure-funnel
    ("dt1_out", "dline_starters_out"),
}


# ---------------------------------------------------------------------------
# Move 2: the empirical copula matrix replaces the hand-declared heuristic.
# docs/props/research/2026-10-13/sgp_correlations.json carries the pairwise
# leg correlations measured from 1,088 nflverse team-games (2024-2025). When a
# same-mechanism signal pair has a measured rho, the damping factor is DERIVED
# from it (w = sqrt(rho): 1.0 at rho=0 -> independent, stronger damping as the
# legs co-move), and every step cites the matrix cell. Pairs outside the
# measured set fall back to the declared-pair heuristic - logged as a NAMED
# GAP in the step note, never silently.
# ---------------------------------------------------------------------------

EMPIRICAL_COPULA_PATH = (
    REPO_ROOT / "docs" / "props" / "research" / "2026-10-13" / "sgp_correlations.json"
)


def _load_empirical_copula() -> dict:
    try:
        data = json.loads(EMPIRICAL_COPULA_PATH.read_text(encoding="utf-8"))
        legs = data["leg_names"]
        matrix = data["matrix"]
        rhos: dict[tuple[str, str], float] = {}
        for i, a in enumerate(legs):
            for j, b in enumerate(legs):
                if i != j:
                    rhos[frozenset((a, b)).__str__()] = float(matrix[i][j])
        return {"leg_names": legs, "rhos": rhos, "n_team_games": data.get("n_team_games"),
                "source": str(EMPIRICAL_COPULA_PATH).replace("\\", "/")}
    except Exception:
        return {}


_EMPIRICAL_COPULA_CACHE: dict | None = None


def _empirical_copula() -> dict:
    global _EMPIRICAL_COPULA_CACHE
    if _EMPIRICAL_COPULA_CACHE is None:
        _EMPIRICAL_COPULA_CACHE = _load_empirical_copula()
    return _EMPIRICAL_COPULA_CACHE


# declared signal-pair -> (copula leg a, copula leg b) when a measured rho exists
SIGNAL_PAIR_TO_COPULA_LEGS: dict[tuple[str, str], tuple[str, str]] = {
    # passing volume and scoring are the measured qb_pass_yards~qb_pass_tds cell
    ("qb_pass_volume", "qb_pass_tds"): ("qb_pass_yards", "qb_pass_tds"),
    # receiver production co-moves with qb volume (qb_pass_yards~wr_rec_yards cell)
    ("qb_pass_volume", "wr_production"): ("qb_pass_yards", "wr_rec_yards"),
    # receiver scoring with receiver volume (wr_rec_yards~wr_anytime_td cell)
    ("wr_production", "wr_touchdown"): ("wr_rec_yards", "wr_anytime_td"),
}

HEURISTIC_PAIRS: set[tuple[str, str]] = {
    ("air_density_kg_m3", "wind_kmh"),
    ("dline_starters_out", "pressure_rate"),
    ("dt1_out", "dline_starters_out"),
}


def correlated_update(prior: "MarketPrior", signals: list["Signal"]) -> "BayesianUpdate":
    """update() with same-mechanism compounding.

    Signals matching the prior are grouped by mechanism class (metric-based
    pairing table). Within a group the product is dampened: LR_eff =
    sqrt(prod(group LRs)) per pair, full LR otherwise. Every dampening is
    recorded in the step notes so the math stays auditable.
    """
    import math

    prior_odds = prior.prior / (1.0 - prior.prior)
    steps: list[UpdateStep] = []
    unapplied: list[dict[str, Any]] = []
    groups: dict[str, list[Signal]] = {}
    singles: list[Signal] = []
    matched = [s for s in signals if s.hypothesis == prior.hypothesis]

    for s in matched:
        if s.direction == "neutral" or s.likelihood_ratio == 1.0:
            unapplied.append({**s.to_dict(), "reason": "neutral / LR=1.0"})
            continue
        placed = False
        for (a, b) in list(SIGNAL_PAIR_TO_COPULA_LEGS) + list(HEURISTIC_PAIRS):
            if s.metric == a and not any(x.metric == b for x in matched):
                continue
            if s.metric == b and not any(x.metric == a for x in matched):
                continue
            if s.metric in (a, b):
                groups.setdefault(frozenset((a, b)).__str__(), []).append(s)
                placed = True
                break
        if not placed:
            singles.append(s)

    log_shift = 0.0
    weights_doc = _load_online_hedge_weights()
    weights_meta = (
        {
            "mode": "online_hedge_weighted_plus_walkforward_cv_v2",
            "regret_bound_per_round": weights_doc.get("theoretical_regret_bound_per_round"),
            "training_window": weights_doc.get("training_window"),
            "n_updates": weights_doc.get("n_updates"),
            "learned_weights_v2_artifact": "data/calibration/walkforward_cv_learned_weights_2026_11_29.json",
            "refit_cadence": "weekly_tuesday_post_mnf_settlement",
        }
        if weights_doc
        else {
            "mode": "walkforward_cv_v2_only",
            "learned_weights_v2_artifact": "data/calibration/walkforward_cv_learned_weights_2026_11_29.json",
            "refit_cadence": "weekly_tuesday_post_mnf_settlement",
        }
    )
    for s in singles:
        lr = s.effective_lr()
        hm = _hedge_multiplier_for_metric(s.metric, weights_doc)
        step_shift = (math.log(lr) if lr > 0 else 0.0) * hm
        lr_eff = math.exp(step_shift) if lr > 0 else 1.0
        log_shift += step_shift
        steps.append(UpdateStep(metric=s.metric, subject=s.subject, direction=s.direction,
                                lr=round(lr_eff, 4), verification=s.verification, source=s.source, note=s.note,
                                log_odds_shift=round(step_shift, 6)))
    emp = _empirical_copula()
    for key, grp in groups.items():
        if len(grp) == 1:
            s = grp[0]
            lr = s.effective_lr()
            hm = _hedge_multiplier_for_metric(s.metric, weights_doc)
            step_shift = (math.log(lr) if lr > 0 else 0.0) * hm
            lr_eff = math.exp(step_shift) if lr > 0 else 1.0
            log_shift += step_shift
            steps.append(UpdateStep(metric=s.metric, subject=s.subject, direction=s.direction,
                                    lr=round(lr_eff, 4), verification=s.verification, source=s.source, note=s.note,
                                    log_odds_shift=round(step_shift, 6)))
            continue
        prod = 1.0
        for s in grp:
            prod *= s.effective_lr()
        metrics = frozenset(s.metric for s in grp)
        emp_note = None
        eff = None
        # 1) empirical matrix first: measured rho -> derived damping weight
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
                        f"LR {prod:.4f}^(w) = {eff:.4f} (independent product would overstate)"
                    )
                break
        # 2) heuristic fallback for declared pairs without a measured cell - NAMED, never silent
        if eff is None:
            eff = math.sqrt(prod)
            if emp:
                emp_note = (
                    f"heuristic damping (NO measured rho for this pair in the empirical matrix): "
                    f"sqrt(prod)={eff:.4f} instead of prod={prod:.4f}; named gap, not silent"
                )
            else:
                emp_note = (
                    f"heuristic damping (empirical copula artifact unavailable): "
                    f"sqrt(prod)={eff:.4f} instead of prod={prod:.4f}; named gap, not silent"
                )
        step_shift = math.log(eff) if eff > 0 else 0.0
        log_shift += step_shift
        names = "+".join(s.metric for s in grp)
        steps.append(UpdateStep(
            metric=names, subject="same-mechanism group", direction="supports",
            lr=round(eff, 4), verification="COMPUTED", source="bayes.correlated_update",
            note=emp_note, log_odds_shift=round(step_shift, 6),
        ))

    return _finalize_update(prior, steps, unapplied, log_shift, online_weights_meta=weights_meta)
