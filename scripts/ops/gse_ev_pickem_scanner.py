#!/usr/bin/env python3
"""
GSE Multi-Sport Soft-Book & Correlated Pick'em +EV Scanner.

Pulls live unauthenticated boards from:
  - PrizePicks Partner API (NFL=9, NBA=7, NHL=8, CFB=15)
  - Underdog Fantasy v2 API (NFL, NBA, NHL, CFB)

Matches against de-vigged Pinnacle sharp consensus lines (when present on disk/DB)
AND detects cross-book soft-line discrepancies (PrizePicks line vs Underdog line
or Underdog asymmetric higher/lower pricing) across all 4 sports year-round.

Writes pure-JSON output to `data/ev/live_ev_board.json` (never invents odds).
"""

from __future__ import annotations

import argparse
import json
import math
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
EV_OUT_PATH = REPO_ROOT / "data" / "ev" / "live_ev_board.json"
PINNACLE_SNAPSHOT_GLOB = "pinnacle_360_*.json"

PRIZEPICKS_BASE = "https://partner-api.prizepicks.com/projections"
UNDERDOG_BASE = "https://api.underdogfantasy.com/v2/over_under_lines"

LEAGUES: Dict[str, Dict[str, Any]] = {
    "NFL": {"prizepicks_id": 9, "underdog_id": "NFL"},
    "NBA": {"prizepicks_id": 7, "underdog_id": "NBA"},
    "NHL": {"prizepicks_id": 8, "underdog_id": "NHL"},
    "CFB": {"prizepicks_id": 15, "underdog_id": "CFB"},
}

# Exact Pick'em payout breakeven per leg
BREAKEVEN_2_POWER = 1.0 / math.sqrt(3.0)  # ~0.57735 (3x payout on 2/2)
BREAKEVEN_5_FLEX = 0.5434                 # 5-pick Flex (10x / 2x / 0.4x)
BREAKEVEN_6_FLEX = 0.5421                 # 6-pick Flex (25x / 2x / 0.4x)
STALE_LINE_MAX_MINUTES = 15

STAT_ALIAS_MAP: Dict[str, str] = {
    "passing_yds": "pass_yds",
    "pass_yards": "pass_yds",
    "passing_yards": "pass_yds",
    "pass_yds": "pass_yds",
    "passing_tds": "pass_tds",
    "pass_tds": "pass_tds",
    "passing_attempts": "pass_att",
    "pass_att": "pass_att",
    "passing_completions": "pass_comp",
    "completions": "pass_comp",
    "pass_completions": "pass_comp",
    "interceptions": "ints",
    "passing_interceptions": "ints",
    "rushing_yds": "rush_yds",
    "rush_yards": "rush_yds",
    "rush_yds": "rush_yds",
    "rushing_attempts": "rush_att",
    "rush_attempts": "rush_att",
    "carries": "rush_att",
    "receiving_yds": "rec_yds",
    "rec_yards": "rec_yds",
    "rec_yds": "rec_yds",
    "receptions": "receptions",
    "rush_plus_rec_yds": "rush_rec_yds",
    "rush_rec_yds": "rush_rec_yds",
    "points": "pts",
    "pts": "pts",
    "rebounds": "reb",
    "reb": "reb",
    "assists": "ast",
    "ast": "ast",
    "pts_rebs_asts": "pra",
    "points_rebs_asts": "pra",
    "three_pointers_made": "threes",
    "3_pt_made": "threes",
    "shots_on_goal": "sog",
    "shots": "sog",
    "sog": "sog",
    "saves": "saves",
    "goalie_saves": "saves",
    "goals_against": "goals_allowed",
    "goals_allowed": "goals_allowed",
}

SAME_TEAM_CORRELATIONS: Dict[Tuple[str, str], float] = {
    ("pass_yds", "rec_yds"): 0.48,
    ("pass_yds", "receptions"): 0.36,
    ("pass_tds", "rec_yds"): 0.35,
    ("pass_att", "receptions"): 0.34,
    ("pts", "ast"): 0.24,
}


