"""Explainable NFL Draft WAR Recommender (Continuous Need Curves) & Asymmetric Trade Engine.

Implements:
1. Continuous team-need curve in [1.00, 1.24] replacing binary need flags.
2. Per-pick explainable recommendation scoring returning full factor decomposition:
   board_value, need_value, pos_value, qb_grade_adj, warp_expected, and composite_score.
3. Monotone NFL Draft pick trade value chart (1: 3000 -> 262) + future discounting
   (picks * 0.65^years, players * 0.80^years) + asymmetric buy/sell player valuations.
"""
from __future__ import annotations

import math
from typing import Any, Sequence


_ANCHOR_PICK_VALUES: dict[int, float] = {
    1: 3000.0,
    2: 2600.0,
    3: 2200.0,
    4: 1800.0,
    5: 1700.0,
    6: 1600.0,
    7: 1500.0,
    8: 1400.0,
    9: 1350.0,
    10: 1300.0,
    16: 1000.0,
    24: 740.0,
    32: 590.0,
    48: 420.0,
    64: 270.0,
    96: 116.0,
    128: 44.0,
    160: 26.0,
    192: 14.0,
    224: 4.0,
    262: 1.0,
}

POS_SCARCITY_CURVES: dict[str, float] = {
    "QB": 1.17,
    "OT": 1.13,
    "T": 1.13,
    "ED": 1.12,
    "EDGE": 1.12,
    "DE": 1.11,
    "WR": 1.10,
    "CB": 1.08,
    "DI": 1.02,
    "DT": 1.02,
    "S": 0.96,
    "TE": 0.95,
    "G": 0.94,
    "C": 0.93,
    "LB": 0.91,
    "RB": 0.87,
}


def get_pick_trade_value(pick_no: int) -> float:
    """Return monotone pick trade chart value for overall pick 1..262."""
    p = max(1, min(262, int(pick_no)))
    if p in _ANCHOR_PICK_VALUES:
        return _ANCHOR_PICK_VALUES[p]
    anchors = sorted(_ANCHOR_PICK_VALUES.items())
    for (p0, v0), (p1, v1) in zip(anchors[:-1], anchors[1:]):
        if p0 <= p <= p1:
            frac = (p - p0) / max(1, p1 - p0)
            return round(v0 + frac * (v1 - v0), 2)
    return 1.0


DEFAULT_PICK_TRADE_CHART: dict[int, float] = {
    p: get_pick_trade_value(p) for p in range(1, 263)
}


def compute_continuous_need_factor(
    team_roster_gaps: dict[str, float] | Sequence[str], position: str
) -> float:
    """Compute continuous team-need intensity in [1.00, 1.24] from depth-chart gap scores."""
    pos_u = str(position).upper()
    if isinstance(team_roster_gaps, dict):
        # Continuous gap score expected in [0.0, 1.0] per position
        raw_gap = float(team_roster_gaps.get(pos_u, 0.0))
        if raw_gap > 1.0:
            raw_gap = raw_gap / 100.0
        gap = min(1.0, max(0.0, raw_gap))
        # Smooth S-curve intensity mapping [0, 1] -> [1.00, 1.24]
        intensity = 1.0 + 0.24 * (gap ** 0.85)
        return round(intensity, 4)

    # Ordered list of team needs (highest priority index 0)
    needs_list = [str(x).upper() for x in team_roster_gaps]
    if pos_u in needs_list:
        idx = needs_list.index(pos_u)
        gap = max(0.25, 1.0 - 0.18 * idx)
        return round(1.0 + 0.24 * gap, 4)
    return 1.0


