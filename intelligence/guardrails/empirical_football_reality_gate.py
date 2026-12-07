"""Empirical Football Reality Gates (R1-R12).

Fail-closed domain sanity and freshness checks for NFL pregame/live pipelines
and multi-ticket portfolios, matching the fail-loud discipline of the NBA
conservation check (`assert_nba_filipe_conservation`).
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any


class EmpiricalRealityGateError(RuntimeError):
    """Raised when an NFL pipeline run violates an empirical reality gate."""

    def __init__(self, violations: Sequence[str] | str) -> None:
        """Initialize the gate error with all recorded violation messages."""
        self.violations = [violations] if isinstance(violations, str) else list(violations)
        summary = "; ".join(self.violations[:6])
        if len(self.violations) > 6:
            summary += f" (+{len(self.violations) - 6} more)"
        super().__init__(f"EmpiricalRealityGateError ({len(self.violations)}): {summary}")


# Canonical stadium roof classification by home team abbreviation (LA/LAR normalized).
CANONICAL_NFL_STADIUM_ROOFS: dict[str, str] = {
    "ARI": "retractable_closed",
    "ATL": "retractable_closed",
    "BAL": "outdoor",
    "BUF": "outdoor",
    "CAR": "outdoor",
    "CHI": "outdoor",
    "CIN": "outdoor",
    "CLE": "outdoor",
    "DAL": "retractable_closed",
    "DEN": "outdoor",
    "DET": "dome",
    "GB": "outdoor",
    "HOU": "retractable_closed",
    "IND": "retractable_closed",
    "JAC": "outdoor",
    "JAX": "outdoor",
    "KC": "outdoor",
    "LA": "dome",
    "LAR": "dome",
    "LAC": "dome",
    "LV": "dome",
    "LVR": "dome",
    "OAK": "dome",
    "MIA": "outdoor",
    "MIN": "dome",
    "NE": "outdoor",
    "NO": "dome",
    "NYG": "outdoor",
    "NYJ": "outdoor",
    "PHI": "outdoor",
    "PIT": "outdoor",
    "SEA": "outdoor",
    "SF": "outdoor",
    "TB": "outdoor",
    "TEN": "outdoor",
    "WAS": "outdoor",
    "WSH": "outdoor",
}

CANONICAL_NFL_STADIUM_COORDS: dict[str, tuple[float, float]] = {
    "ARI": (33.5276, -112.2626),
    "ATL": (33.7554, -84.4008),
    "BAL": (39.2780, -76.6227),
    "BUF": (42.7738, -78.7870),
    "CAR": (35.2258, -80.8528),
    "CHI": (41.8623, -87.6167),
    "CIN": (39.0954, -84.5160),
    "CLE": (41.5061, -81.6995),
    "DAL": (32.7473, -97.0945),
    "DEN": (39.7439, -105.0201),
    "DET": (42.3400, -83.0456),
    "GB": (44.5013, -88.0622),
    "HOU": (29.6847, -95.4107),
    "IND": (39.7601, -86.1639),
    "JAC": (30.3239, -81.6373),
    "JAX": (30.3239, -81.6373),
    "KC": (39.0489, -94.4839),
    "LA": (33.9535, -118.3390),
    "LAR": (33.9535, -118.3390),
    "LAC": (33.9535, -118.3390),
    "LV": (36.0909, -115.1833),
    "LVR": (36.0909, -115.1833),
    "OAK": (36.0909, -115.1833),
    "MIA": (25.9580, -80.2389),
    "MIN": (44.9736, -93.2575),
    "NE": (42.0909, -71.2643),
    "NO": (29.9511, -90.0812),
    "NYG": (40.8128, -74.0742),
    "NYJ": (40.8128, -74.0742),
    "PHI": (39.9008, -75.1675),
    "PIT": (40.4468, -80.0158),
    "SEA": (47.5952, -122.3316),
    "SF": (37.4033, -121.9694),
    "TB": (27.9759, -82.5033),
    "TEN": (36.1665, -86.7713),
    "WAS": (38.9076, -76.8645),
    "WSH": (38.9076, -76.8645),
}


def normalize_team_abbr(team: Any) -> str:
    """Normalize franchise team abbreviations to nflverse canonical keys."""
    u = str(team or "").strip().upper()
    return {"LAR": "LA", "WSH": "WAS", "JAC": "JAX", "LVR": "LV", "OAK": "LV"}.get(u, u)


def normalize_player_name(raw: Any) -> str:
    """Normalize a player display name for cross-source matching."""
    ascii_s = (
        unicodedata.normalize("NFKD", str(raw or "")).encode("ascii", "ignore").decode("ascii")
    )
    s = ascii_s.strip().lower()
    s = re.sub(r"\s*\([^)]*\)", " ", s)
    s = re.sub(r"\b([a-z])\.\s*([a-z])\.?\b", r"\1\2", s)
    s = s.replace("-", " ").replace("_", " ")
    s = re.sub(r"['.,]", "", s)
    s = re.sub(r"\b(?:jr|sr|ii|iii|iv|v)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_indoor_venue(home_team: str, explicit_roof: str | None = None) -> bool:
    """Return True if the canonical home stadium is indoor / closed-retractable."""
    if explicit_roof and explicit_roof.strip().lower() in ("retractable_open", "open"):
        return False
    tm = str(home_team or "").strip().upper()
    roof = CANONICAL_NFL_STADIUM_ROOFS.get(tm) or CANONICAL_NFL_STADIUM_ROOFS.get(
        normalize_team_abbr(tm),
        "outdoor",
    )
    return roof in ("dome", "indoor", "closed", "retractable_closed")


def check_data_freshness(
    max_parquet_week: int,
    current_week: int,
    *,
    has_live_espn_overlay: bool,
    max_overlay_week: int | None = None,
    overlay_player_rows: int | None = None,
) -> list[str]:
    """Gate R1: reject stale multi-week data gaps unless a live overlay covers week - 1."""
    if current_week <= 1:
        return []
    required_min_week = int(current_week) - 1
    if (
        int(max_parquet_week) < required_min_week
        and overlay_player_rows is not None
        and int(overlay_player_rows) <= 0
    ):
        raise EmpiricalRealityGateError(
            [
                f"R1_EMPTY_ESPN_PLAYER_OVERLAY: max_parquet_week={max_parquet_week} "
                f"< required={current_week - 1} with overlay_player_rows={overlay_player_rows}"
            ]
        )
    effective_week = int(max_parquet_week)
    if has_live_espn_overlay and max_overlay_week is not None:
        effective_week = max(effective_week, int(max_overlay_week))
    if effective_week < required_min_week:
        return [
            f"R1_STALE_DATA: effective_max_week={effective_week} < required={required_min_week} "
            f"(parquet_max_week={max_parquet_week}, has_live_espn_overlay={has_live_espn_overlay})"
        ]
    return []


def _finite_float(val: Any, default: float = 0.0) -> tuple[bool, float]:
    if val is None:
        try:
            d = float(default)
        except (TypeError, ValueError):
            return False, float("nan")
        return math.isfinite(d), d
    try:
        fv = float(val)
    except (TypeError, ValueError):
        return False, float("nan")
    return math.isfinite(fv), fv


def check_weather_integrity(game_weathers: Sequence[Mapping[str, Any]]) -> list[str]:
    """Gate R2: catch silent fallback weather, collapsed placeholders, and dome/outdoor drift."""
    violations: list[str] = []
    outdoor_readings: list[tuple[float, float]] = []

    for idx, entry in enumerate(game_weathers):
        home_team = (
            str(entry.get("home_team") or entry.get("home") or entry.get("homeTeam") or "")
            .strip()
            .upper()
        )
        matchup = str(entry.get("matchup") or home_team or f"game_{idx}")
        roof = str(entry.get("roof") or "").strip().lower()
        is_dome = bool(entry.get("is_dome"))
        source = str(entry.get("source") or "").strip().lower()
        status = str(entry.get("status") or "").strip().lower()

        if not home_team:
            violations.append(
                f"R2_MISSING_HOME_TEAM({matchup}): home_team missing for roof verification"
            )
            canonical_indoor = is_dome
        else:
            canonical_indoor = is_indoor_venue(home_team, explicit_roof=roof or None)
            if canonical_indoor != is_dome and roof != "retractable_open":
                violations.append(
                    f"R2_ROOF_MISMATCH({matchup}): is_dome={is_dome} contradicts "
                    f"canonical roof for {home_team} (expected indoor={canonical_indoor})"
                )

        non_finite = False
        for wf in ("temp_f", "wind_mph", "wind_gust_mph", "gust_mph", "precip_pct", "precip_prob"):
            ok_f, _ = _finite_float(entry.get(wf), 0.0)
            if not ok_f:
                violations.append(f"R2_NON_FINITE_INPUT({matchup}): {wf}={entry.get(wf)!r}")
                non_finite = True
                break
        if non_finite:
            continue

        if not canonical_indoor:
            raw_temp = entry.get("temp_f")
            raw_wind = entry.get("wind_mph")
            temp_f = round(float(raw_temp or 0.0), 1)
            wind_mph = round(float(raw_wind or 0.0), 1)
            espn_default = source == "espn_live_fallback" and (
                raw_temp is None
                or raw_wind is None
                or (temp_f, wind_mph) in ((52.0, 6.0), (54.0, 7.0), (0.0, 0.0))
            )
            if (
                source in ("blueprint_fallback", "placeholder", "weather_unavailable")
                or status in ("fallback", "error")
                or espn_default
            ):
                violations.append(
                    f"R2_WEATHER_FALLBACK({matchup}): outdoor weather came from {source}/{status}"
                )
            outdoor_readings.append((temp_f, wind_mph))

    if len(outdoor_readings) >= 3:
        most_common_val, most_common_cnt = Counter(outdoor_readings).most_common(1)[0]
        if most_common_cnt >= max(3, int(len(outdoor_readings) * 0.65)):
            violations.append(
                f"R2_COLLAPSED_OUTDOOR_WEATHER: {most_common_cnt}/{len(outdoor_readings)} "
                f"outdoor games share reading temp={most_common_val[0]}F "
                f"wind={most_common_val[1]}mph"
            )
    return violations


def is_severe_weather(wx: Mapping[str, Any]) -> tuple[bool, str]:
    """Detect outdoor conditions severe enough to suppress passing, 1Q, and kicking Overs."""
    if bool(wx.get("is_dome")):
        return False, ""

    ok_pp, precip_pct = _finite_float(wx.get("precip_pct") or wx.get("precip_prob"), 0.0)
    ok_pi, precip_in = _finite_float(wx.get("precip_in") or wx.get("rain_in"), 0.0)
    ok_sn, snow_in = _finite_float(wx.get("snow_in") or wx.get("snowfall_in"), 0.0)
    ok_wi, wind_mph = _finite_float(wx.get("wind_mph"), 0.0)
    ok_gu, gust_mph = _finite_float(wx.get("wind_gust_mph") or wx.get("gust_mph"), 0.0)
    if not (ok_pp and ok_pi and ok_sn and ok_wi and ok_gu):
        return True, "R2_NON_FINITE_INPUT"
    cond = str(wx.get("condition") or wx.get("display") or "").lower()

    reasons: list[str] = []
    if snow_in > 0.0 or "snow" in cond:
        reasons.append(f"snow={snow_in:.2f}in")
    if "thunderstorm" in cond or precip_pct >= 50.0 or precip_in >= 0.05:
        reasons.append(f"precip={precip_pct:.0f}%/{precip_in:.2f}in")
    if gust_mph >= 22.0 or wind_mph >= 15.0:
        reasons.append(f"wind={wind_mph:.1f}mph_gust={gust_mph:.1f}mph")

    return (bool(reasons), ",".join(reasons))


def compute_weather_log_odds_penalty(wx: Mapping[str, Any]) -> float:
    """Compute Stage-2 situational log-odds penalty for outdoor rain, wind, gusts, and snow."""
    if bool(wx.get("is_dome")):
        return 0.0

    def _safe_nonneg(val: Any) -> float:
        ok_v, f_v = _finite_float(val, 0.0)
        return max(0.0, f_v) if ok_v else 0.0

    wind_mph = _safe_nonneg(wx.get("wind_mph"))
    gust_mph = _safe_nonneg(
        wx.get("wind_gust_mph") if wx.get("wind_gust_mph") is not None else wx.get("gust_mph")
    )
    precip_pct = _safe_nonneg(
        wx.get("precip_pct") if wx.get("precip_pct") is not None else wx.get("precip_prob")
    )
    precip_in = _safe_nonneg(
        wx.get("precip_in") if wx.get("precip_in") is not None else wx.get("rain_in")
    )
    snow_in = _safe_nonneg(
        wx.get("snow_in") if wx.get("snow_in") is not None else wx.get("snowfall_in")
    )
    cond = str(wx.get("condition") or "").lower()

    eff_wind = max(wind_mph, gust_mph * 0.68)
    wind_pen = -0.004 * max(0.0, eff_wind - 12.0)
    rain_pen = -0.012 * max(0.0, (precip_pct - 40.0) / 30.0) - 0.04 * min(0.5, precip_in)
    snow_pen = -0.025 if (snow_in > 0.0 or "snow" in cond or "thunderstorm" in cond) else 0.0
    return round(max(-0.14, min(0.0, wind_pen + rain_pen + snow_pen)), 4)


def compute_realistic_player_share_weight(
    *,
    recent_stat_avg: float | None,
    season_stat_avg: float | None,
    snap_pct: float | None,
    role_floor_cap: float = 0.0,
) -> float:
    """Gate R3: compute realistic share weight without `0.0 or fallback` truthiness inflation.

    Explicitly separates missing values (`None`) from genuine zero production (`0.0`).
    Low-snap backups with 0.0 historical yards receive a tiny snap-scaled weight (<= 1.0
    for snap <= 10%), never an arbitrary 20.0 RB2 fallback.
    """
    for raw_v in (recent_stat_avg, season_stat_avg, snap_pct, role_floor_cap):
        if raw_v is not None:
            ok_v, _ = _finite_float(raw_v, 0.0)
            if not ok_v:
                return 0.05

    rec = None if recent_stat_avg is None else max(0.0, float(recent_stat_avg))
    szn = None if season_stat_avg is None else max(0.0, float(season_stat_avg))
    snap = max(0.0, min(100.0, float(snap_pct))) if snap_pct is not None else 0.0
    cap_val = max(0.0, float(role_floor_cap))

    if rec is not None and szn is not None:
        blended = 0.65 * rec + 0.35 * szn
    elif rec is not None:
        blended = rec
    elif szn is not None:
        blended = szn
    else:
        blended = 0.0

    if blended > 0.0:
        return round(max(blended, cap_val), 3)

    # Zero recorded volume: bound residual strictly by observed snap share.
    snap_scaled = (snap / 10.0) * 0.85
    if snap <= 10.0:
        snap_scaled = min(1.0, snap_scaled)
    return round(
        max(0.05, max(min(6.0, snap_scaled), cap_val if snap >= 25.0 else 0.0)),
        3,
    )


def check_prop_snap_floor(
    *,
    pos: str,
    side: str,
    snap_pct: float | None,
    rb_min_snap: float = 30.0,
    pass_catcher_min_snap: float = 42.0,
) -> tuple[bool, str]:
    """Gate R4: block OVER/MORE/HIGHER props for low-snap backups while permitting UNDER."""
    if snap_pct is not None:
        ok_snap, snap = _finite_float(snap_pct, 0.0)
        if not ok_snap:
            return False, "R4_NON_FINITE_INPUT(snap_pct is non-finite)"
    else:
        snap = 0.0
    ok_rb, rb_min_f = _finite_float(rb_min_snap, 30.0)
    ok_pc, pc_min_f = _finite_float(pass_catcher_min_snap, 42.0)
    if not (ok_rb and ok_pc):
        return False, "R4_NON_FINITE_INPUT(snap threshold is non-finite)"

    side_u = str(side or "").strip().upper()
    if not (side_u.startswith(("OVER", "MORE", "HIGHER")) or side_u in ("O", "YES")):
        return True, ""

    pos_u = str(pos or "").strip().upper()
    if pos_u in ("QB", "K", "DST"):
        return True, ""

    if pos_u == "RB" and snap < rb_min_f:
        return False, f"R4_LOW_SNAP_RB_OVER(snap={snap:.1f}% < {rb_min_f:.1f}%)"
    if pos_u in ("WR", "TE") and snap < pc_min_f:
        return False, f"R4_LOW_SNAP_{pos_u}_OVER(snap={snap:.1f}% < {pc_min_f:.1f}%)"
    return True, ""


def detect_backfield_committee(team_rbs_l2: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Gate R5: detect RB committee splits when RB2 approaches or exceeds RB1 workload in L2."""
    rbs = [dict(x) for x in team_rbs_l2 if str(x.get("name") or "").strip()]
    if len(rbs) < 2:
        lead = str(rbs[0].get("name")) if rbs else ""
        return {"is_committee": False, "lead_l2": lead, "reason": ""}

    def _safe_nonneg(val: Any) -> float:
        ok_v, f_v = _finite_float(val, 0.0)
        return max(0.0, f_v) if ok_v else 0.0

    def _carries_list(row: Mapping[str, Any]) -> list[float]:
        raw = row.get("carries_l2")
        if isinstance(raw, Mapping):
            return [_safe_nonneg(raw[k]) for k in sorted(raw.keys())]
        if isinstance(raw, (list, tuple)):
            return [_safe_nonneg(v) for v in raw]
        return [_safe_nonneg(raw)]

    def _align_pairs(a: Mapping[str, Any], b: Mapping[str, Any]) -> tuple[list[float], list[float]]:
        ra, rb = a.get("carries_l2"), b.get("carries_l2")
        if isinstance(ra, Mapping) and isinstance(rb, Mapping):
            all_keys = sorted(set(ra.keys()) | set(rb.keys()))
            return [_safe_nonneg(ra.get(k)) for k in all_keys], [
                _safe_nonneg(rb.get(k)) for k in all_keys
            ]
        la, lb = _carries_list(a), _carries_list(b)
        width = max(len(la), len(lb), 1)
        pad_a = [0.0] * (width - len(la)) + la
        pad_b = [0.0] * (width - len(lb)) + lb
        return pad_a, pad_b

    rb1 = next((r for r in rbs if bool(r.get("is_depth_rb1"))), rbs[0])
    rb1_cars = _carries_list(rb1)
    rb1_sum = sum(rb1_cars)

    top_l2 = max(rbs, key=lambda r: sum(_carries_list(r)))
    top_l2_name = str(top_l2.get("name"))

    others = [r for r in rbs if r is not rb1]
    max_other = max(others, key=lambda r: sum(_carries_list(r)))
    other_aligned, rb1_aligned = _align_pairs(max_other, rb1)
    other_sum = sum(other_aligned)

    out_carried_any_game = any(
        o_c > r_c for o_c, r_c in zip(other_aligned, rb1_aligned, strict=True)
    )
    ratio = (other_sum / rb1_sum) if rb1_sum > 0 else (1.0 if other_sum > 0 else 0.0)
    is_committee = bool(out_carried_any_game or (ratio >= 0.85 and other_sum >= 8.0))

    reason = ""
    if is_committee:
        reason = (
            f"R5_COMMITTEE_SPLIT({rb1.get('name')} L2={rb1_sum:.0f}car vs "
            f"{max_other.get('name')} L2={other_sum:.0f}car, ratio={ratio:.2f})"
        )
    return {
        "is_committee": is_committee,
        "lead_l2": top_l2_name,
        "depth_rb1": str(rb1.get("name")),
        "rb1_l2_carries": round(rb1_sum, 1),
        "rb2_l2_carries": round(other_sum, 1),
        "reason": reason,
    }


