"""Clean-room explainable draft board recommender and symmetric trade evaluator (Phase P2)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

TradeVerdict = Literal["FAIR", "FAVORS_SIDE_A", "FAVORS_SIDE_B"]

# Standard first-10 draft pick valuation curve anchors (rounded down beyond #10 via decay).
_TOP10_ANCHORS: tuple[float, ...] = (
    3000.0,
    2600.0,
    2200.0,
    1800.0,
    1700.0,
    1600.0,
    1500.0,
    1400.0,
    1350.0,
    1300.0,
)

_POS_VALUE_TABLE: dict[str, float] = {
    "QB": 1.17,
    "EDGE": 1.12,
    "DE": 1.11,
    "OT": 1.10,
    "T": 1.10,
    "WR": 1.08,
    "CB": 1.06,
    "DT": 1.01,
    "IDL": 1.01,
    "IOL": 0.96,
    "OG": 0.96,
    "C": 0.96,
    "LB": 0.94,
    "S": 0.94,
    "TE": 0.92,
    "RB": 0.87,
    "K": 0.72,
    "P": 0.70,
    "LS": 0.70,
}

_FUTURE_DISCOUNT_TABLE: dict[int, float] = {
    0: 1.00,
    1: 0.80,
    2: 0.65,
}


def _require_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{name} must be numeric, not bool")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"{name} must be finite (got {val!r})")
    return f


def _require_positive_int(val: int, name: str, *, max_val: int | None = None) -> int:
    if isinstance(val, bool) or not isinstance(val, int) or val < 1:
        raise ValueError(f"{name} must be an integer >= 1 (got {val!r})")
    if max_val is not None and val > max_val:
        raise ValueError(f"{name} must be <= {max_val} (got {val!r})")
    return val


@dataclass(frozen=True)
class ProspectCard:
    """Draft prospect evaluation input record."""

    player_id: str
    name: str
    position: str
    overall_rank: int
    positional_rank: int
    war_projection: float
    qb_grade_adj: float = 0.0

    def __post_init__(self) -> None:
        """Validate prospect attributes and clamp context adjustment."""
        if not isinstance(self.player_id, str) or not self.player_id.strip():
            raise ValueError("player_id must be non-empty")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be non-empty")
        if not isinstance(self.position, str) or not self.position.strip():
            raise ValueError("position must be non-empty")
        object.__setattr__(self, "player_id", self.player_id.strip())
        object.__setattr__(self, "name", self.name.strip())
        object.__setattr__(self, "position", self.position.strip().upper())
        _require_positive_int(self.overall_rank, "overall_rank")
        _require_positive_int(self.positional_rank, "positional_rank")
        war = _require_finite(self.war_projection, "war_projection")
        if war < 0.0:
            raise ValueError(f"war_projection must be >= 0 (got {war})")
        qb_adj = _require_finite(self.qb_grade_adj, "qb_grade_adj")
        object.__setattr__(self, "war_projection", war)
        object.__setattr__(self, "qb_grade_adj", max(-0.25, min(0.25, qb_adj)))


@dataclass(frozen=True)
class DraftRecommendation:
    """Explainable per-prospect pick recommendation with factor decomposition."""

    player_id: str
    name: str
    position: str
    board_value: float
    need_value: float
    pos_value: float
    qb_context_adj: float
    expected_war_add: float
    composite_score: float


@dataclass(frozen=True)
class TradeEvaluation:
    """Symmetric reciprocal draft-pick package trade assessment."""

    side_a_value: float
    side_b_value: float
    net_delta_for_a: float
    fairness_ratio: float
    verdict: TradeVerdict


def pick_trade_value(pick_number: int, future_years_out: int = 0) -> float:
    """Return discounted draft pick chart value for a single overall selection."""
    pick = _require_positive_int(pick_number, "pick_number", max_val=300)
    if isinstance(future_years_out, bool) or not isinstance(future_years_out, int):
        raise ValueError("future_years_out must be an int")
    if future_years_out < 0 or future_years_out > 5:
        raise ValueError(f"future_years_out must be in [0, 5] (got {future_years_out})")

    if pick <= len(_TOP10_ANCHORS):
        base_val = _TOP10_ANCHORS[pick - 1]
    else:
        base_val = max(1.0, _TOP10_ANCHORS[-1] * math.exp(-0.0225 * (pick - 10)))

    discount = _FUTURE_DISCOUNT_TABLE.get(future_years_out, 0.50)
    return round(max(0.5, base_val * discount), 4)


def score_prospect_for_pick(
    prospect: ProspectCard,
    pick_number: int,
    team_needs: Mapping[str, float],
) -> DraftRecommendation:
    """Compute bounded, factorized pick fit score for a single prospect."""
    pick = _require_positive_int(pick_number, "pick_number", max_val=300)

    # Positive when consensus overall_rank is better (lower number) than the pick slot.
    rank_edge = (pick - prospect.overall_rank) / max(float(pick), 16.0)
    board_value = round(max(0.50, min(1.40, 1.0 + 0.35 * rank_edge)), 4)

    raw_need = team_needs.get(prospect.position, 0.0)
    need_weight = max(0.0, min(1.0, _require_finite(raw_need, f"team_needs[{prospect.position}]")))
    need_value = round(1.0 + 0.18 * need_weight, 4)

    pos_value = round(_POS_VALUE_TABLE.get(prospect.position, 1.00), 4)
    qb_context_adj = round(prospect.qb_grade_adj, 4)

    expected_war_add = round(
        max(0.0, prospect.war_projection)
        * board_value
        * need_value
        * pos_value
        * (1.0 + qb_context_adj),
        4,
    )
    composite = round(
        board_value
        * need_value
        * pos_value
        * (1.0 + qb_context_adj)
        * (1.0 + 0.25 * max(0.0, prospect.war_projection))
        * 100.0,
        4,
    )

    return DraftRecommendation(
        player_id=prospect.player_id,
        name=prospect.name,
        position=prospect.position,
        board_value=board_value,
        need_value=need_value,
        pos_value=pos_value,
        qb_context_adj=qb_context_adj,
        expected_war_add=expected_war_add,
        composite_score=composite,
    )


def rank_draft_board(
    prospects: Sequence[ProspectCard],
    pick_number: int,
    team_needs: Mapping[str, float],
    *,
    top_n: int = 10,
) -> list[DraftRecommendation]:
    """Rank available prospects deterministically at a target draft slot."""
    limit = _require_positive_int(top_n, "top_n")
    norm_needs = {str(k).strip().upper(): v for k, v in team_needs.items()}
    scored = [
        (score_prospect_for_pick(p, pick_number, norm_needs), p.overall_rank)
        for p in prospects
    ]
    scored.sort(
        key=lambda item: (
            -item[0].composite_score,
            -item[0].expected_war_add,
            item[1],
            item[0].player_id,
        )
    )
    return [rec for rec, _rank in scored[:limit]]


def _sum_trade_package(picks: Sequence[int | tuple[int, int]], side_label: str) -> float:
    if isinstance(picks, (str, bytes)) or len(picks) == 0:
        raise ValueError(f"{side_label} must contain at least one pick")
    total = 0.0
    for entry in picks:
        if isinstance(entry, tuple):
            if len(entry) != 2:
                raise ValueError(
                    f"{side_label} tuple picks must be (pick_number, future_years_out)"
                )
            total += pick_trade_value(entry[0], entry[1])
        else:
            total += pick_trade_value(entry, 0)
    return round(total, 4)


def evaluate_draft_trade(
    side_a_picks: Sequence[int | tuple[int, int]],
    side_b_picks: Sequence[int | tuple[int, int]],
) -> TradeEvaluation:
    """Evaluate two draft-pick packages symmetrically without side asymmetry bias."""
    val_a = _sum_trade_package(side_a_picks, "side_a_picks")
    val_b = _sum_trade_package(side_b_picks, "side_b_picks")
    net_a = round(val_a - val_b, 4)
    ratio = round(val_a / val_b, 4)
    tolerance = 0.05 * max(val_a, val_b)
    if abs(net_a) <= tolerance:
        verdict: TradeVerdict = "FAIR"
    elif net_a > 0.0:
        verdict = "FAVORS_SIDE_A"
    else:
        verdict = "FAVORS_SIDE_B"
    return TradeEvaluation(
        side_a_value=val_a,
        side_b_value=val_b,
        net_delta_for_a=net_a,
        fairness_ratio=ratio,
        verdict=verdict,
    )
