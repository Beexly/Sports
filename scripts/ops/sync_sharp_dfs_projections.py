"""Sync DraftKings NFL DFS pool projections to sharp 2-sided props & live inactives.

Anchors DK Classic PPR projections to unauthenticated live Pinnacle Arcadia
2-sided sharp lines (with Underdog v2 fallback) and official ESPN inactives.
Defaults strictly to --dry-run (reads pool safely without overwriting it).
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import re
import sys
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

for _pk in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
    os.environ.pop(_pk, None)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = Path(__file__).resolve().parent
for _p in (str(_OPS_DIR), str(_REPO_ROOT / "src"), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from intelligence.guardrails.empirical_football_reality_gate import (  # noqa: E402
    CANONICAL_NFL_STADIUM_ROOFS,
    is_indoor_venue,
    normalize_player_name,
    normalize_team_abbr,
)
from live_sharp_pickem_scanner import (  # noqa: E402
    BROWSER_HEADERS,
    _norm_cdf,
    _norm_ppf,
    canonical_stat,
    fetch_pinnacle_arcadia_props,
    fetch_underdog_v2_lines,
)

DEFAULT_POOL_PATH = _REPO_ROOT / "apps" / "web" / "lib" / "fantasy" / "active-dk-nfl-pool.json"

_STAT_STD_DEVS: dict[str, float] = {
    "pass_yds": 62.0,  # nosec B105
    "pass_tds": 0.95,  # nosec B105
    "pass_rush_yds": 66.0,  # nosec B105
    "interceptions": 0.72,
    "rush_yds": 24.0,
    "rec_yds": 24.0,
    "receptions": 1.8,
    "rush_rec_yds": 29.0,
    "kicking_pts": 2.9,
    "fg_made": 0.85,
}

_INACTIVE_STATUSES = {"OUT", "INJURED RESERVE", "INACTIVE", "SUSPENDED", "PUP", "NFI", "O", "IR"}

_ANYTIME_TD_KEYS = {
    "touchdowns",
    "anytime_td",
    "anytime_touchdown",
    "anytime_touchdown_scorer",
    "rush_rec_tds",
}


_NEWLY_COMPUTED_SHARP_SOURCES = frozenset({"pinnacle", "underdog_fallback", "dst_dual"})

_NFL_TEAM_NAME_ALIASES: dict[str, str] = {
    "arizona cardinals": "ARI",
    "cardinals": "ARI",
    "arizona": "ARI",
    "atlanta falcons": "ATL",
    "falcons": "ATL",
    "atlanta": "ATL",
    "baltimore ravens": "BAL",
    "ravens": "BAL",
    "baltimore": "BAL",
    "buffalo bills": "BUF",
    "bills": "BUF",
    "buffalo": "BUF",
    "carolina panthers": "CAR",
    "panthers": "CAR",
    "carolina": "CAR",
    "chicago bears": "CHI",
    "bears": "CHI",
    "chicago": "CHI",
    "cincinnati bengals": "CIN",
    "bengals": "CIN",
    "cincinnati": "CIN",
    "cleveland browns": "CLE",
    "browns": "CLE",
    "cleveland": "CLE",
    "dallas cowboys": "DAL",
    "cowboys": "DAL",
    "dallas": "DAL",
    "denver broncos": "DEN",
    "broncos": "DEN",
    "denver": "DEN",
    "detroit lions": "DET",
    "lions": "DET",
    "detroit": "DET",
    "green bay packers": "GB",
    "packers": "GB",
    "green bay": "GB",
    "houston texans": "HOU",
    "texans": "HOU",
    "houston": "HOU",
    "indianapolis colts": "IND",
    "colts": "IND",
    "indianapolis": "IND",
    "jacksonville jaguars": "JAX",
    "jaguars": "JAX",
    "jacksonville": "JAX",
    "kansas city chiefs": "KC",
    "chiefs": "KC",
    "kansas city": "KC",
    "los angeles rams": "LA",
    "rams": "LA",
    "los angeles chargers": "LAC",
    "chargers": "LAC",
    "las vegas raiders": "LV",
    "oakland raiders": "LV",
    "raiders": "LV",
    "las vegas": "LV",
    "miami dolphins": "MIA",
    "dolphins": "MIA",
    "miami": "MIA",
    "minnesota vikings": "MIN",
    "vikings": "MIN",
    "minnesota": "MIN",
    "new england patriots": "NE",
    "patriots": "NE",
    "new england": "NE",
    "new orleans saints": "NO",
    "saints": "NO",
    "new orleans": "NO",
    "new york giants": "NYG",
    "giants": "NYG",
    "new york jets": "NYJ",
    "jets": "NYJ",
    "philadelphia eagles": "PHI",
    "eagles": "PHI",
    "philadelphia": "PHI",
    "pittsburgh steelers": "PIT",
    "steelers": "PIT",
    "pittsburgh": "PIT",
    "seattle seahawks": "SEA",
    "seahawks": "SEA",
    "seattle": "SEA",
    "san francisco 49ers": "SF",
    "49ers": "SF",
    "san francisco": "SF",
    "tampa bay buccaneers": "TB",
    "buccaneers": "TB",
    "tampa bay": "TB",
    "tennessee titans": "TEN",
    "titans": "TEN",
    "tennessee": "TEN",
    "washington commanders": "WAS",
    "commanders": "WAS",
    "washington": "WAS",
}

_CANONICAL_NFL_ABBRS = frozenset(normalize_team_abbr(k) for k in CANONICAL_NFL_STADIUM_ROOFS)
_SORTED_NFL_TEAM_ALIASES = sorted(_NFL_TEAM_NAME_ALIASES.items(), key=lambda kv: -len(kv[0]))


def _parse_valid_market_line(raw_val: Any) -> float | None:
    """Parse a finite non-negative market line; return None for NaN/Inf/negative."""
    if raw_val is None or isinstance(raw_val, bool):
        return None
    try:
        val = float(raw_val)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(val) or val < 0.0:
        return None
    return val


def _parse_valid_prob(raw_val: Any) -> float | None:
    """Parse a finite probability in [0.0, 1.0]; return None otherwise."""
    if raw_val is None or isinstance(raw_val, bool):
        return None
    try:
        val = float(raw_val)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(val) or val < 0.0 or val > 1.0:
        return None
    return val


def _finite_float_or(raw_val: Any, default: float) -> float:
    """Return finite float or fallback `default`."""
    if raw_val is None or isinstance(raw_val, bool):
        return default
    try:
        val = float(raw_val)
    except (TypeError, ValueError):
        return default
    return val if math.isfinite(val) else default


def _parse_utc_datetime(raw_ts: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp into UTC datetime, or return None."""
    text = str(raw_ts or "").strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _extract_matchup_teams(raw_matchup: Any) -> set[str]:
    """Extract canonical NFL team abbreviations from a matchup label."""
    text = str(raw_matchup or "").strip()
    if not text:
        return set()
    teams: set[str] = set()
    parts = [
        p.strip()
        for p in re.split(r"\s*(?:@|\bvs\.?\b|\bat\b)\s*", text, flags=re.IGNORECASE)
        if p.strip()
    ]
    for part in parts:
        clean_u = normalize_team_abbr(part)
        if clean_u in _CANONICAL_NFL_ABBRS:
            teams.add(clean_u)
            continue
        low = " ".join(part.lower().split())
        if low in _NFL_TEAM_NAME_ALIASES:
            teams.add(_NFL_TEAM_NAME_ALIASES[low])
            continue
        matched = False
        for alias, abbr in _SORTED_NFL_TEAM_ALIASES:
            if re.search(rf"\b{re.escape(alias)}\b", low):
                teams.add(abbr)
                matched = True
                break
        if not matched and part.isupper() and 2 <= len(part) <= 4 and part.isalpha():
            teams.add(clean_u)
    return teams