def compute_qb_swap_epa_haircut(
    *,
    active_qb: str,
    season_primary_qb: str,
    active_qb_share_of_team_att: float | None,
    team_base_off_epa: float,
    backup_qb_tier: str = "backup",
) -> float:
    """Gate R6: penalize offense EPA when a backup QB replaces the season starter."""
    tier_scale = {"elite_backup": 0.45, "bridge": 0.70, "backup": 1.0, "emergency": 1.25}.get(
        str(backup_qb_tier or "backup").lower(),
        1.0,
    )
    a_norm = normalize_player_name(active_qb)
    s_norm = normalize_player_name(season_primary_qb)
    if active_qb_share_of_team_att is None and a_norm and a_norm == s_norm:
        return 0.0
    ok_sh, share_raw = _finite_float(active_qb_share_of_team_att, 0.0)
    ok_epa, off_epa = _finite_float(team_base_off_epa, 0.0)
    if not (ok_sh and ok_epa):
        return round(min(-0.04, -min(0.11, 0.055 * tier_scale)), 4)

    share = max(0.0, min(1.0, share_raw))

    if not a_norm or (a_norm == s_norm and share >= 0.50):
        return 0.0
    if share >= 0.65:
        return 0.0

    missing_share = max(0.25, 1.0 - share)
    base_drop = 0.055 if off_epa <= 0.0 else min(0.095, 0.055 + 0.35 * off_epa)
    haircut = -min(0.11, base_drop * missing_share * tier_scale)
    return round(min(-0.04, haircut), 4)


