"""Live Sharp Pick'em Line Scanner (Underdog v2 + PrizePicks Standard vs Pinnacle Arcadia).

Pulls live unauthenticated public sharp lines and 1.0x pick'em lines without
probing blocked endpoints or bypassing anti-bot gates. Applies calibrated
variance-aware probability estimation for line gaps (separating integer-line
push mass from win probability) and enforces zero player overlap across
multi-app portfolios.
"""
from __future__ import annotations

import argparse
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
for _p in (str(_REPO_ROOT / "src"), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from intelligence.guardrails.empirical_football_reality_gate import (  # noqa: E402
    assert_zero_overlap_tickets,
    normalize_player_name,
)

try:
    from intelligence.props.gse_prop_composite_and_edge_engine import (  # noqa: E402
        shin_devig_pair,
    )
except ImportError:
    shin_devig_pair = None

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

STAT_ALIASES: dict[str, str] = {
    "passing_yds": "pass_yds",  # nosec B105
    "passing_yards": "pass_yds",  # nosec B105
    "pass_yards": "pass_yds",  # nosec B105
    "pass_yds": "pass_yds",  # nosec B105
    "pass_rush_yards": "pass_rush_yds",  # nosec B105
    "passing_rushing_yards": "pass_rush_yds",  # nosec B105
    "passing_rushing_yds": "pass_rush_yds",  # nosec B105
    "rushing_yds": "rush_yds",
    "rushing_yards": "rush_yds",
    "rush_yards": "rush_yds",
    "rush_yds": "rush_yds",
    "receiving_yds": "rec_yds",
    "receiving_yards": "rec_yds",
    "rec_yards": "rec_yds",
    "receptions": "receptions",
    "rush_attempts": "rush_att",
    "rushing_attempts": "rush_att",
    "rush_att": "rush_att",
    "pass_attempts": "pass_att",  # nosec B105
    "passing_attempts": "pass_att",  # nosec B105
    "pass_att": "pass_att",  # nosec B105
    "pass_completions": "pass_comp",  # nosec B105
    "passing_completions": "pass_comp",  # nosec B105
    "completions": "pass_comp",  # nosec B105
    "passing_tds": "pass_tds",  # nosec B105
    "pass_tds": "pass_tds",  # nosec B105
    "touchdown_passes": "pass_tds",  # nosec B105
    "pass_touchdowns": "pass_tds",  # nosec B105
    "passing_touchdowns": "pass_tds",  # nosec B105
    "interceptions": "interceptions",
    "ints_thrown": "interceptions",
    "interceptions_thrown": "interceptions",
    "rushing_receiving_yds": "rush_rec_yds",
    "rush_rec_yards": "rush_rec_yds",
    "rushing_receiving_yards": "rush_rec_yds",
    "rush_rec_yds": "rush_rec_yds",
    "field_goals": "fg_made",
    "fg_made": "fg_made",
    "kicking_points": "kicking_pts",
    "points": "pts",
    "rebounds": "reb",
    "assists": "ast",
    "pts_&_rebs_&_asts": "pra",
    "pts_rebs_asts": "pra",
    "three_pointers_made": "threes",
    "3_pointers_made": "threes",
    "threes_made": "threes",
    "3_pt_made": "threes",
}

_DISCRETE_POISSON_STATS = frozenset(
    {"pass_tds", "interceptions", "receptions", "threes", "fg_made"}  # nosec B105
)

_EXCLUDED_SPECIAL_RE = re.compile(
    r"1st\s+quarter|2nd\s+quarter|3rd\s+quarter|4th\s+quarter|"
    r"1st\s+half|2nd\s+half|\b1q\b|\b1h\b|\blongest\b|\bshortest\b|"
    r"odd\s*/\s*even|odd\s+or\s+even",
    re.IGNORECASE,
)

_EXCLUDED_STAT_PREFIXES = (
    "1q_",
    "1h_",
    "2q_",
    "3q_",
    "4q_",
    "2h_",
    "first_quarter",
    "first_half",
    "second_half",
    "longest_",
    "shortest_",
    "period_",
)

_FLEX_PAYOUT_TABLES: dict[str, dict[int, dict[int, float]]] = {
    "6_flex": {
        6: {6: 25.0, 5: 2.0, 4: 0.4},
        5: {5: 10.0, 4: 2.0, 3: 0.4},
        4: {4: 5.0, 3: 1.5},
        3: {3: 2.25, 2: 1.25},
        2: {2: 3.0},
        1: {1: 1.0, 0: 1.0},
        0: {0: 1.0},
    },
    "5_flex": {
        5: {5: 10.0, 4: 2.0, 3: 0.4},
        4: {4: 5.0, 3: 1.5},
        3: {3: 2.25, 2: 1.25},
        2: {2: 3.0},
        1: {1: 1.0, 0: 1.0},
        0: {0: 1.0},
    },
}

_PRIZEPICKS_LEAGUE_IDS: dict[str, int] = {
    "NFL": 9,
    "NBA": 7,
    "NHL": 8,
    "CFB": 15,
}


def _slugify_stat(raw: Any) -> str:
    s = (
        str(raw or "")
        .strip()
        .lower()
        .replace("&", "_")
        .replace("+", "_")
        .replace(" ", "_")
        .replace("-", "_")
    )
    while "__" in s:
        s = s.replace("__", "_")
    return s.strip("_")


def canonical_stat(raw: Any) -> str:
    """Normalize stat display labels into canonical GSE stat keys."""
    s = _slugify_stat(raw)
    return STAT_ALIASES.get(s, s)


def american_to_implied(american: int | float) -> float:
    """Convert American odds (-110, +135) into raw implied probability."""
    a = float(american)
    if a == 0.0:
        return 0.5
    return abs(a) / (abs(a) + 100.0) if a < 0 else 100.0 / (a + 100.0)


def devig_two_sided(over_odds: int | float, under_odds: int | float) -> tuple[float, float]:
    """Two-way Shin de-vig (falling back to proportional) returning (p_over, p_under)."""
    if shin_devig_pair is not None and float(over_odds) != 0.0 and float(under_odds) != 0.0:
        p_o, p_u = shin_devig_pair(over_odds, under_odds)
        return round(float(p_o), 4), round(float(p_u), 4)
    p_o = american_to_implied(over_odds)
    p_u = american_to_implied(under_odds)
    tot = max(1e-9, p_o + p_u)
    return round(p_o / tot, 4), round(p_u / tot, 4)


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _norm_ppf(p: float) -> float:
    """Acklam normal quantile approximation (pure stdlib math, valid on (0, 1))."""
    p = max(1e-6, min(1.0 - 1e-6, float(p)))
    a = (
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    )
    b = (
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    )
    c = (
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    )
    d = (
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    )
    plow, phigh = 0.02425, 1.0 - 0.02425
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        num = ((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]
        den = (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        return num / den
    if p > phigh:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        num = ((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]
        den = (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        return -(num / den)
    q = p - 0.5
    r = q * q
    num = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
    den = ((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0
    return num / den


def _poisson_pmf(lam: float, k: int) -> float:
    if k < 0 or lam <= 0.0:
        return 0.0
    term = math.exp(-lam)
    for i in range(1, k + 1):
        term *= lam / float(i)
    return term


def _poisson_tail_gt(lam: float, k: int) -> float:
    """Compute P(X > k) for X ~ Poisson(lam)."""
    if k < 0:
        return 1.0
    if lam <= 0.0:
        return 0.0
    term = math.exp(-lam)
    cdf = term
    for i in range(1, k + 1):
        term *= lam / float(i)
        cdf += term
    return max(0.0, min(1.0, 1.0 - cdf))


def _poisson_outcome_probs(lam: float, line: float) -> tuple[float, float, float]:
    """Return exact (P(over), P(push), P(under)) for X ~ Poisson(lam) at `line`."""
    line_f = float(line)
    if abs(line_f - round(line_f)) < 1e-9:
        k = int(round(line_f))
        if k < 0:
            return 1.0, 0.0, 0.0
        p_over = _poisson_tail_gt(lam, k)
        p_push = _poisson_pmf(lam, k)
        p_under = max(0.0, 1.0 - p_over - p_push)
        return p_over, p_push, p_under
    p_over = _poisson_tail_gt(lam, math.floor(line_f))
    return p_over, 0.0, max(0.0, 1.0 - p_over)


def _poisson_cond_over_prob(lam: float, line: float) -> float:
    """Return conditional P(X > line | X != line) for integer lines >= 1, else P(X > floor)."""
    p_over, p_push, p_under = _poisson_outcome_probs(lam, line)
    if p_push > 0.0:
        line_k = int(round(float(line)))
        if line_k >= 1 and (p_over + p_under) > 1e-9:
            return p_over / (p_over + p_under)
        return p_over + 0.5 * p_push
    return p_over


def _poisson_over_prob(lam: float, line: float) -> float:
    """Return tie-split P(X > line) + 0.5 * P(X == line) for scalar backwards compatibility."""
    p_over, p_push, _ = _poisson_outcome_probs(lam, line)
    return p_over + 0.5 * p_push


def _solve_poisson_lambda(p_ref_over: float, ref_line: float) -> float:
    target = max(0.01, min(0.99, float(p_ref_over)))
    lo, hi = 0.001, 35.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if _poisson_cond_over_prob(mid, ref_line) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def estimate_calibrated_line_gap_probs(
    *,
    p_ref_side: float,
    ref_line: float,
    app_line: float,
    side: str,
    stat_key: str,
) -> dict[str, float]:
    """Return push-separated calibrated win, push, loss, and conditional win probabilities.

    For integer lines on `_DISCRETE_POISSON_STATS`, `p_push` uses the exact Poisson
    PMF at the integer threshold and `p_win` strictly excludes push probability mass
    (never half-counting `0.5 * P(X == k)`). Conservative 0.80 shrinkage applies to
    the non-push conditional win/loss probability so `p_win + p_push + p_loss == 1.0`
    and `p_win_conditional = p_win / max(1e-9, 1.0 - p_push)`.
    """
    side_u = str(side).strip().upper()
    stat_c = canonical_stat(stat_key)
    is_over = side_u in ("HIGHER", "OVER", "MORE")

    if stat_c in _DISCRETE_POISSON_STATS:
        p_ref_over = float(p_ref_side) if is_over else (1.0 - float(p_ref_side))
        lam = _solve_poisson_lambda(p_ref_over, float(ref_line))
        p_over_raw, p_push_raw, p_under_raw = _poisson_outcome_probs(lam, float(app_line))
        p_win_raw = p_over_raw if is_over else p_under_raw
        non_push = max(1e-9, 1.0 - p_push_raw)
        p_cond_raw = max(0.0, min(1.0, p_win_raw / non_push))
        p_cond_shrunk = max(0.05, min(0.72, 0.5 + 0.80 * (p_cond_raw - 0.5)))

        p_push = round(max(0.0, min(1.0, p_push_raw)), 6)
        rem = max(0.0, 1.0 - p_push)
        p_win = round(p_cond_shrunk * rem, 6)
        p_loss = round(max(0.0, 1.0 - p_push - p_win), 6)
        p_win_conditional = round(p_win / max(1e-9, 1.0 - p_push), 6)
        return {
            "p_win": p_win,
            "p_push": p_push,
            "p_loss": p_loss,
            "p_win_conditional": p_win_conditional,
        }

    ref_abs = max(1.5, abs(float(ref_line)))

    # Realistic dispersion scale by market family (std dev in stat units).
    if stat_c in ("rush_att", "pass_att", "pass_comp"):  # nosec B105
        sigma = max(3.5, ref_abs * 0.28)
    elif stat_c in ("pts", "reb", "ast", "pra"):
        sigma = max(3.2, math.sqrt(ref_abs * 2.2))
    else:
        # NFL yardage props carry high skew/variance (e.g. std ~ 10-28 yds).
        sigma = max(9.5, math.sqrt(ref_abs) * 3.1)

    if is_over:
        favorable_gap = float(ref_line) - float(app_line)
    else:
        favorable_gap = float(app_line) - float(ref_line)

    z_ref = _norm_ppf(max(0.05, min(0.95, float(p_ref_side))))
    z_shift = favorable_gap / sigma
    # Conservative shrinkage (0.85x) avoids over-claiming tail shifts on skewed outcomes.
    z_est = z_ref + 0.85 * z_shift
    p_est = round(max(0.05, min(0.68, _norm_cdf(z_est))), 6)
    p_loss = round(1.0 - p_est, 6)
    return {
        "p_win": p_est,
        "p_push": 0.0,
        "p_loss": p_loss,
        "p_win_conditional": p_est,
    }


def estimate_calibrated_line_gap_prob(
    *,
    p_ref_side: float,
    ref_line: float,
    app_line: float,
    side: str,
    stat_key: str,
) -> float:
    """Calibrated variance-aware probability shift when app_line differs from sharp ref_line.

    Uses implied Poisson count distributions for discrete stats (`pass_tds`,
    `interceptions`, `receptions`, `threes`, `fg_made`) and conservative normal
    scaling for continuous props. Preserves scalar [0.05, 0.72] compatibility.
    """
    probs = estimate_calibrated_line_gap_probs(
        p_ref_side=p_ref_side,
        ref_line=ref_line,
        app_line=app_line,
        side=side,
        stat_key=stat_key,
    )
    hi_cap = 0.72 if canonical_stat(stat_key) in _DISCRETE_POISSON_STATS else 0.68
    p_scalar = probs["p_win"] + 0.5 * probs["p_push"]
    return round(max(0.05, min(hi_cap, p_scalar)), 4)


def _exact_flex_roi_pct(p_win: float, p_push: float, slip_type: str) -> float:
    """Compute exact push-downgrade multinomial Flex slip ROI (%) for identical legs."""
    n_legs = 6 if slip_type == "6_flex" else 5
    table = _FLEX_PAYOUT_TABLES[slip_type]
    p_p = max(0.0, min(0.95, float(p_push)))
    p_w = max(0.0, min(1.0 - p_p, float(p_win)))
    p_l = max(0.0, 1.0 - p_w - p_p)
    dp: dict[tuple[int, int], float] = {(0, 0): 1.0}
    for _ in range(n_legs):
        nxt: dict[tuple[int, int], float] = {}
        for (act, wins), mass in dp.items():
            if p_w > 0.0:
                nxt[(act + 1, wins + 1)] = nxt.get((act + 1, wins + 1), 0.0) + mass * p_w
            if p_l > 0.0:
                nxt[(act + 1, wins)] = nxt.get((act + 1, wins), 0.0) + mass * p_l
            if p_p > 0.0:
                nxt[(act, wins)] = nxt.get((act, wins), 0.0) + mass * p_p
        dp = nxt
    expected_ret = sum(
        mass * table.get(act, {}).get(wins, 0.0) for (act, wins), mass in dp.items()
    )
    return round((expected_ret - 1.0) * 100.0, 2)


def _resolve_underdog_stat(app_st: Mapping[str, Any]) -> tuple[str, str] | None:
    """Resolve Underdog stat checking machine `stat` first and falling back to `display_stat`."""
    raw_stat = str(app_st.get("stat") or "").strip()
    raw_display = str(app_st.get("display_stat") or "").strip()
    stat_slug = _slugify_stat(raw_stat)
    display_slug = _slugify_stat(raw_display)

    if (
        stat_slug.startswith(_EXCLUDED_STAT_PREFIXES)
        or display_slug.startswith(_EXCLUDED_STAT_PREFIXES)
        or _EXCLUDED_SPECIAL_RE.search(raw_stat)
        or _EXCLUDED_SPECIAL_RE.search(raw_display)
    ):
        return None

    if stat_slug and stat_slug in STAT_ALIASES:
        raw_stat_str = raw_stat
        stat_c = STAT_ALIASES[stat_slug]
    elif display_slug and display_slug in STAT_ALIASES:
        raw_stat_str = raw_display
        stat_c = STAT_ALIASES[display_slug]
    else:
        raw_stat_str = raw_stat or raw_display
        stat_c = canonical_stat(raw_stat_str)

    if not stat_c or stat_c.startswith(_EXCLUDED_STAT_PREFIXES):
        return None
    return raw_stat_str, stat_c


def fetch_underdog_v2_lines(
    sport: str,
    *,
    timeout: float = 12.0,
    upcoming_only: bool = True,
    now_utc: datetime | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Fetch open Underdog v2 pick'em lines and filter standard 1.0x vs boosted payouts."""
    sp = sport.strip().upper()
    url = f"https://api.underdogfantasy.com/v2/over_under_lines?product=fantasy&sport_id={sp}"
    try:
        resp = httpx.get(
            url, headers=BROWSER_HEADERS, timeout=timeout, trust_env=False, follow_redirects=True
        )
        if resp.status_code != 200:
            return f"HTTP_{resp.status_code}", []
        raw = resp.json()
    except (OSError, ValueError, httpx.HTTPError) as exc:
        return f"ERR:{exc}", []

    if not isinstance(raw, Mapping):
        return "ERR:invalid_payload", []

    apps = {a["id"]: a for a in raw.get("appearances") or [] if isinstance(a, Mapping)}
    players = {p["id"]: p for p in raw.get("players") or [] if isinstance(p, Mapping)}
    games = {g["id"]: g for g in raw.get("games") or [] if isinstance(g, Mapping)}
    ref_now = now_utc or datetime.now(UTC)

    out: list[dict[str, Any]] = []
    for ln in raw.get("over_under_lines") or []:
        if not isinstance(ln, Mapping) or ln.get("status") != "active":
            continue
        ou = ln.get("over_under") or {}
        app_st = ou.get("appearance_stat") or {}
        app = apps.get(app_st.get("appearance_id"), {})
        pl = players.get(app.get("player_id"), {})
        if str(pl.get("sport_id") or "").upper() != sp:
            continue
        pname = f"{pl.get('first_name', '')} {pl.get('last_name', '')}".strip()
        if not pname:
            continue
        sv = ln.get("stat_value")
        if sv is None or isinstance(sv, bool):
            continue
        try:
            line_val = float(sv)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(line_val) or line_val < 0.0:
            continue

        gm = games.get(app.get("match_id"), {})
        scheduled_at = str(gm.get("scheduled_at") or "").strip()
        if upcoming_only and scheduled_at:
            try:
                dt_sched = datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
                if dt_sched.tzinfo is None:
                    dt_sched = dt_sched.replace(tzinfo=UTC)
                if dt_sched <= ref_now:
                    continue
            except ValueError:
                pass

        resolved_stat = _resolve_underdog_stat(app_st)
        if resolved_stat is None:
            continue
        raw_stat_str, stat_c = resolved_stat

        opts = ln.get("options") or []
        mults = {str(o.get("choice") or "").lower(): o.get("payout_multiplier") for o in opts}
        try:
            m_hi = float(mults.get("higher") or 0.0)
            m_lo = float(mults.get("lower") or 0.0)
        except (TypeError, ValueError):
            continue
        is_flat_1x = abs(m_hi - 1.0) < 1e-3 and abs(m_lo - 1.0) < 1e-3
        out.append(
            {
                "book": "Underdog",
                "player": pname,
                "player_norm": normalize_player_name(pname),
                "pos": str(pl.get("position_name") or ""),
                "matchup": str(gm.get("abbreviated_title") or ""),
                "scheduled_at": scheduled_at,
                "stat_raw": raw_stat_str,
                "stat": stat_c,
                "line": line_val,
                "is_flat_1x": is_flat_1x,
                "mult_higher": mults.get("higher"),
                "mult_lower": mults.get("lower"),
            }
        )
    return "OK", out


def fetch_prizepicks_standard_lines(
    sport: str,
    *,
    timeout: float = 12.0,
    upcoming_only: bool = True,
    now_utc: datetime | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Fetch PrizePicks Partner API projections filtered strictly to standard 1.0x lines."""
    sp = sport.strip().upper()
    league_id = _PRIZEPICKS_LEAGUE_IDS.get(sp, 7)
    url = f"https://partner-api.prizepicks.com/projections?league_id={league_id}&per_page=1000"
    try:
        resp = httpx.get(
            url, headers=BROWSER_HEADERS, timeout=timeout, trust_env=False, follow_redirects=True
        )
        if resp.status_code != 200:
            return f"HTTP_{resp.status_code}", []
        raw = resp.json()
    except (OSError, ValueError, httpx.HTTPError) as exc:
        return f"ERR:{exc}", []

    if not isinstance(raw, Mapping) or not isinstance(raw.get("data"), list):
        return "ERR:invalid_payload", []

    players: dict[str, dict[str, str]] = {}
    for inc in raw.get("included") or []:
        if not isinstance(inc, Mapping) or inc.get("type") != "new_player":
            continue
        pid = str(inc.get("id") or "")
        attrs = inc.get("attributes") or {}
        if pid and isinstance(attrs, Mapping):
            players[pid] = {
                "name": str(attrs.get("display_name") or attrs.get("name") or "").strip(),
                "team": str(attrs.get("team") or "").strip().upper(),
                "position": str(attrs.get("position") or "").strip(),
            }

    ref_now = now_utc or datetime.now(UTC)
    out: list[dict[str, Any]] = []
    for item in raw.get("data") or []:
        if not isinstance(item, Mapping):
            continue
        attrs = item.get("attributes") or {}
        if not isinstance(attrs, Mapping):
            continue
        if str(attrs.get("odds_type") or "").strip().lower() != "standard":
            continue
        if attrs.get("is_promo") is True or attrs.get("flash_sale_line_score") is not None:
            continue
        status_val = str(attrs.get("status") or "pre_game").strip().lower()
        if upcoming_only and status_val not in ("pre_game", ""):
            continue

        rels = item.get("relationships") or {}
        np_rel = rels.get("new_player") if isinstance(rels, Mapping) else {}
        np_data = np_rel.get("data") if isinstance(np_rel, Mapping) else {}
        pid = str(np_data.get("id") or "") if isinstance(np_data, Mapping) else ""
        pinfo = players.get(pid, {})
        pname = str(pinfo.get("name") or "").strip()
        if not pname or "+" in pname:
            continue

        raw_line = attrs.get("line_score")
        if raw_line is None or isinstance(raw_line, bool):
            continue
        try:
            line_val = float(raw_line)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(line_val) or line_val < 0.0:
            continue

        start_time = str(attrs.get("start_time") or "").strip()
        if upcoming_only and start_time:
            try:
                dt_start = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
                if dt_start.tzinfo is None:
                    dt_start = dt_start.replace(tzinfo=UTC)
                if dt_start <= ref_now:
                    continue
            except ValueError:
                pass

        raw_stat = str(attrs.get("stat_type") or attrs.get("stat_display_name") or "").strip()
        if not raw_stat or "(combo)" in raw_stat.lower():
            continue
        raw_slug = _slugify_stat(raw_stat)
        stat_c = canonical_stat(raw_stat)
        if (
            not stat_c
            or stat_c.startswith(_EXCLUDED_STAT_PREFIXES)
            or raw_slug.startswith(_EXCLUDED_STAT_PREFIXES)
            or _EXCLUDED_SPECIAL_RE.search(raw_stat)
        ):
            continue

        out.append(
            {
                "book": "PrizePicks",
                "player": pname,
                "player_norm": normalize_player_name(pname),
                "pos": pinfo.get("position", ""),
                "team": pinfo.get("team", ""),
                "matchup": str(attrs.get("description") or "").strip(),
                "scheduled_at": start_time,
                "start_time": start_time,
                "stat_raw": raw_stat,
                "stat": stat_c,
                "line": line_val,
                "is_flat_1x": True,
                "odds_type": "standard",
            }
        )
    return "OK", out


def _parse_pinnacle_description(cat_desc: str) -> tuple[str, str] | None:
    desc = str(cat_desc or "").strip()
    if not desc:
        return None
    m_total = re.match(
        r"^([^()]+(?:\([^()]+\))?)\s+Total\s+([^()]+)$", desc, flags=re.IGNORECASE
    )
    if m_total:
        pl_clean = re.sub(r"\s*\([^()]*\)", " ", m_total.group(1)).strip()
        return re.sub(r"\s+", " ", pl_clean), m_total.group(2).strip()
    parens = re.findall(r"\(([^()]+)\)", desc)
    if parens:
        stat_part = re.sub(r"^total\s+", "", parens[-1].strip(), flags=re.IGNORECASE)
        last_open = desc.rfind("(")
        pl_clean = re.sub(r"\s*\([^()]*\)", " ", desc[:last_open]).strip()
        pl_clean = re.sub(r"\s+", " ", pl_clean)
        if pl_clean and stat_part:
            return pl_clean, stat_part
    m_td = re.match(r"^(.+?)\s+(?:Anytime\s+)?(Touchdowns?)$", desc, flags=re.IGNORECASE)
    if m_td:
        return m_td.group(1).strip(), m_td.group(2).strip()
    return None


def _build_pinnacle_matchup_label(parent: Mapping[str, Any]) -> str:
    parts = [p for p in (parent.get("participants") or []) if isinstance(p, Mapping)]
    away = next(
        (str(p.get("name") or "").strip() for p in parts if p.get("alignment") == "away"),
        "",
    )
    home = next(
        (str(p.get("name") or "").strip() for p in parts if p.get("alignment") == "home"),
        "",
    )
    if away and home:
        return f"{away} @ {home}"
    if len(parts) >= 2:
        return " @ ".join(str(p.get("name") or "").strip() for p in parts[:2])
    return ""


def parse_pinnacle_arcadia_specials(
    matchups: Sequence[Any],
    markets: Sequence[Any],
    *,
    upcoming_only: bool = True,
    now_utc: datetime | None = None,
) -> list[dict[str, Any]]:
    """Parse Pinnacle Arcadia player-prop specials with participantId side resolution."""
    mu_map = {m.get("id"): m for m in matchups if isinstance(m, Mapping)}
    mkt_by_mu: dict[Any, list[dict[str, Any]]] = {}
    for mk in markets:
        if isinstance(mk, Mapping):
            mkt_by_mu.setdefault(mk.get("matchupId"), []).append(dict(mk))

    ref_now = now_utc or datetime.now(UTC)
    out: list[dict[str, Any]] = []
    for mu in matchups:
        if not isinstance(mu, Mapping) or mu.get("type") != "special":
            continue
        spec = mu.get("special") or {}
        if not isinstance(spec, Mapping):
            continue
        raw_cat = str(spec.get("category") or "")
        if "player" not in raw_cat.lower():
            continue
        raw_desc = str(spec.get("description") or mu.get("description") or "")
        if _EXCLUDED_SPECIAL_RE.search(raw_desc) or _EXCLUDED_SPECIAL_RE.search(raw_cat):
            continue
        parsed = _parse_pinnacle_description(raw_desc)
        if not parsed:
            continue
        player_part, stat_part = parsed
        units = str(mu.get("units") or "").strip()
        if units:
            raw_slug = stat_part.lower().replace("+", "_").replace(" ", "_").replace("-", "_")
            unit_slug = units.lower().replace("+", "_").replace(" ", "_").replace("-", "_")
            if canonical_stat(stat_part) == raw_slug and canonical_stat(units) != unit_slug:
                stat_part = units

        parent = (
            mu.get("parent")
            if isinstance(mu.get("parent"), Mapping)
            else mu_map.get(mu.get("parentId"), {})
        )
        if not isinstance(parent, Mapping):
            parent = {}
        start_time = str(mu.get("startTime") or parent.get("startTime") or "")
        if upcoming_only and start_time:
            try:
                dt_start = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
                if dt_start.tzinfo is None:
                    dt_start = dt_start.replace(tzinfo=UTC)
                if dt_start <= ref_now:
                    continue
            except ValueError:
                pass

        matchup_lbl = _build_pinnacle_matchup_label(parent)
        pid_to_side = {
            p.get("id"): str(p.get("name") or "").strip().lower()
            for p in (mu.get("participants") or [])
            if isinstance(p, Mapping)
        }
        for mk in mkt_by_mu.get(mu.get("id"), []):
            if mk.get("type") != "total" or mk.get("isAlternate"):
                continue
            if int(mk.get("period") or 0) != 0:
                continue
            prices = mk.get("prices") or []
            over_p = None
            under_p = None
            for pr in prices:
                if not isinstance(pr, Mapping):
                    continue
                side = str(
                    pr.get("designation") or pid_to_side.get(pr.get("participantId")) or ""
                ).lower()
                if side == "over":
                    over_p = pr
                elif side == "under":
                    under_p = pr
            if (
                not over_p
                or not under_p
                or over_p.get("points") is None
                or over_p.get("price") is None
                or under_p.get("price") is None
            ):
                continue
            p_over, p_under = devig_two_sided(int(over_p["price"]), int(under_p["price"]))
            out.append(
                {
                    "player": player_part,
                    "player_norm": normalize_player_name(player_part),
                    "matchup": matchup_lbl,
                    "start_time": start_time,
                    "stat_raw": stat_part,
                    "stat": canonical_stat(stat_part),
                    "line": float(over_p["points"]),
                    "over_odds": int(over_p["price"]),
                    "under_odds": int(under_p["price"]),
                    "p_fair_over": p_over,
                    "p_fair_under": p_under,
                }
            )
    return out


def fetch_pinnacle_arcadia_props(
    sport: str,
    *,
    timeout: float = 12.0,
    upcoming_only: bool = True,
) -> tuple[str, list[dict[str, Any]]]:
    """Fetch 2-sided sharp player props from Pinnacle's open Arcadia endpoint."""
    league_id = 889 if sport.strip().upper() == "NFL" else 487
    base = f"https://guest.api.arcadia.pinnacle.com/0.1/leagues/{league_id}"
    try:
        r_m = httpx.get(
            f"{base}/matchups",
            headers=BROWSER_HEADERS,
            timeout=timeout,
            trust_env=False,
            follow_redirects=True,
        )
        if r_m.status_code != 200:
            return f"HTTP_{r_m.status_code}", []
        matchups = r_m.json()
        r_mk = httpx.get(
            f"{base}/markets/straight",
            headers=BROWSER_HEADERS,
            timeout=timeout,
            trust_env=False,
            follow_redirects=True,
        )
        markets = r_mk.json() if r_mk.status_code == 200 else []
    except (OSError, ValueError, httpx.HTTPError) as exc:
        return f"ERR:{exc}", []

    return "OK", parse_pinnacle_arcadia_specials(
        matchups, markets, upcoming_only=upcoming_only
    )


def match_sharp_edges(
    ud_lines: Sequence[Mapping[str, Any]],
    pin_lines: Sequence[Mapping[str, Any]],
    *,
    min_leg_prob: float = 0.545,
) -> list[dict[str, Any]]:
    """Cross-match live flat-1x soft-book lines (Underdog + PrizePicks) vs Pinnacle props."""
    pin_index: dict[tuple[str, str], Mapping[str, Any]] = {
        (str(p["player_norm"]), str(p["stat"])): p for p in pin_lines
    }
    edges: list[dict[str, Any]] = []
    for u in ud_lines:
        if not u.get("is_flat_1x"):
            continue
        ref = pin_index.get((str(u["player_norm"]), str(u["stat"])))
        if ref is None:
            continue
        try:
            u_line = float(u["line"])
            p_line = float(ref["line"])
            p_over = float(ref["p_fair_over"])
            p_under = float(ref["p_fair_under"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (
            math.isfinite(u_line)
            and math.isfinite(p_line)
            and math.isfinite(p_over)
            and math.isfinite(p_under)
        ):
            continue
        stat_s = str(u["stat"])

        probs_hi = estimate_calibrated_line_gap_probs(
            p_ref_side=p_over,
            ref_line=p_line,
            app_line=u_line,
            side="HIGHER",
            stat_key=stat_s,
        )
        probs_lo = estimate_calibrated_line_gap_probs(
            p_ref_side=p_under,
            ref_line=p_line,
            app_line=u_line,
            side="LOWER",
            stat_key=stat_s,
        )
        if probs_hi["p_win_conditional"] >= probs_lo["p_win_conditional"]:
            side = "HIGHER"
            p_ref = p_over
            best_probs = probs_hi
        else:
            side = "LOWER"
            p_ref = p_under
            best_probs = probs_lo

        p_cal = round(best_probs["p_win_conditional"], 4)
        if p_cal < float(min_leg_prob):
            continue

        ev_5flex = _exact_flex_roi_pct(best_probs["p_win"], best_probs["p_push"], "5_flex")
        ev_6flex = _exact_flex_roi_pct(best_probs["p_win"], best_probs["p_push"], "6_flex")
        book_name = str(u.get("book") or "Underdog")

        p_win_r = round(best_probs["p_win"], 4)
        p_push_r = round(best_probs["p_push"], 4)
        p_loss_r = round(max(0.0, 1.0 - p_win_r - p_push_r), 4)
        p_cond_r = round(best_probs["p_win_conditional"], 4)

        edges.append(
            {
                "book": book_name,
                "player": u["player"],
                "player_norm": u["player_norm"],
                "matchup": u.get("matchup") or ref.get("matchup"),
                "scheduled_at": u.get("scheduled_at") or u.get("start_time"),
                "stat": u["stat"],
                "side": side,
                "ud_line": u_line,
                "pinnacle_line": p_line,
                "pinnacle_over_odds": ref["over_odds"],
                "pinnacle_under_odds": ref["under_odds"],
                "pinnacle_p_fair_side": p_ref,
                "calibrated_p_est": p_cal,
                "p_win": p_win_r,
                "p_push": p_push_r,
                "p_loss": p_loss_r,
                "p_win_conditional": p_cond_r,
                "ev_5flex_pct": ev_5flex,
                "ev_6flex_pct": ev_6flex,
                "line_gap": round(p_line - u_line if side == "HIGHER" else u_line - p_line, 2),
            }
        )
    edges.sort(
        key=lambda e: (
            -max(float(e["ev_5flex_pct"]), float(e["ev_6flex_pct"])),
            -float(e["calibrated_p_est"]),
            -float(e["line_gap"]),
        )
    )
    return edges


def build_zero_overlap_slips(
    ranked_edges: Sequence[Mapping[str, Any]],
    slip_sizes: Sequence[int] = (4, 3, 2),
    *,
    max_ticket_exposure: int = 1,
) -> list[dict[str, Any]]:
    """Allocate top edges greedily into disjoint slips verified by Gate R7."""
    tickets: list[dict[str, Any]] = []
    used_counts: dict[str, int] = {}
    for idx, sz in enumerate(slip_sizes):
        chosen: list[Mapping[str, Any]] = []
        for edge in ranked_edges:
            pn = str(edge.get("player_norm") or normalize_player_name(edge.get("player")))
            if used_counts.get(pn, 0) >= max_ticket_exposure:
                continue
            chosen.append(edge)
            used_counts[pn] = used_counts.get(pn, 0) + 1
            if len(chosen) == sz:
                break
        if chosen:
            tickets.append({"ticket_id": f"slip_{idx + 1}", "legs": chosen})

    violations = assert_zero_overlap_tickets(tickets, max_exposure=max_ticket_exposure)
    if violations:
        raise RuntimeError(f"Zero-overlap ticket invariant failed: {violations}")
    return tickets


def run_scan(
    *,
    sport: str = "both",
    limit: int = 15,
    max_ticket_exposure: int = 1,
    timeout: float = 12.0,
    upcoming_only: bool = True,
    min_leg_prob: float = 0.545,
) -> dict[str, Any]:
    """Run live Underdog v2 + PrizePicks standard vs Pinnacle Arcadia comparison."""
    sports = ["NFL", "NBA"] if sport.lower() == "both" else [sport.upper()]
    report: dict[str, Any] = {
        "schema": "gse_live_sharp_pickem_scan_v1",
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "blocked_public_hosts_note": (
            "Pick6/DK-Nash skipped when HTTP 403; "
            "open Underdog v2 + PrizePicks standard + Pinnacle Arcadia used."
        ),
        "sports": {},
    }
    for sp in sports:
        try:
            ud_status, ud_lines = fetch_underdog_v2_lines(
                sp, timeout=timeout, upcoming_only=upcoming_only
            )
        except Exception as exc:
            ud_status, ud_lines = f"ERR:{exc}", []

        try:
            pp_status, pp_lines = fetch_prizepicks_standard_lines(
                sp, timeout=timeout, upcoming_only=upcoming_only
            )
        except Exception as exc:
            pp_status, pp_lines = f"ERR:{exc}", []

        try:
            pin_status, pin_lines = fetch_pinnacle_arcadia_props(
                sp, timeout=timeout, upcoming_only=upcoming_only
            )
        except Exception as exc:
            pin_status, pin_lines = f"ERR:{exc}", []

        soft_lines: list[dict[str, Any]] = []
        if ud_status == "OK":
            soft_lines.extend(ud_lines)
        if pp_status == "OK":
            soft_lines.extend(pp_lines)

        edges = (
            match_sharp_edges(soft_lines, pin_lines, min_leg_prob=min_leg_prob)
            if (pin_status == "OK" and soft_lines)
            else []
        )
        slips = (
            build_zero_overlap_slips(
                edges, (4, 3, 2), max_ticket_exposure=max_ticket_exposure
            )
            if edges
            else []
        )
        report["sports"][sp] = {
            "underdog_status": ud_status,
            "underdog_active_count": len(ud_lines),
            "prizepicks_status": pp_status,
            "prizepicks_standard_count": len(pp_lines),
            "pinnacle_status": pin_status,
            "pinnacle_props_count": len(pin_lines),
            "matched_edges_count": len(edges),
            "top_edges": edges[:limit],
            "zero_overlap_slips": slips,
        }
    return report


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for live sharp pick'em scanner."""
    parser = argparse.ArgumentParser(
        description="Live Sharp Pick'em Scanner (Underdog v2 + PrizePicks vs Pinnacle Arcadia)"
    )
    parser.add_argument("--sport", choices=["nfl", "nba", "both"], default="both")
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument("--max-ticket-exposure", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=12.0)
    parser.add_argument("--include-started", action="store_true")
    parser.add_argument("--min-leg-prob", type=float, default=0.545)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    rep = run_scan(
        sport=args.sport,
        limit=args.limit,
        max_ticket_exposure=args.max_ticket_exposure,
        timeout=args.timeout,
        upcoming_only=not args.include_started,
        min_leg_prob=args.min_leg_prob,
    )
    txt = json.dumps(rep, indent=2, ensure_ascii=True) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(txt.encode("ascii"))
    for sp, sec in rep["sports"].items():
        print(
            f"[{sp}] UD={sec['underdog_status']} ({sec['underdog_active_count']}) | "
            f"PP={sec['prizepicks_status']} ({sec['prizepicks_standard_count']}) | "
            f"PIN={sec['pinnacle_status']} ({sec['pinnacle_props_count']}) | "
            f"MATCHED={sec['matched_edges_count']}",
            flush=True,
        )
        for e in sec["top_edges"][:5]:
            print(
                f"  [{e.get('book', 'Underdog')}] {e['player']} ({e['matchup']}) "
                f"{e['stat']} {e['side']} {e['ud_line']} "
                f"(Pin {e['pinnacle_line']} {e['pinnacle_over_odds']}/{e['pinnacle_under_odds']}, "
                f"cal_p={e['calibrated_p_est']}, push={e['p_push']}, "
                f"5flex={e['ev_5flex_pct']:+.1f}%)",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
