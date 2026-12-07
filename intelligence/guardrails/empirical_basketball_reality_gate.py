"""Empirical Basketball Reality Gates (NBA R1-R10) enforcing NFL <-> NBA parity.

Translates every empirical NFL safeguard (`empirical_football_reality_gate.py`) into NBA
equivalents alongside NBA-native T-30m lineup, -250 heavy-juice, and 12% edge-quarantine
protections so no prop/side error repeats across sports. Pure 7-bit ASCII.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any

from intelligence.guardrails.empirical_football_reality_gate import (
    HEAVY_JUICE_MAX_PRICE,
    _finite_float,
    assert_zero_overlap_tickets,
    check_book_pulled_prop_canary,
    check_extreme_model_disagreement,
)

NBA_STAGE5_EDGE_QUARANTINE_MAX: float = 0.120
NBA_MIN_MINUTES_OVER: float = 18.0
NBA_UNCONFIRMED_STATUSES: frozenset[str] = frozenset(
    {"QUESTIONABLE", "DOUBTFUL", "GTD", "GAME_TIME_DECISION", "Q", "D"}
)
NBA_BLOCKED_STATUSES: frozenset[str] = frozenset(
    {"OUT", "O", "INACTIVE", "G_LEAGUE_OUT", "TWO_WAY_OUT", "SUSPENDED", "BOOK_PULLED_LIKELY_OUT"}
)
_ALTITUDE_ARENAS: frozenset[str] = frozenset({"DEN", "UTA"})


def normalize_nba_player_name(raw: Any) -> str:
    """Normalize NBA player display name with accent folding and spaced initial collapsing."""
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


def check_nba_data_freshness(
    max_boxscore_age_hours: float | int | None,
    *,
    max_allowed_hours: float = 36.0,
    has_live_espn_overlay: bool = False,
) -> list[str]:
    """Gate NBA R1: verify NBA boxscore/rotation logs are current ahead of tipoff."""
    ok_age, age_h = _finite_float(max_boxscore_age_hours, float("nan"))
    ok_lim, lim_h = _finite_float(max_allowed_hours, 36.0)
    if not (ok_age and ok_lim) or age_h < 0.0:
        return ["NBA_R1_NON_FINITE_AGE: boxscore age must be finite and >= 0"]
    if age_h > lim_h and not has_live_espn_overlay:
        return [
            f"NBA_R1_STALE_LOGS: latest NBA log is {age_h:.1f}h old (> {lim_h:.1f}h) "
            "without live overlay"
        ]
    return []


def compute_nba_situational_fatigue_penalty(ctx: Mapping[str, Any]) -> float:
    """Gate NBA R2: bounded log-odds penalty/boost for B2B, 3-in-4, altitude, and rest."""
    def _safe_nonneg(val: Any) -> float:
        ok_v, fv = _finite_float(val, 0.0)
        return max(0.0, fv) if ok_v else 0.0

    pen = 0.0
    if bool(ctx.get("is_b2b")):
        pen -= 0.035
    if bool(ctx.get("is_3_in_4")):
        pen -= 0.020
    home_tm = str(ctx.get("home_team") or "").strip().upper()
    alt_venue = home_tm in _ALTITUDE_ARENAS or bool(ctx.get("is_altitude"))
    if bool(ctx.get("is_road_team")) and alt_venue:
        pen -= 0.020
    rest_diff = _safe_nonneg(ctx.get("team_rest_days")) - _safe_nonneg(ctx.get("opp_rest_days"))
    pen += max(-0.025, min(0.025, rest_diff * 0.012))
    return round(max(-0.12, min(0.03, pen)), 4)


def compute_nba_realistic_usage_weight(
    *,
    recent_stat_avg: float | None,
    season_stat_avg: float | None,
    minutes_avg: float | None,
    role_floor_cap: float = 0.0,
) -> float:
    """Gate NBA R3: separate missing data from genuine 0.0 volume; require >= 18m for cap."""
    for raw_v in (recent_stat_avg, season_stat_avg, minutes_avg, role_floor_cap):
        if raw_v is not None:
            ok_v, _ = _finite_float(raw_v, 0.0)
            if not ok_v:
                return 0.05

    rec = None if recent_stat_avg is None else max(0.0, float(recent_stat_avg))
    szn = None if season_stat_avg is None else max(0.0, float(season_stat_avg))
    mins = max(0.0, min(48.0, float(minutes_avg))) if minutes_avg is not None else 0.0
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
        return round(max(blended, cap_val if mins >= NBA_MIN_MINUTES_OVER else 0.0), 3)

    min_scaled = (mins / 10.0) * 0.85
    if mins <= 8.0:
        min_scaled = min(0.75, min_scaled)
    floor = cap_val if mins >= NBA_MIN_MINUTES_OVER else 0.0
    return round(max(0.05, max(min(5.0, min_scaled), floor)), 3)


def check_nba_minutes_floor(
    *,
    side: str,
    minutes_avg: float | None,
    min_minutes: float = NBA_MIN_MINUTES_OVER,
) -> tuple[bool, str]:
    """Gate NBA R4: block OVER/MORE/HIGHER props for low-minute bench roles while allowing UNDER."""
    if minutes_avg is not None:
        ok_m, mins = _finite_float(minutes_avg, 0.0)
        if not ok_m:
            return False, "NBA_R4_NON_FINITE_INPUT(minutes_avg is non-finite)"
    else:
        mins = 0.0
    ok_lim, lim_m = _finite_float(min_minutes, NBA_MIN_MINUTES_OVER)
    if not ok_lim:
        return False, "NBA_R4_NON_FINITE_INPUT(min_minutes is non-finite)"

    side_u = str(side or "").strip().upper()
    if not (side_u.startswith(("OVER", "MORE", "HIGHER")) or side_u in ("O", "YES")):
        return True, ""
    if mins < lim_m:
        return False, f"NBA_R4_LOW_MINUTES_OVER(mins={mins:.1f} < {lim_m:.1f})"
    return True, ""


def detect_nba_rotation_committee(pos_group_l2: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Gate NBA R5: detect center/wing rotation committee splits via aligned L2 minutes."""
    players = [dict(x) for x in pos_group_l2 if str(x.get("name") or "").strip()]
    if len(players) < 2:
        lead = str(players[0].get("name")) if players else ""
        return {"is_committee": False, "lead_l2": lead, "reason": ""}

    def _safe_nonneg(val: Any) -> float:
        ok_v, fv = _finite_float(val, 0.0)
        return max(0.0, fv) if ok_v else 0.0

    def _mins_list(row: Mapping[str, Any]) -> list[float]:
        raw = row.get("minutes_l2")
        if isinstance(raw, Mapping):
            return [_safe_nonneg(raw[k]) for k in sorted(raw.keys())]
        if isinstance(raw, (list, tuple)):
            return [_safe_nonneg(v) for v in raw]
        return [_safe_nonneg(raw)]

    def _align(a: Mapping[str, Any], b: Mapping[str, Any]) -> tuple[list[float], list[float]]:
        ra, rb = a.get("minutes_l2"), b.get("minutes_l2")
        if isinstance(ra, Mapping) and isinstance(rb, Mapping):
            keys = sorted(set(ra.keys()) | set(rb.keys()))
            return [_safe_nonneg(ra.get(k)) for k in keys], [_safe_nonneg(rb.get(k)) for k in keys]
        la, lb = _mins_list(a), _mins_list(b)
        width = max(len(la), len(lb), 1)
        return [0.0] * (width - len(la)) + la, [0.0] * (width - len(lb)) + lb

    starter = next((r for r in players if bool(r.get("is_starter"))), players[0])
    starter_sum = sum(_mins_list(starter))
    top_l2 = max(players, key=lambda r: sum(_mins_list(r)))
    others = [r for r in players if r is not starter]
    max_other = max(others, key=lambda r: sum(_mins_list(r)))
    other_al, starter_al = _align(max_other, starter)
    other_sum = sum(other_al)

    out_min_any = any(o_m > s_m for o_m, s_m in zip(other_al, starter_al, strict=True))
    ratio = (other_sum / starter_sum) if starter_sum > 0 else (1.0 if other_sum > 0 else 0.0)
    is_comm = bool(out_min_any or (ratio >= 0.85 and other_sum >= 24.0))
    reason = ""
    if is_comm:
        reason = (
            f"NBA_R5_ROTATION_COMMITTEE({starter.get('name')} L2={starter_sum:.0f}m vs "
            f"{max_other.get('name')} L2={other_sum:.0f}m, ratio={ratio:.2f})"
        )
    return {
        "is_committee": is_comm,
        "lead_l2": str(top_l2.get("name")),
        "starter": str(starter.get("name")),
        "starter_l2_minutes": round(starter_sum, 1),
        "backup_l2_minutes": round(other_sum, 1),
        "reason": reason,
    }


