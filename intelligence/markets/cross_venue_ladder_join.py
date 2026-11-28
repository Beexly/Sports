"""
Cross-Venue Ladder Rung Canonicalizer & +/-0.5 Push-Mass Join (Closing Hermes's LEADLAG Gap).

Solves the exact structural join bug observed on `intel/2026-11-27-plus` (`docs/LEADLAG.md`),
where nine cross-venue lead-lag attempts returned zero pairs because:
  1. Kalshi quotes whole-number handicaps keyed to either team (e.g. DEN -3 or PIT +3).
  2. Polymarket quotes half-point rungs keyed to the game favorite (e.g. DEN -2.5, -3.5).
  3. Team abbreviations (`LA` vs `LAR`, `WSH` vs `WAS`, `JAC` vs `JAX`) differ across feeds.

This module maps every venue rung onto a unified signed home-spread coordinate `h`
(where `h = -3.0` means home favored by 3.0 points, `h = +3.0` means home underdog by 3.0),
applies empirical NFL key-number push mass (`3`: 9.2%, `7`: 6.4%, etc.) instead of naive
equality tolerances, and accounts for exact Kalshi quadratic taker fees.
"""
from __future__ import annotations

from datetime import datetime, timezone
import bisect
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

from intelligence.audit.multi_season_walkforward_harness import norm_team
from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
    kalshi_fee_drag_bps,
    kalshi_taker_fee,
)

# Empirical NFL closing margin frequency at exact integers (push mass when spread = -margin)
NFL_KEY_NUMBER_PUSH_MASS: Dict[int, float] = {
    1: 0.035,
    2: 0.031,
    3: 0.092,
    4: 0.039,
    5: 0.028,
    6: 0.041,
    7: 0.064,
    8: 0.026,
    10: 0.044,
    14: 0.036,
}

NFL_32_TEAMS: frozenset[str] = frozenset({
    "ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE",
    "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAX", "KC",
    "LAC", "LAR", "LV", "MIA", "MIN", "NE", "NO", "NYG",
    "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS",
})


def canonicalize_fixture_key(away_team: str, home_team: str, game_date_utc: str) -> str:
    """Canonical cross-venue fixture join key: YYYY-MM-DD|AWAY@HOME."""
    away_n = norm_team(away_team)
    home_n = norm_team(home_team)
    date_part = str(game_date_utc or "").strip()[:10]
    if not date_part or len(date_part) != 10:
        date_part = "UNKNOWN-DT"
    return f"{date_part}|{away_n}@{home_n}"


def estimate_integer_push_mass(integer_line: float) -> float:
    """Return empirical NFL push probability mass at an integer handicap."""
    abs_h = abs(float(integer_line))
    nearest = int(round(abs_h))
    if abs(abs_h - nearest) > 1e-6 or nearest == 0:
        return 0.020
    return float(NFL_KEY_NUMBER_PUSH_MASS.get(nearest, 0.025))


def normalize_venue_rung_to_home_spread(
    venue: str,
    quoted_team: str,
    quoted_line: float,
    home_team: str,
    away_team: str,
    p_yes: float,
    *,
    market_convention: str = "team_spread",
) -> Dict[str, Any]:
    """
    Map a team-keyed or favorite-keyed venue spread contract onto canonical signed home spread `h`.

    Convention:
      - Signed home spread `h`: negative (`h < 0`) => home must win by > |h| (e.g. home -2.5).
        Positive (`h > 0`) => home can lose by < h and still cover (e.g. home +3.0).
      - `p_home_cover`: probability the home side wins the YES/cover side of `h`.
    """
    qt = norm_team(quoted_team)
    ht = norm_team(home_team)
    at = norm_team(away_team)
    p_clamped = min(0.999, max(0.001, float(p_yes)))
    line_f = float(quoted_line)

    if qt not in (ht, at):
        raise ValueError(f"Quoted team '{quoted_team}' ({qt}) does not match {at}@{ht}")

    if qt == ht:
        home_spread = line_f
        p_home_cover = p_clamped
    else:
        # Away quoted at `line_f` (e.g., Away -2.5 => Home +2.5; P(Home +2.5) = 1 - P(Away -2.5))
        home_spread = -line_f
        p_home_cover = 1.0 - p_clamped

    is_integer = abs(home_spread - round(home_spread)) < 1e-6
    return {
        "venue": str(venue or "").strip().lower(),
        "quoted_team": qt,
        "quoted_line": round(line_f, 3),
        "home_spread": round(home_spread, 3),
        "p_home_cover": round(p_home_cover, 6),
        "is_integer_rung": is_integer,
        "push_mass_if_integer": estimate_integer_push_mass(home_spread) if is_integer else 0.0,
        "market_convention": market_convention,
    }


