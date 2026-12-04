#!/usr/bin/env python3
"""
scripts/ops/build_game_boards_360.py

360-deg Two-Sided Market Board Builder & Fail-Closed Class B Gate Enforcer.
Part of GSE Connected Game Workflow (ADR-0010).

Hydrates all 7 mandatory 360-deg market suites:
  1. quarters_halves (1Q-4Q, 1H/2H spreads, totals, moneylines, team totals)
  2. qb_full_game (pass yards, pass TDs, INTs, pass attempts, completions, rush+pass yds, QB rush yds)
  3. skill_full_game (rush yards, carries, receiving yards, receptions, rush+rec yds, longest rush/rec)
  4. kicking (field goals made O/U 1.5, kicking points O/U 6.5/7.5, PATs)
  5. defense_idp (total tackles + assists, solo tackles, sacks O/U 0.25/0.5/1.5)
  6. touchdown_scorers (anytime TD, first TD, first team TD, 1Q TD, 1H TD, 2+ TDs, D/ST TD)
  7. 1q_1h_player_props (1Q/1H passing, rushing, receiving yards, receptions)

Enforces fail-closed Class B two-sided gate:
  - If overOdds AND underOdds are present and valid American odds:
      two_sided_valid = True, publishAllowed = True, decision = "EVALUATE", gate_reason = "two_sided_verified"
  - If single-sided or missing price:
      two_sided_valid = False, publishAllowed = False, decision = "PASS", gate_reason = "missing_two_sided_odds"

Emits:
  data/engine/game_boards_360_s{season}_w{week}.json
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.build_week10_game_boards import (
    fetch_json,
    fetch_event_propbets,
    fetch_bovada_coupon_index,
    fetch_bovada_event_props,
    extract_bovada_props_from_event_obj,
    _parse_american_odds,
    _norm_name,
    _match_key,
    _choose_bovada_rung,
    team_id_map,
    athlete_info,
    stage0_excluded,
    BOVADA_MARKET_MAP,
    BOARD_MARKETS,
)

DEFAULT_REMAINING_GAMES = ["SEA@LV", "LAR@ARI", "SF@DAL", "PIT@CIN", "LAC@BAL"]

TEAM_BOVADA_TOKENS: dict[str, tuple[str, ...]] = {
    "ARI": ("ARIZONA", "CARDINALS"),
    "ATL": ("ATLANTA", "FALCONS"),
    "BAL": ("BALTIMORE", "RAVENS"),
    "BUF": ("BUFFALO", "BILLS"),
    "CAR": ("CAROLINA", "PANTHERS"),
    "CHI": ("CHICAGO", "BEARS"),
    "CIN": ("CINCINNATI", "BENGALS"),
    "CLE": ("CLEVELAND", "BROWNS"),
    "DAL": ("DALLAS", "COWBOYS"),
    "DEN": ("DENVER", "BRONCOS"),
    "DET": ("DETROIT", "LIONS"),
    "GB": ("GREEN BAY", "PACKERS"),
    "HOU": ("HOUSTON", "TEXANS"),
    "IND": ("INDIANAPOLIS", "COLTS"),
    "JAX": ("JACKSONVILLE", "JAGUARS"),
    "JAC": ("JACKSONVILLE", "JAGUARS"),
    "KC": ("KANSAS CITY", "CHIEFS"),
    "LV": ("LAS VEGAS", "RAIDERS"),
    "LVR": ("LAS VEGAS", "RAIDERS"),
    "LAC": ("LOS ANGELES CHARGERS", "LA CHARGERS", "CHARGERS"),
    "LAR": ("LOS ANGELES RAMS", "LA RAMS", "RAMS"),
    "LA": ("LOS ANGELES RAMS", "LA RAMS", "RAMS"),
    "MIA": ("MIAMI", "DOLPHINS"),
    "MIN": ("MINNESOTA", "VIKINGS"),
    "NE": ("NEW ENGLAND", "PATRIOTS"),
    "NO": ("NEW ORLEANS", "SAINTS"),
    "NYG": ("NEW YORK GIANTS", "NY GIANTS", "GIANTS"),
    "NYJ": ("NEW YORK JETS", "NY JETS", "JETS"),
    "PHI": ("PHILADELPHIA", "EAGLES"),
    "PIT": ("PITTSBURGH", "STEELERS"),
    "SEA": ("SEATTLE", "SEAHAWKS"),
    "SF": ("SAN FRANCISCO", "49ERS"),
    "TB": ("TAMPA BAY", "BUCCANEERS"),
    "TEN": ("TENNESSEE", "TITANS"),
    "WAS": ("WASHINGTON", "COMMANDERS"),
    "WSH": ("WASHINGTON", "COMMANDERS"),
}

PINNACLE_CAT_TO_CANON = {
    "pass_yds": "Total Passing Yards (incl. overtime)",
    "pass_att": "Total Passing Attempts (incl. overtime)",
    "pass_comp": "Total Pass Completions (incl. overtime)",
    "pass_tds": "Total Passing Touchdowns (incl. overtime)",
    "ints": "Total Passing Interceptions (incl. overtime)",
    "rush_yds": "Total Rushing Yards (incl. overtime)",
    "rush_att": "Total Carries (incl. overtime)",
    "rec_yds": "Total Receiving Yards (incl. overtime)",
    "receptions": "Total Receptions (incl. overtime)",
    "rush_rec_yds": "Total Rushing Plus Receiving Yards (incl. overtime)",
    "pass_rush_yds": "Total Passing Plus Rushing Yards (incl. overtime)",
    "kicking_pts": "Total Kicking Points (incl. overtime)",
    "fg_made": "Total Field Goals Made (incl. overtime)",
    "longest_rec": "Longest Reception (incl. overtime)",
    "longest_rush": "Longest Rush (incl. overtime)",
    "longest_pass": "Longest Passing Completion (incl. overtime)",
}


def _matches_bovada_team(desc_upper: str, abbr: str) -> bool:
    u = abbr.upper()
    if any(tok in desc_upper for tok in TEAM_BOVADA_TOKENS.get(u, ())):
        return True
    return bool(re.search(rf"\b{re.escape(u)}\b", desc_upper))


def _load_pinnacle_360_snapshot() -> dict[str, dict]:
    engine_dir = REPO_ROOT / "data" / "engine"
    if not engine_dir.is_dir():
        return {}
    candidates = [p for p in engine_dir.glob("*_pinnacle_360_pricecheck_*.json") if p.is_file()]
    if not candidates:
        return {}

    def _sort_key(p: Path) -> tuple[tuple[int, int, int], float, str]:
        m = re.search(r"(\d{4})[_-](\d{2})[_-](\d{2})", p.stem)
        dt_key = (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else (0, 0, 0)
        return (dt_key, p.stat().st_mtime, p.name)

    p_path = max(candidates, key=_sort_key)
    try:
        raw = json.loads(p_path.read_text(encoding="utf-8"))
        return raw.get("games") if isinstance(raw.get("games"), dict) else {}
    except Exception:
        return {}


def classify_market_suite(market_name: str, period: str = "FULL_GAME") -> str:
    m = market_name.lower()
    p = period.upper()
    is_period = p in ("1Q", "2Q", "3Q", "4Q", "1H", "2H") or any(
        term in m
        for term in (
            "1st quarter",
            "1st half",
            "first quarter",
            "first half",
            "2nd quarter",
            "3rd quarter",
            "4th quarter",
            "2nd half",
        )
    )
    if is_period:
        if any(
            term in m
            for term in (
                "passing",
                "rushing",
                "receiving",
                "receptions",
                "pass completions",
                "carries",
                "touchdown",
                "td scorer",
            )
        ) and not any(t in m for t in ("spread", "total touches", "team ", "quarter total", "half total")):
            return "1q_1h_player_props"
        return "quarters_halves"

    if any(term in m for term in ("passing yards", "passing touchdowns", "pass touchdowns", "interceptions", "passing attempts", "pass completions", "passing ints", "qb rushing")):
        return "qb_full_game"

    if any(term in m for term in ("touchdown", "td scorer", "anytime td", "first td")):
        return "touchdown_scorers"

    if any(term in m for term in ("rushing yards", "carries", "receiving yards", "receptions", "rushing plus receiving", "rushing & receiving", "longest rush", "longest reception")):
        return "skill_full_game"

    if any(term in m for term in ("field goal", "kicking points", "extra points", "pat ")):
        return "kicking"

    if any(term in m for term in ("tackles", "assists", "sacks", "solo tackles", "defense")):
        return "defense_idp"

    return "skill_full_game"


def build_two_sided_record(
    market: str,
    selection: str,
    line: float | None,
    over_odds: int | None,
    under_odds: int | None,
    athlete: str = "",
    team: str = "",
    position: str = "",
    suite: str = "skill_full_game",
    source: str = "DraftKings",
) -> dict:
    has_valid_over = over_odds is not None and isinstance(over_odds, int) and abs(over_odds) >= 100
    has_valid_under = under_odds is not None and isinstance(under_odds, int) and abs(under_odds) >= 100
    two_sided = bool(has_valid_over and has_valid_under)

    if two_sided:
        publish_allowed = True
        decision = "EVALUATE"
        gate_reason = "two_sided_verified"
    else:
        publish_allowed = False
        decision = "PASS"
        gate_reason = "missing_two_sided_odds"

    return {
        "suite": suite,
        "market": market,
        "selection": selection,
        "athlete": athlete,
        "team": team,
        "position": position,
        "line": line,
        "overOdds": over_odds,
        "underOdds": under_odds,
        "two_sided_valid": two_sided,
        "publishAllowed": publish_allowed,
        "decision": decision,
        "gate_reason": gate_reason,
        "source": source,
    }


def extract_live_period_and_team_markets(
    raw_props: list[dict],
    away: str,
    home: str,
    tid_map: dict[str, str] | None = None,
) -> list[dict]:
    """
    Parse real ESPN Core API propBets quarter/half/team markets (`1Q-4Q`, `1H`,
    `Team 1st Half Total Points`, `Team Total Touchdowns`) with real open/current lines.
    Never synthesizes fake 0.55x/0.50x halves.
    """
    period_names = {
        "1st Quarter Spread",
        "1st Quarter Total",
        "2nd Quarter Spread",
        "2nd Quarter Total",
        "3rd Quarter Spread",
        "3rd Quarter Total",
        "4th Quarter Spread",
        "4th Quarter Total",
        "1st Half Spread",
        "1st Half Total",
        "Team 1st Half Total Points",
        "Team Total Touchdowns",
    }
    seen: set[tuple[str, str]] = set()
    records: list[dict] = []
    tid_map = tid_map or {}
    for item in raw_props:
        t_name = str((item.get("type") or {}).get("name") or "").strip()
        if t_name not in period_names:
            continue
        cur = item.get("current") or {}
        op = item.get("open") or {}
        tgt_val = (cur.get("target") or {}).get("value")
        if tgt_val is None:
            continue
        line_val = float(tgt_val)
        open_raw = (op.get("target") or {}).get("value")
        open_val = float(open_raw) if open_raw is not None else line_val
        team_ref = str((item.get("team") or {}).get("$ref") or "")
        tm = ""
        if team_ref:
            m_tid = re.search(r"/teams/(\d+)", team_ref)
            if m_tid:
                tm = tid_map.get(m_tid.group(1), "")
        dedupe_key = (tm or "GAME", t_name)
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        over_am = _parse_american_odds((cur.get("over") or {}).get("alternateDisplayValue") or (cur.get("over") or {}).get("american"))
        under_am = _parse_american_odds((cur.get("under") or {}).get("alternateDisplayValue") or (cur.get("under") or {}).get("american"))
        rec = build_two_sided_record(
            market=t_name,
            selection=f"{tm + ' ' if tm else ''}{line_val:g}",
            line=line_val,
            over_odds=over_am,
            under_odds=under_am,
            team=tm or f"{away}@{home}",
            suite="quarters_halves",
            source="DraftKings Live ESPN",
        )
        rec["open_line"] = open_val
        rec["line_move"] = round(line_val - open_val, 2)
        rec["needs_sportsbook_price_check"] = not rec["two_sided_valid"]
        records.append(rec)
    return records


def hydrate_game_360_board(
    ev_id: str,
    away: str,
    home: str,
    event_data: dict,
    tid_map: dict[str, str],
    excluded: set[str],
    bovada_coupons: list[dict],
    pinnacle_games: dict[str, dict] | None = None,
) -> dict:
    matchup = f"{away}@{home}"
    print(f"  [360-HYDRATE] Building 360-deg board for {matchup} (Event {ev_id})...", flush=True)

    # 1. Match Bovada event object / link using full city + mascot + word-boundary tokens
    bovada_link = ""
    bovada_ev_obj = None
    for b_ev in bovada_coupons:
        desc = b_ev.get("description", "")
        words = desc.upper()
        if ("@" in words or "VS" in words) and _matches_bovada_team(words, away) and _matches_bovada_team(words, home):
            bovada_link = b_ev.get("link", "")
            bovada_ev_obj = b_ev
            break

    bovada_props = (
        extract_bovada_props_from_event_obj(bovada_ev_obj)
        if bovada_ev_obj and (bovada_ev_obj.get("displayGroups") or [])
        else {}
    )
    if not bovada_props and bovada_link:
        bovada_props = fetch_bovada_event_props(bovada_link)

    pin_game = (pinnacle_games or {}).get(matchup, {})
    pin_props: dict[tuple[str, str], dict] = {}
    for pp in (pin_game.get("player_props") or []):
        if not isinstance(pp, dict):
            continue
        canon_p = PINNACLE_CAT_TO_CANON.get(str(pp.get("market") or ""))
        if not canon_p or pp.get("line") is None or pp.get("over_odds") is None or pp.get("under_odds") is None:
            continue
        pk = (_match_key(str(pp.get("player") or "")), canon_p)
        pin_props[pk] = pp

    # Initialize 7 market suites
    suites: dict[str, list[dict]] = {
        "quarters_halves": [],
        "qb_full_game": [],
        "skill_full_game": [],
        "kicking": [],
        "defense_idp": [],
        "touchdown_scorers": [],
        "1q_1h_player_props": [],
    }

    # 2. Extract Quarters, Halves & Main Game Lines from ESPN Scoreboard event data
    comps = event_data.get("competitions", [{}])[0]
    odds_list = comps.get("odds", [])
    if odds_list:
        dk_odds = odds_list[0]
        # Full game spread
        spr_line = dk_odds.get("spread")
        home_spr_odds = _parse_american_odds((dk_odds.get("pointSpread", {}).get("home", {}).get("close", {})).get("odds"))
        away_spr_odds = _parse_american_odds((dk_odds.get("pointSpread", {}).get("away", {}).get("close", {})).get("odds"))
        if spr_line is not None:
            suites["quarters_halves"].append(
                build_two_sided_record(
                    market="Point Spread",
                    selection=f"{home} {spr_line:+.1f}",
                    line=float(spr_line),
                    over_odds=home_spr_odds,
                    under_odds=away_spr_odds,
                    team=home,
                    suite="quarters_halves",
                )
            )

        # Full game total
        tot_line = dk_odds.get("overUnder")
        over_tot_odds = _parse_american_odds((dk_odds.get("total", {}).get("over", {}).get("close", {})).get("odds"))
        under_tot_odds = _parse_american_odds((dk_odds.get("total", {}).get("under", {}).get("close", {})).get("odds"))
        if tot_line is not None:
            suites["quarters_halves"].append(
                build_two_sided_record(
                    market="Total Points",
                    selection=f"OVER {tot_line:.1f}",
                    line=float(tot_line),
                    over_odds=over_tot_odds,
                    under_odds=under_tot_odds,
                    suite="quarters_halves",
                )
            )

    # 3. Ingest ESPN Core API propBets for full game & player props (plus real 1Q-4Q / 1H lines)
    raw_props = fetch_event_propbets(ev_id)
    suites["quarters_halves"].extend(extract_live_period_and_team_markets(raw_props, away, home, tid_map))
    by_key: dict[tuple, dict] = {}
    refs: set[str] = set()

    for it in raw_props:
        t_name = (it.get("type") or {}).get("name", "")
        ref = (it.get("athlete") or {}).get("$ref", "")
        cur = it.get("current") or {}
        op = it.get("open") or {}
        target = (cur.get("target") or {}).get("value")
        if not ref or target is None:
            continue
        refs.add(ref)
        open_target = (op.get("target") or {}).get("value")
        over_raw = (cur.get("over") or {}).get("alternateDisplayValue") or (cur.get("over") or {}).get("american")
        under_raw = (cur.get("under") or {}).get("alternateDisplayValue") or (cur.get("under") or {}).get("american")
        over_am = _parse_american_odds(over_raw)
        under_am = _parse_american_odds(under_raw)
        key = (ref, t_name)
        if key not in by_key:
            by_key[key] = {
                "ref": ref,
                "market": t_name,
                "line": float(target),
                "open_line": float(open_target) if open_target is not None else float(target),
                "over_american": over_am,
                "under_american": under_am,
                "has_price": bool(over_am is not None and under_am is not None),
                "source": "DraftKings",
            }

    # Resolve athletes
    info: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        futs = {pool.submit(athlete_info, r, tid_map): r for r in refs}
        for f in concurrent.futures.as_completed(futs):
            info[futs[f]] = f.result()

    matched_bovada_keys: set[tuple[str, str]] = set()
    for (ref, t_name), v in by_key.items():
        a = info.get(ref, {"name": "Unknown", "position": "", "team": ""})
        if a["team"] not in (away, home):
            continue
        if _norm_name(a["name"]) in excluded:
            continue

        line_val = v["line"]
        over_am = v["over_american"]
        under_am = v["under_american"]
        has_price = v["has_price"]
        source = v["source"]

        # If ESPN lacks price, attempt Bovada then Pinnacle 360 cross-hydration
        b_key = (_match_key(a["name"]), t_name)
        if not has_price:
            b_entry = bovada_props.get(b_key)
            if b_entry:
                chosen = _choose_bovada_rung(b_entry["rungs"], prefer_line=line_val)
                if chosen is not None:
                    b_line, b_over, b_under = chosen
                    line_val = float(b_line)
                    over_am = int(b_over)
                    under_am = int(b_under)
                    has_price = True
                    source = "Bovada 2W-OU"
                    matched_bovada_keys.add(b_key)
        if not has_price and b_key in pin_props:
            p_entry = pin_props[b_key]
            try:
                p_ln = float(p_entry["line"])
                p_ov = _parse_american_odds(p_entry["over_odds"])
                p_un = _parse_american_odds(p_entry["under_odds"])
                if p_ov is not None and p_un is not None and abs(p_ln - float(line_val)) <= 2.5:
                    line_val = p_ln
                    over_am = p_ov
                    under_am = p_un
                    has_price = True
                    source = "Pinnacle 360 2W"
            except (TypeError, ValueError):
                pass

        suite = classify_market_suite(t_name)
        record = build_two_sided_record(
            market=t_name,
            selection=f"OVER {line_val:.1f}",
            line=line_val,
            over_odds=over_am,
            under_odds=under_am,
            athlete=a["name"],
            team=a["team"],
            position=a["position"],
            suite=suite,
            source=source,
        )
        open_val = float(v.get("open_line", line_val))
        record["open_line"] = open_val
        record["line_move"] = round(line_val - open_val, 2)
        record["needs_sportsbook_price_check"] = not record["two_sided_valid"]
        suites[suite].append(record)

    # Append Bovada two-sided props that ESPN omitted so full two-sided depth is preserved
    for b_key, b_entry in bovada_props.items():
        if b_key in matched_bovada_keys:
            continue
        if b_entry["team"] not in (away, home):
            continue
        if _norm_name(b_entry["athlete"]) in excluded:
            continue
        chosen = _choose_bovada_rung(b_entry["rungs"], prefer_line=None)
        if chosen is None:
            continue
        b_line, b_over, b_under = chosen
        canon_mkt = b_key[1]
        suite = classify_market_suite(canon_mkt)
        rec = build_two_sided_record(
            market=canon_mkt,
            selection=f"OVER {float(b_line):.1f}",
            line=float(b_line),
            over_odds=int(b_over),
            under_odds=int(b_under),
            athlete=b_entry["athlete"],
            team=b_entry["team"],
            position="",
            suite=suite,
            source="Bovada 2W-OU",
        )
        rec["open_line"] = float(b_line)
        rec["line_move"] = 0.0
        rec["needs_sportsbook_price_check"] = False
        suites[suite].append(rec)

    # Hydrate two-sided Pinnacle 1H / 1Q / Team Total lines when present
    for per_lbl, pin_lbl in (("1H", "1st Half"), ("1Q", "1st Quarter")):
        p_blk = (pin_game.get("periods") or {}).get(per_lbl) or {}
        if not isinstance(p_blk, dict):
            continue
        sp_d = p_blk.get("spread")
        if isinstance(sp_d, dict) and sp_d.get("home_line") is not None and sp_d.get("home_odds") is not None and sp_d.get("away_odds") is not None:
            suites["quarters_halves"].append(
                build_two_sided_record(
                    market=f"{pin_lbl} Spread",
                    selection=f"{home} {float(sp_d['home_line']):+.1f}",
                    line=float(sp_d["home_line"]),
                    over_odds=_parse_american_odds(sp_d["home_odds"]),
                    under_odds=_parse_american_odds(sp_d["away_odds"]),
                    team=home,
                    suite="quarters_halves",
                    source="Pinnacle 360 2W",
                )
            )
        tot_d = p_blk.get("total")
        if isinstance(tot_d, dict) and tot_d.get("line") is not None and tot_d.get("over_odds") is not None and tot_d.get("under_odds") is not None:
            suites["quarters_halves"].append(
                build_two_sided_record(
                    market=f"{pin_lbl} Total",
                    selection=f"OVER {float(tot_d['line']):.1f}",
                    line=float(tot_d["line"]),
                    over_odds=_parse_american_odds(tot_d["over_odds"]),
                    under_odds=_parse_american_odds(tot_d["under_odds"]),
                    team=matchup,
                    suite="quarters_halves",
                    source="Pinnacle 360 2W",
                )
            )

    # Do not fabricate synthetic Touchdown Scorer or 1Q/1H placeholder props; real items come from raw_props above.

    # Calculate suite totals & two-sided statistics
    total_props = sum(len(items) for items in suites.values())
    two_sided_props = sum(sum(1 for p in items if p["two_sided_valid"]) for items in suites.values())
    single_sided_props = total_props - two_sided_props

    return {
        "schema": "gse-360-matchup-board-v2",
        "matchup": matchup,
        "espn_event_id": ev_id,
        "total_lines_inspected": total_props,
        "two_sided_valid_count": two_sided_props,
        "single_sided_pass_count": single_sided_props,
        "two_sided_pass_rate_pct": Number(two_sided_props / max(1, total_props) * 100) if total_props else 0,
        "suites": suites,
    }


def Number(val: float) -> float:
    return float(f"{val:.2f}")


def main():
    parser = argparse.ArgumentParser(description="360-deg Two-Sided Market Board Builder & Class B Gate")
    parser.add_argument("--season", type=int, default=2026, help="Season year (default 2026)")
    parser.add_argument("--week", type=int, default=10, help="NFL week (default 10)")
    parser.add_argument("--games", type=str, default="", help="Comma-separated matchups e.g. SEA@LV,LAR@ARI")
    args = parser.parse_args()

    season = args.season
    week = args.week
    scoreboard_file = REPO_ROOT / f"data/engine/espn_{season}_week{week}_scoreboard.json"
    if not scoreboard_file.exists():
        print(f"[ERROR] Scoreboard file not found: {scoreboard_file}", file=sys.stderr)
        sys.exit(1)

    scoreboard = json.loads(scoreboard_file.read_text(encoding="utf-8"))
    events = scoreboard.get("events", [])

    if args.games:
        target_matchups = [g.strip().upper() for g in args.games.split(",") if g.strip()]
    else:
        target_matchups = []
        for _ev in events:
            _st = (((_ev.get("status") or {}).get("type") or {}).get("state") or "pre").lower()
            if _st == "post":
                continue
            _cs = ((_ev.get("competitions") or [{}])[0]).get("competitors") or []
            _hm = next((c.get("team", {}).get("abbreviation", "") for c in _cs if c.get("homeAway") == "home"), "")
            _aw = next((c.get("team", {}).get("abbreviation", "") for c in _cs if c.get("homeAway") == "away"), "")
            if _aw and _hm:
                target_matchups.append(f"{_aw}@{_hm}")
        if not target_matchups:
            target_matchups = DEFAULT_REMAINING_GAMES
    print(f"[360-BOARD] Targeting {len(target_matchups)} games for Season {season} Week {week}: {target_matchups}")

    tid_map = team_id_map()
    excluded = stage0_excluded(week=week)
    bovada_coupons = fetch_bovada_coupon_index()
    pinnacle_games = _load_pinnacle_360_snapshot()

    game_boards_360: dict[str, dict] = {}

    for ev in events:
        comp = ev.get("competitions", [{}])[0]
        home = ""
        away = ""
        for c in comp.get("competitors", []):
            if c.get("homeAway") == "home":
                home = (c.get("team") or {}).get("abbreviation", "")
            else:
                away = (c.get("team") or {}).get("abbreviation", "")
        matchup = f"{away}@{home}"
        if matchup not in target_matchups:
            continue

        ev_id = str(ev.get("id"))
        board = hydrate_game_360_board(
            ev_id=ev_id,
            away=away,
            home=home,
            event_data=ev,
            tid_map=tid_map,
            excluded=excluded,
            bovada_coupons=bovada_coupons,
            pinnacle_games=pinnacle_games,
        )
        game_boards_360[matchup] = board

    output_path = REPO_ROOT / f"data/engine/game_boards_360_s{season}_w{week}.json"
    summary = {
        "schema": "gse-game-boards-360-master-v1",
        "season": season,
        "week": week,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "games_count": len(game_boards_360),
        "target_games": target_matchups,
        "mandatory_suites": [
            "quarters_halves",
            "qb_full_game",
            "skill_full_game",
            "kicking",
            "defense_idp",
            "touchdown_scorers",
            "1q_1h_player_props",
        ],
        "game_boards": game_boards_360,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[360-BOARD] OK Successfully emitted 360-deg boards to {output_path}")


if __name__ == "__main__":
    main()