def assert_zero_overlap_tickets(
    tickets: Sequence[Mapping[str, Any]],
    *,
    max_exposure: int = 1,
) -> list[str]:
    """Gate R7: detect correlated player reuse above `max_exposure` across a ticket portfolio."""
    if max_exposure < 1:
        return ["R7_INVALID_MAX_EXPOSURE: max_exposure must be >= 1"]

    player_tickets: dict[str, list[str]] = {}
    for idx, t in enumerate(tickets):
        label = str(t.get("ticket_id") or t.get("name") or f"ticket_{idx + 1}")
        raw_legs = t.get("legs") or t.get("players") or []
        seen_in_ticket: set[str] = set()
        for leg in raw_legs:
            pname = leg.get("player") if isinstance(leg, Mapping) else leg
            pn = normalize_player_name(pname)
            if not pn or pn in seen_in_ticket:
                continue
            seen_in_ticket.add(pn)
            player_tickets.setdefault(pn, []).append(label)

    violations: list[str] = []
    for pn, labels in sorted(player_tickets.items()):
        if len(labels) > max_exposure:
            violations.append(
                f"R7_TICKET_OVERLAP({pn}): appears in {len(labels)} tickets "
                f"{labels} > max_exposure={max_exposure}"
            )
    return violations


def check_extreme_model_disagreement(
    *,
    raw_model_prob: float,
    fair_market_prob: float,
    is_core_market: bool = False,
    max_core_gap: float = 0.20,
    max_prop_gap: float = 0.24,
) -> tuple[bool, str]:
    """Gate R8: quarantine extreme raw model vs market gaps instead of clamping to #1."""
    ok_raw, raw_p = _finite_float(raw_model_prob, float("nan"))
    ok_mkt, mkt_p = _finite_float(fair_market_prob, float("nan"))
    ok_cg, cg_lim = _finite_float(max_core_gap, float("nan"))
    ok_pg, pg_lim = _finite_float(max_prop_gap, float("nan"))
    if not (ok_raw and ok_mkt and ok_cg and ok_pg):
        return (
            False,
            "R8_NON_FINITE_INPUT(raw_model_prob or fair_market_prob is non-finite)",
        )
    gap = abs(raw_p - mkt_p)
    limit = cg_lim if is_core_market else pg_lim
    if gap > limit:
        return (
            False,
            f"R8_EXTREME_DISAGREEMENT(raw={raw_p:.3f} vs mkt={mkt_p:.3f}, "
            f"gap={gap:.3f}>{limit:.2f})",
        )
    return True, ""