def compute_nba_creator_out_ortg_haircut(
    *,
    active_pg: str,
    primary_creator: str,
    active_ast_share: float | None,
    team_base_ortg_delta: float = 0.0,
) -> float:
    """Gate NBA R6: downgrade team efficiency when primary NBA ball-handler/creator sits."""
    if not primary_creator or normalize_nba_player_name(active_pg) == normalize_nba_player_name(
        primary_creator
    ):
        return 0.0
    ok_sh, sh_raw = _finite_float(active_ast_share, float("nan"))
    ok_base, base_raw = _finite_float(team_base_ortg_delta, 0.0)
    if not ok_sh or not ok_base:
        return -0.055
    share = max(0.0, min(1.0, sh_raw))
    if share >= 0.65:
        return 0.0
    drop_frac = min(1.0, (0.65 - share) / 0.55)
    haircut = -0.025 - 0.050 * drop_frac
    if base_raw > 0.0:
        haircut -= min(0.015, base_raw * 0.25)
    return round(max(-0.085, min(0.0, haircut)), 4)


def check_nba_extreme_model_disagreement(
    *,
    raw_model_prob: float,
    fair_market_prob: float,
    max_edge_gap: float = NBA_STAGE5_EDGE_QUARANTINE_MAX,
) -> tuple[bool, str]:
    """Gate NBA R8: quarantine any NBA edge > 12% matching `STAGE5_EDGE_QUARANTINE_MAX`."""
    return check_extreme_model_disagreement(
        raw_model_prob=raw_model_prob,
        fair_market_prob=fair_market_prob,
        is_core_market=True,
        max_core_gap=max_edge_gap,
        max_prop_gap=max_edge_gap,
    )