def recommend_draft_pick(
    pick_no: int,
    team_profile: dict[str, Any],
    available_prospects: Sequence[dict[str, Any]],
    *,
    qb_already_drafted: bool = False,
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """Recommend top draft prospects with complete transparent factor breakdown."""
    p = max(1, int(pick_no))
    pick_decay = max(0.20, min(1.0, (get_pick_trade_value(p) / 3000.0) ** 0.35))
    roster_gaps = team_profile.get("roster_gaps") or team_profile.get("draft_needs") or {}
    team_qb_grade = float(team_profile.get("qb_grade") or 72.0)

    scored: list[dict[str, Any]] = []
    for cand in available_prospects:
        pos = str(cand.get("position") or cand.get("pos") or "WR").upper()
        board_rank = max(1, int(cand.get("board_rank") or cand.get("rank") or 50))
        board_value = round(min(1.37, max(0.53, 1.37 - 0.48 * math.log1p(board_rank - 1) / math.log1p(250))), 4)
        need_value = compute_continuous_need_factor(roster_gaps, pos)
        pos_value = round(POS_SCARCITY_CURVES.get(pos, 1.0), 4)

        if pos == "QB":
            if qb_already_drafted:
                qb_grade_adj = 0.45
            elif team_qb_grade >= 82.0:
                qb_grade_adj = 0.65
            elif team_qb_grade <= 66.0:
                qb_grade_adj = 1.18
            else:
                qb_grade_adj = 1.0
        else:
            qb_grade_adj = 1.0

        warp_expected = float(
            cand.get("warp_expected")
            or cand.get("war_projection")
            or max(0.15, 2.2 * math.exp(-0.015 * (board_rank - 1)))
        )
        raw_score = pick_decay * board_value * need_value * pos_value * qb_grade_adj * warp_expected
        composite_score = round(raw_score, 4)

        explanation = (
            f"{cand.get('name', 'Prospect')} ({pos}) blends board_value={board_value:.3f}, "
            f"continuous need_value={need_value:.3f}, pos_value={pos_value:.2f}, "
            f"projected WAR={warp_expected:.2f}."
        )
        scored.append(
            {
                "player_id": cand.get("player_id"),
                "name": str(cand.get("name") or ""),
                "position": pos,
                "board_rank": board_rank,
                "pick_no": p,
                "factors": {
                    "pick_decay": round(pick_decay, 4),
                    "board_value": board_value,
                    "need_value": need_value,
                    "pos_value": pos_value,
                    "qb_grade_adj": round(qb_grade_adj, 4),
                    "warp_expected": round(warp_expected, 4),
                },
                "composite_score": composite_score,
                "explanation": explanation,
            }
        )

    scored.sort(key=lambda r: r["composite_score"], reverse=True)
    return scored[: max(1, int(top_n))]


def _score_trade_side(
    assets: Sequence[dict[str, Any]],
    *,
    is_giving_side: bool,
    future_discount_players: float,
    future_discount_picks: float,
    current_season: int,
) -> tuple[float, list[dict[str, Any]]]:
    total = 0.0
    breakdown: list[dict[str, Any]] = []
    for a in assets:
        kind = str(a.get("type") or "pick").lower()
        season = int(a.get("season") or current_season)
        years_ahead = max(0, season - int(current_season))
        if kind == "pick":
            pick_no = int(a.get("pick") or a.get("pick_no") or 32)
            base_val = get_pick_trade_value(pick_no)
            disc = float(future_discount_picks) ** years_ahead
            val = round(base_val * disc, 2)
            breakdown.append({"type": "pick", "pick": pick_no, "season": season, "value": val})
            total += val
        else:
            # Asymmetric player valuation: market roster value vs trade-away cost
            if is_giving_side:
                base_val = float(a.get("value_traded_away") or a.get("value") or 0.0)
            else:
                base_val = float(a.get("value") or 0.0)
            disc = float(future_discount_players) ** years_ahead
            val = round(base_val * disc, 2)
            breakdown.append(
                {
                    "type": "player",
                    "name": str(a.get("player_name") or a.get("name") or ""),
                    "season": season,
                    "value": val,
                }
            )
            total += val
    return round(total, 2), breakdown


def evaluate_trade(
    side_a_gives: Sequence[dict[str, Any]],
    side_b_gives: Sequence[dict[str, Any]],
    *,
    future_discount_players: float = 0.80,
    future_discount_picks: float = 0.65,
    current_season: int = 2027,
) -> dict[str, Any]:
    """Symmetric reciprocal trade evaluation with asymmetric player spreads & time discounting."""
    a_gives_for_a, a_out_detail = _score_trade_side(
        side_a_gives,
        is_giving_side=True,
        future_discount_players=future_discount_players,
        future_discount_picks=future_discount_picks,
        current_season=current_season,
    )
    a_receives_from_b, b_out_for_a = _score_trade_side(
        side_b_gives,
        is_giving_side=False,
        future_discount_players=future_discount_players,
        future_discount_picks=future_discount_picks,
        current_season=current_season,
    )
    b_gives_for_b, _ = _score_trade_side(
        side_b_gives,
        is_giving_side=True,
        future_discount_players=future_discount_players,
        future_discount_picks=future_discount_picks,
        current_season=current_season,
    )
    b_receives_from_a, _ = _score_trade_side(
        side_a_gives,
        is_giving_side=False,
        future_discount_players=future_discount_players,
        future_discount_picks=future_discount_picks,
        current_season=current_season,
    )

    side_a_net = round(a_receives_from_b - a_gives_for_a, 2)
    side_b_net = round(b_receives_from_a - b_gives_for_b, 2)
    denom = max(1.0, max(a_gives_for_a, a_receives_from_b))
    fairness_ratio = round(min(a_gives_for_a, a_receives_from_b) / denom, 4)
    verdict = "FAIR_TRADE" if fairness_ratio >= 0.85 else ("FAVORS_SIDE_A" if side_a_net > 0 else "FAVORS_SIDE_B")
    return {
        "side_a": {"gives_value": a_gives_for_a, "receives_value": a_receives_from_b, "net_delta": side_a_net, "assets_given": a_out_detail, "assets_received": b_out_for_a},
        "side_b": {"gives_value": b_gives_for_b, "receives_value": b_receives_from_a, "net_delta": side_b_net},
        "fairness_ratio": fairness_ratio,
        "verdict": verdict,
        "discounts": {"players": future_discount_players, "picks": future_discount_picks},
    }
