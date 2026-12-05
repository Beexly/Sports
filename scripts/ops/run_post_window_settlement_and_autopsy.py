#!/usr/bin/env python3
"""Free-Path Post-Window Settlement & Learning Loop Autopsy Engine.

Evaluates completed games from the authoritative ESPN scoreboard and DraftKings
consensus lines without requiring paid third-party APIs.

Emits trainer-ready learning-loop feeds strictly into:
  brain/feeds/<YYYY-MM-DD>/post_window_autopsy_{season}_w{week}_{window}.jsonl

HARD RULE (AGENTS.md Direct-to-Mind):
  NEVER write directly to brain/mind.jsonl! The Windows trainer owns mind.jsonl.
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.engine.continuous_multigrain_learning_loop import (
    DEFAULT_MULTIGRAIN_PRIORS_PATH,
    grade_completed_game_snaps_and_plays,
    predict_presnap_state_distribution,
    update_multigrain_empirical_bayes_priors,
)

ESPN_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
ESPN_SUMMARY_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary"


def resolve_window_for_event(event: Dict[str, Any]) -> str:
    """Classify ESPN event into canonical window: tnf, black_friday, sat, sun_intl, sun_early, sun_late, snf, mnf."""
    date_str = str(event.get("date") or "")
    if not date_str:
        return "sun_early"
    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        return "sun_early"

    weekday = dt.weekday()  # Monday=0, Tuesday=1, Wednesday=2, Thursday=3, Friday=4, Saturday=5, Sunday=6
    hour_utc = dt.hour + dt.minute / 60.0

    if weekday == 3:  # Thursday evening / Friday early UTC
        return "tnf"
    elif weekday == 4:
        if hour_utc < 6.0:  # Thursday night game spilling into Friday 01:15 UTC
            return "tnf"
        return "black_friday"
    elif weekday == 5:  # Saturday slate
        return "sat"
    elif weekday == 6:  # Sunday
        if hour_utc < 16.0:  # 9:30 AM EST (14:30 UTC) Munich / London
            return "sun_intl"
        elif hour_utc < 20.0:  # 1:00 PM EST (18:00 UTC)
            return "sun_early"
        elif hour_utc < 23.5:  # 4:05 / 4:25 PM EST (21:05/21:25 UTC)
            return "sun_late"
        else:  # 8:20 PM EST (01:20 UTC Monday)
            return "snf"
    elif weekday == 0:  # Monday UTC
        if hour_utc < 6.0:  # Sunday Night Football (01:20 UTC Monday)
            return "snf"
        elif hour_utc >= 20.0:  # Monday afternoon / evening
            return "mnf"
        else:
            return "sun_late"
    elif weekday == 1 and hour_utc < 6.0:  # Monday Night Football (01:15 UTC Tuesday)
        return "mnf"

    return "sun_early"


def parse_game_scores_and_market(event: Dict[str, Any]) -> Dict[str, Any]:
    """Extract scores, team abbreviations, and market closing numbers from ESPN event."""
    comp = (event.get("competitions") or [{}])[0]
    away_ab, home_ab = "", ""
    away_score, home_score = 0, 0
    away_name, home_name = "", ""

    for competitor in comp.get("competitors") or []:
        ab = str((competitor.get("team") or {}).get("abbreviation") or "").upper()
        if ab == "LA":
            ab = "LAR"
        elif ab == "WSH":
            ab = "WAS"
        name = str((competitor.get("team") or {}).get("displayName") or ab)
        raw_score = competitor.get("score")
        score = int(raw_score) if raw_score is not None and str(raw_score).isdigit() else 0

        if competitor.get("homeAway") == "home":
            home_ab = ab
            home_name = name
            home_score = score
        else:
            away_ab = ab
            away_name = name
            away_score = score

    status_obj = event.get("status") or {}
    type_obj = status_obj.get("type") or {}
    is_completed = bool(type_obj.get("completed", False)) or str(type_obj.get("state")) == "post"
    status_name = str(type_obj.get("name") or "")

    odds_list = comp.get("odds") or []
    dk_odds = odds_list[0] if odds_list else {}
    over_under = float(dk_odds.get("overUnder") or 0.0)
    spread_val = float(dk_odds.get("spread") or 0.0)
    details = str(dk_odds.get("details") or "")

    # Extract moneyline odds
    ml_home = None
    ml_away = None
    ml_obj = dk_odds.get("moneyline") or {}
    try:
        ml_home = int((ml_obj.get("home") or {}).get("close", {}).get("odds") or 0)
    except (TypeError, ValueError) as exc:
        logger.debug("Skipping home moneyline close odds parse: %s", exc)
    try:
        ml_away = int((ml_obj.get("away") or {}).get("close", {}).get("odds") or 0)
    except (TypeError, ValueError) as exc:
        logger.debug("Skipping away moneyline close odds parse: %s", exc)

    return {
        "event_id": str(event.get("id") or ""),
        "matchup": f"{away_ab}@{home_ab}",
        "away_team": away_ab,
        "home_team": home_ab,
        "away_name": away_name,
        "home_name": home_name,
        "away_score": away_score,
        "home_score": home_score,
        "is_completed": is_completed,
        "status_name": status_name,
        "kickoff_utc": event.get("date"),
        "over_under": over_under,
        "spread": spread_val,
        "details": details,
        "moneyline_home": ml_home,
        "moneyline_away": ml_away,
    }


def _norm_person_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", str(name or "").lower())
    tokens = [t for t in cleaned.split() if t not in {"jr", "sr", "ii", "iii", "iv", "v"}]
    return " ".join(tokens)


def refresh_espn_scoreboard_preserving_odds(
    sb_file: Path,
    *,
    season: int,
    week: int,
    timeout: float = 12.0,
) -> Dict[str, Any]:
    """Fetch live ESPN NFL scoreboard and merge scores/status while preserving prior closing odds."""
    existing_odds_by_id: Dict[str, List[Dict[str, Any]]] = {}
    existing_data: Dict[str, Any] = {}
    if sb_file.is_file():
        try:
            existing_data = json.loads(sb_file.read_text(encoding="utf-8"))
            for ev in existing_data.get("events") or []:
                ev_id = str(ev.get("id") or "")
                comp = (ev.get("competitions") or [{}])[0]
                odds = comp.get("odds") or []
                if ev_id and odds:
                    existing_odds_by_id[ev_id] = odds
        except Exception:
            existing_data = {}

    url = f"{ESPN_SCOREBOARD_URL}?dates={int(season)}&seasontype=2&week={int(week)}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 GSE-Autopsy/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            live_data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        if existing_data:
            return existing_data
        raise FileNotFoundError(
            f"Authoritative ESPN scoreboard unavailable offline and missing at: {sb_file}"
        ) from exc

    # Preserve DraftKings closing odds when ESPN strips odds after game goes STATUS_FINAL
    for ev in live_data.get("events") or []:
        ev_id = str(ev.get("id") or "")
        comp_list = ev.get("competitions") or []
        if not comp_list:
            continue
        comp = comp_list[0]
        if not (comp.get("odds") or []) and ev_id in existing_odds_by_id:
            comp["odds"] = existing_odds_by_id[ev_id]

    sb_file.parent.mkdir(parents=True, exist_ok=True)
    sb_file.write_text(json.dumps(live_data, indent=2), encoding="utf-8")
    return live_data


def _parse_espn_summary_boxscore(summary_json: Dict[str, Any]) -> Dict[str, Any]:
    """Extract team passing/rushing totals and per-player stats from ESPN summary JSON."""
    box = summary_json.get("boxscore") or {}
    teams_out: Dict[str, Dict[str, float]] = {}
    players_out: Dict[Tuple[str, str], Dict[str, float]] = {}

    for tm_entry in box.get("players") or []:
        tm_ab = str((tm_entry.get("team") or {}).get("abbreviation") or "").upper()
        if tm_ab == "LA":
            tm_ab = "LAR"
        elif tm_ab == "WSH":
            tm_ab = "WAS"
        tm_totals = {"pass_yds": 0.0, "pass_tds": 0.0, "rush_yds": 0.0, "rush_tds": 0.0}
        for cat in tm_entry.get("statistics") or []:
            cname = str(cat.get("name") or "").lower()
            labels = [str(lb).upper() for lb in (cat.get("labels") or [])]
            for ath_row in cat.get("athletes") or []:
                disp = str(((ath_row.get("athlete") or {}).get("displayName")) or "").strip()
                norm_disp = _norm_person_name(disp)
                stats_arr = ath_row.get("stats") or []
                stat_map = {labels[i]: stats_arr[i] for i in range(min(len(labels), len(stats_arr)))}
                rec = players_out.setdefault((tm_ab, norm_disp), {"name": disp})  # type: ignore[arg-type]

                def _num(k: str, _sm: Dict[str, Any] = stat_map) -> float:
                    raw = str(_sm.get(k, "0") or "0")
                    if "/" in raw:
                        raw = raw.split("/")[0]
                    if "-" in raw and not raw.startswith("-"):
                        raw = raw.split("-")[0]
                    try:
                        return float(raw)
                    except ValueError:
                        return 0.0

                if cname == "passing":
                    py = _num("YDS")
                    ptd = _num("TD")
                    ints = _num("INT")
                    comp_att = str(stat_map.get("C/ATT", "0/0"))
                    parts = comp_att.split("/")
                    pc = float(parts[0]) if len(parts) == 2 and parts[0].isdigit() else 0.0
                    pa = float(parts[1]) if len(parts) == 2 and parts[1].isdigit() else 0.0
                    tm_totals["pass_yds"] += py
                    tm_totals["pass_tds"] += ptd
                    rec["pass_yds"] = rec.get("pass_yds", 0.0) + py
                    rec["pass_tds"] = rec.get("pass_tds", 0.0) + ptd
                    rec["interceptions"] = rec.get("interceptions", 0.0) + ints
                    rec["pass_completions"] = rec.get("pass_completions", 0.0) + pc
                    rec["pass_attempts"] = rec.get("pass_attempts", 0.0) + pa
                elif cname == "rushing":
                    ry = _num("YDS")
                    rcar = _num("CAR")
                    rtd = _num("TD")
                    tm_totals["rush_yds"] += ry
                    tm_totals["rush_tds"] += rtd
                    rec["rush_yds"] = rec.get("rush_yds", 0.0) + ry
                    rec["carries"] = rec.get("carries", 0.0) + rcar
                    rec["rush_tds"] = rec.get("rush_tds", 0.0) + rtd
                elif cname == "receiving":
                    recy = _num("YDS")
                    recs = _num("REC")
                    rectd = _num("TD")
                    rec["rec_yds"] = rec.get("rec_yds", 0.0) + recy
                    rec["receptions"] = rec.get("receptions", 0.0) + recs
                    rec["rec_tds"] = rec.get("rec_tds", 0.0) + rectd
        teams_out[tm_ab] = tm_totals

    return {"teams": teams_out, "players": players_out}


def _fetch_espn_summary_safe(event_id: str, timeout: float = 10.0) -> Optional[Dict[str, Any]]:
    if not event_id:
        return None
    try:
        url = f"{ESPN_SUMMARY_URL}?event={event_id}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 GSE-Autopsy/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _extract_summary_weather(sum_json: Dict[str, Any]) -> Tuple[float, bool, bool]:
    gi = sum_json.get("gameInfo") or {}
    venue = gi.get("venue") or {}
    is_dome = bool(venue.get("indoor", False))
    wx = gi.get("weather") or {}
    disp = str(wx.get("displayValue") or "").lower()
    wind = 0.0
    m = re.search(r"(\d+)\s*mph", disp)
    if m:
        wind = float(m.group(1))
    precip = any(tok in disp for tok in ("rain", "snow", "shower", "sleet", "storm"))
    return (0.0 if is_dome else wind), (False if is_dome else precip), is_dome


def compare_game_against_dossier(
    game: Dict[str, Any],
    *,
    week: int,
    repo_root: Path = REPO_ROOT,
    fetch_boxscore: bool = True,
    summary_json: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Compare completed game actuals (team + boxscore players) vs pregame dossier projections."""
    if not game.get("is_completed"):
        return None
    away = game["away_team"]
    home = game["home_team"]
    candidates = [
        repo_root / "data" / "engine" / f"connected_workflow_dossier_{away.lower()}_{home.lower()}_week{week}.json",
    ]
    if away == "WAS":
        candidates.append(repo_root / "data" / "engine" / f"connected_workflow_dossier_wsh_{home.lower()}_week{week}.json")
    if home == "WAS":
        candidates.append(repo_root / "data" / "engine" / f"connected_workflow_dossier_{away.lower()}_wsh_week{week}.json")

    dossier_path = next((p for p in candidates if p.is_file()), None)
    if dossier_path is None:
        return None

    try:
        dossier = json.loads(dossier_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    s34 = dossier.get("stage3_4_conserved_post_sim_projections") or {}
    tp = s34.get("team_post_sim_projections") or {}
    ap = s34.get("athlete_post_sim_projections") or {}
    s5 = dossier.get("stage5_360_conjunction_gate") or {}

    aw_proj = tp.get(away) or tp.get("WSH" if away == "WAS" else away) or {}
    hm_proj = tp.get(home) or tp.get("WSH" if home == "WAS" else home) or {}

    aw_pts_proj = float((aw_proj.get("points") or {}).get("mean", 0.0))
    hm_pts_proj = float((hm_proj.get("points") or {}).get("mean", 0.0))
    aw_pass_proj = float((aw_proj.get("pass_yds") or {}).get("mean", 0.0))
    hm_pass_proj = float((hm_proj.get("pass_yds") or {}).get("mean", 0.0))
    aw_rush_proj = float((aw_proj.get("rush_yds") or {}).get("mean", 0.0))
    hm_rush_proj = float((hm_proj.get("rush_yds") or {}).get("mean", 0.0))

    act_margin = game["home_score"] - game["away_score"]
    proj_margin = hm_pts_proj - aw_pts_proj
    act_total = game["home_score"] + game["away_score"]
    proj_total = hm_pts_proj + aw_pts_proj

    box_parsed: Dict[str, Any] = {"teams": {}, "players": {}}
    if isinstance(summary_json, dict) and summary_json:
        box_parsed = _parse_espn_summary_boxscore(summary_json)
    elif fetch_boxscore and game.get("event_id"):
        fetched_sum = _fetch_espn_summary_safe(str(game["event_id"]))
        if fetched_sum:
            box_parsed = _parse_espn_summary_boxscore(fetched_sum)

    tm_box = box_parsed.get("teams") or {}
    aw_act_box = tm_box.get(away) or {}
    hm_act_box = tm_box.get(home) or {}

    player_errors: List[Dict[str, Any]] = []
    pl_box = box_parsed.get("players") or {}
    if pl_box:
        for p_name, p_rec in ap.items():
            p_tm = str(p_rec.get("team") or "").upper()
            p_tm_norm = "WAS" if p_tm == "WSH" else ("LAR" if p_tm == "LA" else p_tm)
            act_row = pl_box.get((p_tm_norm, _norm_person_name(p_name)))
            if not act_row:
                continue
            projs = p_rec.get("projections") or {}
            pos = str(p_rec.get("position") or "").upper()
            if pos == "QB" and "pass_yds" in projs and "pass_yds" in act_row:
                p_m = float((projs["pass_yds"] or {}).get("mean", 0.0))
                if p_m <= 0.0 and float(act_row.get("pass_attempts", 0.0)) < 10.0:
                    continue
                player_errors.append({
                    "player": p_name, "team": p_tm_norm, "position": pos, "stat": "pass_yds",
                    "projected": round(p_m, 2), "actual": round(act_row["pass_yds"], 2),
                    "error": round(p_m - act_row["pass_yds"], 2),
                })
            if pos == "RB" and "rush_yds" in projs and "rush_yds" in act_row:
                p_m = float((projs["rush_yds"] or {}).get("mean", 0.0))
                player_errors.append({
                    "player": p_name, "team": p_tm_norm, "position": pos, "stat": "rush_yds",
                    "projected": round(p_m, 2), "actual": round(act_row["rush_yds"], 2),
                    "error": round(p_m - act_row["rush_yds"], 2),
                })
            if pos in ("WR", "TE") and "rec_yds" in projs and "rec_yds" in act_row:
                p_m = float((projs["rec_yds"] or {}).get("mean", 0.0))
                player_errors.append({
                    "player": p_name, "team": p_tm_norm, "position": pos, "stat": "rec_yds",
                    "projected": round(p_m, 2), "actual": round(act_row["rec_yds"], 2),
                    "error": round(p_m - act_row["rec_yds"], 2),
                })

    return {
        "dossier_file": dossier_path.name,
        "qb1_projected": (dossier.get("stage0_roster_and_board_allowlist") or {}).get("confirmed_qb1", {}),
        "projected_away_pts": round(aw_pts_proj, 2),
        "projected_home_pts": round(hm_pts_proj, 2),
        "actual_away_pts": game["away_score"],
        "actual_home_pts": game["home_score"],
        "team_points_mae": round(0.5 * (abs(aw_pts_proj - game["away_score"]) + abs(hm_pts_proj - game["home_score"])), 2),
        "spread_error_pts": round(abs(proj_margin - act_margin), 2),
        "total_error_pts": round(abs(proj_total - act_total), 2),
        "projected_away_pass_yds": round(aw_pass_proj, 2),
        "projected_home_pass_yds": round(hm_pass_proj, 2),
        "actual_away_pass_yds": round(float(aw_act_box.get("pass_yds", 0.0)), 2) if aw_act_box else None,
        "actual_home_pass_yds": round(float(hm_act_box.get("pass_yds", 0.0)), 2) if hm_act_box else None,
        "projected_away_rush_yds": round(aw_rush_proj, 2),
        "projected_home_rush_yds": round(hm_rush_proj, 2),
        "actual_away_rush_yds": round(float(aw_act_box.get("rush_yds", 0.0)), 2) if aw_act_box else None,
        "actual_home_rush_yds": round(float(hm_act_box.get("rush_yds", 0.0)), 2) if hm_act_box else None,
        "player_errors_count": len(player_errors),
        "player_yards_mae": round(sum(abs(e["error"]) for e in player_errors) / len(player_errors), 2) if player_errors else None,
        "top_player_misses": sorted(player_errors, key=lambda e: -abs(e["error"]))[:8],
        "stage5_game_lines": [
            {
                "market": gl.get("market"),
                "selection": gl.get("selection"),
                "post_sim_prob": gl.get("post_sim_prob"),
                "market_prob_devig": gl.get("market_prob_devig"),
                "net_edge": gl.get("net_edge"),
                "decision": gl.get("decision"),
            }
            for gl in (s5.get("game_line_evaluations") or [])
        ],
    }


def grade_completed_game(game: Dict[str, Any]) -> Dict[str, Any]:
    """Grade spread, total, and moneyline results against market lines (PENDING if incomplete)."""
    if not game.get("is_completed"):
        return {
            "is_graded": False,
            "margin": None,
            "total_points": None,
            "spread_result": "PENDING",
            "total_result": "PENDING",
            "ml_result": "PENDING",
        }

    home_score = game["home_score"]
    away_score = game["away_score"]
    margin = home_score - away_score
    total_points = home_score + away_score

    # Spread grading: spread is home point spread (e.g. -2.5 means home is favored by 2.5)
    spread = game["spread"]
    if game.get("details") or spread != 0.0:
        if margin + spread > 0:
            spread_result = "HOME_COVER"
        elif margin + spread < 0:
            spread_result = "AWAY_COVER"
        else:
            spread_result = "PUSH"
    else:
        spread_result = "UNAVAILABLE"

    # Total grading
    ou = game["over_under"]
    if ou > 0:
        if total_points > ou:
            total_result = "OVER"
        elif total_points < ou:
            total_result = "UNDER"
        else:
            total_result = "PUSH"
    else:
        total_result = "UNAVAILABLE"

    # ML grading
    if margin > 0:
        ml_result = "HOME_WIN"
    elif margin < 0:
        ml_result = "AWAY_WIN"
    else:
        ml_result = "TIE"

    return {
        "is_graded": True,
        "margin": margin,
        "total_points": total_points,
        "spread_result": spread_result,
        "total_result": total_result,
        "ml_result": ml_result,
    }


def synthesize_autopsy_learning_record(
    game: Dict[str, Any],
    grading: Dict[str, Any],
    season: int,
    week: int,
    window: str,
    projection_autopsy: Optional[Dict[str, Any]] = None,
    multigrain_snap_autopsy: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Generate a clean, structured trainer-ready learning loop record."""
    matchup = game["matchup"]
    away = game["away_team"]
    home = game["home_team"]

    if game["is_completed"]:
        proj_note = ""
        if projection_autopsy:
            proj_note = (
                f"\nPregame Dossier Projection: {away} {projection_autopsy['projected_away_pts']} - "
                f"{home} {projection_autopsy['projected_home_pts']} "
                f"(Team Pts MAE={projection_autopsy['team_points_mae']}, "
                f"Spread Err={projection_autopsy['spread_error_pts']}, "
                f"Total Err={projection_autopsy['total_error_pts']})."
            )
        prompt = (
            f"NFL {season} Week {week} Post-Game Autopsy: {matchup} ({window.upper()}).\n"
            f"Final Score: {away} {game['away_score']}, {home} {game['home_score']} (Total {grading['total_points']}).\n"
            f"Closing Lines: Spread {game['details']} ({game['spread']}), Over/Under {game['over_under']}.\n"
            f"Outcomes: Spread {grading['spread_result']}, Total {grading['total_result']}, Moneyline {grading['ml_result']}."
            f"{proj_note}\n"
            f"Analyze key situational catalysts, trench pressure rates, and pass/run script elasticity."
        )
        completion = (
            f"Autopsy Review for {matchup}:\n"
            f"1. Score Dynamics: {home} finished with margin {grading['margin']:+d} against spread {game['spread']}.\n"
            f"2. Total Calibration: Combined points ({grading['total_points']}) settled {grading['total_result']} vs {game['over_under']}.\n"
            f"3. Situational Feedback: Graded via live ESPN scoreboard + boxscore autopsy. Model weights updated for situational elasticity."
        )
    else:
        prompt = (
            f"NFL {season} Week {week} Pre-Game Expectation: {matchup} ({window.upper()}).\n"
            f"Status: {game['status_name']}. Scheduled kickoff: {game['kickoff_utc']}.\n"
            f"Closing Lines: Spread {game['details']}, Over/Under {game['over_under']}."
        )
        completion = (
            f"Pre-settlement expectation established for {matchup}. Awaiting official post-game scoreboard settlement."
        )

    rec_out: Dict[str, Any] = {
        "schema": "gse-post-window-autopsy-feed-v2",
        "season": season,
        "week": week,
        "window": window,
        "matchup": matchup,
        "event_id": game["event_id"],
        "is_completed": game["is_completed"],
        "game_summary": {
            "away_team": away,
            "home_team": home,
            "away_score": game["away_score"],
            "home_score": game["home_score"],
            "margin": grading["margin"] if game["is_completed"] else None,
            "total_points": grading["total_points"] if game["is_completed"] else None,
            "spread": game["spread"],
            "details": game["details"],
            "over_under": game["over_under"],
        },
        "grading": grading,
        "trainer_prompt": prompt,
        "trainer_completion": completion,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
    }
    if projection_autopsy is not None:
        rec_out["projection_autopsy"] = projection_autopsy
    if multigrain_snap_autopsy is not None:
        rec_out["multigrain_snap_autopsy"] = multigrain_snap_autopsy
    return rec_out


def _sync_deduped_grading_corpus(
    repo_root: Path,
    completed_records: List[Dict[str, Any]],
) -> int:
    """Deduplicate data/corpus/grading_feedback_records.jsonl by game_id and upsert Week 10 grades."""
    corpus_path = repo_root / "data" / "corpus" / "grading_feedback_records.jsonl"
    by_gid: Dict[str, Dict[str, Any]] = {}
    if corpus_path.is_file():
        for raw_line in corpus_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            gid = str(obj.get("game_id") or "")
            if gid:
                by_gid[gid] = obj

    for rec in completed_records:
        if not rec.get("is_completed"):
            continue
        gs = rec["game_summary"]
        gid = f"{rec['season']}_{int(rec['week']):02d}_{gs['away_team']}_{gs['home_team']}"
        autopsy = rec.get("projection_autopsy") or {}
        by_gid[gid] = {
            "game_id": gid,
            "season": int(rec["season"]),
            "week": int(rec["week"]),
            "matchup": f"{gs['away_team']} @ {gs['home_team']}",
            "actual_score": f"{gs['away_team']} {gs['away_score']} - {gs['home_team']} {gs['home_score']}",
            "projected_score": (
                f"{gs['away_team']} {autopsy.get('projected_away_pts')} - "
                f"{gs['home_team']} {autopsy.get('projected_home_pts')}"
                if autopsy
                else None
            ),
            "spread_result": rec["grading"]["spread_result"],
            "total_result": rec["grading"]["total_result"],
            "ml_result": rec["grading"]["ml_result"],
            "team_points_mae": autopsy.get("team_points_mae"),
            "spread_error_pts": autopsy.get("spread_error_pts"),
            "total_error_pts": autopsy.get("total_error_pts"),
            "graded_utc": rec["generated_utc"],
        }

    corpus_path.parent.mkdir(parents=True, exist_ok=True)
    with corpus_path.open("w", encoding="utf-8") as fh:
        for gid in sorted(by_gid.keys()):
            fh.write(json.dumps(by_gid[gid], separators=(",", ":")) + "\n")
    return len(by_gid)


def grade_sealed_sniper_card_and_clv(
    repo_root: Path,
    season: int,
    week: int,
    completed_games: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Grade sealed Sniper card plays against completed games and compute realized open->close CLV."""
    manifest_p = repo_root / "data" / "published" / "active_member_delivery_manifest.json"
    if not manifest_p.is_file():
        return {"available": False, "reason": "missing_manifest", "graded_plays": []}
    try:
        m_doc = json.loads(manifest_p.read_text(encoding="utf-8"))
        card_rel = str(m_doc.get("calibrated_card_relpath") or "")
        card_p = repo_root / card_rel if card_rel.startswith("data/") and ".." not in card_rel else None
        if not (card_p and card_p.is_file()):
            return {"available": False, "reason": "missing_calibrated_card", "graded_plays": []}
        c_doc = json.loads(card_p.read_text(encoding="utf-8"))
    except Exception:
        return {"available": False, "reason": "unreadable_manifest_or_card", "graded_plays": []}

    snap_path = repo_root / "data" / "audits" / f"clv_prekick_snapshots_{int(season)}.jsonl"
    snaps_by_pick: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if snap_path.is_file():
        for ln in snap_path.read_text(encoding="utf-8").splitlines():
            s = ln.strip()
            if not s:
                continue
            try:
                obj = json.loads(s)
            except Exception:
                continue
            pid = str(obj.get("pick_id") or "")
            ph = str(obj.get("phase") or "")
            if pid and ph:
                snaps_by_pick.setdefault(pid, {})[ph] = obj

    games_by_matchup = {
        str(g.get("matchup") or "").upper(): g
        for g in completed_games
        if g.get("is_completed")
    }
    graded_plays: List[Dict[str, Any]] = []
    wins, losses, pushes = 0, 0, 0
    net_units = 0.0
    brier_vals: List[float] = []
    clv_vals: List[float] = []

    for sp in c_doc.get("sniper_card") or []:
        m_key = str(sp.get("matchup") or "").upper()
        gm = games_by_matchup.get(m_key)
        if not gm:
            continue
        sel = str(sp.get("selection") or "").strip().upper()
        mkt = str(sp.get("market") or "SPREAD").upper()
        pick_id = str(sp.get("pickId") or "")
        line = float(sp.get("line") or 0.0)
        odds = float(sp.get("american_odds") or -110.0)
        p_mean = float(sp.get("p_mean") or 0.5)
        units = float(str(sp.get("units") or "0.5").rstrip("u") or 0.5)

        aw, hm = gm["away_team"], gm["home_team"]
        outcome: Optional[str] = None
        if mkt == "SPREAD":
            sel_team = sel.split()[0] if sel else ""
            if sel_team == hm:
                diff = (gm["home_score"] - gm["away_score"]) + line
            elif sel_team == aw:
                diff = (gm["away_score"] - gm["home_score"]) + line
            else:
                diff = 0.0
            outcome = "WIN" if diff > 0 else ("LOSS" if diff < 0 else "PUSH")
        elif mkt == "TOTAL":
            tot = gm["home_score"] + gm["away_score"]
            if "OVER" in sel:
                outcome = "WIN" if tot > line else ("LOSS" if tot < line else "PUSH")
            elif "UNDER" in sel:
                outcome = "WIN" if tot < line else ("LOSS" if tot > line else "PUSH")

        if outcome == "WIN":
            wins += 1
            mult = (odds / 100.0) if odds > 0 else (100.0 / abs(odds))
            u_delta = units * mult
            brier_vals.append((p_mean - 1.0) ** 2)
        elif outcome == "LOSS":
            losses += 1
            u_delta = -units
            brier_vals.append((p_mean - 0.0) ** 2)
        else:
            pushes += 1
            u_delta = 0.0
        net_units += u_delta

        pick_snaps = snaps_by_pick.get(pick_id, {})
        open_snap = pick_snaps.get("pre_slate") or pick_snaps.get("t24h") or pick_snaps.get("t90m_lock")
        close_snap = pick_snaps.get("t15m_close")
        realized_clv: Optional[float] = None
        if open_snap and close_snap and open_snap.get("shin_p_fair") is not None and close_snap.get("shin_p_fair") is not None:
            realized_clv = round(float(close_snap["shin_p_fair"]) - float(open_snap["shin_p_fair"]), 6)
            clv_vals.append(realized_clv)

        graded_plays.append({
            "pick_id": pick_id,
            "matchup": m_key,
            "market": mkt,
            "selection": sp.get("selection"),
            "line": line,
            "outcome": outcome,
            "units_delta": round(u_delta, 4),
            "p_mean": p_mean,
            "realized_clv": realized_clv,
        })

    return {
        "available": True,
        "season": int(season),
        "week": int(week),
        "record": f"{wins}-{losses}-{pushes}",
        "net_units": round(net_units, 4),
        "mean_brier": round(sum(brier_vals) / len(brier_vals), 6) if brier_vals else None,
        "mean_realized_clv": round(sum(clv_vals) / len(clv_vals), 6) if clv_vals else None,
        "graded_plays": graded_plays,
    }


def _hydrate_unsettled_events_from_local_live_games(
    window_games: List[Dict[str, Any]],
    *,
    repo_root: Path,
    season: int,
    week: int,
) -> int:
    """Hydrate final scores for pre-kickoff scoreboard snapshots from local w11_w12_live/games.parquet."""
    games_pq = repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"
    if not games_pq.is_file() or not any(not gm.get("is_completed") for gm in window_games):
        return 0
    try:
        import pandas as pd

        gdf = pd.read_parquet(games_pq)
        sub = gdf[(gdf["season"] == int(season)) & (gdf["week"] == int(week))].copy()
    except Exception:
        return 0
    if sub.empty:
        return 0

    by_espn: Dict[str, Any] = {}
    by_pair: Dict[Tuple[str, str], Any] = {}
    for row in sub.itertuples(index=False):
        aw_s = getattr(row, "away_score", None)
        hm_s = getattr(row, "home_score", None)
        if pd.isna(aw_s) or pd.isna(hm_s):
            continue
        espn_id = str(getattr(row, "espn", "") or "").strip()
        if espn_id.endswith(".0"):
            espn_id = espn_id[:-2]
        aw_ab = str(getattr(row, "away_team", "") or "").strip().upper()
        hm_ab = str(getattr(row, "home_team", "") or "").strip().upper()
        aw_ab = "LAR" if aw_ab == "LA" else ("WAS" if aw_ab == "WSH" else aw_ab)
        hm_ab = "LAR" if hm_ab == "LA" else ("WAS" if hm_ab == "WSH" else hm_ab)
        if espn_id:
            by_espn[espn_id] = (int(round(float(aw_s))), int(round(float(hm_s))))
        if aw_ab and hm_ab:
            by_pair[(aw_ab, hm_ab)] = (int(round(float(aw_s))), int(round(float(hm_s))))

    hydrated = 0
    for gm in window_games:
        if gm.get("is_completed"):
            continue
        scores = by_espn.get(str(gm.get("event_id") or "").strip()) or by_pair.get(
            (str(gm.get("away_team") or ""), str(gm.get("home_team") or ""))
        )
        if scores is not None:
            gm["away_score"], gm["home_score"] = scores
            gm["is_completed"] = True
            gm["status_name"] = "STATUS_FINAL"
            hydrated += 1
    return hydrated


def _grade_local_pbp_game_snaps(
    event_id: str,
    *,
    season: int,
    week: int,
    away_team: str,
    home_team: str,
    team_priors: Optional[Dict[str, Any]],
    repo_root: Path,
) -> Optional[Dict[str, Any]]:
    """Chronologically grade all scrimmage snaps for one completed game from local live PBP parquet."""
    pbp_pq = repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet"
    if not pbp_pq.is_file():
        return None
    try:
        import pandas as pd

        aw_norm = "LA" if away_team == "LAR" else away_team
        hm_norm = "LA" if home_team == "LAR" else home_team
        target_gid = f"{int(season)}_{int(week):02d}_{aw_norm}_{hm_norm}"
        want_cols = [
            "game_id", "play_id", "week", "posteam", "defteam", "qtr", "down",
            "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining",
            "play_type", "yards_gained", "touchdown", "sack", "interception",
            "fumble_lost", "wind", "roof", "weather",
        ]
        df = pd.read_parquet(pbp_pq, columns=want_cols)
        gdf = df[df["game_id"] == target_gid].copy()
    except Exception:
        return None
    if gdf.empty:
        return None

    gdf["play_id_int"] = pd.to_numeric(gdf["play_id"], errors="coerce").fillna(-1).astype("int64")
    scrim = gdf[
        gdf["play_type"].isin(["pass", "run", "punt", "field_goal"])
        & gdf["posteam"].notna()
        & (gdf["posteam"].astype(str) != "")
        & gdf["down"].isin([1, 2, 3, 4])
    ].sort_values("play_id_int", kind="mergesort")
    if scrim.empty:
        return None

    def _canon_tm(raw: Any) -> str:
        t = str(raw or "").strip().upper()
        return "LAR" if t == "LA" else ("WAS" if t == "WSH" else t)

    by_team: Dict[str, Dict[str, float]] = {}
    by_quarter: Dict[str, Dict[str, float]] = {}
    samples: List[Dict[str, Any]] = []
    total_snaps = 0
    pc_brier_sum = 0.0
    exp_brier_sum = 0.0
    dis_brier_sum = 0.0

    for row in scrim.itertuples(index=False):
        off = _canon_tm(getattr(row, "posteam", ""))
        deff = _canon_tm(getattr(row, "defteam", ""))
        if not off:
            continue
        ptype = str(getattr(row, "play_type", "") or "").lower()
        actual_call = "rush" if ptype == "run" else ptype
        if actual_call not in ("pass", "rush", "punt", "field_goal"):
            continue
        yds_raw = getattr(row, "yards_gained", 0.0)
        yds = 0.0 if pd.isna(yds_raw) else float(yds_raw)
        td_raw = getattr(row, "touchdown", 0)
        td = 0 if pd.isna(td_raw) else int(td_raw)
        sack_raw = getattr(row, "sack", 0)
        sack = 0 if pd.isna(sack_raw) else int(sack_raw)
        int_raw = getattr(row, "interception", 0)
        interception = 0 if pd.isna(int_raw) else int(int_raw)
        fumb_raw = getattr(row, "fumble_lost", 0)
        fumb = 0 if pd.isna(fumb_raw) else int(fumb_raw)

        is_exp = (
            (actual_call == "pass" and (yds >= 12.0 or (td == 1 and yds >= 8.0)))
            or (actual_call == "rush" and (yds >= 10.0 or (td == 1 and yds >= 6.0)))
        )
        is_dis = (
            (sack == 1)
            or (interception == 1)
            or (fumb == 1)
            or (actual_call == "rush" and yds < 0.0)
        )

        roof_s = str(getattr(row, "roof", "") or "").lower()
        is_dome = roof_s in ("dome", "closed")
        wx_s = str(getattr(row, "weather", "") or "").lower()
        wind_raw = getattr(row, "wind", 0.0)
        if is_dome:
            wind_v = 0.0
        elif not pd.isna(wind_raw):
            wind_v = float(wind_raw)
        else:
            m_w = re.search(r"(\d+)\s*mph", wx_s)
            wind_v = float(m_w.group(1)) if m_w else 0.0
        precip = False if is_dome else any(tok in wx_s for tok in ("rain", "snow", "shower", "sleet"))

        down_raw = getattr(row, "down", 1)
        down_i = 1 if pd.isna(down_raw) else int(down_raw)
        qtr_raw = getattr(row, "qtr", 1)
        qtr_i = 1 if pd.isna(qtr_raw) else int(qtr_raw)
        sec_raw = getattr(row, "game_seconds_remaining", 1800.0)
        sec_v = 1800.0 if pd.isna(sec_raw) else float(sec_raw)
        sd_raw = getattr(row, "score_differential", 0.0)
        sd_v = 0.0 if pd.isna(sd_raw) else float(sd_raw)
        yd_raw = getattr(row, "ydstogo", 10.0)
        yd_v = 10.0 if pd.isna(yd_raw) else float(yd_raw)
        yl_raw = getattr(row, "yardline_100", 75.0)
        yl_v = 75.0 if pd.isna(yl_raw) else float(yl_raw)

        tm_prior = (team_priors or {}).get(off) if isinstance(team_priors, dict) else None
        pred = predict_presnap_state_distribution(
            {
                "offense": off,
                "defense": deff,
                "quarter": qtr_i,
                "down": down_i,
                "ydstogo": yd_v,
                "yardline_100": yl_v,
                "score_diff": sd_v,
                "wind_mph": wind_v,
                "precipitation_active": precip,
                "is_dome": is_dome,
                "game_seconds_remaining": sec_v,
            },
            team_posterior=tm_prior,
        )
        probs = pred["playcall_probs"]
        pc_brier = 0.5 * sum(
            (probs[cls] - (1.0 if actual_call == cls else 0.0)) ** 2
            for cls in ("pass", "rush", "punt", "field_goal")
        )
        e_brier = (pred["explosive_prob"] - (1.0 if is_exp else 0.0)) ** 2
        d_brier = (pred["disruption_prob"] - (1.0 if is_dis else 0.0)) ** 2

        total_snaps += 1
        pc_brier_sum += pc_brier
        exp_brier_sum += e_brier
        dis_brier_sum += d_brier

        acc = by_team.setdefault(
            off,
            {
                "snaps": 0,
                "pass_actual": 0.0,
                "pass_expected": 0.0,
                "explosive_actual": 0.0,
                "explosive_expected": 0.0,
                "disruption_actual": 0.0,
                "disruption_expected": 0.0,
                "fourth_down_attempts": 0,
                "fourth_down_go_actual": 0.0,
                "fourth_down_go_expected": 0.0,
                "brier_sum": 0.0,
            },
        )
        acc["snaps"] += 1
        acc["pass_actual"] += 1.0 if actual_call == "pass" else 0.0
        acc["pass_expected"] += float(pred["pass_prob"])
        acc["explosive_actual"] += 1.0 if is_exp else 0.0
        acc["explosive_expected"] += float(pred["explosive_prob"])
        acc["disruption_actual"] += 1.0 if is_dis else 0.0
        acc["disruption_expected"] += float(pred["disruption_prob"])
        if down_i == 4:
            acc["fourth_down_attempts"] += 1
            acc["fourth_down_go_actual"] += 1.0 if actual_call in ("pass", "rush") else 0.0
            acc["fourth_down_go_expected"] += float(pred["go_for_it_prob"])
        acc["brier_sum"] += pc_brier

        qk = str(qtr_i)
        q_acc = by_quarter.setdefault(qk, {"snaps": 0, "brier_sum": 0.0})
        q_acc["snaps"] += 1
        q_acc["brier_sum"] += pc_brier

        if len(samples) < 25:
            samples.append(
                {
                    "play_id": str(getattr(row, "play_id_int", len(samples))),
                    "offense": off,
                    "quarter": qtr_i,
                    "down": down_i,
                    "ydstogo": yd_v,
                    "yardline_100": yl_v,
                    "presnap_score_diff": sd_v,
                    "actual_playcall": actual_call,
                    "pred_pass_prob": pred["pass_prob"],
                    "explosive_actual": bool(is_exp),
                    "disruption_actual": bool(is_dis),
                }
            )

    by_team_out = {
        tm: {
            "snaps": int(acc["snaps"]),
            "pass_actual": round(acc["pass_actual"], 4),
            "pass_expected": round(acc["pass_expected"], 4),
            "explosive_actual": round(acc["explosive_actual"], 4),
            "explosive_expected": round(acc["explosive_expected"], 4),
            "disruption_actual": round(acc["disruption_actual"], 4),
            "disruption_expected": round(acc["disruption_expected"], 4),
            "fourth_down_attempts": int(acc["fourth_down_attempts"]),
            "fourth_down_go_actual": round(acc["fourth_down_go_actual"], 4),
            "fourth_down_go_expected": round(acc["fourth_down_go_expected"], 4),
            "brier_sum": round(acc["brier_sum"], 6),
            "playcall_brier": round(acc["brier_sum"] / max(1, int(acc["snaps"])), 6),
        }
        for tm, acc in sorted(by_team.items())
    }
    by_quarter_out = {
        qk: {
            "snaps": int(acc["snaps"]),
            "snap_playcall_brier": round(acc["brier_sum"] / max(1, int(acc["snaps"])), 6),
        }
        for qk, acc in sorted(by_quarter.items())
    }
    denom = max(1, total_snaps)
    return {
        "schema": "gse.multigrain_snap_autopsy.v1",
        "event_id": str(event_id),
        "away_team": _canon_tm(away_team),
        "home_team": _canon_tm(home_team),
        "total_snaps_graded": total_snaps,
        "total_plays_graded": total_snaps,
        "snap_playcall_brier": round(pc_brier_sum / denom, 6),
        "explosive_brier": round(exp_brier_sum / denom, 6),
        "disruption_brier": round(dis_brier_sum / denom, 6),
        "by_team": by_team_out,
        "by_quarter": by_quarter_out,
        "sample_snap_predictions": samples,
    }


def run_post_window_settlement_and_autopsy(
    *,
    season: int = 2026,
    week: int = 10,
    window: str = "sun_early",
    scoreboard_path: Optional[Path | str] = None,
    output_feed_path: Optional[Path | str] = None,
    date_str: Optional[str] = None,
    repo_root: Path = REPO_ROOT,
    live_refresh: Optional[bool] = None,
    fetch_boxscore: Optional[bool] = None,
    sync_grading_corpus: Optional[bool] = None,
    sync_multigrain_priors: Optional[bool] = None,
    hydrate_from_live_pbp: Optional[bool] = None,
    refresh_confidence_tier_ledger: Optional[bool] = None,
) -> Dict[str, Any]:
    """Execute post-window settlement and generate trainer-ready learning feeds."""
    use_default_sb = scoreboard_path is None
    sb_file = (
        Path(scoreboard_path)
        if scoreboard_path
        else (repo_root / "data" / "engine" / f"espn_{season}_week{week}_scoreboard.json")
    )
    do_live = bool(use_default_sb) if live_refresh is None else bool(live_refresh)
    do_box = bool(use_default_sb) if fetch_boxscore is None else bool(fetch_boxscore)
    do_sync_corpus = bool(use_default_sb and output_feed_path is None) if sync_grading_corpus is None else bool(sync_grading_corpus)
    do_sync_priors = bool(do_sync_corpus) if sync_multigrain_priors is None else bool(sync_multigrain_priors)
    do_hydrate_pbp = bool((window == "mnf") and (not do_live)) if hydrate_from_live_pbp is None else bool(hydrate_from_live_pbp)
    do_refresh_conf_ledger = (
        bool(do_sync_corpus)
        if refresh_confidence_tier_ledger is None
        else bool(refresh_confidence_tier_ledger)
    )

    if do_live:
        sb_data = refresh_espn_scoreboard_preserving_odds(sb_file, season=season, week=week)
    else:
        if not sb_file.is_file():
            raise FileNotFoundError(f"Authoritative ESPN scoreboard not found: {sb_file}")
        sb_data = json.loads(sb_file.read_text(encoding="utf-8"))

    today_str = date_str or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_file = (
        Path(output_feed_path)
        if output_feed_path
        else (repo_root / "brain" / "feeds" / today_str / f"post_window_autopsy_{season}_w{week}_{window}.jsonl")
    )

    # HARD DIRECT-TO-MIND DOCTRINE SAFETY ENFORCEMENT
    resolved_out_str = str(out_file.resolve()).replace("\\", "/")
    if resolved_out_str.endswith("brain/mind.jsonl") or "/mind.jsonl" in resolved_out_str:
        raise RuntimeError(
            f"HARD SAFETY VIOLATION: run_post_window_settlement_and_autopsy attempted to write to {out_file}! "
            "Only the Windows trainer owns brain/mind.jsonl. Feeds must go to brain/feeds/<date>/."
        )

    events = sb_data.get("events") or []

    window_games: List[Dict[str, Any]] = []
    for ev in events:
        w = resolve_window_for_event(ev)
        if window == "all" or w == window:
            parsed = parse_game_scores_and_market(ev)
            parsed["detected_window"] = w
            window_games.append(parsed)

    if do_hydrate_pbp and window_games:
        _hydrate_unsettled_events_from_local_live_games(
            window_games, repo_root=repo_root, season=season, week=week
        )

    records: List[Dict[str, Any]] = []
    completed_count = 0
    pending_count = 0
    priors_path = (
        repo_root / "data" / "calibration" / f"multigrain_snap_play_game_priors_{int(season)}.json"
        if repo_root != REPO_ROOT
        else DEFAULT_MULTIGRAIN_PRIORS_PATH
    )
    total_snaps_graded_run = 0
    snap_games_graded_run = 0
    latest_priors_doc: Optional[Dict[str, Any]] = None

    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8") as fh:
        for gm in window_games:
            grading = grade_completed_game(gm)
            sum_json: Optional[Dict[str, Any]] = None
            mg_autopsy: Optional[Dict[str, Any]] = None
            if gm.get("is_completed") and gm.get("event_id"):
                existing_teams = (
                    json.loads(priors_path.read_text(encoding="utf-8")).get("teams")
                    if priors_path.is_file()
                    else None
                )
                if do_box:
                    sum_json = _fetch_espn_summary_safe(str(gm["event_id"]))
                    if sum_json:
                        w_mph, precip, dome = _extract_summary_weather(sum_json)
                        mg_autopsy = grade_completed_game_snaps_and_plays(
                            str(gm["event_id"]),
                            sum_json,
                            home_team=gm.get("home_team") or "",
                            away_team=gm.get("away_team") or "",
                            wind_mph=w_mph,
                            precipitation_active=precip,
                            is_dome=dome,
                            team_priors=existing_teams,
                        )
                if mg_autopsy is None and do_hydrate_pbp:
                    mg_autopsy = _grade_local_pbp_game_snaps(
                        str(gm["event_id"]),
                        season=season,
                        week=week,
                        away_team=gm.get("away_team") or "",
                        home_team=gm.get("home_team") or "",
                        team_priors=existing_teams,
                        repo_root=repo_root,
                    )
                if mg_autopsy is not None:
                    total_snaps_graded_run += int(mg_autopsy.get("total_snaps_graded") or 0)
                    if int(mg_autopsy.get("total_snaps_graded") or 0) > 0:
                        snap_games_graded_run += 1
                        if do_sync_priors:
                            latest_priors_doc = update_multigrain_empirical_bayes_priors(priors_path, mg_autopsy)

            proj_autopsy = compare_game_against_dossier(
                gm,
                week=week,
                repo_root=repo_root,
                fetch_boxscore=do_box,
                summary_json=sum_json,
            )
            if gm["is_completed"]:
                completed_count += 1
            else:
                pending_count += 1
            rec = synthesize_autopsy_learning_record(
                gm,
                grading,
                season,
                week,
                gm.get("detected_window") or window,
                projection_autopsy=proj_autopsy,
                multigrain_snap_autopsy=mg_autopsy,
            )
            records.append(rec)
            fh.write(json.dumps(rec, separators=(",", ":")) + "\n")

    corpus_count = _sync_deduped_grading_corpus(repo_root, records) if do_sync_corpus and completed_count > 0 else None
    sniper_settlement = (
        grade_sealed_sniper_card_and_clv(repo_root, season, week, [gm for gm in window_games if gm.get("is_completed")])
        if completed_count > 0
        else {"available": False, "reason": "no_completed_games", "graded_plays": []}
    )

    conf_ledger_refresh: Dict[str, Any] = {"refreshed": False, "skipped": True}
    if do_refresh_conf_ledger and (completed_count > 0 or refresh_confidence_tier_ledger is True):
        try:
            from scripts.ops.build_confidence_tier_ledger_and_drift import (
                build_confidence_tier_ledger_and_drift,
            )

            ledger_out = build_confidence_tier_ledger_and_drift(repo_root=repo_root)
            conf_ledger_refresh = {
                "refreshed": True,
                "skipped": False,
                "combined_decided_with_prob": int(
                    (ledger_out.get("deduplication") or {}).get("combined_decided_with_prob") or 0
                ),
            }
        except (OSError, ValueError, RuntimeError, KeyError, json.JSONDecodeError) as exc:
            logger.warning("Non-blocking confidence tier ledger refresh failed: %s", exc)
            conf_ledger_refresh = {"refreshed": False, "skipped": False, "error": str(exc)}

    autopsy_games = [r["projection_autopsy"] for r in records if isinstance(r.get("projection_autopsy"), dict)]
    summary = {
        "status": "PASS",
        "season": season,
        "week": week,
        "window": window,
        "scoreboard_source": str(sb_file),
        "total_window_games": len(window_games),
        "completed_games_graded": completed_count,
        "pending_games_cataloged": pending_count,
        "feed_output_path": str(out_file),
        "records_written": len(records),
        "deduped_grading_corpus_rows": corpus_count,
        "confidence_tier_ledger_refresh": conf_ledger_refresh,
        "multigrain_snap_learning": {
            "games_graded_in_run": snap_games_graded_run,
            "snaps_graded_in_run": total_snaps_graded_run,
            "priors_path": str(priors_path),
            "total_games_in_priors": int((latest_priors_doc or {}).get("games_graded") or 0) if latest_priors_doc else None,
            "total_snaps_in_priors": int((latest_priors_doc or {}).get("total_snaps_graded") or 0) if latest_priors_doc else None,
        },
        "sniper_card_settlement": sniper_settlement,
        "mean_team_points_mae": (
            round(sum(a["team_points_mae"] for a in autopsy_games) / len(autopsy_games), 2)
            if autopsy_games
            else None
        ),
        "mean_spread_error_pts": (
            round(sum(a["spread_error_pts"] for a in autopsy_games) / len(autopsy_games), 2)
            if autopsy_games
            else None
        ),
        "mean_total_error_pts": (
            round(sum(a["total_error_pts"] for a in autopsy_games) / len(autopsy_games), 2)
            if autopsy_games
            else None
        ),
        "games": [
            {
                "matchup": r["matchup"],
                "is_completed": r["is_completed"],
                "grading": r["grading"],
                "projection_autopsy": r.get("projection_autopsy"),
            }
            for r in records
        ],
    }
    return summary


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="GSE Free-Path Post-Window Settlement & Autopsy Engine")
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--week", type=int, default=10)
    parser.add_argument(
        "--window",
        default="sun_early",
        choices=("tnf", "black_friday", "sat", "sun_intl", "sun_early", "sun_late", "snf", "mnf", "all"),
        help="Target NFL kickoff window",
    )
    parser.add_argument("--scoreboard-path", default=None)
    parser.add_argument("--output-feed", default=None)
    parser.add_argument("--date", default=None, help="Feed directory date override (YYYY-MM-DD)")
    args = parser.parse_args(argv)

    res = run_post_window_settlement_and_autopsy(
        season=args.season,
        week=args.week,
        window=args.window,
        scoreboard_path=args.scoreboard_path,
        output_feed_path=args.output_feed,
        date_str=args.date,
    )
    print(
        f"[POST-WINDOW AUTOPSY] PASS | season={res['season']} | week={res['week']} | window={res['window']} | "
        f"graded={res['completed_games_graded']} | pending={res['pending_games_cataloged']} | "
        f"feed={res['feed_output_path']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
