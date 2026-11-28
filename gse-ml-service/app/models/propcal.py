"""Prop pricing: de-vig across books, correct the market's over-confidence, rank the value.

Prop prices are the worst-calibrated corner of the board. Measured on 7,143 settled props, the fit is a Platt slope of
0.79 — well under 1 — which means the market's 0.62 wins far less than 62 % of the time. This module de-vigs a
cross-book fair, applies that correction, and reports each book's edge against the corrected number.

The correction is applied to the *over* side and mirrored, so the two sides always sum to one. Correcting each side
independently silently breaks the pair (0.62 and 0.38 corrected separately sum to 0.80).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import median
from typing import Dict, List, Optional, Sequence, Tuple

# Two calibrators that must not be mixed. The intercept was fitted on Kalshi binary YES/NO milestones, whose base
# rate is ~0.47 and whose YES side is retail-heavy; a two-way sportsbook over/under is symmetric around 0.50, so
# carrying -0.461 onto a book stamps a phantom UNDER lean of 9-14 points on every leg.
PRESETS = {
    "kalshi": (0.792, -0.461),
    "book": (0.792, 0.0),      # temperature only: sigmoid(a*logit(1-p)) = 1 - sigmoid(a*logit(p))
    "raw": (1.0, 0.0),
}
DEFAULT_SLOPE = 0.792
DEFAULT_INTERCEPT = -0.461
MIN_PRICE, MAX_PRICE = 0.015, 0.985


def american_to_prob(american: float) -> float:
    if abs(american) < 100:
        raise ValueError(f"American price must be >= +100 or <= -100, got {american}")
    return 100.0 / (american + 100.0) if american > 0 else -american / (-american + 100.0)


def logit(p: float) -> float:
    p = min(1 - 1e-9, max(1e-9, p))
    return math.log(p / (1 - p))


def sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def correct(p: float, slope: float = DEFAULT_SLOPE, intercept: float = DEFAULT_INTERCEPT) -> float:
    """Map a raw over-probability to a believable one, clipped at the tails."""
    if not 0 < p < 1:
        raise ValueError(f"probability must be strictly between 0 and 1, got {p}")
    return min(MAX_PRICE, max(MIN_PRICE, sigmoid(slope * logit(p) + intercept)))


def devig_pair(over: float, under: float) -> float:
    """Cross-book fair probability of the over, from one price pair."""
    po, pu = american_to_prob(over), american_to_prob(under)
    total = po + pu
    if total <= 0:
        raise ValueError("prices imply a non-positive total")
    return po / total


@dataclass(frozen=True)
class Quote:
    book: str
    over: Optional[float]
    under: Optional[float]


@dataclass(frozen=True)
class Level:
    fair: float
    corrected: float
    books: int
    best_over: Optional[Tuple[str, float, float]]      # book, price, edge
    best_under: Optional[Tuple[str, float, float]]
    verdict: str


def price_level(quotes: Sequence[Quote], slope: float = DEFAULT_SLOPE,
                intercept: float = DEFAULT_INTERCEPT, min_edge: float = 0.05) -> Level:
    """Fair, corrected fair, and the best priced side for one player/stat/line level."""
    pairs = [q for q in quotes if q.over is not None and q.under is not None]
    if not pairs:
        raise ValueError("no quote carries both sides, so the level cannot be de-vigged")
    fair = median(devig_pair(float(q.over), float(q.under)) for q in pairs)  # type: ignore[arg-type]
    corrected = correct(fair, slope, intercept)

    def best(side: str):
        cands = []
        for q in quotes:
            price = q.over if side == "over" else q.under
            if price is None:
                continue
            p_side = corrected if side == "over" else 1.0 - corrected
            cands.append((q.book, price, p_side - american_to_prob(price)))
        return max(cands, key=lambda c: c[2]) if cands else None

    bo, bu = best("over"), best("under")
    top = max([c for c in (bo, bu) if c], key=lambda c: c[2], default=None)
    verdict = "no_price" if top is None else ("bet" if top[2] >= min_edge else "pass")
    return Level(fair, corrected, len(pairs), bo, bu, verdict)


def scan(levels: Dict[str, Sequence[Quote]], slope: float = DEFAULT_SLOPE,
         intercept: float = DEFAULT_INTERCEPT, min_edge: float = 0.05) -> List[dict]:
    """Score every level, sorted by the best edge, dropping levels that do not de-vig."""
    out = []
    for key, quotes in levels.items():
        try:
            lvl = price_level(quotes, slope, intercept, min_edge)
        except ValueError:
            continue
        best = max([c for c in (lvl.best_over, lvl.best_under) if c], key=lambda c: c[2], default=None)
        if best is None:
            continue
        out.append({"level": key, "fair": round(lvl.fair, 5), "corrected": round(lvl.corrected, 5),
                    "books": lvl.books, "best_book": best[0], "best_price": best[1],
                    "edge": round(best[2], 5), "verdict": lvl.verdict})
    return sorted(out, key=lambda r: -r["edge"])
