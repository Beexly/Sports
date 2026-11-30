"""Kalshi as a secondary moneyline cross-check, never a primary anchor.

Coach-First discipline: market weight stays 0.0. This module only reads Kalshi's
two-sided bid/ask as an *audit signal*: if our model's moneyline probability
diverges beyond a threshold, the result is flagged for review. It cannot feed
priors, alter sims, or publish picks.

Usage:
    python -m scripts.ops.kalshi_crosscheck --away SEA --home SF --model-p 0.62
    python -m scripts.ops.kalshi_crosscheck --self-test
"""
from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request
from typing import Any

KALSHI_SERIES = "KXNFLGAME"
API = "https://api.elections.kalshi.com/trade-api/v2/markets"
DEFAULT_DIVERGENCE = 0.12  # 12 probability points -> review flag

# Kalshi event tickers embed two 2-3 char team codes, e.g. 26DEC07DALSEA.
TEAM_ALIASES = {
    "ARI": "ARI", "ATL": "ATL", "BAL": "BAL", "BUF": "BUF", "CAR": "CAR",
    "CHI": "CHI", "CIN": "CIN", "CLE": "CLE", "DAL": "DAL", "DEN": "DEN",
    "DET": "DET", "GB": "GB", "HOU": "HOU", "IND": "IND", "JAX": "JAX",
    "KC": "KC", "LAC": "LAC", "LAR": "LAR", "LV": "LV", "MIA": "MIA",
    "MIN": "MIN", "NE": "NE", "NO": "NO", "NYG": "NYG", "NYJ": "NYJ",
    "PHI": "PHI", "PIT": "PIT", "SEA": "SEA", "SF": "SF", "TB": "TB",
    "TEN": "TEN", "WAS": "WAS",
}


def fetch_open_game_markets(limit: int = 200, timeout: float = 25.0) -> list[dict[str, Any]]:
    url = f"{API}?{urllib.parse.urlencode({'limit': limit, 'series_ticker': KALSHI_SERIES, 'status': 'open'})}"
    req = urllib.request.Request(url, headers={"User-Agent": "gse-kalshi-crosscheck/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.load(resp)
    ms = payload.get("markets") if isinstance(payload, dict) else None
    return [m for m in (ms or []) if isinstance(m, dict)]


def _mid(market: dict[str, Any]) -> float | None:
    def num(key: str) -> float | None:
        v = market.get(key)
        if v in (None, ""):
            return None
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    bid, ask = num("yes_bid_dollars"), num("yes_ask_dollars")
    if bid is not None and ask is not None and 0.0 <= bid <= 1.0 and 0.0 <= ask <= 1.0:
        return (bid + ask) / 2.0
    last = num("last_price_dollars")
    return last if last is not None and 0.0 <= last <= 1.0 else None


def resolve_game(markets: list[dict[str, Any]], away: str, home: str) -> dict[str, Any]:
    """Find the two Kalshi moneyline contracts for an away/home pair."""
    a, h = TEAM_ALIASES.get(away.upper()), TEAM_ALIASES.get(home.upper())
    if not a or not h:
        return {"resolved": False, "reason": "UNKNOWN_TEAM", "away": away, "home": home}
    by_event: dict[str, dict[str, dict[str, Any]]] = {}
    for m in markets:
        tick = str(m.get("ticker", ""))
        event = str(m.get("event_ticker", ""))
        if not tick.startswith(KALSHI_SERIES) or "-" not in tick or not event:
            continue
        suffix = tick.rsplit("-", 1)[-1]
        if suffix not in (a, h):
            continue
        by_event.setdefault(event, {})[suffix] = m
    # Require BOTH teams in the SAME event. Matching suffixes across different
    # events would silently pair CIN@CLE with NO@CIN and report a bogus price.
    matched = [(event, legs) for event, legs in by_event.items() if a in legs and h in legs]
    if not matched:
        return {"resolved": False, "reason": "NO_MATCHING_CONTRACT", "away": away, "home": home,
                "partial_events": {e: list(legs.keys()) for e, legs in by_event.items()}}
    event, legs = max(matched, key=lambda x: str(x[1][h].get("created_time") or ""))
    ma, mh = legs[a], legs[h]
    pa, ph = _mid(ma), _mid(mh)
    if pa is None or ph is None:
        return {"resolved": False, "reason": "NO_TWO_SIDED_QUOTE", "away": away, "home": home,
                "away_ticker": ma.get("ticker"), "home_ticker": mh.get("ticker")}
    norm = pa + ph
    return {
        "resolved": True, "away": away, "home": home,
        "away_ticker": ma.get("ticker"), "home_ticker": mh.get("ticker"),
        "away_prob_raw": round(pa, 6), "home_prob_raw": round(ph, 6),
        "away_prob_devig": round(pa / norm, 6), "home_prob_devig": round(ph / norm, 6),
        "market_weight": 0.0, "use": "AUDIT_ONLY",
    }


def crosscheck(markets: list[dict[str, Any]], away: str, home: str,
               model_p_home: float, threshold: float = DEFAULT_DIVERGENCE) -> dict[str, Any]:
    res = resolve_game(markets, away, home)
    if not res["resolved"]:
        return {**res, "verdict": "UNAVAILABLE", "publish_blocked": False,
                "reason_note": "Kalshi cross-check unavailable; coach-first audit only, never an anchor."}
    delta = abs(model_p_home - res["home_prob_devig"])
    flagged = delta > threshold
    return {
        **res, "model_p_home": round(model_p_home, 6),
        "kalshi_p_home": res["home_prob_devig"], "abs_delta": round(delta, 6),
        "threshold": threshold, "verdict": "REVIEW" if flagged else "AGREES",
        "publish_blocked": False,  # audit only; the Stage-5 fitness gate owns publication
        "market_weight": 0.0,
    }


def self_test() -> dict[str, Any]:
    sample = [
        {"ticker": "KXNFLGAME-26DEC07DALSEA-SEA", "event_ticker": "KXNFLGAME-26DEC07DALSEA",
         "created_time": "2026-11-24T05:00:00Z", "yes_bid_dollars": "0.72", "yes_ask_dollars": "0.74"},
        {"ticker": "KXNFLGAME-26DEC07DALSEA-DAL", "event_ticker": "KXNFLGAME-26DEC07DALSEA",
         "created_time": "2026-11-24T05:00:00Z", "yes_bid_dollars": "0.26", "yes_ask_dollars": "0.28"},
    ]
    ok = crosscheck(sample, "DAL", "SEA", 0.73)
    bad = crosscheck(sample, "DAL", "SEA", 0.30)
    missing = crosscheck(sample, "NYG", "IND", 0.50)
    return {
        "resolved": ok["resolved"], "devig": ok["home_prob_devig"],
        "agrees_verdict": ok["verdict"], "review_verdict": bad["verdict"],
        "unavailable_verdict": missing["verdict"],
        "passes": (ok["verdict"] == "AGREES" and bad["verdict"] == "REVIEW"
                   and missing["verdict"] == "UNAVAILABLE" and ok["market_weight"] == 0.0),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--away")
    ap.add_argument("--home")
    ap.add_argument("--model-p", type=float)
    ap.add_argument("--threshold", type=float, default=DEFAULT_DIVERGENCE)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        r = self_test()
        print(json.dumps(r, indent=2))
        return 0 if r["passes"] else 1
    if not (args.away and args.home and args.model_p is not None):
        ap.error("--away, --home and --model-p are required unless --self-test")
    markets = fetch_open_game_markets()
    print(json.dumps(crosscheck(markets, args.away, args.home, args.model_p, args.threshold), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