HEAVY_JUICE_MAX_PRICE: int = -250
UNCONFIRMED_INJURY_STATUSES: frozenset[str] = frozenset(
    {"QUESTIONABLE", "DOUBTFUL", "GTD", "GAME_TIME_DECISION", "Q", "D"}
)
INACTIVE_BLOCKED_STATUSES: frozenset[str] = frozenset(
    {"OUT", "O", "IR", "INACTIVE", "SUSPENDED", "BOOK_PULLED_LIKELY_OUT"}
)


def check_book_pulled_prop_canary(
    *,
    player_name: str,
    side: str,
    expected_starter_or_core: bool,
    has_live_sharp_two_sided_prop: bool,
) -> tuple[bool, str]:
    """Gate R9 (NBA->NFL): block OVER props when sharp books pull a starter's primary prop."""
    side_u = str(side or "").strip().upper()
    if not (side_u.startswith(("OVER", "MORE", "HIGHER")) or side_u in ("O", "YES")):
        return True, ""
    if expected_starter_or_core and not has_live_sharp_two_sided_prop:
        pname = normalize_player_name(player_name) or str(player_name or "unknown")
        return False, f"R9_BOOK_PULLED_PROP_CANARY({pname}: missing sharp two-sided prop)"
    return True, ""


def check_t90m_inactive_and_heavy_juice_gate(
    *,
    minutes_to_kickoff: float | None,
    injury_status: str | None,
    side: str,
    american_odds: int | float | None,
    heavy_juice_floor: int = HEAVY_JUICE_MAX_PRICE,
) -> tuple[bool, str]:
    """Gate R10 (NBA->NFL): enforce -250 heavy-juice firewall and T-90m injury lock."""
    if american_odds is not None:
        ok_odds, odds_v = _finite_float(american_odds, 0.0)
        if not ok_odds:
            return False, "R10_NON_FINITE_ODDS(american_odds is non-finite)"
        if odds_v <= float(heavy_juice_floor):
            return (
                False,
                f"R10_HEAVY_JUICE_FIREWALL(odds={int(round(odds_v))} <= {heavy_juice_floor})",
            )

    status_u = str(injury_status or "").strip().upper()
    if status_u in INACTIVE_BLOCKED_STATUSES:
        return False, f"R10_INACTIVE_PLAYER_BLOCKED(status={status_u})"

    side_u = str(side or "").strip().upper()
    is_over = side_u.startswith(("OVER", "MORE", "HIGHER")) or side_u in ("O", "YES")
    if is_over and minutes_to_kickoff is not None:
        ok_mtk, mtk = _finite_float(minutes_to_kickoff, 999.0)
        if not ok_mtk:
            return False, "R10_NON_FINITE_INPUT(minutes_to_kickoff is non-finite)"
        if mtk <= 90.0 and status_u in UNCONFIRMED_INJURY_STATUSES:
            return (
                False,
                f"R10_UNCONFIRMED_T90M_INJURY_OVER(status={status_u}, mtk={mtk:.0f}m)",
            )
    return True, ""


