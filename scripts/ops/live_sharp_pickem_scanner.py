"""Live Sharp Pick'em Line Scanner (Underdog v2 vs Pinnacle Arcadia + ESPN + Open-Meteo).

Pulls live unauthenticated public sharp lines and 1.0x pick'em lines without
probing blocked endpoints or bypassing anti-bot gates. Applies calibrated
variance-aware probability estimation for line gaps and enforces zero player
overlap across multi-app portfolios.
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


def canonical_stat(raw: Any) -> str:
    """Normalize stat display labels into canonical GSE stat keys."""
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
    s = s.strip("_")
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


def _poisson_over_prob(lam: float, line: float) -> float:
    """Return P(X > line) + 0.5 * P(X == line) for integer lines, else P(X > floor(line))."""
    line_f = float(line)
    if abs(line_f - round(line_f)) < 1e-9:
        k = int(round(line_f))
        if k < 0:
            return 1.0
        return _poisson_tail_gt(lam, k) + 0.5 * _poisson_pmf(lam, k)
    return _poisson_tail_gt(lam, math.floor(line_f))


def _solve_poisson_lambda(p_ref_over: float, ref_line: float) -> float:
    target = max(0.01, min(0.99, float(p_ref_over)))
    lo, hi = 0.001, 35.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if _poisson_over_prob(mid, ref_line) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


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
    scaling for continuous props.
    """
    side_u = str(side).strip().upper()
    stat_c = canonical_stat(stat_key)
    is_over = side_u in ("HIGHER", "OVER", "MORE")

    if stat_c in _DISCRETE_POISSON_STATS:
        p_ref_over = float(p_ref_side) if is_over else (1.0 - float(p_ref_side))
        lam = _solve_poisson_lambda(p_ref_over, float(ref_line))
        p_app_over = _poisson_over_prob(lam, float(app_line))
        p_raw_side = p_app_over if is_over else (1.0 - p_app_over)
        p_shrunk = 0.5 + 0.80 * (p_raw_side - 0.5)
        return round(max(0.05, min(0.72, p_shrunk)), 4)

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
    p_est = _norm_cdf(z_est)
    return round(max(0.05, min(0.68, p_est)), 4)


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

    apps = {a["id"]: a for a in raw.get("appearances") or [] if isinstance(a, Mapping)}
    players = {p["id"]: p for p in raw.get("players") or [] if isinstance(p, Mapping)}
    games = {g["id"]: g for g in raw.get("games") or [] if isinstance(g, Mapping)}
    ref_now = now_utc or datetime.now(UTC)

    out: list[dict[str, Any]] = []
    for ln in raw.get("over_under_lines") or []:
        if ln.get("status") != "active":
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
        if sv is None:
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

        raw_stat_str = str(app_st.get("display_stat") or app_st.get("stat") or "")
        raw_slug = (
            raw_stat_str.strip()
            .lower()
            .replace("&", "_")
            .replace("+", "_")
            .replace(" ", "_")
            .replace("-", "_")
        )
        stat_c = canonical_stat(raw_stat_str)
        bad_pfx = ("1q_", "1h_", "first_quarter", "first_half", "longest_")
        if stat_c.startswith(bad_pfx) or raw_slug.startswith(bad_pfx):
            continue

        opts = ln.get("options") or []
        mults = {str(o.get("choice") or "").lower(): o.get("payout_multiplier") for o in opts}
        is_flat_1x = (
            abs(float(mults.get("higher") or 0.0) - 1.0) < 1e-3
            and abs(float(mults.get("lower") or 0.0) - 1.0) < 1e-3
        )
        out.append(
            {
                "player": pname,
                "player_norm": normalize_player_name(pname),
                "pos": str(pl.get("position_name") or ""),
                "matchup": str(gm.get("abbreviated_title") or ""),
                "scheduled_at": scheduled_at,
                "stat_raw": raw_stat_str,
                "stat": stat_c,
                "line": float(sv),
                "is_flat_1x": is_flat_1x,
                "mult_higher": mults.get("higher"),
                "mult_lower": mults.get("lower"),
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
    """Cross-match live Underdog 1.0x lines against sharp 2-sided Pinnacle props."""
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
        u_line = float(u["line"])
        p_line = float(ref["line"])
        p_over = float(ref["p_fair_over"])
        p_under = float(ref["p_fair_under"])
        stat_s = str(u["stat"])

        p_cal_hi = estimate_calibrated_line_gap_prob(
            p_ref_side=p_over,
            ref_line=p_line,
            app_line=u_line,
            side="HIGHER",
            stat_key=stat_s,
        )
        p_cal_lo = estimate_calibrated_line_gap_prob(
            p_ref_side=p_under,
            ref_line=p_line,
            app_line=u_line,
            side="LOWER",
            stat_key=stat_s,
        )
        if p_cal_hi >= p_cal_lo:
            side = "HIGHER"
            p_ref = p_over
            p_cal = p_cal_hi
        else:
            side = "LOWER"
            p_ref = p_under
            p_cal = p_cal_lo

        if p_cal < float(min_leg_prob):
            continue

        edges.append(
            {
                "player": u["player"],
                "player_norm": u["player_norm"],
                "matchup": u.get("matchup") or ref.get("matchup"),
                "scheduled_at": u.get("scheduled_at"),
                "stat": u["stat"],
                "side": side,
                "ud_line": u_line,
                "pinnacle_line": p_line,
                "pinnacle_over_odds": ref["over_odds"],
                "pinnacle_under_odds": ref["under_odds"],
                "pinnacle_p_fair_side": p_ref,
                "calibrated_p_est": p_cal,
                "line_gap": round(p_line - u_line if side == "HIGHER" else u_line - p_line, 2),
            }
        )
    edges.sort(key=lambda e: (-float(e["calibrated_p_est"]), -float(e["line_gap"])))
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
    """Run live Underdog v2 vs Pinnacle Arcadia comparison across selected sports."""
    sports = ["NFL", "NBA"] if sport.lower() == "both" else [sport.upper()]
    report: dict[str, Any] = {
        "schema": "gse_live_sharp_pickem_scan_v1",
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "blocked_public_hosts_note": (
            "PrizePicks/Pick6/DK-Nash skipped when HTTP 403; "
            "open Underdog v2 + Pinnacle Arcadia used."
        ),
        "sports": {},
    }
    for sp in sports:
        ud_status, ud_lines = fetch_underdog_v2_lines(
            sp, timeout=timeout, upcoming_only=upcoming_only
        )
        pin_status, pin_lines = fetch_pinnacle_arcadia_props(
            sp, timeout=timeout, upcoming_only=upcoming_only
        )
        edges = (
            match_sharp_edges(ud_lines, pin_lines, min_leg_prob=min_leg_prob)
            if (ud_status == "OK" and pin_status == "OK")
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
        description="Live Sharp Pick'em Scanner (Underdog v2 vs Pinnacle Arcadia)"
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
            f"PIN={sec['pinnacle_status']} ({sec['pinnacle_props_count']}) | "
            f"MATCHED={sec['matched_edges_count']}",
            flush=True,
        )
        for e in sec["top_edges"][:5]:
            print(
                f"  {e['player']} ({e['matchup']}) {e['stat']} {e['side']} {e['ud_line']} "
                f"(Pin {e['pinnacle_line']} {e['pinnacle_over_odds']}/{e['pinnacle_under_odds']}, "
                f"cal_p={e['calibrated_p_est']})",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
