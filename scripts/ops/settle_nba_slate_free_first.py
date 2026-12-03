#!/usr/bin/env python3
"""
scripts/ops/settle_nba_slate_free_first.py

Free-First NBA Post-Game Settlement Grader & Box-Score Residual Auditor (w4-s02).

Doctrines enforced:
  - Free-first settlement ALWAYS (`oddsApiRequired = False`, `path = "free"`,
    `paidSupplement = None`), using ESPN scoreboard + game summary boxscores.
  - Grades paper ledger picks (spreads, totals, moneylines, player props)
    without ever mutating locked pre-game cards or writing `brain/mind.jsonl`.
  - Computes pre-game vs realized box-score residuals (points, pace, margin,
    rebounds, assists) against pre-game workflow dossiers.
  - Emits dated trainer-ready JSONL records to
    `brain/feeds/<date>/nba_settlement_residuals.jsonl`.

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.nba_live_feeds import (  # noqa: E402
    fetch_espn_game_summary,
    fetch_espn_scoreboard,
    normalize_nba_team,
    normalize_player_name,
    to_ascii,
)

DATA_ENGINE_NBA_DIR = REPO_ROOT / "data" / "engine" / "nba"
BRAIN_FEEDS_DIR = REPO_ROOT / "brain" / "feeds"


def _default_settlement_date(now_utc: Optional[datetime] = None) -> str:
    ref = now_utc or datetime.now(timezone.utc)
    et_yesterday = (ref - timedelta(hours=5)) - timedelta(days=1)
    return et_yesterday.strftime("%Y-%m-%d")


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return float(default)
    try:
        v = float(str(val).strip())
        return v if math.isfinite(v) else float(default)
    except (TypeError, ValueError):
        return float(default)


def _parse_made_att(raw: Any) -> Tuple[float, float]:
    s = str(raw or "").strip()
    if "-" in s:
        left, right = s.split("-", 1)
        return _safe_float(left, 0.0), _safe_float(right, 0.0)
    return 0.0, 0.0


def _american_profit_per_unit(american_odds: float | int) -> float:
    price = float(american_odds)
    if price < 0.0:
        return 100.0 / (-price)
    return price / 100.0


def extract_espn_boxscore_metrics(
    event_meta: Mapping[str, Any],
    summary: Mapping[str, Any],
) -> Dict[str, Any]:
    """
    Parse ESPN scoreboard event + summary boxscore into team totals, 48-min Oliver pace,
    and per-player box-score dictionaries.
    """
    away_team = normalize_nba_team(event_meta.get("away_team"))
    home_team = normalize_nba_team(event_meta.get("home_team"))
    home_pts = _safe_float(event_meta.get("home_score"), 0.0)
    away_pts = _safe_float(event_meta.get("away_score"), 0.0)

    boxscore = summary.get("boxscore") or {}
    team_stats: Dict[str, Dict[str, float]] = {}

    for tblock in boxscore.get("teams") or []:
        if not isinstance(tblock, Mapping):
            continue
        t_obj = tblock.get("team") or {}
        tm = normalize_nba_team(t_obj.get("abbreviation"))
        if not tm:
            ha = str(tblock.get("homeAway") or "").lower()
            tm = home_team if ha == "home" else (away_team if ha == "away" else "")
        if not tm:
            continue

        raw_map: Dict[str, str] = {}
        for st in tblock.get("statistics") or []:
            if isinstance(st, Mapping) and st.get("name"):
                raw_map[str(st["name"])] = str(st.get("displayValue") or "")

        fgm, fga = _parse_made_att(raw_map.get("fieldGoalsMade-fieldGoalsAttempted"))
        fg3m, fg3a = _parse_made_att(raw_map.get("threePointFieldGoalsMade-threePointFieldGoalsAttempted"))
        ftm, fta = _parse_made_att(raw_map.get("freeThrowsMade-freeThrowsAttempted"))
        oreb = _safe_float(raw_map.get("offensiveRebounds"), 0.0)
        dreb = _safe_float(raw_map.get("defensiveRebounds"), 0.0)
        reb = _safe_float(raw_map.get("totalRebounds"), oreb + dreb)
        ast = _safe_float(raw_map.get("assists"), 0.0)
        stl = _safe_float(raw_map.get("steals"), 0.0)
        blk = _safe_float(raw_map.get("blocks"), 0.0)
        tov = _safe_float(raw_map.get("totalTurnovers") or raw_map.get("turnovers"), 0.0)
        team_pts_calc = 2.0 * (fgm - fg3m) + 3.0 * fg3m + ftm

        team_stats[tm] = {
            "pts": home_pts if (tm == home_team and home_pts > 0) else (away_pts if (tm == away_team and away_pts > 0) else team_pts_calc),
            "fgm": fgm,
            "fga": fga,
            "fg3m": fg3m,
            "fg3a": fg3a,
            "ftm": ftm,
            "fta": fta,
            "oreb": oreb,
            "dreb": dreb,
            "reb": reb,
            "ast": ast,
            "stl": stl,
            "blk": blk,
            "tov": tov,
        }

    players_by_norm: Dict[str, Dict[str, Any]] = {}
    team_min_sums: Dict[str, float] = {}

    for pblock in boxscore.get("players") or []:
        if not isinstance(pblock, Mapping):
            continue
        tm = normalize_nba_team((pblock.get("team") or {}).get("abbreviation"))
        for st_group in pblock.get("statistics") or []:
            if not isinstance(st_group, Mapping):
                continue
            labels = [str(lb).upper() for lb in (st_group.get("labels") or [])]
            idx_map = {lb: i for i, lb in enumerate(labels)}
            for ath_row in st_group.get("athletes") or []:
                if not isinstance(ath_row, Mapping):
                    continue
                ath = ath_row.get("athlete") or {}
                pname = to_ascii(ath.get("displayName") or ath.get("shortName") or "")
                norm_p = normalize_player_name(pname)
                if not norm_p:
                    continue
                dnp = bool(ath_row.get("didNotPlay", False))
                vals = list(ath_row.get("stats") or [])

                def _col(lbl: str, default: float = 0.0) -> float:
                    i = idx_map.get(lbl)
                    if i is None or i >= len(vals):
                        return default
                    return _safe_float(vals[i], default)

                def _col_made(lbl: str) -> float:
                    i = idx_map.get(lbl)
                    if i is None or i >= len(vals):
                        return 0.0
                    m, _ = _parse_made_att(vals[i])
                    return m

                mins = 0.0 if dnp else _col("MIN", 0.0)
                if tm:
                    team_min_sums[tm] = team_min_sums.get(tm, 0.0) + mins

                pts = 0.0 if dnp else _col("PTS", 0.0)
                reb = 0.0 if dnp else _col("REB", 0.0)
                ast = 0.0 if dnp else _col("AST", 0.0)
                stl = 0.0 if dnp else _col("STL", 0.0)
                blk = 0.0 if dnp else _col("BLK", 0.0)
                tov = 0.0 if dnp else _col("TO", _col("TOV", 0.0))
                oreb = 0.0 if dnp else _col("OREB", 0.0)
                dreb = 0.0 if dnp else _col("DREB", 0.0)
                fg3m = 0.0 if dnp else _col_made("3PT")
                cats_ge10 = sum(1 for v in (pts, reb, ast, stl, blk) if v >= 10.0)

                players_by_norm[norm_p] = {
                    "player_name": pname,
                    "norm_player": norm_p,
                    "team": tm,
                    "did_not_play": bool(dnp or mins <= 0.0),
                    "MIN": mins,
                    "PTS": pts,
                    "REB": reb,
                    "AST": ast,
                    "3PM": fg3m,
                    "STL": stl,
                    "BLK": blk,
                    "STOCKS": stl + blk,
                    "TOV": tov,
                    "OREB": oreb,
                    "DREB": dreb,
                    "PRA": pts + reb + ast,
                    "PR": pts + reb,
                    "PA": pts + ast,
                    "RA": reb + ast,
                    "DD": 1.0 if cats_ge10 >= 2 else 0.0,
                    "TD": 1.0 if cats_ge10 >= 3 else 0.0,
                }

    # Estimate OT count from team total player minutes (240 + 25 * N_OT)
    max_tm_min = max(team_min_sums.values(), default=240.0)
    n_ot = max(0, int(round((max_tm_min - 240.0) / 25.0))) if max_tm_min > 250.0 else 0
    game_minutes = 48.0 + 5.0 * float(n_ot)

    h_st = team_stats.get(home_team, {})
    a_st = team_stats.get(away_team, {})
    h_poss = max(
        0.0,
        h_st.get("fga", 0.0) + 0.44 * h_st.get("fta", 0.0) - h_st.get("oreb", 0.0) + h_st.get("tov", 0.0),
    )
    a_poss = max(
        0.0,
        a_st.get("fga", 0.0) + 0.44 * a_st.get("fta", 0.0) - a_st.get("oreb", 0.0) + a_st.get("tov", 0.0),
    )
    if h_poss > 0.0 and a_poss > 0.0:
        realized_pace = round(0.5 * (h_poss + a_poss) * (48.0 / game_minutes), 3)
    else:
        realized_pace = None

    return {
        "event_id": to_ascii(str(event_meta.get("event_id") or "")),
        "away_team": away_team,
        "home_team": home_team,
        "matchup": f"{away_team}@{home_team}",
        "status_state": str(event_meta.get("status_state") or "").lower(),
        "home_pts": home_pts,
        "away_pts": away_pts,
        "total_pts": home_pts + away_pts,
        "margin": home_pts - away_pts,
        "n_ot": n_ot,
        "realized_pace": realized_pace,
        "home_reb": float(h_st.get("reb", 0.0)),
        "away_reb": float(a_st.get("reb", 0.0)),
        "home_ast": float(h_st.get("ast", 0.0)),
        "away_ast": float(a_st.get("ast", 0.0)),
        "team_stats": team_stats,
        "players": players_by_norm,
    }


def grade_paper_pick(
    pick: Mapping[str, Any],
    box: Mapping[str, Any],
) -> Dict[str, Any]:
    """Grade a single NBA paper ledger pick against finalized ESPN boxscore metrics."""
    status_state = str(box.get("status_state") or "").lower()
    base_out = {
        "pickId": to_ascii(str(pick.get("pickId") or "")),
        "gameId": to_ascii(str(pick.get("gameId") or box.get("event_id") or "")),
        "matchup": to_ascii(str(pick.get("matchup") or box.get("matchup") or "")),
        "market": to_ascii(str(pick.get("market") or "")),
        "selection": to_ascii(str(pick.get("selection") or "")),
        "american_odds": pick.get("american_odds"),
        "recommended_units": float(pick.get("recommended_units") or 1.0),
        "pinnacle_487_priced": bool(pick.get("pinnacle_487_priced", False)),
        "closing_line": pick.get("closing_line", pick.get("line")),
    }

    if status_state != "post":
        return {**base_out, "status": "PENDING", "realized_value": None, "net_units": 0.0}

    stake = float(base_out["recommended_units"])
    odds = pick.get("american_odds")
    win_mult = _american_profit_per_unit(odds) if odds is not None else 1.0

    mgroup = str(pick.get("market_group") or "").upper()
    mkt = str(pick.get("market") or "").upper()
    sel = str(pick.get("selection") or "").strip()
    home_team = str(box.get("home_team") or "")
    away_team = str(box.get("away_team") or "")
    home_pts = float(box.get("home_pts") or 0.0)
    away_pts = float(box.get("away_pts") or 0.0)

    def _finish(outcome: str, realized: Any) -> Dict[str, Any]:
        if outcome == "WON":
            pnl = round(stake * win_mult, 4)
        elif outcome == "LOST":
            pnl = round(-stake, 4)
        else:
            pnl = 0.0
        return {**base_out, "status": outcome, "realized_value": realized, "net_units": pnl}

    # Player prop grading
    player_name = pick.get("player_name")
    prop_family = pick.get("prop_family")
    if mgroup == "PLAYER_PROP" or (player_name and prop_family):
        norm_p = normalize_player_name(str(player_name or ""))
        pbox = (box.get("players") or {}).get(norm_p)
        if not pbox or bool(pbox.get("did_not_play")):
            return _finish("VOID", None)
        fam = str(prop_family or "").upper()
        if fam not in pbox:
            return {**base_out, "status": "HOLD_UNSUPPORTED_STAT", "realized_value": None, "net_units": 0.0}
        realized_val = float(pbox[fam])
        line_val = float(pick.get("line") if pick.get("line") is not None else 0.5)
        is_over = "OVER" in sel.upper()
        is_under = "UNDER" in sel.upper()
        if not is_over and not is_under:
            return {**base_out, "status": "HOLD_AMBIGUOUS_DIRECTION", "realized_value": realized_val, "net_units": 0.0}
        if abs(realized_val - line_val) < 1e-9:
            return _finish("PUSH", realized_val)
        won = (realized_val > line_val) if is_over else (realized_val < line_val)
        return _finish("WON" if won else "LOST", realized_val)

    # Full-game spread, total, moneyline
    if "SPREAD" in mkt:
        # Parse team + spread from selection like "PHI +8.0" or "DEN -8.0"
        m = re.match(r"^\s*([A-Z]{2,4})\s+([+-]?\d+(?:\.\d+)?)\s*$", sel.upper())
        if not m:
            return {**base_out, "status": "HOLD_UNPARSED_SPREAD", "realized_value": None, "net_units": 0.0}
        sel_tm = normalize_nba_team(m.group(1))
        sel_spread = float(m.group(2))
        if sel_tm == home_team:
            diff = (home_pts - away_pts) + sel_spread
        elif sel_tm == away_team:
            diff = (away_pts - home_pts) + sel_spread
        else:
            return {**base_out, "status": "HOLD_TEAM_MISMATCH", "realized_value": None, "net_units": 0.0}
        if abs(diff) < 1e-9:
            return _finish("PUSH", round(home_pts - away_pts, 2))
        return _finish("WON" if diff > 0.0 else "LOST", round(home_pts - away_pts, 2))

    if "TOTAL" in mkt:
        m = re.match(r"^\s*(OVER|UNDER)\s+(\d+(?:\.\d+)?)\s*$", sel.upper())
        if not m:
            return {**base_out, "status": "HOLD_UNPARSED_TOTAL", "realized_value": None, "net_units": 0.0}
        direction = m.group(1)
        tot_line = float(m.group(2))
        realized_tot = home_pts + away_pts
        if abs(realized_tot - tot_line) < 1e-9:
            return _finish("PUSH", realized_tot)
        won = (realized_tot > tot_line) if direction == "OVER" else (realized_tot < tot_line)
        return _finish("WON" if won else "LOST", realized_tot)

    if "MONEYLINE" in mkt or mkt.endswith("_ML") or sel.upper().endswith(" ML"):
        sel_tm = normalize_nba_team(sel.upper().replace("ML", "").strip())
        if sel_tm not in {home_team, away_team}:
            return {**base_out, "status": "HOLD_TEAM_MISMATCH", "realized_value": None, "net_units": 0.0}
        if abs(home_pts - away_pts) < 1e-9:
            return _finish("PUSH", round(home_pts - away_pts, 2))
        winner = home_team if home_pts > away_pts else away_team
        return _finish("WON" if sel_tm == winner else "LOST", round(home_pts - away_pts, 2))

    return {**base_out, "status": "HOLD_UNSUPPORTED_MARKET", "realized_value": None, "net_units": 0.0}


def compute_boxscore_residuals(
    dossier: Optional[Mapping[str, Any]],
    box: Mapping[str, Any],
) -> Dict[str, Any]:
    """
    Compute pre-game vs realized box-score residuals across points, pace, margin,
    team/player rebounds, and team/player assists.
    """
    if not dossier:
        return {
            "dossier_matched": False,
            "points_total_err": None,
            "points_home_err": None,
            "points_away_err": None,
            "margin_err": None,
            "pace_err": None,
            "home_reb_err": None,
            "away_reb_err": None,
            "home_ast_err": None,
            "away_ast_err": None,
            "player_residuals": [],
        }

    s2 = dossier.get("stage2_simulation") or {}
    exp_h_pts = _safe_float(s2.get("expected_home_pts"), 0.0)
    exp_a_pts = _safe_float(s2.get("expected_away_pts"), 0.0)
    exp_tot = _safe_float(s2.get("expected_total"), exp_h_pts + exp_a_pts)
    exp_mgn = _safe_float(s2.get("expected_margin"), exp_h_pts - exp_a_pts)
    exp_pace = s2.get("expected_pace")

    psummary = s2.get("player_summary") or {}
    exp_h_reb = sum(_safe_float(p.get("reb_mean"), 0.0) for p in (psummary.get("home") or []))
    exp_a_reb = sum(_safe_float(p.get("reb_mean"), 0.0) for p in (psummary.get("away") or []))
    exp_h_ast = sum(_safe_float(p.get("ast_mean"), 0.0) for p in (psummary.get("home") or []))
    exp_a_ast = sum(_safe_float(p.get("ast_mean"), 0.0) for p in (psummary.get("away") or []))

    real_pace = box.get("realized_pace")
    pace_err = (
        round(float(real_pace) - float(exp_pace), 3)
        if (real_pace is not None and exp_pace is not None)
        else None
    )

    player_residuals: List[Dict[str, Any]] = []
    box_players = box.get("players") or {}
    for side_key in ("home", "away"):
        for p_pre in psummary.get(side_key) or []:
            pname = to_ascii(str(p_pre.get("player") or ""))
            norm_p = normalize_player_name(pname)
            real_p = box_players.get(norm_p)
            if not real_p or bool(real_p.get("did_not_play")):
                continue
            pts_m = _safe_float(p_pre.get("pts_mean"), 0.0)
            reb_m = _safe_float(p_pre.get("reb_mean"), 0.0)
            ast_m = _safe_float(p_pre.get("ast_mean"), 0.0)
            player_residuals.append(
                {
                    "player": pname,
                    "side": side_key,
                    "pts_pred": round(pts_m, 2),
                    "pts_real": round(float(real_p["PTS"]), 2),
                    "pts_err": round(float(real_p["PTS"]) - pts_m, 2),
                    "reb_pred": round(reb_m, 2),
                    "reb_real": round(float(real_p["REB"]), 2),
                    "reb_err": round(float(real_p["REB"]) - reb_m, 2),
                    "ast_pred": round(ast_m, 2),
                    "ast_real": round(float(real_p["AST"]), 2),
                    "ast_err": round(float(real_p["AST"]) - ast_m, 2),
                }
            )

    return {
        "dossier_matched": True,
        "pregame_expectations": {
            "expected_home_pts": round(exp_h_pts, 3),
            "expected_away_pts": round(exp_a_pts, 3),
            "expected_total": round(exp_tot, 3),
            "expected_margin": round(exp_mgn, 3),
            "expected_pace": round(float(exp_pace), 3) if exp_pace is not None else None,
            "expected_home_reb": round(exp_h_reb, 2),
            "expected_away_reb": round(exp_a_reb, 2),
            "expected_home_ast": round(exp_h_ast, 2),
            "expected_away_ast": round(exp_a_ast, 2),
        },
        "points_total_err": round(float(box["total_pts"]) - exp_tot, 3),
        "points_home_err": round(float(box["home_pts"]) - exp_h_pts, 3),
        "points_away_err": round(float(box["away_pts"]) - exp_a_pts, 3),
        "margin_err": round(float(box["margin"]) - exp_mgn, 3),
        "pace_err": pace_err,
        "home_reb_err": round(float(box["home_reb"]) - exp_h_reb, 2),
        "away_reb_err": round(float(box["away_reb"]) - exp_a_reb, 2),
        "home_ast_err": round(float(box["home_ast"]) - exp_h_ast, 2),
        "away_ast_err": round(float(box["away_ast"]) - exp_a_ast, 2),
        "player_residuals": player_residuals,
    }


def _load_dossiers_for_date(
    slate_date: str,
    engine_dir: Path = DATA_ENGINE_NBA_DIR,
) -> Dict[str, Dict[str, Any]]:
    by_matchup: Dict[str, Dict[str, Any]] = {}
    if not engine_dir.is_dir():
        return by_matchup
    for path in sorted(engine_dir.glob(f"nba_workflow_dossier_{slate_date}_*.json")):
        try:
            obj = json.loads(path.read_text(encoding="ascii"))
            matchup = to_ascii(str(obj.get("matchup") or "")).upper()
            if matchup:
                by_matchup[matchup] = obj
        except Exception:
            continue
    return by_matchup


def settle_nba_slate_free_first(
    *,
    slate_date: Optional[str] = None,
    use_cache: bool = True,
    scoreboard_data: Optional[Mapping[str, Any]] = None,
    summaries_by_event: Optional[Mapping[str, Mapping[str, Any]]] = None,
    paper_ledger_entries: Optional[Sequence[Mapping[str, Any]]] = None,
    dossiers: Optional[Sequence[Mapping[str, Any]]] = None,
    engine_dir: Path = DATA_ENGINE_NBA_DIR,
    feeds_root_dir: Path = BRAIN_FEEDS_DIR,
    write_feed: bool = True,
) -> Dict[str, Any]:
    """
    Settle a finished NBA slate strictly via free-first ESPN scoreboard/summary feeds
    (`oddsApiRequired = False`, `path = "free"`), grade paper ledger picks, compute
    box-score residuals, and emit `brain/feeds/<date>/nba_settlement_residuals.jsonl`.
    """
    eff_date = slate_date or _default_settlement_date()
    yyyymmdd = eff_date.replace("-", "")

    eff_sb = (
        dict(scoreboard_data)
        if scoreboard_data is not None
        else fetch_espn_scoreboard(date_yyyymmdd=yyyymmdd, use_cache=use_cache)
    )
    events = list(eff_sb.get("events") or [])

    dossier_map: Dict[str, Dict[str, Any]] = _load_dossiers_for_date(eff_date, engine_dir=engine_dir)
    for d in dossiers or []:
        m_str = to_ascii(str(d.get("matchup") or "")).upper()
        if m_str:
            dossier_map[m_str] = dict(d)

    picks_by_matchup: Dict[str, List[Mapping[str, Any]]] = {}
    picks_by_game_id: Dict[str, List[Mapping[str, Any]]] = {}
    for pk in paper_ledger_entries or []:
        m_str = to_ascii(str(pk.get("matchup") or "")).upper()
        gid_str = to_ascii(str(pk.get("gameId") or ""))
        if m_str:
            picks_by_matchup.setdefault(m_str, []).append(pk)
        if gid_str:
            picks_by_game_id.setdefault(gid_str, []).append(pk)

    feed_records: List[Dict[str, Any]] = []
    graded_picks_all: List[Dict[str, Any]] = []
    settled_games_count = 0
    pending_games_count = 0

    for ev in events:
        eid = to_ascii(str(ev.get("event_id") or ""))
        away = normalize_nba_team(ev.get("away_team"))
        home = normalize_nba_team(ev.get("home_team"))
        if not away or not home:
            continue
        matchup = f"{away}@{home}"
        state = str(ev.get("status_state") or "").lower()

        if state != "post":
            pending_games_count += 1
            for pk in picks_by_game_id.get(eid) or picks_by_matchup.get(matchup) or []:
                graded_picks_all.append(
                    grade_paper_pick(
                        pk,
                        {
                            "event_id": eid,
                            "away_team": away,
                            "home_team": home,
                            "matchup": matchup,
                            "status_state": state,
                        },
                    )
                )
            continue

        if summaries_by_event is not None and eid in summaries_by_event:
            summary = dict(summaries_by_event[eid])
        else:
            summary = fetch_espn_game_summary(eid, use_cache=use_cache)

        box = extract_espn_boxscore_metrics(ev, summary)
        settled_games_count += 1

        game_picks = list(picks_by_game_id.get(eid) or [])
        if not game_picks:
            game_picks = list(picks_by_matchup.get(matchup) or [])
        graded_game = [grade_paper_pick(pk, box) for pk in game_picks]
        graded_picks_all.extend(graded_game)

        residuals = compute_boxscore_residuals(dossier_map.get(matchup), box)

        rec = {
            "schema": "nba_settlement_residual_v1",
            "slate_date": eff_date,
            "settled_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "path": "free",
            "oddsApiRequired": False,
            "paidSupplement": None,
            "event_id": eid,
            "matchup": matchup,
            "realized_boxscore": {
                "home_pts": box["home_pts"],
                "away_pts": box["away_pts"],
                "total_pts": box["total_pts"],
                "margin": box["margin"],
                "n_ot": box["n_ot"],
                "realized_pace": box["realized_pace"],
                "home_reb": box["home_reb"],
                "away_reb": box["away_reb"],
                "home_ast": box["home_ast"],
                "away_ast": box["away_ast"],
            },
            "residuals": residuals,
            "graded_paper_picks": graded_game,
        }
        feed_records.append(rec)

    feed_path: Optional[Path] = None
    if write_feed:
        feed_dir = feeds_root_dir / eff_date
        feed_dir.mkdir(parents=True, exist_ok=True)
        feed_path = feed_dir / "nba_settlement_residuals.jsonl"
        lines = [json.dumps(r, ensure_ascii=True) for r in feed_records]
        feed_path.write_text(("\n".join(lines) + "\n") if lines else "", encoding="ascii")

    wins = sum(1 for g in graded_picks_all if g["status"] == "WON")
    losses = sum(1 for g in graded_picks_all if g["status"] == "LOST")
    pushes = sum(1 for g in graded_picks_all if g["status"] == "PUSH")
    voids = sum(1 for g in graded_picks_all if g["status"] == "VOID")
    pending = sum(1 for g in graded_picks_all if g["status"] == "PENDING")
    net_units = round(sum(float(g.get("net_units") or 0.0) for g in graded_picks_all), 4)

    return {
        "schema": "gse_nba_free_first_settlement_v1",
        "slate_date": eff_date,
        "path": "free",
        "oddsApiRequired": False,
        "paidSupplement": None,
        "events_total": len(events),
        "settled_games_count": settled_games_count,
        "pending_games_count": pending_games_count,
        "paper_ledger_record": {
            "wins": wins,
            "losses": losses,
            "pushes": pushes,
            "voids": voids,
            "pending": pending,
            "net_units": net_units,
        },
        "graded_picks": graded_picks_all,
        "feed_records_count": len(feed_records),
        "feed_path": str(feed_path) if feed_path is not None else None,
        "records": feed_records,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Free-first ESPN NBA postgame settlement grader & residual emitter."
    )
    parser.add_argument("--date", default=None, help="Slate date YYYY-MM-DD (default: yesterday ET)")
    parser.add_argument("--no-cache", action="store_true", help="Bypass live feed disk cache")
    parser.add_argument("--paper-card", default=None, help="Optional JSON file containing paper ledger picks")
    args = parser.parse_args(argv)

    paper_picks: List[Mapping[str, Any]] = []
    if args.paper_card:
        raw_card = json.loads(Path(args.paper_card).read_text(encoding="ascii"))
        if isinstance(raw_card, list):
            paper_picks = raw_card
        elif isinstance(raw_card, Mapping):
            paper_picks = list(
                raw_card.get("selected_paper_plays")
                or (raw_card.get("stage5_slate_selection") or {}).get("selected_paper_plays")
                or []
            )

    res = settle_nba_slate_free_first(
        slate_date=args.date,
        use_cache=not args.no_cache,
        paper_ledger_entries=paper_picks,
        write_feed=True,
    )
    print(
        json.dumps(
            {
                "slate_date": res["slate_date"],
                "path": res["path"],
                "oddsApiRequired": res["oddsApiRequired"],
                "settled_games_count": res["settled_games_count"],
                "pending_games_count": res["pending_games_count"],
                "paper_ledger_record": res["paper_ledger_record"],
                "feed_records_count": res["feed_records_count"],
                "feed_path": res["feed_path"],
            },
            indent=2,
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