_COMBO_PROP_KEYS: frozenset[str] = frozenset(
    {
        "pass_rush_yds",
        "pass_rush_yards",
        "passing_rush_yds",
        "passing_rush_yards",
        "passing_rushing_yds",
        "passing_rushing_yards",
        "pass_rushing_yds",
        "pass_rushing_yards",
        "passing_and_rushing_yards",
        "rush_rec_yds",
        "rush_rec_yards",
        "rushing_rec_yds",
        "rushing_rec_yards",
        "rush_receiving_yds",
        "rush_receiving_yards",
        "rushing_receiving_yds",
        "rushing_receiving_yards",
        "rushing_and_receiving_yards",
    }
)
_SUMMED_MEDIAN_BENCHMARKS: frozenset[str] = frozenset(
    {"summed_medians", "pinnacle_summed_medians", "naive_sum"}
)


def reject_naive_combo_median_sum(
    *,
    market: str,
    benchmark_source: str,
) -> tuple[bool, str]:
    """Gate R11: reject naive summed component medians as a combo-prop benchmark."""
    m_norm = re.sub(r"[\s_+&/\-]+", "_", str(market or "").strip().lower()).strip("_")
    is_combo = m_norm in _COMBO_PROP_KEYS or any(
        tok in m_norm
        for tok in (
            "pass_rush",
            "passing_rushing",
            "passing_rush",
            "pass_rushing",
            "rush_rec",
            "rushing_receiving",
            "rushing_rec",
            "rush_receiving",
        )
    )
    src_norm = re.sub(r"[\s\-]+", "_", str(benchmark_source or "").strip().lower()).strip("_")
    is_summed = src_norm in _SUMMED_MEDIAN_BENCHMARKS or (
        "summed_median" in src_norm or "naive_sum" in src_norm
    )
    if is_combo and is_summed:
        return False, "R11_NAIVE_COMBO_MEDIAN_SUM_FORBIDDEN"
    return True, "OK"