def interpolate_integer_rung_from_half_points(
    half_point_rungs: Dict[float, float],
    target_integer_h: float,
    *,
    strictly_greater: bool = True,
) -> Dict[str, Any]:
    """
    Estimate push-adjusted integer-rung `p_home_cover` from half-point home-spread rungs.

    When home margin M = home_score - away_score:
      - Home covers integer `h` strictly (`M + h > 0`, e.g., Kalshi "wins by > |h|") iff M >= -h + 1,
        meaning P(M > -h) equals half-point `h - 0.5`!
      - Half-point `h + 0.5` captures `M + h + 0.5 > 0` => M >= -h (`win OR push`).
      - Push mass at `-h` = `P(h + 0.5) - P(h - 0.5)`.
    """
    h_int = float(round(float(target_integer_h)))
    h_lo = round(h_int - 0.5, 3)  # stricter line (lower cover prob)
    h_hi = round(h_int + 0.5, 3)  # looser line (higher cover prob, includes push)
    prior_push = estimate_integer_push_mass(h_int)

    norm_map = {round(float(k), 3): min(0.999, max(0.001, float(v))) for k, v in half_point_rungs.items()}
    p_lo = norm_map.get(h_lo)
    p_hi = norm_map.get(h_hi)

    if p_lo is not None and p_hi is not None:
        implied_push = max(0.0, p_hi - p_lo)
        # No-push win probability conditional on resolution, vs raw strict exceedance
        non_push = max(0.05, 1.0 - implied_push)
        p_strict = p_lo
        p_no_push_fair = min(0.999, max(0.001, p_lo / non_push))
        p_adj = p_strict if strictly_greater else p_no_push_fair
        mode = "BRACKETED_EXACT_PUSH_INTERPOLATION"
    elif p_lo is not None:
        implied_push = prior_push
        p_adj = p_lo if strictly_greater else min(0.999, p_lo / max(0.05, 1.0 - prior_push))
        mode = "LOWER_HALF_PLUS_EMPIRICAL_PUSH"
    elif p_hi is not None:
        implied_push = prior_push
        p_strict_est = max(0.001, p_hi - prior_push)
        p_adj = p_strict_est if strictly_greater else min(0.999, p_strict_est / max(0.05, 1.0 - prior_push))
        mode = "UPPER_HALF_MINUS_EMPIRICAL_PUSH"
    else:
        return {"available": False, "reason": "NO_HALF_POINT_WITHIN_0_5_TOLERANCE"}

    return {
        "available": True,
        "mode": mode,
        "target_integer_h": h_int,
        "p_home_cover_adj": round(float(p_adj), 6),
        "estimated_push_mass": round(float(implied_push), 6),
    }


def _to_epoch_seconds(ts: Any) -> float:
    if isinstance(ts, (int, float)):
        return float(ts)
    s = str(ts or "").strip()
    if not s:
        return 0.0
    try:
        return float(s)
    except Exception:
        pass
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return float(dt.astimezone(timezone.utc).timestamp())


def _is_nfl_fixture(away_team: str, home_team: str) -> bool:
    return norm_team(away_team) in NFL_32_TEAMS and norm_team(home_team) in NFL_32_TEAMS


def _within_kickoff_horizon(
    quote: Dict[str, Any],
    *,
    reference_ts: Optional[float],
    max_days_to_kickoff: Optional[float],
) -> bool:
    if reference_ts is None or max_days_to_kickoff is None:
        return True
    kickoff_raw = quote.get("kickoff_ts") or quote.get("kickoff_utc")
    if kickoff_raw is None:
        return True
    kick_s = _to_epoch_seconds(kickoff_raw)
    if kick_s <= 0.0:
        return True
    return (kick_s - float(reference_ts)) <= float(max_days_to_kickoff) * 86400.0