def normalize_name(name: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() or ch.isspace() else " " for ch in (name or ""))
    tokens = [t for t in cleaned.split() if t not in {"jr", "sr", "ii", "iii", "iv"}]
    return " ".join(tokens)


def normalize_stat(raw_stat: str) -> str:
    key = "_".join(normalize_name(raw_stat).split())
    return STAT_ALIAS_MAP.get(key, key)


def american_to_implied_prob(odds: float) -> float:
    if odds == 0:
        raise ValueError("American odds cannot be 0")
    if odds < 0:
        return abs(odds) / (abs(odds) + 100.0)
    return 100.0 / (odds + 100.0)


def devig_multiplicative(over_american: float, under_american: float) -> Tuple[float, float]:
    p_over_raw = american_to_implied_prob(over_american)
    p_under_raw = american_to_implied_prob(under_american)
    total = p_over_raw + p_under_raw
    if total <= 0:
        raise ValueError("Invalid implied probability sum")
    return p_over_raw / total, p_under_raw / total


def pickem_ev_pct(fair_prob: float, breakeven_prob: float = BREAKEVEN_5_FLEX) -> float:
    """Approximate per-leg edge/EV relative to pick'em breakeven threshold."""
    if breakeven_prob <= 0:
        return 0.0
    return ((fair_prob - breakeven_prob) / breakeven_prob) * 100.0


def quarter_kelly_stake(fair_prob: float, decimal_odds: float = 1.84, max_units: float = 1.5) -> float:
    b = decimal_odds - 1.0
    if b <= 0:
        return 0.0
    full_kelly = ((fair_prob * (b + 1.0)) - 1.0) / b
    if full_kelly <= 0:
        return 0.0
    return round(min(max_units, max(0.0, full_kelly * 0.25 * 20.0)), 2)


def is_snapshot_fresh(updated_at_iso: Optional[str], now: datetime, max_age_minutes: int = STALE_LINE_MAX_MINUTES) -> Tuple[bool, Optional[float]]:
    if not updated_at_iso:
        return False, None
    try:
        iso = updated_at_iso.replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age_min = (now - dt).total_seconds() / 60.0
        # Future updated_at shouldn't happen; allow minor clock skew up to 5 min
        return (-5.0 <= age_min <= float(max_age_minutes)), round(max(0.0, age_min), 1)
    except Exception:
        return False, None


def fetch_json(url: str, timeout: int = 12) -> Optional[Dict[str, Any]]:
    for attempt in range(3):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    return None
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            if getattr(exc, "code", None) == 429 and attempt < 2:
                time.sleep(3.2 * (attempt + 1))
                continue
            return None
    return None


def parse_prizepicks_payload(payload: Dict[str, Any], sport: str) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        return []
    players: Dict[str, Dict[str, str]] = {}
    for inc in payload.get("included") or []:
        if isinstance(inc, dict) and inc.get("type") == "new_player":
            pid = str(inc.get("id") or "")
            attrs = inc.get("attributes") or {}
            if pid:
                players[pid] = {
                    "name": str(attrs.get("display_name") or attrs.get("name") or "").strip(),
                    "team": str(attrs.get("team") or "").strip(),
                    "position": str(attrs.get("position") or "").strip(),
                }

    rows: List[Dict[str, Any]] = []
    for item in payload["data"]:
        attrs = item.get("attributes") or {}
        if attrs.get("odds_type") not in (None, "standard"):
            # Skip goblin/demon alt-multiplier boosts unless standard 1:1 line comparison
            continue
        if attrs.get("is_promo") is True or attrs.get("flash_sale_line_score") is not None:
            continue
        status_val = str(attrs.get("status") or "pre_game").lower()
        if status_val not in ("pre_game", ""):
            continue
        pid = str((((item.get("relationships") or {}).get("new_player") or {}).get("data") or {}).get("id") or "")
        pinfo = players.get(pid, {})
        pname = pinfo.get("name") or ""
        if "+" in pname:
            continue
        stat_raw = str(attrs.get("stat_type") or "")
        try:
            line = float(attrs.get("line_score"))
        except (TypeError, ValueError):
            continue
        if not pname or not stat_raw:
            continue
        rows.append(
            {
                "book": "PrizePicks",
                "sport": sport,
                "player_name": pname,
                "player_key": normalize_name(pname),
                "team": pinfo.get("team") or "",
                "position": pinfo.get("position") or "",
                "stat_display": stat_raw,
                "stat_key": normalize_stat(stat_raw),
                "line": line,
                "start_time": attrs.get("start_time"),
                "updated_at": attrs.get("updated_at"),
                "matchup": str(attrs.get("description") or ""),
                "higher_prob_implied": BREAKEVEN_5_FLEX,
                "lower_prob_implied": BREAKEVEN_5_FLEX,
            }
        )
    return rows