def _prop_matches_target_game(
    prop: Mapping[str, Any],
    target_ctx: Mapping[str, Any],
    *,
    max_window_hours: float = 18.0,
) -> tuple[bool, tuple[int, float]]:
    """Return (matches, preference_score) verifying team, matchup, and kickoff window."""
    target_team = normalize_team_abbr(target_ctx.get("team"))
    target_opp = normalize_team_abbr(target_ctx.get("opp"))
    target_dt = target_ctx.get("kickoff_dt")

    raw_prop_team = str(prop.get("team") or "").strip()
    prop_team = normalize_team_abbr(raw_prop_team) if raw_prop_team else ""
    if prop_team and target_team and prop_team != target_team:
        return False, (-1, 0.0)

    raw_matchup = str(prop.get("matchup") or "").strip()
    matchup_teams = _extract_matchup_teams(raw_matchup)
    if matchup_teams and target_team:
        if target_team not in matchup_teams:
            return False, (-1, 0.0)
        if target_opp and target_opp != "BYE" and len(matchup_teams) >= 2 and (
            target_opp not in matchup_teams
        ):
            return False, (-1, 0.0)

    prop_dt = _parse_utc_datetime(
        prop.get("start_time")
        or prop.get("scheduled_at")
        or prop.get("kickoffUtc")
        or prop.get("kickoff_utc")
    )
    time_diff = 0.0
    if prop_dt is not None and isinstance(target_dt, datetime):
        time_diff = abs((prop_dt - target_dt).total_seconds())
        if time_diff > max_window_hours * 3600.0:
            return False, (-1, 0.0)

    specificity = (
        (1 if prop_team else 0)
        + (2 if matchup_teams else 0)
        + (2 if prop_dt is not None else 0)
    )
    return True, (specificity, -time_diff)


def devigged_expected_stat(line: float, over_prob: float, std_dev: float) -> float:
    """Convert a two-sided sharp prop (line, P(Over)) into an implied mean."""
    line_f = float(line)
    over_f = float(over_prob)
    std_f = float(std_dev)
    if not (math.isfinite(line_f) and math.isfinite(over_f) and math.isfinite(std_f)):
        raise ValueError("Non-finite input to devigged_expected_stat")
    p = max(0.05, min(0.95, over_f))
    sigma = max(0.05, std_f)
    # P(X > L) = Phi((mu - L) / sigma) => mu = L + sigma * Phi^-1(P(X > L))
    mu = line_f + sigma * _norm_ppf(p)
    return round(max(0.0, mu), 3)


def _normalize_dfs_stat_key(raw_stat: Any) -> str:
    s = canonical_stat(raw_stat)
    if s in _ANYTIME_TD_KEYS:
        return "anytime_td"
    return s