def match_cross_venue_ladder_pairs(
    kalshi_quotes: Sequence[Dict[str, Any]],
    poly_quotes: Sequence[Dict[str, Any]],
    *,
    max_rung_tol: float = 0.5,
    max_time_diff_s: float = 30.0,
    enforce_nfl32: bool = True,
    max_days_to_kickoff: Optional[float] = 4.0,
    reference_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Join Kalshi and Polymarket ladder quotes on canonical fixture_key, +/-0.5 signed
    home-spread tolerance, push-mass adjustment, and Kalshi taker fee deduction, while
    filtering out non-NFL (NCAAF) teams and fixtures beyond Kalshi's pre-kickoff horizon.
    """
    rejected_non_nfl_quotes = 0
    rejected_beyond_kalshi_horizon = 0
    poly_by_fixture: Dict[str, List[Dict[str, Any]]] = {}
    for pq in poly_quotes:
        if enforce_nfl32 and not _is_nfl_fixture(pq["away_team"], pq["home_team"]):
            rejected_non_nfl_quotes += 1
            continue
        if not _within_kickoff_horizon(pq, reference_ts=reference_ts, max_days_to_kickoff=max_days_to_kickoff):
            rejected_beyond_kalshi_horizon += 1
            continue
        fkey = canonicalize_fixture_key(pq["away_team"], pq["home_team"], pq["game_date_utc"])
        norm = normalize_venue_rung_to_home_spread(
            venue="polymarket",
            quoted_team=pq["quoted_team"],
            quoted_line=float(pq["quoted_line"]),
            home_team=pq["home_team"],
            away_team=pq["away_team"],
            p_yes=float(pq["p_yes"]),
            market_convention=str(pq.get("market_convention", "favorite_half_point")),
        )
        poly_by_fixture.setdefault(fkey, []).append({**norm, "ts": _to_epoch_seconds(pq.get("ts"))})

    matched: List[Dict[str, Any]] = []
    unmatched_fixtures: set[str] = set()
    tradable_count = 0
    rung_deltas: List[float] = []

    for kq in kalshi_quotes:
        if enforce_nfl32 and not _is_nfl_fixture(kq["away_team"], kq["home_team"]):
            rejected_non_nfl_quotes += 1
            continue
        if not _within_kickoff_horizon(kq, reference_ts=reference_ts, max_days_to_kickoff=max_days_to_kickoff):
            rejected_beyond_kalshi_horizon += 1
            continue
        fkey = canonicalize_fixture_key(kq["away_team"], kq["home_team"], kq["game_date_utc"])
        k_ts = _to_epoch_seconds(kq.get("ts"))
        knorm = normalize_venue_rung_to_home_spread(
            venue="kalshi",
            quoted_team=kq["quoted_team"],
            quoted_line=float(kq["quoted_line"]),
            home_team=kq["home_team"],
            away_team=kq["away_team"],
            p_yes=float(kq["p_yes"]),
            market_convention=str(kq.get("market_convention", "team_integer_strict")),
        )
        cands = poly_by_fixture.get(fkey) or []
        if not cands:
            unmatched_fixtures.add(fkey)
            continue

        # Filter to close timestamp and +/- max_rung_tol on canonical signed home spread
        close_time = [c for c in cands if abs(c["ts"] - k_ts) <= max_time_diff_s or (k_ts == 0.0 and c["ts"] == 0.0)]
        close_rungs = [c for c in close_time if abs(c["home_spread"] - knorm["home_spread"]) <= max_rung_tol + 1e-6]
        if not close_rungs:
            unmatched_fixtures.add(fkey)
            continue

        # Build half-point map for empirical push-mass interpolation when Kalshi rung is integer
        half_map = {float(c["home_spread"]): float(c["p_home_cover"]) for c in close_rungs}
        strict_flag = "strict" in str(knorm["market_convention"]).lower()
        if knorm["is_integer_rung"]:
            interp = interpolate_integer_rung_from_half_points(
                half_map,
                knorm["home_spread"],
                strictly_greater=strict_flag,
            )
            p_poly_adj = float(interp["p_home_cover_adj"])
            push_mass = float(interp["estimated_push_mass"])
            join_mode = str(interp["mode"])
        else:
            nearest = min(close_rungs, key=lambda c: abs(c["home_spread"] - knorm["home_spread"]))
            p_poly_adj = float(nearest["p_home_cover"])
            push_mass = 0.0
            join_mode = "EXACT_HALF_POINT_MATCH"

        raw_prob_edge = p_poly_adj - knorm["p_home_cover"]
        fee_usd = kalshi_taker_fee(knorm["p_home_cover"])
        fee_bps = kalshi_fee_drag_bps(knorm["p_home_cover"])
        net_after_fee = abs(raw_prob_edge) - fee_usd
        tradable = bool(net_after_fee > 0.005)
        if tradable:
            tradable_count += 1

        best_c = min(close_rungs, key=lambda c: abs(c["home_spread"] - knorm["home_spread"]))
        rung_delta = abs(knorm["home_spread"] - float(best_c["home_spread"]))
        rung_deltas.append(rung_delta)

        matched.append({
            "fixture_key": fkey,
            "kalshi_home_spread": knorm["home_spread"],
            "poly_nearest_home_spread": best_c["home_spread"],
            "rung_delta_pts": round(rung_delta, 3),
            "join_mode": join_mode,
            "estimated_push_mass": round(push_mass, 6),
            "p_home_cover_kalshi": knorm["p_home_cover"],
            "p_home_cover_poly_push_adj": round(p_poly_adj, 6),
            "raw_prob_diff": round(raw_prob_edge, 6),
            "kalshi_taker_fee_prob": round(fee_usd, 4),
            "kalshi_fee_bps": fee_bps,
            "net_edge_after_kalshi_fee": round(net_after_fee, 6),
            "tradable_after_fee": tradable,
        })

    return {
        "schema": "gse.cross_venue_ladder_join.v1",
        "kalshi_input_count": len(kalshi_quotes),
        "poly_input_count": len(poly_quotes),
        "rejected_non_nfl_quotes": rejected_non_nfl_quotes,
        "rejected_beyond_kalshi_horizon": rejected_beyond_kalshi_horizon,
        "matched_pairs_count": len(matched),
        "unmatched_fixture_count": len(unmatched_fixtures),
        "tradable_after_fee_count": tradable_count,
        "avg_rung_delta_pts": round(sum(rung_deltas) / len(rung_deltas), 4) if rung_deltas else 0.0,
        "pairs": matched,
    }


def _build_home_cover_series_at_spread(
    quotes: Sequence[Dict[str, Any]],
    *,
    away_team: str,
    home_team: str,
    target_home_spread: float,
    max_days_to_kickoff: Optional[float],
    reference_ts: Optional[float],
) -> Tuple[str, List[Tuple[float, float]]]:
    """Convert raw quotes from one venue (half-point or integer) into (ts, p_home_cover) series."""
    venue_name = "unknown"
    by_ts: Dict[float, Dict[float, float]] = {}
    for q in quotes:
        if not _within_kickoff_horizon(q, reference_ts=reference_ts, max_days_to_kickoff=max_days_to_kickoff):
            continue
        venue_name = str(q.get("venue") or venue_name).strip().lower()
        norm = normalize_venue_rung_to_home_spread(
            venue=venue_name,
            quoted_team=q["quoted_team"],
            quoted_line=float(q["quoted_line"]),
            home_team=home_team,
            away_team=away_team,
            p_yes=float(q["p_yes"]),
        )
        t_sec = _to_epoch_seconds(q.get("ts"))
        by_ts.setdefault(t_sec, {})[float(norm["home_spread"])] = float(norm["p_home_cover"])

    target_is_int = abs(target_home_spread - round(target_home_spread)) < 1e-6
    series: List[Tuple[float, float]] = []
    for t_sec in sorted(by_ts.keys()):
        rungs = by_ts[t_sec]
        if round(float(target_home_spread), 3) in rungs:
            series.append((t_sec, float(rungs[round(float(target_home_spread), 3)])))
        elif target_is_int:
            interp = interpolate_integer_rung_from_half_points(rungs, target_home_spread, strictly_greater=True)
            if interp.get("available"):
                series.append((t_sec, float(interp["p_home_cover_adj"])))
        else:
            near = min(rungs.keys(), key=lambda h: abs(h - target_home_spread))
            if abs(near - target_home_spread) <= 0.5 + 1e-6:
                series.append((t_sec, float(rungs[near])))
    return venue_name, series


def compute_asynchronous_cross_venue_leadlag(
    quotes_a: Sequence[Dict[str, Any]],
    quotes_b: Sequence[Dict[str, Any]],
    *,
    away_team: str,
    home_team: str,
    game_date_utc: str,
    target_home_spread: float,
    max_lag_sec: int = 120,
    max_staleness_sec: float = 15.0,
    max_days_to_kickoff: Optional[float] = 4.0,
    reference_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Compute push-mass-bridged causal lead-lag across asynchronous venue quote streams."""
    if not _is_nfl_fixture(away_team, home_team):
        return {"available": False, "reason": "NON_NFL_32_FIXTURE"}
    fkey = canonicalize_fixture_key(away_team, home_team, game_date_utc)
    va, sa = _build_home_cover_series_at_spread(
        quotes_a,
        away_team=away_team,
        home_team=home_team,
        target_home_spread=target_home_spread,
        max_days_to_kickoff=max_days_to_kickoff,
        reference_ts=reference_ts,
    )
    vb, sb = _build_home_cover_series_at_spread(
        quotes_b,
        away_team=away_team,
        home_team=home_team,
        target_home_spread=target_home_spread,
        max_days_to_kickoff=max_days_to_kickoff,
        reference_ts=reference_ts,
    )
    if len(sa) < 6 or len(sb) < 6:
        return {"available": False, "fixture_key": fkey, "reason": "INSUFFICIENT_QUOTES", "len_a": len(sa), "len_b": len(sb)}

    tb_ts = [t for t, _ in sb]
    tb_vals = [v for _, v in sb]
    best_lag = 0
    best_r = 0.0
    best_n = 0
    for lag in range(-int(max_lag_sec), int(max_lag_sec) + 1):
        xs: List[float] = []
        ys: List[float] = []
        for t_a, pa in sa:
            idx = bisect.bisect_right(tb_ts, t_a + lag) - 1
            if idx < 0 or ((t_a + lag) - tb_ts[idx]) > float(max_staleness_sec):
                continue
            xs.append(pa)
            ys.append(tb_vals[idx])
        if len(xs) < 5:
            continue
        ma = sum(xs) / len(xs)
        mb = sum(ys) / len(ys)
        num = sum((x - ma) * (y - mb) for x, y in zip(xs, ys))
        da = math.sqrt(sum((x - ma) ** 2 for x in xs))
        db_ = math.sqrt(sum((y - mb) ** 2 for y in ys))
        r = num / (da * db_) if (da > 1e-12 and db_ > 1e-12) else 0.0
        if (abs(r) > abs(best_r) + 1e-9) or (abs(abs(r) - abs(best_r)) <= 1e-9 and abs(lag) < abs(best_lag) and lag != 0):
            best_r = r
            best_lag = lag
            best_n = len(xs)

    lead_venue = va if best_lag > 0 else (vb if best_lag < 0 else "simultaneous")
    lag_venue = vb if best_lag > 0 else (va if best_lag < 0 else "simultaneous")
    last_p = sb[-1][1]
    fee_bps = kalshi_fee_drag_bps(last_p)
    return {
        "schema": "gse.async_cross_venue_leadlag.v1",
        "available": best_n >= 5,
        "fixture_key": fkey,
        "target_home_spread": float(target_home_spread),
        "venue_a": va,
        "venue_b": vb,
        "optimal_lag_sec": int(best_lag),
        "peak_corr": round(best_r, 6),
        "abs_corr": round(abs(best_r), 6),
        "n_aligned": int(best_n),
        "leading_venue": lead_venue,
        "lagging_venue": lag_venue,
        "kalshi_fee_drag_bps": fee_bps,
        "tradable_signal": bool(best_n >= 5 and abs(best_r) >= 0.50),
    }