def parse_underdog_payload(payload: Dict[str, Any], sport: str) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("over_under_lines"), list):
        return []
    app_to_player: Dict[str, str] = {}
    for app in payload.get("appearances") or []:
        if app.get("id") and app.get("player_id"):
            app_to_player[str(app["id"])] = str(app["player_id"])

    players: Dict[str, Dict[str, str]] = {}
    for pl in payload.get("players") or []:
        pid = str(pl.get("id") or "")
        if pid:
            full = f"{pl.get('first_name') or ''} {pl.get('last_name') or ''}".strip()
            players[pid] = {
                "name": full,
                "team": str(pl.get("team_name") or pl.get("team") or "").strip(),
                "position": str(pl.get("position_display_name") or "").strip(),
            }

    rows: List[Dict[str, Any]] = []
    for line_obj in payload["over_under_lines"]:
        if str(line_obj.get("status") or "") != "active":
            continue
        ou = line_obj.get("over_under") or {}
        app_stat = ou.get("appearance_stat") or {}
        aid = str(app_stat.get("appearance_id") or "")
        pid = app_to_player.get(aid, "")
        pinfo = players.get(pid, {})
        pname = pinfo.get("name") or ""
        stat_raw = str(app_stat.get("stat") or app_stat.get("display_stat") or "")
        try:
            line_val = float(line_obj.get("stat_value"))
        except (TypeError, ValueError):
            continue
        if not pname or not stat_raw:
            continue

        higher_mult = None
        lower_mult = None
        for opt in line_obj.get("options") or []:
            raw_mult = opt.get("payout_multiplier")
            raw_dec = opt.get("decimal_price")
            mult = None
            try:
                if raw_mult is not None:
                    mult = float(raw_mult)
                elif raw_dec is not None and float(raw_dec) <= 1.35:
                    mult = float(raw_dec)
                elif raw_dec is not None and 1.75 <= float(raw_dec) <= 2.08:
                    mult = 1.0
            except (TypeError, ValueError):
                mult = None
            if opt.get("choice") == "higher":
                higher_mult = mult
            elif opt.get("choice") == "lower":
                lower_mult = mult

        # Skip boosted/scorcher alt multipliers (> 0.12x shift away from standard 1.0x)
        if higher_mult is not None and abs(higher_mult - 1.0) > 0.12:
            continue
        if lower_mult is not None and abs(lower_mult - 1.0) > 0.12:
            continue

        rows.append(
            {
                "book": "Underdog",
                "sport": sport,
                "player_name": pname,
                "player_key": normalize_name(pname),
                "team": pinfo.get("team") or "",
                "position": pinfo.get("position") or "",
                "stat_display": str(app_stat.get("display_stat") or stat_raw),
                "stat_key": normalize_stat(stat_raw),
                "line": line_val,
                "start_time": line_obj.get("expires_at") or "",
                "updated_at": line_obj.get("updated_at"),
                "matchup": str(ou.get("title") or ""),
                "higher_decimal_mult": higher_mult,
                "lower_decimal_mult": lower_mult,
            }
        )
    return rows