def _milestone_bonus_prob(mean_val: float, threshold: float, std_dev: float) -> float:
    if mean_val <= 0.0 or std_dev <= 0.0:
        return 0.0
    z = (threshold - mean_val) / std_dev
    return max(0.0, min(1.0, 1.0 - _norm_cdf(z)))


def _has_required_core_props(pos_u: str, stats: Mapping[str, float]) -> bool:
    """Return True only when stats contain the primary volume prop for `pos_u`."""
    pos = str(pos_u or "").strip().upper()
    keys: set[str] = set()
    for k, v in stats.items():
        fv = _parse_valid_market_line(v)
        if fv is not None and fv > 0.0:
            keys.add(str(k))
    if pos == "QB":
        return "pass_yds" in keys or "pass_rush_yds" in keys  # nosec B105
    if pos == "RB":
        return "rush_yds" in keys or "rush_rec_yds" in keys
    if pos in ("WR", "TE"):
        return "rec_yds" in keys or "rush_rec_yds" in keys
    if pos == "K":
        return bool(keys & {"kicking_points", "kicking_pts", "fg_made", "field_goals"})
    return bool(keys)


def compute_dk_ppr_from_sharp_props(
    pos: str,
    stats: Mapping[str, float],
    *,
    implied_pts: float | None = None,
) -> dict[str, Any]:
    """Compute DraftKings Classic NFL PPR expectation from sharp prop expectations."""
    for stat_k, stat_v in stats.items():
        if _parse_valid_market_line(stat_v) is None:
            raise ValueError(f"Non-finite or negative stat value for {stat_k}: {stat_v!r}")

    safe_implied = (
        _finite_float_or(implied_pts, 21.5) if implied_pts is not None else None
    )
    pos_u = str(pos or "").strip().upper()
    matched_keys = [k for k in stats if k != "anytime_td" or stats[k] > 0]

    if pos_u == "K":
        k_pts = max(
            0.0,
            float(stats.get("kicking_points", stats.get("kicking_pts", 0.0))),
        )
        fg_m = max(
            0.0,
            float(stats.get("fg_made", stats.get("field_goals", 0.0))),
        )
        pat_m = max(0.0, float(stats.get("pat", stats.get("extra_points_made", 0.0))))
        if k_pts > 0.0:
            total_proj = round(k_pts * 1.08, 2)
        elif fg_m > 0.0:
            pat_est = (
                pat_m
                if pat_m > 0.0
                else max(1.0, ((safe_implied or 21.0) - fg_m * 3.0) / 7.0)
            )
            total_proj = round(fg_m * 3.45 + pat_est, 2)
        else:
            total_proj = 0.0
        return {
            "sharp_proj": total_proj,
            "bonus_pts": 0.0,
            "matched_stats": sorted(set(matched_keys)),
            "coverage_ratio": round(min(1.0, float(len(matched_keys))), 2),
        }

    pass_yds = max(0.0, float(stats.get("pass_yds", 0.0)))  # nosec B105
    pass_tds = max(0.0, float(stats.get("pass_tds", 0.0)))  # nosec B105
    pass_rush_yds = max(0.0, float(stats.get("pass_rush_yds", 0.0)))  # nosec B105
    ints = max(0.0, float(stats.get("interceptions", 0.0)))
    rush_yds = max(0.0, float(stats.get("rush_yds", 0.0)))
    rec_yds = max(0.0, float(stats.get("rec_yds", 0.0)))
    receptions = max(0.0, float(stats.get("receptions", 0.0)))
    rush_rec_yds = max(0.0, float(stats.get("rush_rec_yds", 0.0)))

    if pos_u == "QB" and pass_yds == 0.0 and pass_rush_yds > 0.0:
        pass_yds = max(0.0, pass_rush_yds - rush_yds)

    if rush_rec_yds > 0.0:
        if rush_yds == 0.0 and rec_yds == 0.0:
            if pos_u == "RB":
                rush_yds = 0.72 * rush_rec_yds
                rec_yds = 0.28 * rush_rec_yds
            else:
                rec_yds = rush_rec_yds
        elif rush_yds == 0.0 and rec_yds > 0.0:
            rush_yds = max(0.0, rush_rec_yds - rec_yds)
        elif rec_yds == 0.0 and rush_yds > 0.0:
            rec_yds = max(0.0, rush_rec_yds - rush_yds)

    if rec_yds > 0.0 and receptions == 0.0 and pos_u in ("WR", "TE", "RB"):
        ypr = 12.2 if pos_u == "WR" else (10.5 if pos_u == "TE" else 8.0)
        receptions = rec_yds / ypr

    if pass_yds > 0.0 and "pass_tds" not in stats:  # nosec B105
        team_scale = max(0.75, min(1.30, (safe_implied or 22.0) / 22.0))
        pass_tds = round((pass_yds / 160.0) * team_scale, 3)

    if pass_yds > 0.0 and "interceptions" not in stats:
        ints = 0.72

    if "anytime_td" in stats:
        td_expected = max(0.0, min(2.2, float(stats["anytime_td"])))
    elif pos_u == "QB":
        # QBs rush TDs stay separate from passing TDs so pass TDs are never double-counted.
        td_expected = 0.12 if rush_yds >= 18.0 else 0.05
    else:
        total_scrim = rush_yds + rec_yds
        team_scale = max(0.75, min(1.30, (safe_implied or 21.0) / 21.0))
        rate = 0.0052 if pos_u == "RB" else 0.0044
        td_expected = round(min(1.15, total_scrim * rate * team_scale), 3)

    p300_pass = (
        _milestone_bonus_prob(pass_yds, 299.5, _STAT_STD_DEVS["pass_yds"])  # nosec B105
        if pass_yds > 0
        else 0.0
    )
    p100_rush = (
        _milestone_bonus_prob(rush_yds, 99.5, _STAT_STD_DEVS["rush_yds"])
        if rush_yds > 0
        else 0.0
    )
    p100_rec = (
        _milestone_bonus_prob(rec_yds, 99.5, _STAT_STD_DEVS["rec_yds"])
        if rec_yds > 0
        else 0.0
    )
    bonus_pts = 3.0 * (p300_pass + p100_rush + p100_rec)

    base_pts = (
        pass_yds * 0.04
        + pass_tds * 4.0
        - ints * 1.0
        + rush_yds * 0.10
        + rec_yds * 0.10
        + receptions * 1.0
        + td_expected * 6.0
    )
    total_proj = round(max(0.0, base_pts + bonus_pts), 2)

    expected_core = 2 if pos_u == "QB" else (2 if pos_u in ("WR", "TE", "RB") else 1)
    coverage = round(min(1.0, len(matched_keys) / max(1, expected_core)), 2)

    return {
        "sharp_proj": total_proj,
        "bonus_pts": round(bonus_pts, 2),
        "matched_stats": sorted(set(matched_keys)),
        "coverage_ratio": coverage,
    }


