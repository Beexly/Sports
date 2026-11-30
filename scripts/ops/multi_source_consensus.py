#!/usr/bin/env python3
"""Multi-source price consensus cross-check (audit-only, fail-closed).

ONE feed is not a cross-check. This module requires agreement between at least
TWO independent price sources before a model divergence is trusted:

  * Kalshi prediction market (KXNFLGAME moneyline, bid/ask midpoint, de-vigged)
  * DraftKings moneyline embedded in the ESPN scoreboard feed (home/away close)

Both are converted to a de-vigged probability for the home team. The gate
requires >= MIN_SOURCES independent sources and dispersion <= MAX_DISPERSION;
otherwise the result is UNVERIFIED, never a pass. `market_weight` stays 0.0 and
nothing here can publish a pick or feed a prior (Coach-First discipline).

Usage:
    python -m scripts.ops.multi_source_consensus --away SEA --home SF --model-p 0.62
    python -m scripts.ops.multi_source_consensus --self-test
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from scripts.ops.kalshi_crosscheck import crosscheck as kalshi_crosscheck
from scripts.ops.kalshi_crosscheck import fetch_open_game_markets

MIN_SOURCES = 2
MAX_DISPERSION = 0.10          # 10pp max spread between source probabilities
DEFAULT_DIVERGENCE = 0.12      # model vs consensus review threshold
ESPN_BOARD = Path(__file__).resolve().parents[2] / "data/engine/espn_2026_week12_scoreboard.json"


def american_to_prob(odds: Any) -> float | None:
    try:
        v = float(str(odds).replace("+", ""))
    except (TypeError, ValueError):
        return None
    if v > 0:
        return 100.0 / (v + 100.0)
    if v < 0:
        return (-v) / (-v + 100.0)
    return None


def _espn_home_prob(away: str, home: str, board: dict[str, Any]) -> float | None:
    for ev in board.get("events", []):
        comp = (ev.get("competitions") or [None])[0]
        if not comp:
            continue
        teams = {str((c.get("team") or {}).get("abbreviation", "")).upper(): c.get("homeAway")
                 for c in (comp.get("competitors") or [])}
        if teams.get(away.upper()) != "away" or teams.get(home.upper()) != "home":
            continue
        for o in (comp.get("odds") or []):
            ml = o.get("moneyline") or {}
            hp = american_to_prob((ml.get("home") or {}).get("close", {}).get("odds"))
            ap = american_to_prob((ml.get("away") or {}).get("close", {}).get("odds"))
            if hp is None or ap is None:
                continue
            tot = hp + ap
            if tot > 0:
                return hp / tot  # de-vigged home probability
    return None


def consensus(away: str, home: str, model_p_home: float,
              kalshi_markets: list[dict[str, Any]] | None = None,
              espn_board: dict[str, Any] | None = None,
              threshold: float = DEFAULT_DIVERGENCE) -> dict[str, Any]:
    sources: list[dict[str, Any]] = []

    k = kalshi_crosscheck(kalshi_markets or [], away, home, model_p_home, threshold)
    if k.get("resolved") and k.get("home_prob_devig") is not None:
        sources.append({"source": "kalshi", "p_home": k["home_prob_devig"],
                        "ticker": k.get("home_ticker")})

    if espn_board is None:
        try:
            espn_board = json.loads(ESPN_BOARD.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            espn_board = {}
    dk = _espn_home_prob(away, home, espn_board)
    if dk is not None:
        sources.append({"source": "draftkings_espn", "p_home": round(dk, 6)})

    result: dict[str, Any] = {
        "away": away, "home": home, "model_p_home": round(model_p_home, 6),
        "sources": sources, "n_sources": len(sources),
        "market_weight": 0.0, "use": "AUDIT_ONLY", "publish_blocked": False,
    }
    if len(sources) < MIN_SOURCES:
        result.update({"verdict": "UNVERIFIED", "dispersion": None, "consensus_p": None,
                       "reasons": ["INSUFFICIENT_INDEPENDENT_SOURCES"]})
        return result

    probs = [s["p_home"] for s in sources]
    cons = sum(probs) / len(probs)
    disp = max(probs) - min(probs)
    result["consensus_p"] = round(cons, 6)
    result["dispersion"] = round(disp, 6)
    delta = abs(model_p_home - cons)
    result["abs_delta"] = round(delta, 6)
    result["threshold"] = threshold
    reasons = []
    if disp > MAX_DISPERSION:
        reasons.append("SOURCES_DISAGREE")
    if delta > threshold:
        reasons.append("MODEL_DIVERGENCE")
    result["reasons"] = reasons or ["SOURCES_AGREE"]
    result["verdict"] = "REVIEW" if reasons else "AGREES"
    return result


def self_test() -> dict[str, Any]:
    markets = [
        {"ticker": "KXNFLGAME-26DEC07DALSEA-SEA", "event_ticker": "KXNFLGAME-26DEC07DALSEA", "created_time": "2026-11-24T05:00:00Z",
         "yes_bid_dollars": "0.72", "yes_ask_dollars": "0.74"},
        {"ticker": "KXNFLGAME-26DEC07DALSEA-DAL", "event_ticker": "KXNFLGAME-26DEC07DALSEA", "created_time": "2026-11-24T05:00:00Z",
         "yes_bid_dollars": "0.26", "yes_ask_dollars": "0.28"},
    ]
    board = {"events": [{"competitions": [{
        "competitors": [
            {"homeAway": "away", "team": {"abbreviation": "DAL"}},
            {"homeAway": "home", "team": {"abbreviation": "SEA"}},
        ],
        "odds": [{"moneyline": {"home": {"close": {"odds": "-320"}},
                                 "away": {"close": {"odds": "+260"}}}}],
    }]}]}
    good = consensus("DAL", "SEA", 0.73, markets, board)
    divergent = consensus("DAL", "SEA", 0.20, markets, board)
    single = consensus("DAL", "SEA", 0.73, markets, {})
    disagree = consensus("DAL", "SEA", 0.73, markets, {"events": [{"competitions": [{
        "competitors": [
            {"homeAway": "away", "team": {"abbreviation": "DAL"}},
            {"homeAway": "home", "team": {"abbreviation": "SEA"}},
        ],
        "odds": [{"moneyline": {"home": {"close": {"odds": "-1200"}},
                                 "away": {"close": {"odds": "+750"}}}}],
    }]}]})
    return {
        "good": good["verdict"], "divergent": divergent["verdict"],
        "single_source": single["verdict"], "source_disagreement": disagree["verdict"],
        "passes": (good["n_sources"] == 2 and good["verdict"] == "AGREES"
                   and "MODEL_DIVERGENCE" in divergent["reasons"]
                   and single["verdict"] == "UNVERIFIED"
                   and "SOURCES_DISAGREE" in disagree["reasons"]
                   and good["market_weight"] == 0.0),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--away")
    ap.add_argument("--home")
    ap.add_argument("--model-p", type=float)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        r = self_test()
        print(json.dumps(r, indent=2))
        return 0 if r["passes"] else 1
    if not (args.away and args.home and args.model_p is not None):
        ap.error("--away, --home, --model-p required unless --self-test")
    print(json.dumps(consensus(args.away, args.home, args.model_p,
                               fetch_open_game_markets()), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