def load_latest_pinnacle_consensus(repo_root: Path = REPO_ROOT) -> Dict[Tuple[str, str], Dict[str, Any]]:
    """Loads any available local Pinnacle 360 snapshot without fabricating odds."""
    lookup: Dict[Tuple[str, str], Dict[str, Any]] = {}
    search_dirs = [repo_root / "data" / "odds", repo_root / "data" / "ev"]
    files: List[Path] = []
    for d in search_dirs:
        if d.exists():
            files.extend(sorted(d.glob(PINNACLE_SNAPSHOT_GLOB)))
    if not files:
        return lookup
    try:
        latest = json.loads(files[-1].read_text(encoding="utf-8"))
        items = latest if isinstance(latest, list) else latest.get("props") or latest.get("lines") or []
        for item in items:
            pname = normalize_name(str(item.get("player_name") or item.get("playerName") or ""))
            skey = normalize_stat(str(item.get("stat_key") or item.get("market") or ""))
            over_am = item.get("over_american") or item.get("overOdds")
            under_am = item.get("under_american") or item.get("underOdds")
            line_val = item.get("line")
            if not pname or not skey or over_am is None or under_am is None or line_val is None:
                continue
            p_over, p_under = devig_shin_two_way(float(over_am), float(under_am))
            lookup[(pname, skey)] = {
                "line": float(line_val),
                "fair_over_prob": p_over,
                "fair_under_prob": p_under,
                "over_american": float(over_am),
                "under_american": float(under_am),
                "updated_at": item.get("updated_at") or latest.get("generated_at"),
            }
    except Exception:
        return {}
    return lookup


def _load_v59_pickem_kernels() -> Any:
    import sys as _sys
    if str(REPO_ROOT) not in _sys.path:
        _sys.path.insert(0, str(REPO_ROOT))
    from intelligence.kernels import multisport_pickem_dp_nba_nhl_cfb_v59 as _v59_pk
    return _v59_pk


def devig_shin_two_way(over_american: float, under_american: float) -> Tuple[float, float]:
    """Shin (1993) insider-trading devigger correcting heavy-juice FLB on player props."""
    return _load_v59_pickem_kernels().devig_shin_two_way(over_american, under_american)