def compute_dst_dual_projections(
    opp_implied_pts: float,
    spread: float = 0.0,
    is_indoor: bool = False,
    wind_mph: float = 0.0,
    precip_prob: float = 0.0,
) -> dict[str, float]:
    """Return both unadjusted pure Vegas DST and bounded outdoor weather DST projections."""
    opp_raw = _finite_float_or(opp_implied_pts, 20.0)
    opp_pts = max(6.0, min(42.0, opp_raw if opp_raw > 0.0 else 20.0))
    spread_f = _finite_float_or(spread, 0.0)
    wind_f = max(0.0, _finite_float_or(wind_mph, 0.0))
    precip_f = max(0.0, _finite_float_or(precip_prob, 0.0))
    # Anchor monotonically to Vegas opponent implied team total (baseline ~7.6 DK at 17.5 opp pts).
    base_vegas = 13.7 - 0.345 * opp_pts
    # Small bounded favorite sack/script adjustment (negative spread = favorite).
    spread_adj = max(-0.8, min(1.0, -spread_f * 0.06))
    dst_vegas_pure = round(max(1.5, min(14.0, base_vegas + spread_adj)), 2)

    wx_boost = 0.0
    if not is_indoor:
        if wind_f >= 15.0:
            wx_boost += min(1.3, (wind_f - 13.0) * 0.08)
        if precip_f >= 50.0:
            wx_boost += min(0.7, (precip_f - 40.0) * 0.014)
        wx_boost = max(0.0, min(2.0, wx_boost))

    dst_wx_adj = round(min(15.0, dst_vegas_pure + wx_boost), 2)
    return {
        "dst_vegas_pure": dst_vegas_pure,
        "dst_wx_adj": dst_wx_adj,
        "wx_boost": round(wx_boost, 2),
    }


def is_live_inactive_writeback_authorized(espn_status: str, *, no_espn: bool = False) -> bool:
    """Return True only when live ESPN inactive coverage is complete or explicitly skipped."""
    if no_espn:
        return True
    return str(espn_status or "").strip() == "OK"


def fetch_espn_live_inactives(timeout: float = 12.0) -> tuple[str, set[str]]:
    """Fetch normalized inactive/Out player names from live ESPN scoreboard + summaries."""
    inactives: set[str] = set()
    failed_events: list[str] = []
    sb_url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
    try:
        sb_resp = httpx.get(
            sb_url, headers=BROWSER_HEADERS, timeout=timeout, trust_env=False, follow_redirects=True
        )
        if sb_resp.status_code != 200:
            return f"HTTP_{sb_resp.status_code}", inactives
        sb = sb_resp.json()
    except (OSError, ValueError, httpx.HTTPError) as exc:
        return f"ERR:{exc}", inactives

    if not isinstance(sb, Mapping):
        return "ERR:invalid_scoreboard_payload", inactives

    event_ids = [
        str(ev.get("id"))
        for ev in (sb.get("events") or [])
        if isinstance(ev, Mapping) and ev.get("id")
    ]
    for eid in event_ids:
        sum_url = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}"
        try:
            r = httpx.get(
                sum_url,
                headers=BROWSER_HEADERS,
                timeout=timeout,
                trust_env=False,
                follow_redirects=True,
            )
            if r.status_code != 200:
                failed_events.append(f"{eid}:HTTP_{r.status_code}")
                continue
            data = r.json()
        except (OSError, ValueError, httpx.HTTPError) as exc:
            failed_events.append(f"{eid}:ERR_{type(exc).__name__}")
            continue

        if not isinstance(data, Mapping):
            failed_events.append(f"{eid}:INVALID_JSON")
            continue

        for blk in data.get("injuries") or []:
            if not isinstance(blk, Mapping):
                continue
            for item in blk.get("injuries") or []:
                if not isinstance(item, Mapping):
                    continue
                status_u = str(item.get("status") or "").strip().upper()
                f_stat = (item.get("details") or {}).get("fantasyStatus") or {}
                det_u = str(f_stat.get("abbreviation") or "").upper()
                if status_u in _INACTIVE_STATUSES or det_u in _INACTIVE_STATUSES:
                    name = str((item.get("athlete") or {}).get("displayName") or "").strip()
                    if name:
                        inactives.add(normalize_player_name(name))

    if failed_events:
        return "PARTIAL_ESPN_COVERAGE", inactives
    return "OK", inactives


