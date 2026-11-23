"""
Sniper 5 Hard Conjunction Gate, Weekly Regress Kill-Switch & Portfolio Card Builder.

Strict rules:
- Max 3-8 official NFL plays per week, max 1 play per game.
- Hard structural market bans: 1Q markets, parlays/SGPs, MLs worse than -175,
  FG Made, Passing Yards, Pass Attempts, and un-catalyzed Totals UNDER.
- Quarantines suspicious >12% claimed Pinnacle/sharp edge spikes (stale-prior / missing-injury traps).
- Enforces DropConnect 90% posterior lower bound `p_low_90 > market_implied_prob + min_ev_buffer`.
- Weekly Regress Kill-Switch: if rolling Sniper units <= -5.0u OR 30-day CLV < 0,
  bottom-up Sniper flips to PASS_KILL_SWITCH_ACTIVE while Engine A (/ev) stays live.
- Never emits an unlocked card unless walk-forward proof is verified positive.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional


REPO_ROOT = Path(__file__).resolve().parents[2]
ACTIVE_CARD_PATH = REPO_ROOT / "data" / "published" / "active_sniper_card.json"

BANNED_MARKET_PATTERNS = [
    re.compile(r"\b1q\b|1st\s*quarter|first\s*quarter", re.I),
    re.compile(r"parlay|\bsgp\b|same[- ]game", re.I),
    re.compile(r"fg\s*made|field\s*goals?\s*made", re.I),
    re.compile(r"pass(?:ing)?\s*(?:yards?|yds)", re.I),
    re.compile(r"pass(?:ing)?\s*att(?:empts?)?", re.I),
]


def american_odds_to_breakeven(american_odds: float) -> float:
    if american_odds == 0:
        return 0.5
    if american_odds < 0:
        return (-american_odds) / (-american_odds + 100.0)
    return 100.0 / (american_odds + 100.0)


def evaluate_weekly_regress_kill_switch(
    rolling_units: float,
    clv_30d: float,
    unit_floor: float = -5.0,
) -> Dict[str, Any]:
    """
    Operational Guardrail #3:
    If rolling Sniper 5 units <= -5.0u or 30-day realized CLV < 0,
    flip bottom-up Sniper 5 to PASS-only while keeping Engine A (/ev) live.
    """
    breaches: List[str] = []
    if rolling_units <= unit_floor:
        breaches.append(f"ROLLING_UNITS_BREACH:{rolling_units:.2f}<={unit_floor:.2f}")
    if clv_30d < 0.0:
        breaches.append(f"NEGATIVE_30D_CLV:{clv_30d:.4f}<0")
    return {
        "triggered": len(breaches) > 0,
        "breaches": breaches,
        "rolling_units": round(float(rolling_units), 4),
        "clv_30d": round(float(clv_30d), 4),
        "unit_floor": unit_floor,
    }


@dataclass
class SniperCandidate:
    game_id: str
    matchup: str
    market: str
    selection: str
    american_odds: float
    p_mean: float
    p_low_90: float
    p_high_90: float
    market_fair_prob: float
    catalyzed_under: bool = False
    roster_fresh_verified: bool = True
    environment: str = "outdoor"


def evaluate_sniper_candidate(
    cand: SniperCandidate,
    max_claimed_edge: float = 0.12,
    min_low_ci_edge: float = 0.015,
) -> Dict[str, Any]:
    reasons: List[str] = []

    if not cand.roster_fresh_verified:
        reasons.append("QUARANTINE_STALE_ROSTER")

    market_label = f"{cand.market} {cand.selection}".strip()
    for pat in BANNED_MARKET_PATTERNS:
        if pat.search(market_label):
            reasons.append(f"BANNED_MARKET_STRUCTURE:{pat.pattern}")
            break

    is_ml = "moneyline" in cand.market.lower() or cand.market.lower().strip() == "ml"
    if is_ml and cand.american_odds < -175:
        reasons.append("BANNED_JUICED_MONEYLINE_LT_MINUS_175")

    is_total_under = (
        ("total" in cand.market.lower() or "over/under" in cand.market.lower())
        and "under" in cand.selection.lower()
    )
    if is_total_under and not cand.catalyzed_under:
        reasons.append("BANNED_UNCATALYZED_TOTAL_UNDER")

    claimed_edge = cand.p_mean - cand.market_fair_prob
    if claimed_edge > max_claimed_edge:
        reasons.append(f"QUARANTINE_EXTREME_DIVERGENCE:{claimed_edge:.4f}>{max_claimed_edge:.4f}")

    breakeven = american_odds_to_breakeven(cand.american_odds)
    conservative_edge_vs_vig = cand.p_low_90 - breakeven
    if conservative_edge_vs_vig < min_low_ci_edge:
        reasons.append(f"FAIL_DROPCONNECT_CI_GATE:{cand.p_low_90:.4f}<{breakeven + min_low_ci_edge:.4f}")

    return {
        "approved": len(reasons) == 0,
        "reasons": reasons,
        "claimed_edge": round(claimed_edge, 4),
        "breakeven_prob": round(breakeven, 4),
        "conservative_edge_vs_vig": round(conservative_edge_vs_vig, 4),
    }


def build_sniper_card(
    candidates: List[SniperCandidate],
    walkforward_verified: bool,
    walkforward_summary: Dict[str, Any],
    max_weekly_plays: int = 8,
    min_weekly_plays: int = 3,
    rolling_units: float = 0.0,
    clv_30d: float = 0.0,
    output_path: Path = ACTIVE_CARD_PATH,
) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    kill_switch = evaluate_weekly_regress_kill_switch(rolling_units=rolling_units, clv_30d=clv_30d)
    scored: List[Dict[str, Any]] = []
    quarantined: List[Dict[str, Any]] = []

    for c in candidates:
        verdict = evaluate_sniper_candidate(c)
        row = {
            **asdict(c),
            **verdict,
        }
        if verdict["approved"]:
            scored.append(row)
        else:
            quarantined.append(row)

    scored.sort(key=lambda r: r["conservative_edge_vs_vig"], reverse=True)
    selected: List[Dict[str, Any]] = []
    seen_games = set()
    for row in scored:
        if row["game_id"] in seen_games:
            continue
        selected.append(row)
        seen_games.add(row["game_id"])
        if len(selected) >= max_weekly_plays:
            break

    unlocked = bool((not kill_switch["triggered"]) and walkforward_verified and len(selected) >= 1)
    if kill_switch["triggered"]:
        status = "PASS_KILL_SWITCH_ACTIVE"
    elif unlocked:
        status = "ACTIVE"
    elif walkforward_verified and len(selected) == 0:
        status = "PASS_NO_QUALIFYING_EDGE"
    else:
        status = "PASS_WALKFORWARD_PENDING"

    payload = {
        "schema": "gse.sniper5_card.v1",
        "generated_utc": now_iso,
        "status": status,
        "unlocked": unlocked,
        "max_weekly_plays": max_weekly_plays,
        "target_range": f"{min_weekly_plays}-{max_weekly_plays}",
        "kill_switch": kill_switch,
        "walkforward_summary": walkforward_summary,
        "plays": selected if unlocked else [],
        "quarantined_count": len(quarantined),
        "quarantined_reasons_sample": [q["reasons"] for q in quarantined[:8]],
        "public_message": (
            "Sniper 5 card active (walk-forward verified)."
            if unlocked
            else (
                "Bottom-up NFL Sniper 5 paused automatically by weekly drawdown/CLV kill-switch while /ev Scanner continues live."
                if kill_switch["triggered"]
                else "Bottom-up NFL Sniper 5 is currently in PASS / walk-forward discipline mode until out-of-sample ROI clears -110 vig. Live Pro coverage uses real-time Positive-EV soft-book & pick'em lines on /ev."
            )
        ),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