def check_stage5_banned_market_and_pinnacle_benchmark(
    *,
    market: str,
    side: str,
    edge: float,
    p_low_90: float,
    market_breakeven: float,
    american_odds: int | float,
    book_line: float | None = None,
    pinnacle_line: float | None = None,
    has_weather_or_injury_catalyst: bool = False,
) -> tuple[bool, str]:
    """Gate R12: enforce Stage-5 banned markets, heavy-ML cap, edge/CI gate, and Pinnacle line."""
    m_upper = str(market or "").strip().upper()
    m_norm = re.sub(r"[\s_+/\-]+", "_", m_upper).strip("_")
    side_u = str(side or "").strip().upper()

    is_1q = (
        m_upper.startswith("1Q")
        or m_norm.startswith("1Q_")
        or "_1Q_" in f"_{m_norm}_"
        or "1ST_QUARTER" in m_norm
        or "1ST QUARTER" in m_upper
        or "FIRST_QUARTER" in m_norm
    )
    is_pass_att_or_yds = bool(
        re.search(r"(?:^|_)(?:PASS|PASSING)_(?:ATT|ATTEMPTS|YDS|YARDS)(?:$|_)", m_norm)
    )
    is_fg_made = bool(
        re.search(r"(?:^|_)(?:FG_MADE|FIELD_GOALS_MADE|FIELD_GOAL_MADE)(?:$|_)", m_norm)
    )
    is_game_total = m_norm in {"TOTAL", "GAME_TOTAL", "FULL_GAME_TOTAL"}
    is_under_side = (
        side_u == "UNDER"
        or side_u.startswith(("UNDER_", "UNDER "))
        or side_u == "U"
    )
    is_uncatalyzed_total_under = (
        is_game_total and is_under_side and not has_weather_or_injury_catalyst
    )
    if is_1q or is_pass_att_or_yds or is_fg_made or is_uncatalyzed_total_under:
        return False, f"STAGE5_BANNED_MARKET:{market}"

    ok_odds, odds_v = _finite_float(american_odds, float("nan"))
    ok_edge, edge_v = _finite_float(edge, float("nan"))
    ok_plow, plow_v = _finite_float(p_low_90, float("nan"))
    ok_be, be_v = _finite_float(market_breakeven, float("nan"))
    if not (ok_odds and ok_edge and ok_plow and ok_be):
        return False, "R12_NON_FINITE_INPUT"

    is_moneyline = m_norm in {"MONEYLINE", "ML", "GAME_MONEYLINE"} or m_norm.endswith(
        ("_MONEYLINE", "_ML")
    )
    if is_moneyline and odds_v < -175.0:
        return False, "STAGE5_HEAVY_ML_BLOCKED"

    if edge_v > 0.120 + 1e-9:
        return False, "PASS_MODEL_DIVERGENCE_AUDIT"
    if edge_v < 0.035 - 1e-9:
        return False, "STAGE5_EDGE_BELOW_MIN"

    if plow_v < be_v + 0.015 - 1e-9:
        return False, "STAGE5_CREDIBLE_INTERVAL_BELOW_BREAKEVEN_MARGIN"

    is_spread = m_norm in {
        "SPREAD",
        "GAME_SPREAD",
        "1H_SPREAD",
        "FIRST_HALF_SPREAD",
        "HALF_SPREAD",
        "2H_SPREAD",
    }
    if is_spread and book_line is not None and pinnacle_line is not None:
        ok_bl, bl_v = _finite_float(book_line, float("nan"))
        ok_pl, pl_v = _finite_float(pinnacle_line, float("nan"))
        if ok_bl and ok_pl and bl_v < pl_v - 1e-6:
            return False, "R12_WORSE_THAN_PINNACLE_LINE"

    return True, "OK"


def run_empirical_football_reality_gate(
    *,
    max_parquet_week: int,
    current_week: int,
    has_live_espn_overlay: bool,
    max_overlay_week: int | None = None,
    overlay_player_rows: int | None = None,
    game_weathers: Sequence[Mapping[str, Any]] = (),
    tickets: Sequence[Mapping[str, Any]] = (),
    max_ticket_exposure: int = 1,
    strict: bool = True,
) -> dict[str, Any]:
    """Run all empirical NFL reality checks (R1, R2, R7) and raise on violations if strict."""
    violations: list[str] = []
    violations.extend(
        check_data_freshness(
            max_parquet_week,
            current_week,
            has_live_espn_overlay=has_live_espn_overlay,
            max_overlay_week=max_overlay_week,
            overlay_player_rows=overlay_player_rows,
        )
    )
    if game_weathers:
        violations.extend(check_weather_integrity(game_weathers))
    if tickets:
        violations.extend(assert_zero_overlap_tickets(tickets, max_exposure=max_ticket_exposure))

    if strict and violations:
        raise EmpiricalRealityGateError(violations)

    return {
        "passed": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
    }