def _collect_target_scoped_stats(
    sharp_props: Sequence[Mapping[str, Any]],
    ud_lines: Sequence[Mapping[str, Any]],
    target_contexts: Mapping[Any, Mapping[str, Any]] | None = None,
) -> tuple[dict[Any, dict[str, float]], dict[Any, str]]:
    """Aggregate finite expected stats, scoping props to each target player's slate game."""
    ctx_by_pnorm: dict[str, list[tuple[Any, Mapping[str, Any]]]] = {}
    if target_contexts is not None:
        for key, ctx in target_contexts.items():
            pn = key[0] if isinstance(key, tuple) else str(key)
            ctx_by_pnorm.setdefault(pn, []).append((key, ctx))

    pin_stats: dict[Any, dict[str, float]] = {}
    pin_best_score: dict[tuple[Any, str], tuple[int, float]] = {}
    pin_earliest_dt: dict[tuple[Any, str], datetime | None] = {}

    for prop in sharp_props:
        pnorm = str(prop.get("player_norm") or normalize_player_name(prop.get("player"))).strip()
        stat_k = _normalize_dfs_stat_key(prop.get("stat") or prop.get("stat_raw"))
        if not pnorm or not stat_k:
            continue
        line_val = _parse_valid_market_line(prop.get("line"))
        p_over = _parse_valid_prob(prop.get("p_fair_over"))
        if line_val is None or p_over is None:
            continue
        if stat_k == "anytime_td":
            val = (
                -math.log(max(0.05, 1.0 - min(0.85, p_over)))
                if line_val <= 0.6
                else devigged_expected_stat(line_val, p_over, 0.75)
            )
        else:
            sigma = _STAT_STD_DEVS.get(stat_k, max(1.0, abs(line_val) * 0.25))
            val = devigged_expected_stat(line_val, p_over, sigma)
        if not math.isfinite(val) or val < 0.0:
            continue

        if target_contexts is not None:
            for tkey, ctx in ctx_by_pnorm.get(pnorm, []):
                ok, score = _prop_matches_target_game(prop, ctx)
                if not ok:
                    continue
                prev = pin_best_score.get((tkey, stat_k))
                if prev is None or score > prev:
                    pin_best_score[(tkey, stat_k)] = score
                    pin_stats.setdefault(tkey, {})[stat_k] = val
        else:
            prop_dt = _parse_utc_datetime(
                prop.get("start_time") or prop.get("scheduled_at") or prop.get("kickoffUtc")
            )
            prev_dt = pin_earliest_dt.get((pnorm, stat_k))
            if (pnorm, stat_k) in pin_earliest_dt and prev_dt is not None and (
                prop_dt is None or prop_dt > prev_dt
            ):
                continue
            pin_earliest_dt[(pnorm, stat_k)] = prop_dt
            pin_stats.setdefault(pnorm, {})[stat_k] = val

    ud_stats: dict[Any, dict[str, float]] = {}
    ud_best_score: dict[tuple[Any, str], tuple[int, float]] = {}
    ud_earliest_dt: dict[tuple[Any, str], datetime | None] = {}

    for u in ud_lines:
        if not u.get("is_flat_1x"):
            continue
        pnorm = str(u.get("player_norm") or normalize_player_name(u.get("player"))).strip()
        stat_k = _normalize_dfs_stat_key(u.get("stat") or u.get("stat_raw"))
        line_val = _parse_valid_market_line(u.get("line"))
        if not pnorm or not stat_k or line_val is None:
            continue

        if target_contexts is not None:
            for tkey, ctx in ctx_by_pnorm.get(pnorm, []):
                ok, score = _prop_matches_target_game(u, ctx)
                if not ok:
                    continue
                prev = ud_best_score.get((tkey, stat_k))
                if prev is None or score > prev:
                    ud_best_score[(tkey, stat_k)] = score
                    ud_stats.setdefault(tkey, {})[stat_k] = line_val
        else:
            u_dt = _parse_utc_datetime(
                u.get("start_time") or u.get("scheduled_at") or u.get("kickoffUtc")
            )
            prev_dt = ud_earliest_dt.get((pnorm, stat_k))
            if (pnorm, stat_k) in ud_earliest_dt and prev_dt is not None and (
                u_dt is None or u_dt > prev_dt
            ):
                continue
            ud_earliest_dt[(pnorm, stat_k)] = u_dt
            ud_stats.setdefault(pnorm, {})[stat_k] = line_val

    merged: dict[Any, dict[str, float]] = {}
    sources: dict[Any, str] = {}
    for key in set(pin_stats) | set(ud_stats):
        if key in pin_stats:
            row = dict(ud_stats.get(key, {}))
            row.update(pin_stats[key])
            merged[key] = row
            sources[key] = "pinnacle"
        else:
            merged[key] = dict(ud_stats[key])
            sources[key] = "underdog_fallback"
    return merged, sources


