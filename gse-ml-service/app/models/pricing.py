"""Stateless pricing desk and period-line derivation for gse-ml-service.

Constants are taken directly from the measured `intel/2026-11-27-plus` bundle
(`docs/LINE_MANUFACTURE.md`, `docs/MODEL_BASELINE.md`, `docs/OFFERS.md`, `engines/manufacture.py`)
and are never recomputed at runtime:
  - Sportsbook hold default: 0.05 (5.0% ML / 4.92% corpus median hold)
  - Probability skew slope: -0.0015 per money-over-ticket gap point (`manufacture.py:104`)
  - First-half derivation ratio: 0.500 with empirical [p10=0.481, p90=0.508] band (`n=181` NBA games)

Deliberately omits any top-level ``probability`` key so ``remote-model-client.ts`` never
consumes pricing-desk responses as ensemble win-probability predictions.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple

DEFAULT_HOLD: float = 0.05
DEFAULT_PROB_SKEW_SLOPE: float = -0.0015
HALF_RATIO: float = 0.500
HALF_BAND_P10: float = 0.481
HALF_BAND_P90: float = 0.508
DEFAULT_KELLY_SCALE: float = 0.25
DEFAULT_KELLY_CAP: float = 0.05


def _validate_american(odds: int, label: str = "odds") -> int:
    if isinstance(odds, bool) or not isinstance(odds, int):
        raise ValueError(f"{label} must be an integer American price")
    if -100 < odds < 100:
        raise ValueError(f"{label}={odds} is invalid; American odds must be <= -100 or >= +100")
    if abs(odds) > 100_000:
        raise ValueError(f"{label}={odds} exceeds +/-100000 bound")
    return odds


def american_to_implied(odds: int) -> float:
    """Convert American odds to raw implied probability in (0, 1)."""
    _validate_american(odds)
    if odds > 0:
        return 100.0 / (float(odds) + 100.0)
    return float(-odds) / (float(-odds) + 100.0)


def american_to_decimal(odds: int) -> float:
    """Convert American odds to decimal payout per 1 unit staked (stake included)."""
    _validate_american(odds)
    if odds > 0:
        return 1.0 + float(odds) / 100.0
    return 1.0 + 100.0 / float(-odds)


def implied_to_american(prob: float) -> int:
    """Convert an implied probability in (0, 1) to rounded American odds."""
    if not math.isfinite(prob) or prob <= 0.0 or prob >= 1.0:
        raise ValueError(f"prob must be finite in (0, 1), got {prob}")
    if prob >= 0.5:
        raw = -100.0 * prob / (1.0 - prob)
        return min(-100, int(round(raw)))
    raw = 100.0 * (1.0 - prob) / prob
    return max(100, int(round(raw)))


def devig_two_way(side_odds: int, opposite_odds: int) -> Tuple[float, float]:
    """Multiplicative two-way vig removal returning (fair_prob, source_hold)."""
    ia = american_to_implied(_validate_american(side_odds, "two_way_odds[0]"))
    ib = american_to_implied(_validate_american(opposite_odds, "two_way_odds[1]"))
    overround = ia + ib
    if overround <= 0.0:
        raise ValueError("two-way implied sum must be positive")
    return ia / overround, overround - 1.0


def quote_market(
    *,
    fair_prob: Optional[float] = None,
    two_way_odds: Optional[Tuple[int, int]] = None,
    posted_odds: Optional[int] = None,
    money_gap: float = 0.0,
    hold: float = DEFAULT_HOLD,
    skew_slope: float = DEFAULT_PROB_SKEW_SLOPE,
    kelly_scale: float = DEFAULT_KELLY_SCALE,
    kelly_cap: float = DEFAULT_KELLY_CAP,
) -> Dict[str, Any]:
    """Quote two-way book prices from fair value, hold, and liability skew, and grade posted_odds."""
    if fair_prob is None and two_way_odds is None:
        raise ValueError("either fair_prob or two_way_odds is required")
    if fair_prob is not None and (not math.isfinite(fair_prob) or fair_prob <= 0.0 or fair_prob >= 1.0):
        raise ValueError("fair_prob must be finite in (0, 1)")
    if not math.isfinite(money_gap) or abs(money_gap) > 100.0:
        raise ValueError("money_gap must be finite in [-100, 100]")
    if not math.isfinite(hold) or hold < 0.0 or hold > 0.30:
        raise ValueError("hold must be finite in [0.0, 0.30]")
    if not math.isfinite(skew_slope) or abs(skew_slope) > 0.05:
        raise ValueError("skew_slope must be finite in [-0.05, 0.05]")
    if not math.isfinite(kelly_scale) or kelly_scale < 0.0 or kelly_scale > 1.0:
        raise ValueError("kelly_scale must be finite in [0.0, 1.0]")
    if not math.isfinite(kelly_cap) or kelly_cap < 0.0 or kelly_cap > 1.0:
        raise ValueError("kelly_cap must be finite in [0.0, 1.0]")

    source_hold: Optional[float] = None
    if fair_prob is not None:
        fair = float(fair_prob)
    else:
        assert two_way_odds is not None
        fair, raw_hold = devig_two_way(two_way_odds[0], two_way_odds[1])
        source_hold = round(raw_hold, 6)

    skewed_prob = min(0.99, max(0.01, fair + skew_slope * money_gap))
    quoted_side_prob = min(0.995, max(0.005, skewed_prob * (1.0 + hold)))
    quoted_opp_prob = min(0.995, max(0.005, (1.0 - skewed_prob) * (1.0 + hold)))
    quote_odds = implied_to_american(quoted_side_prob)
    opposite_quote_odds = implied_to_american(quoted_opp_prob)

    if posted_odds is None:
        return {
            "fair_prob": round(fair, 6),
            "skewed_prob": round(skewed_prob, 6),
            "hold": round(hold, 6),
            "source_hold": source_hold,
            "quote_odds": quote_odds,
            "opposite_quote_odds": opposite_quote_odds,
            "posted_odds": None,
            "posted_implied": None,
            "edge": None,
            "ev": None,
            "kelly": 0.0,
            "verdict": "no_price",
        }

    _validate_american(posted_odds, "posted_odds")
    dec = american_to_decimal(posted_odds)
    posted_imp = american_to_implied(posted_odds)
    # Edge is strictly (fair_prob - posted_implied); verdict is strictly EV-driven so a short
    # or vig-heavy price with non-positive expected value can never receive a "bet" verdict.
    edge = fair - posted_imp
    ev = fair * dec - 1.0
    verdict = "bet" if ev > 0.0 else "pass"
    full_kelly = max(0.0, ev / (dec - 1.0)) if ev > 0.0 and dec > 1.0 else 0.0
    capped_kelly = min(kelly_cap, full_kelly * kelly_scale) if verdict == "bet" else 0.0

    return {
        "fair_prob": round(fair, 6),
        "skewed_prob": round(skewed_prob, 6),
        "hold": round(hold, 6),
        "source_hold": source_hold,
        "quote_odds": quote_odds,
        "opposite_quote_odds": opposite_quote_odds,
        "posted_odds": posted_odds,
        "posted_implied": round(posted_imp, 6),
        "edge": round(edge, 6),
        "ev": round(ev, 6),
        "kelly": round(capped_kelly, 6),
        "verdict": verdict,
    }


def derive_period_line(
    *,
    full_game_line: float,
    period: str = "1h",
    hold: float = DEFAULT_HOLD,
) -> Dict[str, Any]:
    """Derive a first-half line from a full-game line using measured 0.500 [0.481, 0.508] ratio."""
    if not math.isfinite(full_game_line) or abs(full_game_line) > 500.0:
        raise ValueError("full_game_line must be finite within [-500, 500]")
    if not math.isfinite(hold) or hold < 0.0 or hold > 0.30:
        raise ValueError("hold must be finite in [0.0, 0.30]")
    norm_period = (period or "").strip().lower()
    if norm_period not in ("1h", "first_half"):
        raise ValueError(f"unsupported period '{period}'; only '1h' has measured [0.481, 0.508] calibration")

    derived = full_game_line * HALF_RATIO
    b1 = full_game_line * HALF_BAND_P10
    b2 = full_game_line * HALF_BAND_P90
    lo, hi = (b1, b2) if b1 <= b2 else (b2, b1)
    vig_side_prob = min(0.99, max(0.01, 0.5 * (1.0 + hold)))
    standard_juice = implied_to_american(vig_side_prob)

    return {
        "period": "1h",
        "full_game_line": round(full_game_line, 3),
        "ratio": HALF_RATIO,
        "derived_line": round(derived, 3),
        "band_p10": round(lo, 3),
        "band_p90": round(hi, 3),
        "hold": round(hold, 6),
        "standard_juice_odds": standard_juice,
    }