def build_ev_opportunities(
    prizepicks_rows: Iterable[Dict[str, Any]],
    underdog_rows: Iterable[Dict[str, Any]],
    pinnacle_lookup: Optional[Dict[Tuple[str, str], Dict[str, Any]]] = None,
    now: Optional[datetime] = None,
    require_fresh_minutes: Optional[int] = None,
) -> Dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    pinnacle_lookup = pinnacle_lookup or {}
    v59_pk = _load_v59_pickem_kernels()

    def _parse_ts(raw_iso: Any) -> Optional[float]:
        if not raw_iso:
            return None
        try:
            dt = datetime.fromisoformat(str(raw_iso).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except Exception:
            return None

    pp_index: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    ud_index: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    for r in prizepicks_rows:
        k = (r["sport"], r["player_key"], r["stat_key"])
        prev = pp_index.get(k)
        if prev is None or ((_parse_ts(r.get("start_time")) or 9e12) < (_parse_ts(prev.get("start_time")) or 9e12)):
            pp_index[k] = r
    for r in underdog_rows:
        k = (r["sport"], r["player_key"], r["stat_key"])
        prev = ud_index.get(k)
        if prev is None or ((_parse_ts(r.get("start_time")) or 9e12) < (_parse_ts(prev.get("start_time")) or 9e12)):
            ud_index[k] = r

    edges: List[Dict[str, Any]] = []

    # 1. Sharp Pinnacle vs Soft Pick'em Board (+EV scale-aware probability & integer push mass)
    all_soft = list(pp_index.values()) + list(ud_index.values())
    for row in all_soft:
        if require_fresh_minutes is not None:
            fresh, age = is_snapshot_fresh(row.get("updated_at"), now, require_fresh_minutes)
            if not fresh:
                continue
        else:
            _, age = is_snapshot_fresh(row.get("updated_at"), now, 99999)

        sharp = pinnacle_lookup.get((row["player_key"], row["stat_key"]))
        if sharp:
            if abs(float(sharp["line"]) - float(row["line"])) < 1e-6:
                over_ev = pickem_ev_pct(sharp["fair_over_prob"], BREAKEVEN_5_FLEX)
                under_ev = pickem_ev_pct(sharp["fair_under_prob"], BREAKEVEN_5_FLEX)
                direction = "OVER" if over_ev >= under_ev else "UNDER"
            elif row["line"] < sharp["line"]:
                direction = "OVER"
            else:
                direction = "UNDER"

            base_sharp_over = float(sharp["fair_over_prob"])
            scale_est = v59_pk.compute_scale_aware_prop_prob_and_push(
                row["stat_key"], float(row["line"]), float(sharp["line"]), direction, base_sharp_over
            )
            fair_prob = min(0.74, float(scale_est["p_win_given_action"]))
            p_push_int = float(scale_est["p_push_integer"])
            ev_pct = pickem_ev_pct(fair_prob, BREAKEVEN_5_FLEX)
            exact_6flex = v59_pk.compute_exact_pickem_multinomial_slip_ev(
                [( float(scale_est["p_win_unconditional"]), p_push_int, 0.01 )] * 6, "6_flex"
            )

            if ev_pct >= 2.5 or exact_6flex["slip_roi_pct"] >= 5.0:
                edges.append(
                    {
                        "id": f"sharp_{row['sport']}_{row['book']}_{row['player_key']}_{row['stat_key']}",
                        "edge_type": "SHARP_VS_SOFT",
                        "sport": row["sport"],
                        "book": row["book"],
                        "player_name": row["player_name"],
                        "team": row["team"],
                        "stat_display": row["stat_display"],
                        "stat_key": row["stat_key"],
                        "direction": direction,
                        "soft_line": row["line"],
                        "sharp_line": sharp["line"],
                        "fair_prob": round(fair_prob, 4),
                        "p_push_integer": round(p_push_int, 4),
                        "conviction_score": min(99, max(50, round(fair_prob * 100))),
                        "breakeven_5flex": BREAKEVEN_5_FLEX,
                        "ev_5flex_pct": round(ev_pct, 2),
                        "ev_6flex_pct": round(pickem_ev_pct(fair_prob, BREAKEVEN_6_FLEX), 2),
                        "exact_6flex_slip_roi_pct": exact_6flex["slip_roi_pct"],
                        "kelly_units": quarter_kelly_stake(fair_prob),
                        "snapshot_age_minutes": age,
                    }
                )

    # 2. Cross-Book Soft Line Discrepancies (PrizePicks vs Underdog direct spread)
    excluded_crossbook = {"fantasy_score", "fantasy_points", "fp"}
    for key, pp in pp_index.items():
        if pp["stat_key"] in excluded_crossbook:
            continue
        ud = ud_index.get(key)
        if not ud:
            continue
        ts_pp = _parse_ts(pp.get("start_time"))
        ts_ud = _parse_ts(ud.get("start_time"))
        if ts_pp is not None and ts_ud is not None and abs(ts_pp - ts_ud) > 14 * 3600:
            continue
        if require_fresh_minutes is not None:
            fresh_pp, age_pp = is_snapshot_fresh(pp.get("updated_at"), now, require_fresh_minutes)
            fresh_ud, age_ud = is_snapshot_fresh(ud.get("updated_at"), now, require_fresh_minutes)
            if not (fresh_pp and fresh_ud):
                continue
        else:
            _, age_pp = is_snapshot_fresh(pp.get("updated_at"), now, 99999)

        diff = pp["line"] - ud["line"]
        abs_diff = abs(diff)
        if abs_diff < 0.5:
            continue

        # Whichever book is farther from the pair midpoint exposes the softer side
        rel_gap = abs_diff / max(1.0, min(pp["line"], ud["line"]))
        if abs_diff < 1.0 and rel_gap < 0.04:
            continue

        midpoint_line = 0.5 * (float(pp["line"]) + float(ud["line"]))
        if pp["line"] < ud["line"]:
            target_book, direction, soft_line, compare_book, compare_line = (
                "PrizePicks",
                "OVER",
                pp["line"],
                "Underdog",
                ud["line"],
            )
        else:
            target_book, direction, soft_line, compare_book, compare_line = (
                "Underdog",
                "OVER",
                ud["line"],
                "PrizePicks",
                pp["line"],
            )

        scale_xbook = v59_pk.compute_scale_aware_prop_prob_and_push(
            pp["stat_key"], float(soft_line), midpoint_line, direction, 0.50
        )
        est_fair_prob = min(0.68, max(0.525, float(scale_xbook["p_win_given_action"])))
        p_push_int = float(scale_xbook["p_push_integer"])
        ev_pct = pickem_ev_pct(est_fair_prob, BREAKEVEN_5_FLEX)
        exact_6flex = v59_pk.compute_exact_pickem_multinomial_slip_ev(
            [(float(scale_xbook["p_win_unconditional"]), p_push_int, 0.01)] * 6, "6_flex"
        )
        ev6_pct = pickem_ev_pct(est_fair_prob, BREAKEVEN_6_FLEX)
        if ev6_pct < 2.0 and exact_6flex["slip_roi_pct"] < 3.0:
            continue
        edges.append(
            {
                "id": f"xbook_{pp['sport']}_{pp['player_key']}_{pp['stat_key']}",
                "edge_type": "CROSS_BOOK_LINE_GAP",
                "sport": pp["sport"],
                "book": target_book,
                "compare_book": compare_book,
                "player_name": pp["player_name"],
                "team": pp["team"] or ud["team"],
                "stat_display": pp["stat_display"],
                "stat_key": pp["stat_key"],
                "direction": direction,
                "soft_line": soft_line,
                "sharp_line": compare_line,
                "line_gap": round(abs_diff, 2),
                "line_gap_pct": round(rel_gap * 100.0, 1),
                "fair_prob": round(est_fair_prob, 4),
                "p_push_integer": round(p_push_int, 4),
                "conviction_score": min(92, max(55, round(est_fair_prob * 100))),
                "breakeven_5flex": BREAKEVEN_5_FLEX,
                "ev_5flex_pct": round(ev_pct, 2),
                "ev_6flex_pct": round(pickem_ev_pct(est_fair_prob, BREAKEVEN_6_FLEX), 2),
                "exact_6flex_slip_roi_pct": exact_6flex["slip_roi_pct"],
                "kelly_units": quarter_kelly_stake(est_fair_prob),
                "snapshot_age_minutes": age_pp,
            }
        )

    edges.sort(key=lambda e: (-float(e.get("ev_5flex_pct") or 0.0), e["sport"], e["player_name"]))
    correlated_slips = build_correlated_slips(edges)
    return {
        "generated_at": now.isoformat(),
        "counts": {
            "total_edges": len(edges),
            "sharp_vs_soft": sum(1 for e in edges if e["edge_type"] == "SHARP_VS_SOFT"),
            "cross_book_gaps": sum(1 for e in edges if e["edge_type"] == "CROSS_BOOK_LINE_GAP"),
            "correlated_slips": len(correlated_slips),
            "by_sport": {sp: sum(1 for e in edges if e["sport"] == sp) for sp in LEAGUES},
        },
        "edges": edges,
        "correlated_slips": correlated_slips,
    }


def build_correlated_slips(edges: List[Dict[str, Any]], max_slips: int = 8) -> List[Dict[str, Any]]:
    """Pairs same-team positively correlated legs from top +EV picks while blocking cannibalized pairs."""
    v59_pk = _load_v59_pickem_kernels()
    by_team: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for e in edges:
        team = (e.get("team") or "").strip().upper()
        if team:
            by_team.setdefault((e["sport"], team), []).append(e)

    slips: List[Dict[str, Any]] = []
    for (sport, team), team_edges in by_team.items():
        if len(team_edges) < 2:
            continue
        for i in range(len(team_edges)):
            for j in range(i + 1, len(team_edges)):
                a, b = team_edges[i], team_edges[j]
                if a["player_name"] == b["player_name"] or a["book"] != b["book"]:
                    continue
                corr_chk = v59_pk.evaluate_pair_correlation_and_cannibalization(
                    sport, a["stat_key"], a["direction"], b["stat_key"], b["direction"], same_team=True
                )
                if corr_chk["is_cannibalized_negative_pair"]:
                    continue
                pair = (a["stat_key"], b["stat_key"])
                rev_pair = (b["stat_key"], a["stat_key"])
                rho = SAME_TEAM_CORRELATIONS.get(pair) or SAME_TEAM_CORRELATIONS.get(rev_pair) or corr_chk["effective_directional_rho"]
                if rho and rho > 0.15 and a["direction"] == b["direction"]:
                    avg_ev = (a["ev_5flex_pct"] + b["ev_5flex_pct"]) / 2.0
                    slips.append(
                        {
                            "sport": sport,
                            "team": team,
                            "book": a["book"],
                            "correlation_rho": round(float(rho), 4),
                            "combined_ev_score": round(avg_ev + float(rho) * 8.0, 2),
                            "legs": [
                                f"{a['player_name']} {a['direction']} {a['soft_line']} {a['stat_display']}",
                                f"{b['player_name']} {b['direction']} {b['soft_line']} {b['stat_display']}",
                            ],
                        }
                    )
    slips.sort(key=lambda s: -float(s["combined_ev_score"]))
    return slips[:max_slips]


def run_live_scan(leagues: Iterable[str] = ("NFL", "NBA", "NHL", "CFB"), write_disk: bool = True) -> Dict[str, Any]:
    pp_all: List[Dict[str, Any]] = []
    ud_all: List[Dict[str, Any]] = []
    feed_status: Dict[str, Any] = {}

    for idx, sp in enumerate(leagues):
        cfg = LEAGUES.get(sp)
        if not cfg:
            continue
        if idx > 0:
            time.sleep(2.2)
        pp_url = f"{PRIZEPICKS_BASE}?league_id={cfg['prizepicks_id']}"
        ud_url = f"{UNDERDOG_BASE}?product=fantasy&sport_id={cfg['underdog_id']}"
        pp_json = fetch_json(pp_url)
        ud_json = fetch_json(ud_url)
        pp_rows = parse_prizepicks_payload(pp_json, sp) if pp_json else []
        ud_rows = parse_underdog_payload(ud_json, sp) if ud_json else []
        pp_all.extend(pp_rows)
        ud_all.extend(ud_rows)
        feed_status[sp] = {"prizepicks_rows": len(pp_rows), "underdog_rows": len(ud_rows)}

    pinnacle = load_latest_pinnacle_consensus()
    board = build_ev_opportunities(pp_all, ud_all, pinnacle_lookup=pinnacle)
    _enrich_nfl_ev_rows_with_wave_j(board.get("edges") or [])
    board["feed_status"] = feed_status

    if write_disk:
        EV_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        EV_OUT_PATH.write_text(json.dumps(board, indent=2) + "\n", encoding="utf-8")
        try:
            from scripts.ops.gse_cloud_artifact_bus import (
                is_cloud_bus_auto_enabled,
                publish_artifact_to_cloud,
            )

            if is_cloud_bus_auto_enabled():
                board["cloud_bus"] = publish_artifact_to_cloud(EV_OUT_PATH, "live_ev_board.json")
        except Exception as exc:
            board["cloud_bus"] = {"ok": False, "error": str(exc)}
    return board


def _enrich_nfl_ev_rows_with_wave_j(edges: List[Dict[str, Any]], repo_root: Path = REPO_ROOT) -> None:
    """Optionally attach Wave J Quantile-50 context & snap velocity to live NFL PrizePicks/Underdog edges."""
    nfl_edges = [e for e in edges if str(e.get("sport") or "").upper() == "NFL"]
    if not nfl_edges:
        return
    if not (repo_root / "data" / "nflverse" / "stats_player_week_2026_w1_w10.parquet").is_file():
        return
    try:
        import pandas as _pd
        from intelligence.audit.multi_season_walkforward_harness import norm_player
        from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
            build_asof_player_and_defense_snapshots,
            build_causal_player_week_frame,
        )
        from intelligence.models.prop_quantile_matchup_engine import (
            predict_player_prop_quantiles,
            train_quantile_prop_models,
        )

        # Dynamically resolve latest settled NFL week rather than hardcoding Week 10/11
        max_settled_wk = 10
        g_w11 = repo_root / "data" / "nflverse" / "games_2026_w11_settled_nonmarket.parquet"
        if g_w11.is_file():
            gdf = _pd.read_parquet(g_w11)
            settled_wks = gdf[gdf["home_score"].notna()]["week"]
            if len(settled_wks) > 0:
                max_settled_wk = int(settled_wks.max())

        team_env: Dict[str, Dict[str, float]] = {}
        w12_ctx_p = repo_root / "data" / "engine" / "week12_live_multifeed_context_2026_11_25.json"
        if w12_ctx_p.is_file():
            ctx_obj = json.loads(w12_ctx_p.read_text(encoding="utf-8"))
            for gm in ctx_obj.get("games") or []:
                wx = gm.get("weather") or {}
                is_dome = 1.0 if bool(gm.get("is_indoor") or wx.get("is_dome")) else 0.0
                wind_mph = 0.0 if is_dome > 0.5 else float(wx.get("wind_mph") or 5.0)
                for t_abbr in (gm.get("home_team"), gm.get("away_team")):
                    if t_abbr:
                        team_env[str(t_abbr).upper()] = {"is_dome": is_dome, "wind_c": wind_mph}

        df_tr = build_causal_player_week_frame(repo_root, max_season=2026, max_week=max_settled_wk)
        q_models = train_quantile_prop_models(df_tr)
        snaps = build_asof_player_and_defense_snapshots(repo_root, season=2026, as_of_week=max_settled_wk + 1)
        for e in nfl_edges:
            mkt = str(e.get("stat_key") or "")
            if mkt not in q_models:
                continue
            nk = norm_player(str(e.get("player_name") or ""))
            ps = snaps["players"].get(nk)
            if not ps:
                continue
            tm_u = str(e.get("team") or "").upper()
            env = team_env.get(tm_u, {"is_dome": 0.0, "wind_c": 5.0})
            q_out = predict_player_prop_quantiles(
                q_models,
                mkt,
                ps,
                {},
                {},
                {"implied_pts": 22.5, "team_spread": 0.0, "total_line": 45.0, **env},
                line=float(e.get("soft_line") or 0.0),
            )
            if not q_out:
                continue
            ln = float(e.get("soft_line") or 0.0)
            side = str(e.get("direction") or "").upper()
            q50 = float(q_out["q50"])
            e["wave_j_q25"] = q_out["q25"]
            e["wave_j_q50"] = q50
            e["wave_j_q75"] = q_out["q75"]
            e["snap_velocity"] = q_out["snap_velocity"]
            e["wave_j_aligned"] = bool((q50 > ln) if side == "OVER" else (q50 < ln))
    except Exception:
        return


def main() -> None:
    parser = argparse.ArgumentParser(description="GSE Multi-Sport Soft-Book & Pick'em +EV Scanner")
    parser.add_argument("--leagues", default="NFL,NBA,NHL,CFB", help="Comma-separated sport keys")
    parser.add_argument("--dry-run", action="store_true", help="Do not overwrite data/ev/live_ev_board.json")
    parser.add_argument("--upload-cloud", action="store_true", help="Publish live_ev_board.json to GCS/R2 artifact bus")
    args = parser.parse_args()
    leagues = [s.strip().upper() for s in args.leagues.split(",") if s.strip()]
    board = run_live_scan(leagues=leagues, write_disk=not args.dry_run)
    if args.upload_cloud and not args.dry_run and "cloud_bus" not in board:
        from scripts.ops.gse_cloud_artifact_bus import publish_artifact_to_cloud

        board["cloud_bus"] = publish_artifact_to_cloud(EV_OUT_PATH, "live_ev_board.json")
    print(json.dumps({"counts": board["counts"], "feed_status": board["feed_status"], "cloud_bus": board.get("cloud_bus")}, indent=2))


if __name__ == "__main__":
    main()