def check_nba_t30m_lineup_and_heavy_juice_gate(
    *,
    minutes_to_tipoff: float | None,
    injury_status: str | None,
    side: str,
    american_odds: int | float | None,
    t30_starting5_confirmed: bool | None = None,
    heavy_juice_floor: int = HEAVY_JUICE_MAX_PRICE,
) -> tuple[bool, str]:
    """Gate NBA R10: enforce -250 heavy-juice firewall, injury block, and T-30m starter check."""
    if american_odds is not None:
        ok_odds, odds_v = _finite_float(american_odds, 0.0)
        if not ok_odds:
            return False, "NBA_R10_NON_FINITE_ODDS(american_odds is non-finite)"
        if odds_v <= float(heavy_juice_floor):
            return (
                False,
                f"NBA_R10_HEAVY_JUICE_FIREWALL(odds={int(round(odds_v))} <= {heavy_juice_floor})",
            )

    status_u = str(injury_status or "").strip().upper()
    if status_u in NBA_BLOCKED_STATUSES:
        return False, f"NBA_R10_INACTIVE_PLAYER_BLOCKED(status={status_u})"

    side_u = str(side or "").strip().upper()
    is_over = side_u.startswith(("OVER", "MORE", "HIGHER")) or side_u in ("O", "YES")
    if is_over and minutes_to_tipoff is not None:
        ok_mtt, mtt = _finite_float(minutes_to_tipoff, 999.0)
        if not ok_mtt:
            return False, "NBA_R10_NON_FINITE_INPUT(minutes_to_tipoff is non-finite)"
        if mtt <= 30.0:
            if t30_starting5_confirmed is False:
                return False, "NBA_R10_T30M_STARTER_UNCONFIRMED_OVER"
            if status_u in NBA_UNCONFIRMED_STATUSES:
                return (
                    False,
                    f"NBA_R10_UNCONFIRMED_T30M_INJURY_OVER(status={status_u}, mtt={mtt:.0f}m)",
                )
    return True, ""


__all__ = [
    "HEAVY_JUICE_MAX_PRICE",
    "NBA_MIN_MINUTES_OVER",
    "NBA_STAGE5_EDGE_QUARANTINE_MAX",
    "assert_zero_overlap_tickets",
    "check_book_pulled_prop_canary",
    "check_nba_data_freshness",
    "check_nba_extreme_model_disagreement",
    "check_nba_minutes_floor",
    "check_nba_t30m_lineup_and_heavy_juice_gate",
    "compute_nba_creator_out_ortg_haircut",
    "compute_nba_realistic_usage_weight",
    "compute_nba_situational_fatigue_penalty",
    "detect_nba_rotation_committee",
    "normalize_nba_player_name",
]
