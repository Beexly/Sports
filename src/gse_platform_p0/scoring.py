"""Clean-room propensity, edge, and staking algorithms (Phase P0)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

MarketSide = Literal["over", "under"]

COMPOSITE_WEIGHTS: dict[str, float] = {
    "gt": 0.15,
    "mu": 0.20,
    "h_l5": 0.20,
    "h_season": 0.15,
    "sa": 0.10,
    "l5a": 0.20,
}


def _clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, float(val)))


def _normalize_rate_to_100(value: float) -> float:
    """Accept either [0, 1] fraction or [0, 100] percentage and rescale cleanly to [0, 100]."""
    v = float(value)
    if 0.0 <= v <= 1.0:
        v *= 100.0
    return round(_clamp(v, 0.0, 100.0), 4)


@dataclass(frozen=True)
class CompositeRatingBreakdown:
    """Factor-by-factor breakdown matching the market-standard 6-term composite rating."""

    side: MarketSide
    game_total_component: float
    matchup_component: float
    l5_hit_rate_component: float
    season_hit_rate_component: float
    season_avg_step_component: float
    l5_avg_step_component: float
    composite_score: float


def compute_composite_prop_rating(
    *,
    side: MarketSide,
    game_total: float,
    defensive_rank: int,
    l5_over_hit_rate: float,
    season_over_hit_rate: float,
    season_avg: float,
    l5_avg: float,
    line: float,
    league_teams: int = 32,
    baseline_game_total: float = 44.5,
    game_total_span: float = 12.0,
) -> CompositeRatingBreakdown:
    """
    Compute the independently specified 6-component prop composite rating on [0, 100]:
      Composite = 0.15*GT + 0.20*MU + 0.20*H_l5 + 0.15*H_season + 0.10*SA + 0.20*L5A

    For `under`, favorable defensive ranks, hit-rate complements, and average-vs-line steps
    mirror `over` symmetrically while GT remains neutral to game total magnitude.
    """
    if side not in ("over", "under"):
        raise ValueError(f"Unsupported side: {side!r}")
    if league_teams < 2:
        raise ValueError("league_teams must be >= 2")

    rank_clamped = int(_clamp(defensive_rank, 1, league_teams))
    # Higher rank (closer to 32 = softer defense allowed) favors Over; lower rank favors Under.
    over_mu_unit = (rank_clamped - 1) / float(league_teams - 1)
    mu_score = (over_mu_unit if side == "over" else (1.0 - over_mu_unit)) * 100.0

    # Game-total curve centered at baseline_game_total (~44.5), mapped cleanly into [0, 100].
    gt_unit = 0.5 + (float(game_total) - float(baseline_game_total)) / (2.0 * float(game_total_span))
    gt_score = _clamp(gt_unit, 0.0, 1.0) * 100.0

    h_l5_over = _normalize_rate_to_100(l5_over_hit_rate)
    h_season_over = _normalize_rate_to_100(season_over_hit_rate)
    if side == "over":
        h_l5_score = h_l5_over
        h_season_score = h_season_over
        sa_score = 100.0 if float(season_avg) > float(line) else 0.0
        l5a_score = 100.0 if float(l5_avg) > float(line) else 0.0
    else:
        h_l5_score = round(100.0 - h_l5_over, 4)
        h_season_score = round(100.0 - h_season_over, 4)
        sa_score = 100.0 if float(season_avg) < float(line) else 0.0
        l5a_score = 100.0 if float(l5_avg) < float(line) else 0.0

    composite = (
        COMPOSITE_WEIGHTS["gt"] * gt_score
        + COMPOSITE_WEIGHTS["mu"] * mu_score
        + COMPOSITE_WEIGHTS["h_l5"] * h_l5_score
        + COMPOSITE_WEIGHTS["h_season"] * h_season_score
        + COMPOSITE_WEIGHTS["sa"] * sa_score
        + COMPOSITE_WEIGHTS["l5a"] * l5a_score
    )
    return CompositeRatingBreakdown(
        side=side,
        game_total_component=round(gt_score, 4),
        matchup_component=round(mu_score, 4),
        l5_hit_rate_component=round(h_l5_score, 4),
        season_hit_rate_component=round(h_season_score, 4),
        season_avg_step_component=round(sa_score, 4),
        l5_avg_step_component=round(l5a_score, 4),
        composite_score=round(_clamp(composite, 0.0, 100.0), 4),
    )


def american_to_implied_prob(american_odds: int) -> float:
    """Convert standard American odds (-110, +125) into raw implied probability."""
    odds = int(american_odds)
    if odds == 0:
        raise ValueError("American odds cannot be 0")
    if odds < 0:
        return (-odds) / ((-odds) + 100.0)
    return 100.0 / (odds + 100.0)


def american_to_decimal_odds(american_odds: int) -> float:
    """Convert standard American odds to European decimal payout multiplier."""
    odds = int(american_odds)
    if odds == 0:
        raise ValueError("American odds cannot be 0")
    if odds < 0:
        return 1.0 + 100.0 / (-odds)
    return 1.0 + odds / 100.0


def devig_two_way_probs(over_odds: int, under_odds: int) -> tuple[float, float]:
    """Return normalized no-vig (over_prob, under_prob) via multiplicative normalization."""
    raw_over = american_to_implied_prob(over_odds)
    raw_under = american_to_implied_prob(under_odds)
    total = raw_over + raw_under
    if total <= 0.0:
        raise ValueError("Invalid implied probability sum")
    return raw_over / total, raw_under / total


def clamp_model_probability(
    raw_model_prob: float,
    market_implied_prob: float,
    max_delta: float = 0.20,
) -> float:
    """Clamp calibrated probability within +-max_delta (default +-0.20) of market probability."""
    lo = max(0.01, float(market_implied_prob) - float(max_delta))
    hi = min(0.99, float(market_implied_prob) + float(max_delta))
    return round(_clamp(float(raw_model_prob), lo, hi), 6)


@dataclass(frozen=True)
class EdgeStakingResult:
    """Market-relative edge and fractional Kelly staking summary."""

    clamped_prob: float
    market_devig_prob: float
    edge: float
    full_kelly_fraction: float
    quarter_kelly_fraction: float


def compute_edge_and_quarter_kelly(
    *,
    raw_model_prob: float,
    side_odds: int,
    opposite_odds: int,
    kelly_multiplier: float = 0.25,
    max_prob_delta: float = 0.20,
) -> EdgeStakingResult:
    """Compute devigged market probability, +-0.20 clamped edge, and fractional Kelly fraction."""
    devig_side, _ = devig_two_way_probs(side_odds, opposite_odds)
    clamped = clamp_model_probability(raw_model_prob, devig_side, max_delta=max_prob_delta)
    edge = round(clamped - devig_side, 6)
    dec_odds = american_to_decimal_odds(side_odds)
    b = dec_odds - 1.0
    if edge <= 0.0 or b <= 0.0:
        return EdgeStakingResult(
            clamped_prob=clamped,
            market_devig_prob=round(devig_side, 6),
            edge=edge,
            full_kelly_fraction=0.0,
            quarter_kelly_fraction=0.0,
        )
    full_kelly = max(0.0, ((b * clamped) - (1.0 - clamped)) / b)
    frac_kelly = full_kelly * float(kelly_multiplier)
    return EdgeStakingResult(
        clamped_prob=clamped,
        market_devig_prob=round(devig_side, 6),
        edge=edge,
        full_kelly_fraction=round(full_kelly, 6),
        quarter_kelly_fraction=round(frac_kelly, 6),
    )