def _build_player_stat_index(
    sharp_props: Sequence[Mapping[str, Any]],
    ud_lines: Sequence[Mapping[str, Any]],
    *,
    target_games_by_player: Mapping[str, Mapping[str, Any]] | None = None,
) -> tuple[dict[str, dict[str, float]], dict[str, str]]:
    """Aggregate expected stats per player prioritizing Pinnacle 2-sided sharp props."""
    merged, sources = _collect_target_scoped_stats(
        sharp_props, ud_lines, target_contexts=target_games_by_player
    )
    return {str(k): v for k, v in merged.items()}, {str(k): v for k, v in sources.items()}


def sync_pool_projections(
    pool_doc: Mapping[str, Any],
    sharp_props: Sequence[Mapping[str, Any]],
    ud_lines: Sequence[Mapping[str, Any]],
    inactive_names: set[str],
    weather_by_home_team: Mapping[str, Mapping[str, float]] | None = None,
    *,
    slate_id: int | None = None,
    include_started: bool = False,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Compare and anchor DK DFS pool projections without mutating the input document."""
    games_by_home: dict[str, Mapping[str, Any]] = {}
    games_by_away: dict[str, Mapping[str, Any]] = {}
    started_teams: set[str] = set()
    ref_now = now_utc or datetime.now(UTC)

    for gm in pool_doc.get("games") or []:
        if not isinstance(gm, Mapping):
            continue
        hm = normalize_team_abbr(gm.get("homeTeam"))
        aw = normalize_team_abbr(gm.get("awayTeam"))
        if hm:
            games_by_home[hm] = gm
        if aw:
            games_by_away[aw] = gm
        dt_k = _parse_utc_datetime(
            gm.get("kickoffUtc") or gm.get("kickoff_utc") or gm.get("scheduled_at")
        )
        if not include_started and dt_k is not None and dt_k <= ref_now:
            if hm:
                started_teams.add(hm)
            if aw:
                started_teams.add(aw)

    target_contexts: dict[tuple[str, str], dict[str, Any]] = {}
    for raw_pl in pool_doc.get("players") or []:
        if not isinstance(raw_pl, Mapping):
            continue
        if slate_id is not None and slate_id not in (raw_pl.get("slateIds") or []):
            continue
        pnorm = normalize_player_name(raw_pl.get("name"))
        team_u = normalize_team_abbr(raw_pl.get("team"))
        if not pnorm:
            continue
        gm = games_by_home.get(team_u) or games_by_away.get(team_u) or {}
        opp_u = normalize_team_abbr(raw_pl.get("opp"))
        if not opp_u and gm:
            hm = normalize_team_abbr(gm.get("homeTeam"))
            aw = normalize_team_abbr(gm.get("awayTeam"))
            opp_u = aw if team_u == hm else (hm if team_u == aw else "")
        kickoff_dt = _parse_utc_datetime(
            raw_pl.get("kickoffUtc")
            or raw_pl.get("kickoff_utc")
            or raw_pl.get("scheduled_at")
            or gm.get("kickoffUtc")
            or gm.get("kickoff_utc")
            or gm.get("scheduled_at")
        )
        target_contexts[(pnorm, team_u)] = {
            "team": team_u,
            "opp": opp_u,
            "kickoff_dt": kickoff_dt,
        }

    stat_index, src_index = _collect_target_scoped_stats(
        sharp_props, ud_lines, target_contexts=target_contexts
    )
    norm_inactives = {normalize_player_name(n) for n in inactive_names if str(n).strip()}
    wx_lookup = {normalize_team_abbr(k): v for k, v in (weather_by_home_team or {}).items()}

    synced_players: list[dict[str, Any]] = []
    counts = {
        "evaluated": 0,
        "pinnacle": 0,
        "underdog_fallback": 0,
        "dst_dual": 0,
        "pool_only": 0,
        "partial_props_kept_pool": 0,
        "locked_or_bye": 0,
        "inactive_zeroed": 0,
        "divergences_5plus": 0,
    }

    for raw_pl in pool_doc.get("players") or []:
        if not isinstance(raw_pl, Mapping):
            continue
        if slate_id is not None and slate_id not in (raw_pl.get("slateIds") or []):
            continue

        pl = copy.deepcopy(dict(raw_pl))
        counts["evaluated"] += 1
        pos_u = str(pl.get("pos") or "").strip().upper()
        name = str(pl.get("name") or "").strip()
        pnorm = normalize_player_name(name)
        team_u = normalize_team_abbr(pl.get("team"))
        pool_proj = round(_finite_float_or(pl.get("proj"), 0.0), 2)
        status_u = str(pl.get("status") or "").strip().upper()
        is_locked_or_bye = status_u in {"BYE", "TNF"} or (
            not include_started and team_u in started_teams
        )
        is_live_scratch = (not is_locked_or_bye) and (pnorm in norm_inactives)
        is_out = (not is_locked_or_bye) and (
            status_u in _INACTIVE_STATUSES or is_live_scratch
        )

        entry: dict[str, Any] = {
            "name": name,
            "pos": pos_u,
            "team": team_u,
            "opp": normalize_team_abbr(pl.get("opp")),
            "salary": pl.get("salary"),
            "pool_proj": pool_proj,
            "inactive_flag": is_out,
            "live_scratch": is_live_scratch,
        }

        if is_locked_or_bye:
            counts["locked_or_bye"] += 1
            entry.update(
                {
                    "sharp_proj": pool_proj,
                    "sharp_source": "locked_or_bye",
                    "delta_pts": 0.0,
                    "divergence_flag": False,
                    "matched_stats": [],
                }
            )
        elif is_out:
            counts["inactive_zeroed"] += 1
            entry.update(
                {
                    "sharp_proj": 0.0,
                    "sharp_source": "inactive_out",
                    "delta_pts": round(-pool_proj, 2),
                    "divergence_flag": pool_proj >= 5.0,
                    "matched_stats": [],
                }
            )
        elif pos_u == "DST":
            counts["dst_dual"] += 1
            gm = games_by_home.get(team_u) or games_by_away.get(team_u) or {}
            home_u = normalize_team_abbr(gm.get("homeTeam"))
            is_home = team_u == home_u
            raw_spread = _finite_float_or(gm.get("spread"), 0.0)
            team_spread = raw_spread if is_home else -raw_spread
            gm_opp_pts = gm.get("awayImpliedPts") if is_home else gm.get("homeImpliedPts")
            raw_opp_val = _finite_float_or(pl.get("oppImpliedPts"), 0.0)
            if raw_opp_val <= 0.0:
                raw_opp_val = _finite_float_or(gm_opp_pts, 20.0)
            opp_pts = raw_opp_val if raw_opp_val > 0.0 else 20.0
            gm_indoor = gm.get("isIndoor")
            indoor = (
                bool(gm_indoor)
                if gm_indoor is not None
                else is_indoor_venue(
                    home_u or team_u, CANONICAL_NFL_STADIUM_ROOFS.get(home_u or team_u)
                )
            )
            wx = wx_lookup.get(home_u or team_u, {})
            dst_res = compute_dst_dual_projections(
                opp_implied_pts=opp_pts,
                spread=team_spread,
                is_indoor=indoor,
                wind_mph=_finite_float_or(wx.get("wind_mph"), 0.0),
                precip_prob=_finite_float_or(wx.get("precip_prob"), 0.0),
            )
            delta = round(dst_res["dst_vegas_pure"] - pool_proj, 2)
            entry.update(
                {
                    "sharp_proj": dst_res["dst_vegas_pure"],
                    "dst_vegas_pure": dst_res["dst_vegas_pure"],
                    "dst_wx_adj": dst_res["dst_wx_adj"],
                    "sharp_source": "dst_dual",
                    "delta_pts": delta,
                    "divergence_flag": abs(delta) >= 5.0,
                    "matched_stats": ["opp_implied_pts", "spread"],
                }
            )
        elif (pnorm, team_u) in stat_index:
            pstats = stat_index[(pnorm, team_u)]
            if not _has_required_core_props(pos_u, pstats):
                counts["partial_props_kept_pool"] += 1
                entry.update(
                    {
                        "sharp_proj": pool_proj,
                        "sharp_source": "partial_props_kept_pool",
                        "delta_pts": 0.0,
                        "divergence_flag": False,
                        "matched_stats": sorted(pstats.keys()),
                    }
                )
            else:
                src = src_index[(pnorm, team_u)]
                counts[src] += 1
                res = compute_dk_ppr_from_sharp_props(
                    pos_u, pstats, implied_pts=_finite_float_or(pl.get("impliedPts"), 21.5)
                )
                delta = round(float(res["sharp_proj"]) - pool_proj, 2)
                entry.update(
                    {
                        "sharp_proj": res["sharp_proj"],
                        "bonus_pts": res["bonus_pts"],
                        "coverage_ratio": res["coverage_ratio"],
                        "sharp_source": src,
                        "delta_pts": delta,
                        "divergence_flag": abs(delta) >= 5.0,
                        "matched_stats": res["matched_stats"],
                    }
                )
        else:
            counts["pool_only"] += 1
            entry.update(
                {
                    "sharp_proj": pool_proj,
                    "sharp_source": "pool_only",
                    "delta_pts": 0.0,
                    "divergence_flag": False,
                    "matched_stats": [],
                }
            )

        if entry["divergence_flag"]:
            counts["divergences_5plus"] += 1
        synced_players.append(entry)

    synced_players.sort(key=lambda r: (-abs(float(r["delta_pts"])), -(float(r["sharp_proj"]))))
    return {
        "schema": "gse-sharp-dfs-projection-sync-v1",
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "slate_id": slate_id,
        "counts": counts,
        "top_divergences": [r for r in synced_players if r["divergence_flag"]][:25],
        "players": synced_players,
    }


def _apply_sync_to_pool_doc(
    pool_doc: Mapping[str, Any], sync_report: Mapping[str, Any]
) -> dict[str, Any]:
    out_doc = copy.deepcopy(dict(pool_doc))
    by_key = {(r["name"], r["team"]): r for r in sync_report.get("players") or []}
    quantile_keys = ("floor", "median", "p85", "p95", "ceiling")
    for pl in out_doc.get("players") or []:
        match = by_key.get(
            (str(pl.get("name") or "").strip(), normalize_team_abbr(pl.get("team")))
        )
        if not match:
            continue
        salary_val = _finite_float_or(pl.get("salary"), 0.0)
        raw_sharp = match.get("sharp_proj")
        sharp_source = str(match.get("sharp_source") or "").strip()
        is_newly_computed = sharp_source in _NEWLY_COMPUTED_SHARP_SOURCES or sharp_source == ""
        if (
            is_newly_computed
            and not match.get("inactive_flag")
            and salary_val >= 5500.0
            and raw_sharp is not None
            and str(raw_sharp).strip() != ""
        ):
            sharp_val = float(raw_sharp)
            if not math.isfinite(sharp_val) or sharp_val < 3.0:
                raise RuntimeError(
                    f"Guardrail triggered: active player {pl.get('name')} "
                    f"(salary={salary_val:.0f}) sharp_proj={raw_sharp} < 3.0"
                )

        old_proj = _finite_float_or(pl.get("proj"), 0.0)
        pl["poolProj"] = pl.get("proj")
        new_proj = _finite_float_or(match.get("sharp_proj"), old_proj)
        pl["proj"] = new_proj
        pl["sharpSource"] = match["sharp_source"]
        if match.get("inactive_flag"):
            is_live_scratch = (
                bool(match["live_scratch"])
                if "live_scratch" in match
                else (str(pl.get("status") or "").strip().upper() not in _INACTIVE_STATUSES)
            )
            if is_live_scratch:
                pl["liveScratch"] = True
            else:
                pl.pop("liveScratch", None)
            for qk in quantile_keys:
                pl[qk] = 0.0
        else:
            pl.pop("liveScratch", None)
            if old_proj > 0.1:
                scale = new_proj / old_proj
                for qk in quantile_keys:
                    if pl.get(qk) is not None:
                        pl[qk] = round(max(0.0, _finite_float_or(pl[qk], 0.0) * scale), 2)
        if "dst_vegas_pure" in match:
            pl["dstVegasPure"] = match["dst_vegas_pure"]
            pl["dstWxAdj"] = match["dst_wx_adj"]
    return out_doc


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint to sync DK DFS pool projections to sharp props."""
    parser = argparse.ArgumentParser(
        description="Sync DK NFL DFS projections to sharp 2-sided props."
    )
    parser.add_argument("--pool", type=Path, default=DEFAULT_POOL_PATH)
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON report path.")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--dry-run", action="store_true", default=True, help="Default safe mode."
    )
    mode_group.add_argument(
        "--write-pool", action="store_true", help="Write sharp projections back to --pool."
    )
    parser.add_argument(
        "--include-started", action="store_true", help="Include started games from Pinnacle."
    )
    parser.add_argument("--no-espn", action="store_true", help="Skip live ESPN inactive lookup.")
    parser.add_argument(
        "--slate-id", type=int, default=None, help="Filter players by DK draftGroupId."
    )
    parser.add_argument("--timeout", type=float, default=12.0)
    args = parser.parse_args(argv)

    if args.out is not None and args.out.resolve() == args.pool.resolve():
        raise ValueError(
            f"Refusing unsafe overwrite: --out ({args.out.resolve()}) "
            f"matches --pool ({args.pool.resolve()})."
        )

    pool_doc = json.loads(args.pool.read_text(encoding="utf-8"))
    pin_status, pin_props = fetch_pinnacle_arcadia_props(
        "NFL", timeout=args.timeout, upcoming_only=not args.include_started
    )
    ud_status, ud_lines = fetch_underdog_v2_lines(
        "NFL", timeout=args.timeout, upcoming_only=not args.include_started
    )
    if args.no_espn:
        espn_status, inactives = "SKIPPED", set()
    else:
        espn_status, inactives = fetch_espn_live_inactives(timeout=args.timeout)

    writeback_ok = is_live_inactive_writeback_authorized(espn_status, no_espn=args.no_espn)
    report = sync_pool_projections(
        pool_doc,
        pin_props,
        ud_lines,
        inactives,
        slate_id=args.slate_id,
        include_started=args.include_started,
    )
    report["feeds"] = {
        "pinnacle_status": pin_status,
        "pinnacle_props": len(pin_props),
        "underdog_status": ud_status,
        "underdog_lines": len(ud_lines),
        "espn_status": espn_status,
        "espn_inactives": len(inactives),
        "espn_writeback_authorized": writeback_ok,
    }

    c = report["counts"]
    print(
        f"DFS_SHARP_SYNC | eval={c['evaluated']} | pin={c['pinnacle']} | "
        f"ud={c['underdog_fallback']} | dst={c['dst_dual']} | "
        f"out_zeroed={c['inactive_zeroed']} | div_5plus={c['divergences_5plus']}"
    )
    for row in report["top_divergences"][:10]:
        print(
            f"  {row['pos']:3s} {row['name']:24s} ({row['team']}) "
            f"pool={row['pool_proj']:5.1f} -> sharp={row['sharp_proj']:5.1f} "
            f"(delta={row['delta_pts']:+5.1f}, src={row['sharp_source']})"
        )

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        out_tmp = args.out.with_suffix(args.out.suffix + ".tmp")
        out_tmp.write_text(json.dumps(report, indent=2), encoding="utf-8")
        os.replace(out_tmp, args.out)

    if args.write_pool:
        if not writeback_ok:
            raise RuntimeError(
                "Fail-closed: refusing --write-pool due to incomplete ESPN live-inactive "
                f"coverage (espn_status={espn_status})."
            )
        updated = _apply_sync_to_pool_doc(pool_doc, report)
        pool_tmp = args.pool.with_suffix(args.pool.suffix + ".tmp")
        pool_tmp.write_text(json.dumps(updated, indent=2), encoding="utf-8")
        os.replace(pool_tmp, args.pool)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
