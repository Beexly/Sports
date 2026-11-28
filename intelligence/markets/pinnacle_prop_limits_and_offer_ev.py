"""Pinnacle Sharp Prop Limits, Two-Way De-Vig Fair Attribution, Per-Sport Calibration,
Single-Book Shopping Law, Offer EV & DFS Tournament Portfolio Metrics (Rules 113-116).

Synthesizes the empirical findings from `intel/2026-11-27-plus` (`PROPS_SHARP.md`,
`MODEL_BASELINE.md`, `DFS_DEEP.md`, `OFFERS.md`, `BACKTEST.md`, `LINE_MANUFACTURE.md`)
into deterministic, offline-testable GSE engine functions.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

PINNACLE_MEDIAN_PROP_HOLD = 0.0409
PINNACLE_P10_PROP_HOLD = 0.0339
PINNACLE_SCORING_PROP_LIMIT_USD = 250.0
PINNACLE_VOLUME_PROP_LIMIT_USD = 1000.0

SPORTS_HOLD = 0.05
CASINO_HOLD = 0.045
BONUS_CONVERSION = 0.70
CASH_CONVERSION = 1.00

TIGHT_LIMIT_MARKETS = frozenset({
    "POINTS",
    "TOTAL_POINTS",
    "PASS_TD",
    "ANYTIME_TD",
    "FIRST_TD",
    "SHOTS_ON_GOAL",
    "TOTAL_SHOTS_ON_GOAL",
    "GOALS",
})

WIDE_LIMIT_MARKETS = frozenset({
    "REBOUNDS",
    "TOTAL_REBOUNDS",
    "ASSISTS",
    "TOTAL_ASSISTS",
    "THREES",
    "TOTAL_THREES_MADE",
    "PRA",
    "PTS_REBS_ASTS",
    "RECEPTIONS",
    "REC_YDS",
    "RUSH_YDS",
    "PASS_YDS",
    "PASS_COMP",
})

PER_SPORT_EMPIRICAL_REGIME: Dict[str, Dict[str, Any]] = {
    "NCAAF": {
        "model_brier": 0.2518,
        "market_fair_brier": 0.2690,
        "money_gap_weight_sign": 1,
        "single_book_viable": True,
        "execution_mode": "STAKE_SINGLE_OR_MULTI_BOOK",
    },
    "NFL": {
        "model_brier": 0.2419,
        "market_fair_brier": 0.2429,
        "money_gap_weight_sign": -1,
        "single_book_viable": True,
        "execution_mode": "SITUATIONAL_CONJUNCTION_SMALL_STAKE",
    },
    "NHL": {
        "model_brier": 0.2448,
        "market_fair_brier": 0.2515,
        "money_gap_weight_sign": -1,
        "single_book_viable": False,
        "execution_mode": "LINE_SHOPPING_REQUIRED_12BOOK",
    },
    "NBA": {
        "model_brier": 0.2408,
        "market_fair_brier": 0.2411,
        "money_gap_weight_sign": -1,
        "single_book_viable": False,
        "execution_mode": "SHARP_MARKET_HOLD_DISCIPLINE",
    },
}

_AMOUNT_RE = re.compile(r"\$\s?([\d,]+(?:\.\d{2})?)")
_QUAL_PREFIX_RE = re.compile(
    r"\b(?:bet|wager|stake|place|deposit|min(?:imum)?\.?(?:\s+(?:bet|wager|deposit))?)(?:\s*(?:of|:|between|from))?\s+(?:at\s+least\s+|up\s+to\s+)?\$\s?[\d,]+(?:\.\d{2})?(?![\d,.])(?:\s*(?:and|to|-|\u2013|or)\s*\$\s?[\d,]+(?:\.\d{2})?(?![\d,.]))?(?!\s*(?:bonus|match|welcome|free|back|credit))",
    re.I,
)
_QUAL_SUFFIX_RE = re.compile(
    r"\$\s?[\d,]+(?:\.\d{2})?(?![\d,.])\s+(?:min(?:imum)?\.?\s+|qualifying\s+|initial\s+|first\s+)?(?:deposit|wager|bet|stake)\b(?!\s*(?:match|bonus|welcome|free|back|credit))",
    re.I,
)
_ROLLOVER_QUALIFIER_PAT = r"(?:(?:bonus|deposit|casino|sports(?:book)?|total|combined|play|through|wagering)\s+){0,2}"
_ROLLOVER_NOUN_PAT = r"(?:rollovers?|playthroughs?|wagering(?:\s+requirements?)?|wagers?)"
_ROLLOVER_BEFORE_RE = re.compile(
    rf"(?<![\d.])(\d{{1,5}}(?:\.\d+)?)\s*(?:x|\u00d7|\*)\s*{_ROLLOVER_QUALIFIER_PAT}{_ROLLOVER_NOUN_PAT}\b",
    re.I,
)
_ROLLOVER_AFTER_RE = re.compile(
    r"\b(?:rollovers?|playthroughs?|wagering(?:\s+requirements?)?|wagers?)(?:\s*(?:of|:|is))?\s*(?<![\d.])(\d{1,5}(?:\.\d+)?)\s*(?:x|\u00d7|\*)(?!\w)",
    re.I,
)
_NO_ROLLOVER_RE = re.compile(
    rf"\b(?:no|zero|(?<![\d.])0(?:\.0+)?\s*(?:x|\u00d7|\*))\s*{_ROLLOVER_QUALIFIER_PAT}{_ROLLOVER_NOUN_PAT}\b",
    re.I,
)
_MENTIONS_ROLLOVER_RE = re.compile(
    r"\b(?:rollovers?|playthroughs?|wagering(?:\s+requirements?)?|wagers?\s+(?:requirements?|applies|required|before\s+withdrawal))\b",
    re.I,
)


def american_to_implied_prob(american: float) -> float:
    """Convert American odds (<= -100 or >= +100) to raw implied probability."""
    a = float(american)
    if abs(a) < 100.0:
        raise ValueError(f"American odds must satisfy |odds| >= 100, got {american}")
    return 100.0 / (a + 100.0) if a > 0 else -a / (-a + 100.0)


def devig_two_way_proportional(side_american: float, opp_american: float) -> Dict[str, float]:
    """Rule 114: Proportional two-way de-vigged fair probability + implied hold."""
    p = american_to_implied_prob(side_american)
    q = american_to_implied_prob(opp_american)
    tot = p + q
    if tot <= 0.0:
        raise ValueError("Non-positive implied probability sum")
    return {
        "fair": round(p / tot, 6),
        "opp_fair": round(q / tot, 6),
        "hold": round(tot - 1.0, 6),
        "raw_implied": round(p, 6),
    }


def compute_prop_limit_aware_kelly_cap(
    market: str,
    *,
    raw_edge: float,
    limit_amount_usd: Optional[float] = None,
    prop_hold: float = PINNACLE_MEDIAN_PROP_HOLD,
    base_max_kelly: float = 0.05,
) -> Dict[str, Any]:
    """Rule 113: Enforce Pinnacle 4.09% prop hold floor and maxRiskStake ($250 vs $1,000) liquidity cap."""
    mkt_u = str(market or "").strip().upper()
    inferred_limit = (
        float(limit_amount_usd)
        if limit_amount_usd is not None and float(limit_amount_usd) > 0
        else (
            PINNACLE_SCORING_PROP_LIMIT_USD
            if mkt_u in TIGHT_LIMIT_MARKETS
            else PINNACLE_VOLUME_PROP_LIMIT_USD
        )
    )
    inside_sharp_hold = float(raw_edge) < float(prop_hold)
    # Scale max bankroll fraction by limit ratio relative to $1,000 wide-limit benchmark (clamped 0.25x..1.0x)
    liquidity_scalar = min(1.0, max(0.25, inferred_limit / PINNACLE_VOLUME_PROP_LIMIT_USD))
    effective_max_kelly = 0.0 if inside_sharp_hold else round(float(base_max_kelly) * liquidity_scalar, 5)
    return {
        "market": mkt_u,
        "inferred_limit_usd": round(inferred_limit, 2),
        "prop_hold_floor": round(float(prop_hold), 4),
        "raw_edge": round(float(raw_edge), 6),
        "inside_sharp_hold_veto": inside_sharp_hold,
        "liquidity_scalar": round(liquidity_scalar, 4),
        "effective_max_kelly": effective_max_kelly,
    }


def evaluate_sport_calibration_and_shopping_law(
    sport: str,
    *,
    scored_against_raw_implied: bool = False,
    cross_sport_blended_weights: bool = False,
    books_shopped_count: int = 1,
) -> Dict[str, Any]:
    """Rules 114 & 116: Enforce de-vigged fair attribution, per-sport calibration, and NHL/NBA single-book guard."""
    sp = str(sport or "NFL").strip().upper()
    regime = PER_SPORT_EMPIRICAL_REGIME.get(sp, PER_SPORT_EMPIRICAL_REGIME["NFL"])
    vetoes: List[str] = []
    warnings: List[str] = []

    if scored_against_raw_implied or cross_sport_blended_weights:
        vetoes.append("RULE_114_DEVIGGED_FAIR_ATTRIBUTION_AND_PERSPORT_CALIBRATION_VETO")

    if not regime["single_book_viable"] and int(books_shopped_count) < 3:
        if sp == "NBA":
            vetoes.append("RULE_116_SINGLE_BOOK_NBA_NEGATIVE_EV_EXCLUSION_VETO")
        elif sp == "NHL":
            vetoes.append("RULE_116_NHL_SINGLE_BOOK_WITHOUT_LINE_SHOPPING_VETO")

    return {
        "sport": sp,
        "regime": regime,
        "books_shopped_count": int(books_shopped_count),
        "blocked": len(vetoes) > 0,
        "vetoes": tuple(vetoes),
        "warnings": tuple(warnings),
    }


def evaluate_dfs_tournament_portfolio_metrics(
    lineups: Sequence[Sequence[Dict[str, Any]]],
    *,
    field_size: int = 100_000,
    max_allowed_overlap: int = 6,
) -> Dict[str, Any]:
    """Rule 115: Compute ownership-product duplication risk, expected rivals, and max-overlap compliance."""
    if not lineups:
        return {
            "lineup_count": 0,
            "max_observed_overlap": 0,
            "overlap_compliant": True,
            "lineup_metrics": [],
            "vetoes": (),
        }

    id_sets: List[set[str]] = []
    metrics: List[Dict[str, Any]] = []
    for idx, lu in enumerate(lineups):
        ids = {str(p.get("id") or p.get("player_id") or p.get("name") or f"slot_{i}") for i, p in enumerate(lu)}
        id_sets.append(ids)
        owns = [
            max(1e-4, min(0.99, (float(p.get("own") or p.get("projected_ownership") or 8.0)) / 100.0))
            for p in lu
        ]
        dup_prod = math.prod(owns) if owns else 0.0
        expected_rivals = max(0.0, float(field_size - 1) * dup_prod)
        projs = [max(0.1, float(p.get("proj") or p.get("projected_points") or 0.1)) for p in lu]
        median_pts = sum(projs)
        # Analytical lognormal 99th-percentile stack ceiling proxy
        ceiling_99 = sum(mu * math.exp(2.326 * 0.28) for mu in projs)
        metrics.append({
            "lineup_index": idx,
            "median_points": round(median_pts, 2),
            "ceiling_p99": round(ceiling_99, 2),
            "duplication_prob": dup_prod,
            "expected_rivals": round(expected_rivals, 3),
        })

    max_overlap = 0
    for i in range(len(id_sets)):
        for j in range(i + 1, len(id_sets)):
            max_overlap = max(max_overlap, len(id_sets[i] & id_sets[j]))

    overlap_ok = len(id_sets) <= 1 or max_overlap <= int(max_allowed_overlap)
    vetoes = () if overlap_ok else ("RULE_115_DFS_PORTFOLIO_MAX_OVERLAP_EXCEEDED_VETO",)
    return {
        "lineup_count": len(lineups),
        "max_observed_overlap": max_overlap,
        "max_allowed_overlap": int(max_allowed_overlap),
        "overlap_compliant": overlap_ok,
        "lineup_metrics": metrics,
        "vetoes": vetoes,
    }


def estimate_offer_ev_py(summary: str) -> Optional[Dict[str, Any]]:
    """Python parity twin of `apps/web/lib/promotions/economics.ts` (`estimateOfferEv`)."""
    if not summary or not summary.strip():
        return None
    cleaned = _QUAL_SUFFIX_RE.sub(" ", _QUAL_PREFIX_RE.sub(" ", summary))
    amounts = [
        float(m.group(1).replace(",", ""))
        for m in _AMOUNT_RE.finditer(cleaned)
        if m.group(1) and float(m.group(1).replace(",", "")) > 0
    ]
    if not amounts:
        return None
    bonus_usd = max(amounts)

    unquant_rem = _NO_ROLLOVER_RE.sub(
        " ", _ROLLOVER_AFTER_RE.sub(" ", _ROLLOVER_BEFORE_RE.sub(" ", summary))
    )
    if _MENTIONS_ROLLOVER_RE.search(unquant_rem):
        return None

    roll_vals = [
        float(m.group(1))
        for rx in (_ROLLOVER_BEFORE_RE, _ROLLOVER_AFTER_RE)
        for m in rx.finditer(summary)
        if m.group(1) is not None
    ]
    parsed_raw = max(roll_vals) if roll_vals else None
    parsed_roll: Optional[Any] = (
        int(parsed_raw) if (parsed_raw is not None and parsed_raw.is_integer()) else parsed_raw
    )
    explicit_no_roll = (parsed_roll == 0) or (
        parsed_roll is None and bool(_NO_ROLLOVER_RE.search(summary))
    )
    rollover: Any = 0 if explicit_no_roll else (parsed_roll if parsed_roll is not None else 1)
    eff_rolls = float(rollover)

    is_casino = bool(re.search(r"casino|slots|table games", summary, re.I))
    hold_used = CASINO_HOLD if is_casino else SPORTS_HOLD
    is_free_play = bool(re.search(r"free bet|free play|bonus bet|site credit", summary, re.I))
    is_cash = (not is_free_play) and (bool(re.search(r"\bcash\b", summary, re.I)) or explicit_no_roll)
    conv = CASH_CONVERSION if is_cash else BONUS_CONVERSION

    raw_ev = math.floor(((conv - eff_rolls * hold_used) * 100.0 * 100.0) + 0.5) / 100.0
    ev_per_100 = 0.0 if raw_ev == 0.0 else raw_ev
    verdict = (
        "avoid"
        if ev_per_100 <= 0
        else ("take-if-cash" if is_free_play else ("take" if ev_per_100 >= 40 else "marginal"))
    )
    if explicit_no_roll:
        conv_label = (
            "full conversion"
            if is_cash
            else f"{int(math.floor(conv * 100.0 + 0.5))} % free-play conversion"
        )
        note = f"explicit no-rollover; {conv_label}{' (casino)' if is_casino else ''}"
    elif parsed_roll is None:
        note = f"no rollover stated; priced as one roll{' (casino hold)' if is_casino else ''}"
    else:
        consumed_pct = int(math.floor(eff_rolls * hold_used * 100.0 + 0.5))
        note = f"{rollover}x rollover at {hold_used * 100.0:.1f} % hold consumes {consumed_pct} % of the bonus"

    return {
        "ev_per_100": ev_per_100,
        "bonus_usd": int(bonus_usd) if bonus_usd.is_integer() else bonus_usd,
        "rollover": rollover,
        "hold_used": hold_used,
        "verdict": verdict,
        "note": note,
    }
