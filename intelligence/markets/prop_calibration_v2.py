"""Decoupled Kalshi vs Sportsbook Two-Way Prop Calibration & Multi-League Routing (v2).

Drop-in Path:
    intelligence/markets/prop_calibration_v2.py

Implements:
1. Strict Two-Calibrator Decoupling:
   - ``KalshiBinaryCalibrator(a=0.792, b=-0.461)`` strictly gated to
     ``market_family == "KALSHI_BINARY"`` (``eta = a * logit(p) + b``).
   - ``SportsbookTwoWayPropCalibrator(a=0.884, b=0.0, ...)`` strictly gated to
     ``market_family == "SPORTSBOOK_TWO_WAY"`` with ``SYMMETRIC_TEMP_ONLY`` mode
     forcing ``effective_b = 0.0`` until ``settled_boxscore_n >= 1000``,
     guaranteeing ``p_over + p_under == 1.0`` naturally with zero phantom Under shift.
2. Empirical Multi-League Book Softness Priors (single-capture 2026-11-27 baseline,
   explicitly tagged ``RESEARCH_LEARN_ONLY_NO_COMMERCIAL_REDISTRIBUTION`` per
   INGEST-AND-LEARN).
3. ``get_league_prop_routing_profile`` and ``scan_two_way_props`` enforcing
   Pinnacle's 4.09% prop hold floor, wide ($1,000) vs tight ($250) limit tiers,
   league-softest book prioritization, and explicit anti-double-count warnings.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize_scalar

from intelligence.calibration.oof_logit_temp_calibration import (
    LogitTempCalibrator,
    generate_purged_oof_calibrated_probs,
    logit,
    sigmoid,
)
from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
    american_to_decimal,
    evaluate_calibration,
    shin_devig,
)
from intelligence.markets.pinnacle_prop_limits_and_offer_ev import (
    PINNACLE_MEDIAN_PROP_HOLD,
    PINNACLE_SCORING_PROP_LIMIT_USD,
    PINNACLE_VOLUME_PROP_LIMIT_USD,
    TIGHT_LIMIT_MARKETS,
    WIDE_LIMIT_MARKETS,
)


RESEARCH_LEARN_ONLY_POLICY = "RESEARCH_LEARN_ONLY_NO_COMMERCIAL_REDISTRIBUTION"

LEAGUE_BOOK_SOFTNESS_PRIORS: Dict[str, Dict[str, Any]] = {
    "NHL": {
        "quotes": 23448,
        "pairs": 2579,
        "books": 9,
        "softest": {"Hard Rock": 0.0022, "ESPN": 0.0020},
        "sharpest": {"FanDuel": -0.0032},
        "spread_bps": 54.0,
        "status": "EMPIRICAL_SINGLE_CAPTURE",
        "provenance": "RESEARCH_LEARN_ONLY",
        "source_policy": RESEARCH_LEARN_ONLY_POLICY,
        "source_dataset": "playerprops.ai_2026_11_27_single_capture",
    },
    "NBA": {
        "quotes": 11439,
        "pairs": 2325,
        "books": 9,
        "softest": {"BetMGM": 0.0018},
        "sharpest": {"FanDuel": -0.0025},
        "spread_bps": 43.0,
        "status": "EMPIRICAL_SINGLE_CAPTURE",
        "provenance": "RESEARCH_LEARN_ONLY",
        "source_policy": RESEARCH_LEARN_ONLY_POLICY,
        "source_dataset": "playerprops.ai_2026_11_27_single_capture",
    },
    "CFB": {
        "quotes": 9560,
        "pairs": 2635,
        "books": 9,
        "softest": {"ESPN": 0.0008},
        "sharpest": {"FanDuel": -0.0006},
        "spread_bps": 14.0,
        "status": "EMPIRICAL_SINGLE_CAPTURE_UNTAPPED_WEEKDAY",
        "provenance": "RESEARCH_LEARN_ONLY",
        "source_policy": RESEARCH_LEARN_ONLY_POLICY,
        "source_dataset": "playerprops.ai_2026_11_27_single_capture",
    },
    "NFL": {
        "quotes": 4641,
        "pairs": 925,
        "books": 9,
        "softest": {"Hard Rock": 0.0009},
        "sharpest": {"FanDuel": -0.0002},
        "spread_bps": 11.0,
        "status": "EMPIRICAL_SINGLE_CAPTURE",
        "provenance": "RESEARCH_LEARN_ONLY",
        "source_policy": RESEARCH_LEARN_ONLY_POLICY,
        "source_dataset": "playerprops.ai_2026_11_27_single_capture",
    },
    "CBB": {
        "quotes": 6347,
        "pairs": 2127,
        "books": 6,
        "softest": {},
        "sharpest": {},
        "per_book_sample_range": (6, 110),
        "status": "DIRECTIONAL_LOW_N",
        "provenance": "RESEARCH_LEARN_ONLY",
        "source_policy": RESEARCH_LEARN_ONLY_POLICY,
        "source_dataset": "playerprops.ai_2026_11_27_single_capture",
    },
}

_LEAGUE_ALIASES: Dict[str, str] = {
    "NCAAF": "CFB",
    "NCAAB": "CBB",
}


class KalshiBinaryCalibrator:
    """Calibrator strictly scoped to single-sided Kalshi binary contracts (eta = a * logit(p) + b)."""

    def __init__(self, a: float = 0.792, b: float = -0.461) -> None:
        if not (math.isfinite(a) and 0.0 < float(a) <= 1.0):
            raise ValueError(f"Kalshi slope a must lie in (0, 1.0], got {a!r}.")
        if not math.isfinite(b):
            raise ValueError(f"Kalshi intercept b must be finite, got {b!r}.")
        self.a = float(a)
        self.b = float(b)

    def calibrate(self, p_raw: float, market_family: str = "KALSHI_BINARY") -> float:
        fam = str(market_family or "").strip().upper()
        if fam != "KALSHI_BINARY":
            raise ValueError(
                f"KalshiBinaryCalibrator strictly requires market_family='KALSHI_BINARY', got {market_family!r}."
            )
        p = float(p_raw)
        if not (math.isfinite(p) and 0.0 <= p <= 1.0):
            raise ValueError(f"p_raw must lie in [0.0, 1.0], got {p_raw!r}.")
        z = float(logit(p))
        return float(sigmoid(self.a * z + self.b))


class SportsbookTwoWayPropCalibrator:
    """Symmetric temperature calibrator for two-way sportsbook props (eta = a * logit(p) + effective_b)."""

    def __init__(
        self,
        a: float = 0.884,
        b: float = 0.0,
        settled_boxscore_n: int = 0,
        min_settled_for_intercept: int = 1000,
    ) -> None:
        if not (math.isfinite(a) and 0.0 < float(a) <= 1.0):
            raise ValueError(f"Temperature slope a must lie in (0, 1.0], got {a!r}.")
        if not math.isfinite(b):
            raise ValueError(f"Intercept b must be finite, got {b!r}.")
        if settled_boxscore_n < 0 or min_settled_for_intercept < 1:
            raise ValueError("settled_boxscore_n >= 0 and min_settled_for_intercept >= 1 required.")
        self.a = float(a)
        self.b = float(b)
        self.settled_boxscore_n = int(settled_boxscore_n)
        self.min_settled_for_intercept = int(min_settled_for_intercept)

    @property
    def effective_b(self) -> float:
        if self.settled_boxscore_n < self.min_settled_for_intercept:
            return 0.0
        return float(self.b)

    @property
    def mode(self) -> str:
        if self.settled_boxscore_n < self.min_settled_for_intercept:
            return "SYMMETRIC_TEMP_ONLY"
        return "FULL_LOGIT_TEMP_INTERCEPT"

    def calibrate(self, p_raw: float, market_family: str = "SPORTSBOOK_TWO_WAY") -> float:
        fam = str(market_family or "").strip().upper()
        if fam != "SPORTSBOOK_TWO_WAY":
            raise ValueError(
                f"SportsbookTwoWayPropCalibrator requires market_family='SPORTSBOOK_TWO_WAY', got {market_family!r}."
            )
        p = float(p_raw)
        if not (math.isfinite(p) and 0.0 <= p <= 1.0):
            raise ValueError(f"p_raw must lie in [0.0, 1.0], got {p_raw!r}.")
        z = float(logit(p))
        return float(sigmoid(self.a * z + self.effective_b))

    def calibrate_two_way(
        self,
        p_over_fair: float,
        p_under_fair: Optional[float] = None,
        market_family: str = "SPORTSBOOK_TWO_WAY",
    ) -> Dict[str, Any]:
        p_o = float(p_over_fair)
        p_u = (1.0 - p_o) if p_under_fair is None else float(p_under_fair)
        if not (math.isfinite(p_o) and math.isfinite(p_u) and p_o >= 0.0 and p_u >= 0.0):
            raise ValueError(f"Invalid two-way fair inputs ({p_over_fair!r}, {p_under_fair!r}).")
        pair_sum = p_o + p_u
        if pair_sum <= 0.0:
            raise ValueError("Two-way fair probability sum must be positive.")
        p_o_norm = min(1.0, max(0.0, p_o / pair_sum))
        p_over_cal = self.calibrate(p_o_norm, market_family=market_family)
        # Anti-symmetric opposite side: sigmoid(a * logit(1 - p) - effective_b) == 1 - p_over_cal
        p_under_cal = 1.0 - p_over_cal
        return {
            "p_over": p_over_cal,
            "p_under": p_under_cal,
            "a": self.a,
            "effective_b": self.effective_b,
            "mode": self.mode,
        }

    def fit_from_settled_boxscores(
        self,
        over_fairs: Sequence[float] | np.ndarray,
        outcomes: Sequence[int | float] | np.ndarray,
        dates: Sequence[str],
        *,
        purge_days: float = 7.0,
        embargo_days: float = 7.0,
        lambda_ridge: float = 25.0,
    ) -> Dict[str, Any]:
        """Fit (a_sb, b_sb) on chronological date-split settled sportsbook boxscores."""
        fairs = np.asarray(over_fairs, dtype=np.float64)
        y_arr = np.asarray(outcomes, dtype=np.float64)
        if fairs.ndim != 1 or y_arr.ndim != 1 or fairs.shape[0] != y_arr.shape[0] or len(dates) != fairs.shape[0]:
            raise ValueError("over_fairs, outcomes, and dates must have equal non-empty 1D length.")
        n = int(fairs.shape[0])
        if n < 10:
            raise ValueError(f"Need at least 10 settled boxscore rows, got {n}.")

        timestamps = [
            datetime.fromisoformat(str(d).strip()[:10]).replace(tzinfo=timezone.utc)
            for d in dates
        ]
        self.settled_boxscore_n = n

        if n >= self.min_settled_for_intercept:
            cal = LogitTempCalibrator(lambda_ridge=lambda_ridge, a_0=0.0, b_0=self.a)
            fit_res = cal.fit(fairs, y_arr)
            a_sb = float(fit_res.b_m)
            b_sb = float(fit_res.a_m)
            self.a = a_sb
            self.b = b_sb
            oof_probs, fitted_mask = generate_purged_oof_calibrated_probs(
                fairs,
                y_arr,
                timestamps,
                purge_days=purge_days,
                embargo_days=embargo_days,
                lambda_ridge=lambda_ridge,
                a_0=0.0,
                b_0=0.884,
            )
        else:
            # Insufficient settled boxscore rows for intercept: fit symmetric temperature a_sb with b=0.0
            z_arr = np.asarray(logit(fairs), dtype=np.float64)
            a_prior = float(self.a)

            def _fit_sym_slope(z_sub: np.ndarray, y_sub: np.ndarray) -> float:
                def _sym_loss(a_val: float) -> float:
                    eta = float(a_val) * z_sub
                    softplus = np.maximum(eta, 0.0) + np.log1p(np.exp(-np.abs(eta)))
                    nll = float(np.sum(softplus - y_sub * eta))
                    return nll + 0.5 * float(lambda_ridge) * ((float(a_val) - a_prior) ** 2)

                opt_sub = minimize_scalar(_sym_loss, bounds=(1e-4, 1.0), method="bounded")
                return float(np.clip(opt_sub.x, 1e-4, 1.0))

            a_sb = _fit_sym_slope(z_arr, y_arr)
            b_sb = 0.0
            self.a = a_sb
            self.b = 0.0

            # Chronological purged OOF evaluation strictly enforcing b=0.0 in every fold
            order = np.argsort(np.array([t.timestamp() for t in timestamps], dtype=np.float64), kind="mergesort")
            ts_sec = np.array([timestamps[int(i)].timestamp() for i in range(n)], dtype=np.float64)
            purge_sec = max(0.0, float(purge_days)) * 86400.0
            n_splits = min(5, max(2, n // 10))
            blocks = np.array_split(order, n_splits + 1)
            oof_probs = np.asarray(sigmoid(a_prior * z_arr), dtype=np.float64)
            fitted_mask = np.zeros(n, dtype=bool)
            for f_idx in range(1, len(blocks)):
                te_idx = blocks[f_idx]
                if te_idx.size == 0:
                    continue
                t_start = float(np.min(ts_sec[te_idx]))
                tr_cand = np.concatenate(blocks[:f_idx])
                tr_idx = tr_cand[(ts_sec[tr_cand] < t_start) & (ts_sec[tr_cand] <= (t_start - purge_sec))]
                fold_a = _fit_sym_slope(z_arr[tr_idx], y_arr[tr_idx]) if tr_idx.size >= 5 else a_prior
                oof_probs[te_idx] = np.asarray(sigmoid(fold_a * z_arr[te_idx]), dtype=np.float64)
                fitted_mask[te_idx] = tr_idx.size >= 5

        eval_mask = fitted_mask if np.any(fitted_mask) else np.ones(n, dtype=bool)
        cal_metrics = evaluate_calibration(
            oof_probs[eval_mask].tolist(),
            [int(round(v)) for v in y_arr[eval_mask].tolist()],
        )

        return {
            "a_sb": self.a,
            "b_sb": b_sb,
            "effective_b": self.effective_b,
            "mode": self.mode,
            "settled_boxscore_n": self.settled_boxscore_n,
            "min_settled_for_intercept": self.min_settled_for_intercept,
            "oof_fitted_n": int(np.sum(fitted_mask)),
            "oof_brier": cal_metrics["brier"],
            "oof_ece": cal_metrics["ece"],
            "oof_log_loss": cal_metrics["log_loss"],
        }


def get_league_prop_routing_profile(league: str) -> Dict[str, Any]:
    """Return book-softness routing profile and RESEARCH_LEARN_ONLY provenance for a league."""
    raw = str(league or "").strip().upper()
    key = _LEAGUE_ALIASES.get(raw, raw)
    if key not in LEAGUE_BOOK_SOFTNESS_PRIORS:
        raise ValueError(
            f"Unsupported league {league!r}; expected one of {tuple(LEAGUE_BOOK_SOFTNESS_PRIORS)}."
        )

    prior = LEAGUE_BOOK_SOFTNESS_PRIORS[key]
    softest = dict(prior.get("softest", {}))
    sharpest = dict(prior.get("sharpest", {}))

    soft_ordered = [b for b, _ in sorted(softest.items(), key=lambda kv: kv[1], reverse=True)]
    sharp_ordered = [b for b, _ in sorted(sharpest.items(), key=lambda kv: kv[1])]

    if "spread_bps" in prior:
        spread_bps = float(prior["spread_bps"])
    elif softest and sharpest:
        spread_bps = round((max(softest.values()) - min(sharpest.values())) * 10_000.0, 2)
    else:
        spread_bps = 0.0

    profile: Dict[str, Any] = {
        "league": key,
        "quotes": int(prior["quotes"]),
        "pairs": int(prior["pairs"]),
        "books": int(prior["books"]),
        "status": str(prior["status"]),
        "softest": softest,
        "sharpest": sharpest,
        "softest_books": soft_ordered,
        "softest_book": soft_ordered[0] if soft_ordered else None,
        "sharpest_books": sharp_ordered,
        "sharpest_book": sharp_ordered[0] if sharp_ordered else None,
        "spread_bps": spread_bps,
        "book_priority_order": soft_ordered + sharp_ordered,
        "pinnacle_median_prop_hold": PINNACLE_MEDIAN_PROP_HOLD,
        "provenance": str(prior["provenance"]),
        "source_policy": str(prior["source_policy"]),
        "source_dataset": str(prior["source_dataset"]),
    }
    if "per_book_sample_range" in prior:
        profile["per_book_sample_range"] = prior["per_book_sample_range"]
    return profile


def _extract_decimals(quote: Mapping[str, Any]) -> Tuple[float, float]:
    if quote.get("over_decimal") is not None and quote.get("under_decimal") is not None:
        return float(quote["over_decimal"]), float(quote["under_decimal"])
    over_am = quote.get("over_odds", quote.get("over_american"))
    under_am = quote.get("under_odds", quote.get("under_american"))
    if over_am is None or under_am is None:
        raise ValueError("Each two-way prop quote must supply over/under American or decimal odds.")
    return american_to_decimal(float(over_am)), american_to_decimal(float(under_am))


def _book_priority_rank(book: str, profile: Mapping[str, Any]) -> Tuple[int, str]:
    soft_list = list(profile.get("softest_books", []))
    sharp_list = list(profile.get("sharpest_books", []))
    if book in soft_list:
        return (soft_list.index(book), "SOFTEST")
    if book in sharp_list:
        return (100 + sharp_list.index(book), "SHARPEST")
    return (50, "NEUTRAL")


def scan_two_way_props(
    quotes: Sequence[Mapping[str, Any]],
    calibrator: SportsbookTwoWayPropCalibrator,
    league: str = "NBA",
    min_edge: float = 0.04,
    min_hold_floor: float = 0.0409,
    include_raw_model_edge: bool = False,
) -> Dict[str, Any]:
    """Scan two-way prop quotes using Shin de-vig, Pinnacle 4.09% hold floor, limit tiers, and book softness."""
    if not isinstance(calibrator, SportsbookTwoWayPropCalibrator):
        raise TypeError("scan_two_way_props requires a SportsbookTwoWayPropCalibrator instance.")

    profile = get_league_prop_routing_profile(league)
    effective_min_edge = max(float(min_edge), float(min_hold_floor), PINNACLE_MEDIAN_PROP_HOLD)
    anti_double_count = bool(include_raw_model_edge)
    anti_double_count_reason = (
        "RAW_MODEL_EDGE_STACKED_WITH_MARKET_CALIBRATION_RISK_OF_DOUBLE_COUNTING"
        if anti_double_count
        else None
    )

    # Group quotes by (player, market, line) to form consensus / sharp fair reference when multi-book
    grouped_fairs: Dict[Tuple[str, str, float], List[Tuple[str, float]]] = {}
    parsed_quotes: List[Dict[str, Any]] = []

    for q in quotes:
        player = str(q.get("player") or q.get("athlete") or "UNKNOWN")
        market = str(q.get("market") or "UNKNOWN").strip().upper()
        line = float(q.get("line", 0.0))
        book = str(q.get("book") or "UNKNOWN")
        over_dec, under_dec = _extract_decimals(q)
        dv = shin_devig(over_dec, under_dec)
        key = (player, market, line)
        grouped_fairs.setdefault(key, []).append((book, float(dv["p_a"])))
        parsed_quotes.append(
            {
                "raw": q,
                "key": key,
                "player": player,
                "market": market,
                "line": line,
                "book": book,
                "over_dec": over_dec,
                "under_dec": under_dec,
                "shin": dv,
            }
        )

    ref_fair_by_key: Dict[Tuple[str, str, float], float] = {}
    sharp_books = set(profile.get("sharpest_books", []))
    for key, entries in grouped_fairs.items():
        sharp_entries = [p for b, p in entries if b in sharp_books]
        if sharp_entries:
            ref_fair_by_key[key] = float(np.median(sharp_entries))
        else:
            ref_fair_by_key[key] = float(np.median([p for _, p in entries]))

    evaluated: List[Dict[str, Any]] = []
    for item in parsed_quotes:
        q = item["raw"]
        key = item["key"]
        mkt_u = item["market"]
        book = item["book"]
        dv = item["shin"]

        if q.get("reference_fair_over") is not None:
            ref_over_raw = float(q["reference_fair_over"])
        elif q.get("sharp_fair_over") is not None:
            ref_over_raw = float(q["sharp_fair_over"])
        else:
            ref_over_raw = ref_fair_by_key[key]

        cal_ref = calibrator.calibrate_two_way(
            ref_over_raw,
            1.0 - ref_over_raw,
            market_family="SPORTSBOOK_TWO_WAY",
        )
        p_true_over = float(cal_ref["p_over"])
        p_true_under = float(cal_ref["p_under"])

        if anti_double_count and q.get("raw_model_p_over") is not None:
            raw_m_over = float(np.clip(float(q["raw_model_p_over"]), 1e-4, 1.0 - 1e-4))
            p_true_over = float(np.clip(0.5 * p_true_over + 0.5 * raw_m_over, 1e-4, 1.0 - 1e-4))
            p_true_under = 1.0 - p_true_over

        is_tight = mkt_u in TIGHT_LIMIT_MARKETS
        if is_tight:
            limit_tier = "TIGHT_SCORING"
            limit_usd = PINNACLE_SCORING_PROP_LIMIT_USD
        elif mkt_u in WIDE_LIMIT_MARKETS:
            limit_tier = "WIDE_VOLUME"
            limit_usd = PINNACLE_VOLUME_PROP_LIMIT_USD
        else:
            limit_tier = "STANDARD"
            limit_usd = PINNACLE_VOLUME_PROP_LIMIT_USD

        prio_rank, softness_tier = _book_priority_rank(book, profile)

        for side, p_true, dec_odds, book_fair in (
            ("OVER", p_true_over, item["over_dec"], float(dv["p_a"])),
            ("UNDER", p_true_under, item["under_dec"], float(dv["p_b"])),
        ):
            implied_offer = 1.0 / dec_odds
            edge_vs_implied = p_true - implied_offer
            prob_edge_vs_fair = p_true - book_fair
            ev = p_true * dec_odds - 1.0
            passes_hold = edge_vs_implied >= float(min_hold_floor)
            passes_edge = edge_vs_implied >= effective_min_edge

            evaluated.append(
                {
                    "league": profile["league"],
                    "player": item["player"],
                    "market": mkt_u,
                    "line": item["line"],
                    "side": side,
                    "book": book,
                    "book_softness_tier": softness_tier,
                    "book_priority_rank": prio_rank,
                    "decimal_odds": dec_odds,
                    "book_overround": float(dv["overround"]),
                    "book_fair_prob": book_fair,
                    "calibrated_true_prob": p_true,
                    "edge_vs_implied": edge_vs_implied,
                    "prob_edge_vs_fair": prob_edge_vs_fair,
                    "ev": ev,
                    "min_hold_floor": float(min_hold_floor),
                    "effective_min_edge": effective_min_edge,
                    "passes_hold_floor": bool(passes_hold),
                    "qualified": bool(passes_hold and passes_edge),
                    "limit_tier": limit_tier,
                    "limit_usd": limit_usd,
                    "anti_double_count_warning": anti_double_count,
                    "anti_double_count_reason": anti_double_count_reason,
                }
            )

    evaluated.sort(
        key=lambda row: (
            0 if row["qualified"] else 1,
            int(row["book_priority_rank"]),
            -float(row["edge_vs_implied"]),
        )
    )
    qualified = [row for row in evaluated if row["qualified"]]

    return {
        "league": profile["league"],
        "routing_profile": profile,
        "calibrator_mode": calibrator.mode,
        "effective_min_edge": effective_min_edge,
        "min_hold_floor": float(min_hold_floor),
        "anti_double_count_warning": anti_double_count,
        "anti_double_count_reason": anti_double_count_reason,
        "total_quotes_scanned": len(quotes),
        "qualified_plays": qualified,
        "all_evaluated": evaluated,
    }
