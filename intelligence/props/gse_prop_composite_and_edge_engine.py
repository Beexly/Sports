"""Market-standard composite prop rating, V2 de-vig edge, alternate scaling & Kelly engine.

Clean-room specification implementing:
1. 6-factor composite prop rating (0.15*GT + 0.20*MU + 0.20*L5HR + 0.15*SHR + 0.10*SA + 0.20*L5A)
   with exact factor waterfall diagnostics.
2. Power de-vig (k=1.053) and iterative Shin de-vig.
3. Season-decayed baseline (0.55*L3 + 0.30*L5 + 0.15*Season) + NGS/EPA matchup adjustment.
4. Isotonic regression calibrator strictly clamped to +/-0.20 of de-vigged market probability.
5. Quarter-Kelly fractional staking gated strictly on positive edge.
6. Per-stat logarithmic alternate-line probability scaling and consensus book outlier detection.
7. Normalized projection contract with role-cascade injury impact generation.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

try:
    from sklearn.isotonic import IsotonicRegression  # type: ignore

    HAS_SKLEARN = True
except Exception:
    IsotonicRegression = None
    HAS_SKLEARN = False


_GT_KNOTS: tuple[tuple[float, float], ...] = (
    (39.5, 0.0),
    (41.0, 8.0),
    (43.0, 25.3333),
    (43.5, 29.3333),
    (44.5, 37.3333),
    (46.0, 50.0),
    (51.5, 96.0),
    (54.5, 100.0),
)

_ALT_LINE_PARAMS: dict[str, tuple[float, float]] = {
    "pass_yds": (0.0045, 80.0),
    "passing_yards": (0.0045, 80.0),
    "rec_yds": (0.0110, 40.0),
    "receiving_yards": (0.0110, 40.0),
    "rush_yds": (0.0105, 40.0),
    "rushing_yards": (0.0105, 40.0),
    "receptions": (0.0450, 3.5),
    "pass_tds": (0.0950, 1.5),
    "passing_tds": (0.0950, 1.5),
    "sacks": (0.1400, 1.0),
    "kicking_pts": (0.0320, 5.0),
    "fg_made": (0.0900, 1.5),
    "pts": (0.0350, 4.0),
    "reb": (0.0550, 3.0),
    "ast": (0.0550, 3.0),
    "stl": (0.0600, 1.5),
    "blk": (0.0600, 2.0),
}


def _normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def american_to_implied_prob(american_odds: int | float) -> float:
    odds = float(american_odds)
    if odds == 0.0:
        raise ValueError("American odds cannot be 0")
    if odds > 0:
        return 100.0 / (odds + 100.0)
    return abs(odds) / (abs(odds) + 100.0)


def game_environment_score(game_total: float, side: str = "over") -> float:
    """Monotone game-total environment curve normalized to [0, 100]."""
    t = float(game_total)
    if t <= _GT_KNOTS[0][0]:
        over_val = 0.0
    elif t >= _GT_KNOTS[-1][0]:
        over_val = 100.0
    else:
        over_val = 50.0
        for (x0, y0), (x1, y1) in zip(_GT_KNOTS[:-1], _GT_KNOTS[1:]):
            if x0 <= t <= x1:
                frac = (t - x0) / max(1e-9, x1 - x0)
                over_val = y0 + frac * (y1 - y0)
                break
    val = over_val if str(side).lower() != "under" else (100.0 - over_val)
    return round(min(100.0, max(0.0, val)), 4)


def defensive_matchup_score(rank: int | float, side: str = "over", n_teams: int = 32) -> float:
    """Def-vs-pos matchup modifier in [0, 100]: over=(32-rank)/32*100, under=rank/32*100."""
    n = max(1, int(n_teams))
    r = min(float(n), max(1.0, float(rank)))
    raw = ((n - r) / n) * 100.0 if str(side).lower() != "under" else (r / n) * 100.0
    return round(min(100.0, max(0.0, raw)), 4)


def compute_composite_prop_rating(
    *,
    game_total: float,
    matchup_rank: int | float,
    l5_hit_pct: float,
    season_hit_pct: float,
    season_avg: float,
    l5_avg: float,
    line: float,
    side: str = "over",
    n_teams: int = 32,
) -> dict[str, Any]:
    """Compute exact 6-factor composite prop rating and per-factor waterfall."""
    s = str(side).lower()
    if s not in ("over", "under"):
        raise ValueError(f"side must be 'over' or 'under', got {side}")

    gt = game_environment_score(game_total, s)
    mu = defensive_matchup_score(matchup_rank, s, n_teams=n_teams)
    l5_hr = min(100.0, max(0.0, float(l5_hit_pct)))
    s_hr = min(100.0, max(0.0, float(season_hit_pct)))

    if s == "over":
        sa = 100.0 if float(season_avg) >= float(line) else 0.0
        l5a = 100.0 if float(l5_avg) >= float(line) else 0.0
    else:
        sa = 100.0 if float(season_avg) <= float(line) else 0.0
        l5a = 100.0 if float(l5_avg) <= float(line) else 0.0

    components = [
        ("gameTotal", "Game Environment", gt, 0.15, f"Total {game_total:.1f}"),
        ("matchup", "Defensive Matchup", mu, 0.20, f"Rank {int(round(matchup_rank))}/{n_teams}"),
        ("l5HitRate", "L5 Hit Rate", l5_hr, 0.20, f"{l5_hr:.1f}/100"),
        ("seasonHitRate", "Season Hit Rate", s_hr, 0.15, f"{s_hr:.1f}/100"),
        ("seasonAvg", "Season Avg vs Line", sa, 0.10, f"{season_avg:.1f} vs {line:.1f}"),
        ("l5Avg", "L5 Avg vs Line", l5a, 0.20, f"{l5_avg:.1f} vs {line:.1f}"),
    ]

    waterfall: list[dict[str, Any]] = []
    running = 0.0
    for key, label, value, weight, detail in components:
        contrib = round(value * weight, 4)
        running = round(running + contrib, 4)
        waterfall.append(
            {
                "key": key,
                "label": label,
                "value": round(value, 4),
                "weight": weight,
                "contribution": contrib,
                "running_total": running,
                "width_pct": round(value, 2),
                "detail": detail,
            }
        )

    composite = round(min(100.0, max(0.0, running)), 2)
    return {
        "composite_rating": composite,
        "side": s,
        "weights": {c[0]: c[3] for c in components},
        "criteria_waterfall": waterfall,
    }


def power_devig(
    over_odds: int | float, under_odds: int | float, k: float = 1.053
) -> tuple[float, float]:
    """Two-sided power de-vig using audited exponent k."""
    p_o = american_to_implied_prob(over_odds)
    p_u = american_to_implied_prob(under_odds)
    pk_o = p_o ** float(k)
    pk_u = p_u ** float(k)
    denom = max(1e-12, pk_o + pk_u)
    return (round(pk_o / denom, 6), round(pk_u / denom, 6))


def shin_devig_pair(over_odds: int | float, under_odds: int | float) -> tuple[float, float]:
    """Two-sided iterative Shin de-vig for exact fair over/under probabilities."""
    p_o = american_to_implied_prob(over_odds)
    p_u = american_to_implied_prob(under_odds)
    overround = p_o + p_u
    if overround <= 1.0:
        s = max(1e-12, overround)
        return (round(p_o / s, 6), round(p_u / s, 6))

    lo, hi = 0.0, 0.5
    for _ in range(50):
        z = 0.5 * (lo + hi)
        s = 0.0
        for p in (p_o, p_u):
            disc = max(0.0, z * z + 4.0 * (1.0 - z) * (p * p) / overround)
            s += (math.sqrt(disc) - z) / max(1e-12, 2.0 * (1.0 - z))
        if s > 1.0:
            lo = z
        else:
            hi = z
    z = 0.5 * (lo + hi)
    probs = []
    for p in (p_o, p_u):
        disc = max(0.0, z * z + 4.0 * (1.0 - z) * (p * p) / overround)
        probs.append((math.sqrt(disc) - z) / max(1e-12, 2.0 * (1.0 - z)))
    norm = max(1e-12, sum(probs))
    return (round(probs[0] / norm, 6), round(probs[1] / norm, 6))


def clamp_probability_to_market(
    model_prob: float, market_devig_prob: float, max_dev: float = 0.20
) -> float:
    """Guardrail clamping model probabilities within +/-max_dev of de-vigged market probability."""
    p_m = min(0.99, max(0.01, float(model_prob)))
    p_b = min(0.99, max(0.01, float(market_devig_prob)))
    lo = max(0.01, p_b - float(max_dev))
    hi = min(0.99, p_b + float(max_dev))
    return round(min(hi, max(lo, p_m)), 6)


class IsotonicClampedCalibrator:
    """Isotonic regression probability calibrator with strict market deviation clamping."""

    def __init__(self, max_market_deviation: float = 0.20) -> None:
        self.max_market_deviation = float(max_market_deviation)
        self._iso = IsotonicRegression(out_of_bounds="clip") if HAS_SKLEARN else None
        self._p_bins: list[tuple[float, float]] = []
        self._fitted = False

    def fit(self, raw_probs: Sequence[float], outcomes: Sequence[int | float]) -> "IsotonicClampedCalibrator":
        if len(raw_probs) < 5 or len(raw_probs) != len(outcomes):
            self._fitted = False
            return self
        if self._iso is not None:
            self._iso.fit(list(raw_probs), list(outcomes))
            self._fitted = True
            return self
        # Simple monotone quantile bin fallback if sklearn unavailable
        pairs = sorted(zip(raw_probs, outcomes), key=lambda x: x[0])
        bins = 5
        step = max(1, len(pairs) // bins)
        self._p_bins = []
        for i in range(0, len(pairs), step):
            chunk = pairs[i : i + step]
            mx = sum(p for p, _ in chunk) / len(chunk)
            my = sum(y for _, y in chunk) / len(chunk)
            if self._p_bins and my < self._p_bins[-1][1]:
                my = self._p_bins[-1][1]
            self._p_bins.append((mx, my))
        self._fitted = True
        return self

    def calibrate(self, raw_prob: float, market_devig_prob: float) -> float:
        p = float(raw_prob)
        if self._fitted:
            if self._iso is not None:
                p = float(self._iso.predict([p])[0])
            elif self._p_bins:
                best = min(self._p_bins, key=lambda b: abs(b[0] - p))
                p = float(best[1])
        return clamp_probability_to_market(p, market_devig_prob, max_dev=self.max_market_deviation)


def quarter_kelly_stake(
    prob: float, american_odds: int | float, fraction: float = 0.25, max_units: float = 1.5
) -> float:
    """Compute fractional Kelly units (0.0 if negative or zero expectation)."""
    p = min(0.99, max(0.01, float(prob)))
    o = float(american_odds)
    b = (o / 100.0) if o > 0 else (100.0 / abs(o))
    full_kelly = (b * p - (1.0 - p)) / max(1e-9, b)
    if full_kelly <= 0.0:
        return 0.0
    units = full_kelly * float(fraction) * 10.0  # normalized to 1.0u ~= 10% scaled bankroll sleeve
    return round(min(float(max_units), max(0.0, units)), 3)


def alternate_line_log_adjustment(
    base_prob: float, base_line: float, alt_line: float, stat_type: str, side: str = "over"
) -> float:
    """Adjust hit probability across alternate lines using per-stat logarithmic scaling."""
    factor, max_diff = _ALT_LINE_PARAMS.get(str(stat_type).lower(), (0.03, 5.0))
    diff = float(alt_line) - float(base_line)
    if abs(diff) < 1e-9:
        return round(min(0.99, max(0.01, float(base_prob))), 6)
    mag = factor * math.log2(1.0 + min(abs(diff), max_diff))
    # Higher alt_line lowers over prob and raises under prob
    signed = -mag if diff > 0 else +mag
    if str(side).lower() == "under":
        signed = -signed
    return round(min(0.99, max(0.01, float(base_prob) + signed)), 6)


def detect_consensus_line_outliers(
    book_lines: Sequence[dict[str, Any]], outlier_threshold: float = 1.0
) -> dict[str, Any]:
    """Compare cross-book lines against market consensus median and flag shading outliers."""
    valid = [b for b in book_lines if b.get("line") is not None]
    if not valid:
        return {
            "books_count": 0,
            "consensus_mean": None,
            "consensus_median": None,
            "min_line": None,
            "max_line": None,
            "line_spread": 0.0,
            "outliers": [],
        }
    lines = sorted(float(b["line"]) for b in valid)
    n = len(lines)
    mid = n // 2
    median = lines[mid] if n % 2 == 1 else 0.5 * (lines[mid - 1] + lines[mid])
    mean = sum(lines) / n
    outliers = []
    for b in valid:
        ln = float(b["line"])
        dev = round(ln - median, 3)
        if abs(dev) >= float(outlier_threshold):
            outliers.append(
                {
                    "book": str(b.get("book") or "unknown"),
                    "line": ln,
                    "deviation_from_median": dev,
                    "signal": "EASIER_OVER" if dev < 0 else "EASIER_UNDER",
                }
            )
    return {
        "books_count": n,
        "consensus_mean": round(mean, 3),
        "consensus_median": round(median, 3),
        "min_line": lines[0],
        "max_line": lines[-1],
        "line_spread": round(lines[-1] - lines[0], 3),
        "outliers": outliers,
    }


def compute_gse_v2_prop_evaluation(
    *,
    player_name: str,
    market_id: int | str,
    stat_type: str,
    line: float,
    over_odds: int,
    under_odds: int,
    l3_avg: float,
    l5_avg: float,
    season_avg: float,
    stat_sigma: float,
    opp_pos_epa_adj: float = 0.0,
    ngs_adj: float = 0.0,
    game_total: float = 44.5,
    matchup_rank: int = 16,
    l5_hit_pct: float = 50.0,
    season_hit_pct: float = 50.0,
    volume_trend_z: float = 0.0,
    calibrator: IsotonicClampedCalibrator | None = None,
) -> dict[str, Any]:
    """Unified V2 prop evaluation returning rating waterfall, clamped probability, EV & normalized contract."""
    baseline = 0.55 * float(l3_avg) + 0.30 * float(l5_avg) + 0.15 * float(season_avg)
    proj_value = round(baseline * (1.0 + float(opp_pos_epa_adj) + float(ngs_adj)), 3)
    sigma = max(0.25, float(stat_sigma))
    raw_p_over = _normal_cdf((proj_value - float(line)) / sigma)
    raw_p_under = 1.0 - raw_p_over

    fair_over, fair_under = shin_devig_pair(over_odds, under_odds)
    if calibrator is not None:
        cal_p_over = calibrator.calibrate(raw_p_over, fair_over)
        cal_p_under = clamp_probability_to_market(1.0 - cal_p_over, fair_under, calibrator.max_market_deviation)
    else:
        cal_p_over = clamp_probability_to_market(raw_p_over, fair_over, 0.20)
        cal_p_under = clamp_probability_to_market(raw_p_under, fair_under, 0.20)

    edge_over = round(cal_p_over - fair_over, 4)
    edge_under = round(cal_p_under - fair_under, 4)
    rec_side = "over" if edge_over >= edge_under else "under"
    rec_prob = cal_p_over if rec_side == "over" else cal_p_under
    rec_edge = edge_over if rec_side == "over" else edge_under
    rec_odds = over_odds if rec_side == "over" else under_odds
    rec_hr = l5_hit_pct if rec_side == "over" else (100.0 - l5_hit_pct)

    comp = compute_composite_prop_rating(
        game_total=game_total,
        matchup_rank=matchup_rank,
        l5_hit_pct=l5_hit_pct if rec_side == "over" else (100.0 - l5_hit_pct),
        season_hit_pct=season_hit_pct if rec_side == "over" else (100.0 - season_hit_pct),
        season_avg=season_avg,
        l5_avg=l5_avg,
        line=line,
        side=rec_side,
    )
    z_edge = rec_edge / 0.04
    z_hr = (rec_hr - 50.0) / 20.0
    z_mu = (comp["composite_rating"] - 50.0) / 20.0
    prop_score = round(
        min(100.0, max(0.0, 50.0 + 18.0 * (0.40 * z_edge + 0.25 * z_hr + 0.20 * z_mu + 0.15 * float(volume_trend_z)))),
        2,
    )
    dec_odds = 1.0 + (rec_odds / 100.0 if rec_odds > 0 else 100.0 / abs(rec_odds))
    ev = round(rec_prob * dec_odds - 1.0, 4)
    kelly_units = quarter_kelly_stake(rec_prob, rec_odds)
    alpha_trigger = bool(prop_score >= 72.0 and rec_edge >= 0.04)

    return {
        "player_name": player_name,
        "market_id": market_id,
        "stat_type": stat_type,
        "line": float(line),
        "composite_rating": comp["composite_rating"],
        "criteria_waterfall": comp["criteria_waterfall"],
        "prop_score": prop_score,
        "alpha_trigger": alpha_trigger,
        "kelly_units": kelly_units,
        "projection": {
            "value": proj_value,
            "diff": round(proj_value - float(line), 3),
            "recommended_side": rec_side,
            "probability": round(rec_prob, 4),
            "devig_market_prob": round(fair_over if rec_side == "over" else fair_under, 4),
            "edge": rec_edge,
            "expected_value": ev,
            "bet_rating": min(5, max(1, int(round(prop_score / 20.0)))),
        },
    }


def compute_injury_cascade_impacts(
    injured_players: Sequence[dict[str, Any]],
    active_teammates: Sequence[dict[str, Any]],
    sinkhorn_delta_by_role: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Build structured positive/negative teammate role-cascade impact records."""
    out_roles = {str(p.get("role") or p.get("position") or "").upper() for p in injured_players}
    injured_names = ", ".join(str(p.get("name") or "Starter") for p in injured_players) or "Injured starter"
    impacts: list[dict[str, Any]] = []
    for tm in active_teammates:
        role = str(tm.get("role") or tm.get("position") or "").upper()
        delta = float((sinkhorn_delta_by_role or {}).get(role, 0.0))
        ol_out = any(r in ("OL", "C", "G", "OT", "T") for r in out_roles)
        skill_out = any(r in ("WR1", "WR2", "TE1", "RB1", "WR", "TE") for r in out_roles)
        if ol_out and role in ("QB", "QB1", "RB1"):
            impact = "negative" if role.startswith("QB") else "neutral"
            reason = f"Protection strain with {injured_names} inactive"
        elif skill_out or delta > 0.01:
            impact = "positive"
            reason = f"Expanded target/usage funnel (+{delta:.3f} share) with {injured_names} out"
        else:
            impact = "neutral"
            reason = "Standard baseline usage expected"
        impacts.append(
            {
                "name": str(tm.get("name") or ""),
                "position": str(tm.get("position") or ""),
                "role": role,
                "status": str(tm.get("status") or "Active"),
                "impact": impact,
                "share_delta": round(delta, 4),
                "reason": reason,
            }
        )
    return impacts
