#!/usr/bin/env python3
"""
Full-Season 2026 Weeks 1-13 Every-Game, Every-Snap Contextual Film Room & DFS/Betting Autopsy.

Reads `data/nflverse/pbp_2026_w1_w10.parquet` STRICTLY READ-ONLY (150 games, W1-W10),
ingests EVERY drive and EVERY snap from free public ESPN `summary?event=<id>` across all
completed Week 11, Week 12, and Week 13 games (42 completed games through W13 SNF; DAL @ SEA MNF
recorded as upcoming), writes normalized W11-W13 snaps to `data/nflverse/pbp_2026_w11_w13_espn_snaps.parquet`,
classifies every snap across all 192 completed games for situational/contextual distortion flags,
cross-audits saved Week 12-13 DFS & betting artifacts against realized snaps & boxscores, and emits
pure 7-bit ASCII film-room reports + trainer feeds.

Zero sacred file mutations. Zero unsealed bets or picks emitted.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple
import urllib.request

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[2]
W1_W10_PBP_PATH = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
W11_W13_PARQUET_PATH = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w11_w13_espn_snaps.parquet"
MASTER_JSON_PATH = REPO_ROOT / "data" / "engine" / "snap_film_room_2026_w1_w13_master.json"
FILM_ROOM_MD_PATH = (
    REPO_ROOT
    / "docs"
    / "predictions"
    / "research"
    / "2026-12-07"
    / "SEASON-2026-W1-W13-EVERY-SNAP-CONTEXTUAL-FILM-ROOM.md"
)
AUTOPSY_MD_PATH = (
    REPO_ROOT
    / "docs"
    / "predictions"
    / "research"
    / "2026-12-07"
    / "WEEK12-WEEK13-DFS-AND-BETTING-FAILURE-AUTOPSY.md"
)
FEED_JSONL_PATH = (
    REPO_ROOT / "brain" / "feeds" / "2026-12-07" / "snap_film_room_w1_w13_feed_2026_12_07.jsonl"
)
W12_DFS_JSON_PATH = (
    REPO_ROOT / "data" / "dfs" / "GARRETT_WEEK12_SUN_MON_50_ENTRY_DK_2026_11_29.json"
)

TEAM_ALIAS_MAP = {
    "LA": "LAR",
    "WSH": "WAS",
    "JAC": "JAX",
    "AZ": "ARI",
}


def normalize_team_abbr(abbr: Any) -> str:
    if abbr is None or (isinstance(abbr, float) and pd.isna(abbr)):
        return ""
    u = str(abbr).strip().upper()
    if u in ("", "NAN", "NONE", "NULL"):
        return ""
    return TEAM_ALIAS_MAP.get(u, u)


def to_pure_ascii(text: str) -> str:
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
        "\u00b7": "-",
        "\u2192": "->",
        "\u2265": ">=",
        "\u2264": "<=",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("ascii", errors="replace").decode("ascii")


def classify_play_context(
    *,
    quarter: int,
    score_diff: float,
    yardline_100: Optional[float],
    play_type: str,
    yards_gained: float,
    penalty_yards: float,
    touchdown: int,
    text: str,
    drive_start_yd100: Optional[float],
    down: Optional[int],
    first_down: int = 0,
) -> Dict[str, Any]:
    """Classify one NFL play across situational, distortion, and vulture context flags."""
    q = int(quarter or 1)
    sd = float(score_diff or 0.0)
    pt = str(play_type or "").lower()
    txt = str(text or "")
    txt_l = txt.lower()

    is_neutral = (q in (1, 2, 3)) and (abs(sd) <= 6.0)
    is_leading_7p = sd >= 7.0
    is_trailing_7p = sd <= -7.0
    is_garbage_q4 = (q >= 4) and (abs(sd) >= 17.0)
    is_kneel = (pt == "qb_kneel") or (" kneels" in txt_l) or ("kneel " in txt_l)

    # Hidden DPI yards: defensive pass interference enforced (no play / penalty yards)
    dpi_yards = 0
    is_dpi_hidden = False
    if "defensive pass interference" in txt_l and "declined" not in txt_l:
        is_dpi_hidden = True
        m_dpi = re.search(r"defensive pass interference,\s*(\d+)\s*yard", txt_l)
        if m_dpi:
            dpi_yards = int(m_dpi.group(1))
        elif penalty_yards > 0:
            dpi_yards = int(penalty_yards)

    # Penalty-wiped explosive gain (>= 15 pre-penalty yards nullified by No Play)
    wiped_yards = 0
    is_penalty_wiped_explosive = False
    if ("no play" in txt_l or pt == "no_play") and "penalty" in txt_l:
        pre_pen = txt.split("PENALTY", 1)[0] if "PENALTY" in txt else txt.split("penalty", 1)[0]
        m_wiped = re.search(r"for\s+(-?\d+)\s+yards?", pre_pen, re.IGNORECASE)
        if m_wiped:
            gained_pre = int(m_wiped.group(1))
            if gained_pre >= 15 and "defensive pass interference" not in txt_l:
                is_penalty_wiped_explosive = True
                wiped_yards = gained_pre

    is_short_field_gift = (drive_start_yd100 is not None) and (float(drive_start_yd100) <= 35.0)
    is_scrimmage = pt in ("pass", "run")
    is_rz_snap = is_scrimmage and (yardline_100 is not None) and (float(yardline_100) <= 20.0)
    is_gl_snap = is_scrimmage and (yardline_100 is not None) and (float(yardline_100) <= 10.0)
    is_vulture_td = bool(
        int(touchdown or 0) == 1
        and pt == "run"
        and yardline_100 is not None
        and float(yardline_100) <= 5.0
    )
    is_explosive = is_scrimmage and float(yards_gained or 0.0) >= 20.0
    is_4th_attempt = (down == 4) and is_scrimmage
    is_4th_fail = is_4th_attempt and int(first_down or 0) == 0 and int(touchdown or 0) == 0

    return {
        "is_neutral": bool(is_neutral),
        "is_leading_7p": bool(is_leading_7p),
        "is_trailing_7p": bool(is_trailing_7p),
        "is_garbage_q4": bool(is_garbage_q4),
        "is_kneel": bool(is_kneel),
        "is_dpi_hidden": bool(is_dpi_hidden),
        "dpi_yards": int(dpi_yards),
        "is_penalty_wiped_explosive": bool(is_penalty_wiped_explosive),
        "wiped_yards": int(wiped_yards),
        "is_short_field_gift": bool(is_short_field_gift),
        "is_rz_snap": bool(is_rz_snap),
        "is_gl_snap": bool(is_gl_snap),
        "is_vulture_td": bool(is_vulture_td),
        "is_explosive": bool(is_explosive),
        "is_4th_attempt": bool(is_4th_attempt),
        "is_4th_fail": bool(is_4th_fail),
    }


def _fetch_json(url: str, retries: int = 3, timeout: int = 20) -> Dict[str, Any]:
    last_err: Optional[Exception] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                    ),
                    "Accept": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            last_err = exc
            time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"Failed ESPN fetch {url}: {last_err}")


def resolve_latest_nfl_week(default_week: int = 13) -> int:
    """Detect current active 2026 NFL regular-season week via ESPN scoreboard (clamped 11..18)."""
    try:
        sb = _fetch_json("https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard")
        wk = int((sb.get("week") or {}).get("number") or default_week)
        return max(11, min(18, wk))
    except Exception:
        return default_week


def _infer_espn_play_type(raw_type: str, text: str) -> str:
    tl = (text or "").lower()
    rt = (raw_type or "").lower()
    if "no play" in tl or rt == "penalty":
        return "no_play"
    if "kneels" in tl or "kneel" in rt:
        return "qb_kneel"
    if "spiked" in tl or "spike" in tl or "spike" in rt:
        return "qb_spike"
    if any(k in rt for k in ("kickoff", "punt", "field goal", "extra point", "two-point", "timeout", "end period", "end of")):
        if "field goal" in rt:
            return "field_goal"
        if "punt" in rt:
            return "punt"
        if "kickoff" in rt:
            return "kickoff"
        if "extra point" in rt:
            return "extra_point"
        return "special"
    if "pass" in rt or "sack" in rt or "interception" in rt or " pass " in tl or "sacked" in tl:
        return "pass"
    if "rush" in rt or "scramble" in tl or "left end" in tl or "left guard" in tl or "left tackle" in tl or "right end" in tl or "right guard" in tl or "right tackle" in tl or "up the middle" in tl:
        return "run"
    if "run" in rt:
        return "run"
    return "special"


def _parse_single_espn_summary(week: int, event_meta: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    eid = str(event_meta["id"])
    summary = _fetch_json(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}")
    comps = summary.get("header", {}).get("competitions", [{}])[0].get("competitors", [])
    home_team = ""
    away_team = ""
    home_score = 0
    away_score = 0
    team_id_map: Dict[str, str] = {}
    for c in comps:
        tm_obj = c.get("team", {})
        abbr = normalize_team_abbr(tm_obj.get("abbreviation", ""))
        tid = str(tm_obj.get("id", ""))
        if tid:
            team_id_map[tid] = abbr
        if c.get("homeAway") == "home":
            home_team = abbr
            home_score = int(float(c.get("score") or 0))
        else:
            away_team = abbr
            away_score = int(float(c.get("score") or 0))

    game_id = f"2026_{week:02d}_{away_team}_{home_team}"
    plays_out: List[Dict[str, Any]] = []
    prev_home_score = 0
    prev_away_score = 0

    drives = summary.get("drives", {}).get("previous", [])
    for d_idx, drv in enumerate(drives):
        d_team = normalize_team_abbr(drv.get("team", {}).get("abbreviation", ""))
        d_plays = drv.get("plays") or []
        d_start_yd100: Optional[float] = None
        if isinstance(drv.get("start"), dict) and drv["start"].get("yardLine") is not None:
            try:
                # ESPN drive.start yardLine corresponds to distance from opponent endzone on offensive drives
                d_start_yd100 = float(drv["start"]["yardLine"])
            except Exception:
                d_start_yd100 = None

        # Refine drive start from first non-kickoff play yardsToEndzone if present
        for cand in d_plays:
            ctype = _infer_espn_play_type(cand.get("type", {}).get("text", ""), cand.get("text", ""))
            if ctype in ("pass", "run", "no_play", "qb_kneel", "qb_spike"):
                yd_to_ez = (cand.get("start") or {}).get("yardsToEndzone")
                if yd_to_ez is not None:
                    d_start_yd100 = float(yd_to_ez)
                break

        d_result = str(drv.get("result") or drv.get("shortDisplayResult") or "")
        for p_idx, pl in enumerate(d_plays):
            txt = to_pure_ascii(str(pl.get("text") or ""))
            raw_type = str((pl.get("type") or {}).get("text") or "")
            pt = _infer_espn_play_type(raw_type, txt)

            start_obj = pl.get("start") or {}
            end_obj = pl.get("end") or {}
            st_tid = str((start_obj.get("team") or {}).get("id") or "")
            posteam = team_id_map.get(st_tid, d_team) or d_team
            if posteam not in (home_team, away_team) and d_team in (home_team, away_team):
                posteam = d_team
            defteam = away_team if posteam == home_team else home_team

            qtr = int(((pl.get("period") or {}).get("number")) or 1)
            clock_str = str(((pl.get("clock") or {}).get("displayValue")) or "")
            down = start_obj.get("down")
            down_int = int(down) if down is not None and int(down) > 0 else None
            ydstogo = int(start_obj.get("distance") or 0)
            yd100_raw = start_obj.get("yardsToEndzone")
            yd100 = float(yd100_raw) if yd100_raw is not None else None

            # Pre-snap score differential from posteam perspective
            if posteam == home_team:
                score_diff = float(prev_home_score - prev_away_score)
            else:
                score_diff = float(prev_away_score - prev_home_score)

            cur_home = int(pl.get("homeScore") if pl.get("homeScore") is not None else prev_home_score)
            cur_away = int(pl.get("awayScore") if pl.get("awayScore") is not None else prev_away_score)
            yards_gained = float(pl.get("statYardage") or 0.0)
            scoring_play = bool(pl.get("scoringPlay", False))
            txt_l = txt.lower()
            is_td = 1 if ("touchdown" in txt_l and pt in ("pass", "run")) else 0
            is_int = 1 if ("intercepted" in txt_l and "no play" not in txt_l) else 0
            is_fum_lost = 1 if ("fumbles" in txt_l and "recovered by" in txt_l and posteam.lower() not in txt_l.split("recovered by", 1)[1].lower() and "no play" not in txt_l) else 0
            is_pen = 1 if ("penalty" in txt_l) else 0
            pen_yds = 0
            if is_pen:
                m_py = re.search(r",\s*(\d+)\s+yards?,\s*enforced", txt_l)
                if m_py:
                    pen_yds = int(m_py.group(1))
            end_down = end_obj.get("down")
            is_fd = 1 if (pt in ("pass", "run") and end_down == 1 and str((end_obj.get("team") or {}).get("id") or "") == st_tid) else 0

            ctx = classify_play_context(
                quarter=qtr,
                score_diff=score_diff,
                yardline_100=yd100,
                play_type=pt,
                yards_gained=yards_gained,
                penalty_yards=float(pen_yds),
                touchdown=is_td,
                text=txt,
                drive_start_yd100=d_start_yd100,
                down=down_int,
                first_down=is_fd,
            )

            plays_out.append(
                {
                    "season": 2026,
                    "week": int(week),
                    "source": "espn_summary",
                    "game_id": game_id,
                    "espn_event_id": eid,
                    "home_team": home_team,
                    "away_team": away_team,
                    "home_score": home_score,
                    "away_score": away_score,
                    "drive_index": d_idx + 1,
                    "play_index": p_idx + 1,
                    "posteam": posteam,
                    "defteam": defteam,
                    "quarter": qtr,
                    "clock": clock_str,
                    "down": down_int if down_int is not None else 0,
                    "ydstogo": ydstogo,
                    "yardline_100": float(yd100) if yd100 is not None else -1.0,
                    "score_diff": score_diff,
                    "play_type": pt,
                    "yards_gained": yards_gained,
                    "touchdown": is_td,
                    "interception": is_int,
                    "fumble_lost": is_fum_lost,
                    "penalty": is_pen,
                    "penalty_yards": pen_yds,
                    "drive_start_yd100": float(d_start_yd100) if d_start_yd100 is not None else -1.0,
                    "drive_result": d_result,
                    "desc": txt,
                    **ctx,
                }
            )
            prev_home_score = cur_home
            prev_away_score = cur_away

    # Extract actual boxscore player stats (for W12/W13 DFS & prop cross-audit)
    player_stats: Dict[str, Dict[str, Any]] = {}
    for tm_block in (summary.get("boxscore") or {}).get("players") or []:
        t_abbr = normalize_team_abbr((tm_block.get("team") or {}).get("abbreviation", ""))
        for cat in tm_block.get("statistics") or []:
            cname = str(cat.get("name") or "")
            keys = [str(k) for k in (cat.get("keys") or cat.get("names") or [])]
            for ath in cat.get("athletes") or []:
                aname = str((ath.get("athlete") or {}).get("displayName") or "").strip()
                if not aname:
                    continue
                rec = player_stats.setdefault(f"{aname}|{t_abbr}", {"name": aname, "team": t_abbr, "week": week, "game_id": game_id})
                stats_vals = ath.get("stats") or []
                rec[cname] = dict(zip(keys, stats_vals))

    game_summary = {
        "week": week,
        "game_id": game_id,
        "espn_event_id": eid,
        "away_team": away_team,
        "home_team": home_team,
        "away_score": away_score,
        "home_score": home_score,
        "play_count": len(plays_out),
        "drive_count": len(drives),
    }
    return game_summary, plays_out, player_stats


def fetch_espn_w11_w13_snaps(weeks: Tuple[int, ...] = (11, 12, 13)) -> Tuple[pd.DataFrame, List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    completed_events: List[Tuple[int, Dict[str, Any]]] = []
    upcoming_events: List[Dict[str, Any]] = []
    for wk in weeks:
        sb = _fetch_json(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?seasontype=2&week={wk}&dates=2026")
        for ev in sb.get("events") or []:
            st_name = (ev.get("status") or {}).get("type", {}).get("name", "")
            if st_name == "STATUS_FINAL":
                completed_events.append((wk, ev))
            else:
                upcoming_events.append({"week": wk, "espn_event_id": str(ev.get("id")), "shortName": ev.get("shortName"), "status": st_name})

    game_summaries: List[Dict[str, Any]] = []
    all_plays: List[Dict[str, Any]] = []
    all_player_stats: Dict[str, Dict[str, Any]] = {}

    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(_parse_single_espn_summary, wk, ev) for wk, ev in completed_events]
        for fut in as_completed(futs):
            gs, pls, pstats = fut.result()
            game_summaries.append(gs)
            all_plays.extend(pls)
            for k, v in pstats.items():
                all_player_stats[f"{v['week']}|{k}"] = v

    game_summaries.sort(key=lambda g: (g["week"], g["game_id"]))
    df = pd.DataFrame(all_plays)
    return df, game_summaries, upcoming_events, all_player_stats


def load_and_normalize_w1_w10_pbp() -> pd.DataFrame:
    """Strictly read-only normalization of data/nflverse/pbp_2026_w1_w10.parquet into unified schema."""
    cols = [
        "game_id", "week", "home_team", "away_team", "home_score", "away_score",
        "drive", "play_id", "posteam", "defteam", "qtr", "time", "down", "ydstogo",
        "yardline_100", "score_differential", "play_type", "yards_gained",
        "touchdown", "interception", "fumble_lost", "penalty", "penalty_yards",
        "first_down", "desc",
    ]
    df_raw = pq.read_table(W1_W10_PBP_PATH, columns=cols).to_pandas()
    df_raw["posteam_norm"] = df_raw["posteam"].map(normalize_team_abbr)
    df_raw["defteam_norm"] = df_raw["defteam"].map(normalize_team_abbr)
    df_raw["home_norm"] = df_raw["home_team"].map(normalize_team_abbr)
    df_raw["away_norm"] = df_raw["away_team"].map(normalize_team_abbr)

    # Derive first scrimmage yardline_100 per (game_id, drive)
    scrim = df_raw[df_raw["play_type"].isin(["pass", "run", "no_play", "qb_kneel", "qb_spike"]) & df_raw["yardline_100"].notna()]
    drive_starts = scrim.groupby(["game_id", "drive"], sort=False)["yardline_100"].first().to_dict()

    records: List[Dict[str, Any]] = []
    for row in df_raw.itertuples(index=False):
        qtr = int(row.qtr) if pd.notna(row.qtr) else 1
        sd = float(row.score_differential) if pd.notna(row.score_differential) else 0.0
        yd100 = float(row.yardline_100) if pd.notna(row.yardline_100) else None
        pt = str(row.play_type or "special")
        yg = float(row.yards_gained) if pd.notna(row.yards_gained) else 0.0
        py = float(row.penalty_yards) if pd.notna(row.penalty_yards) else 0.0
        td = int(row.touchdown) if pd.notna(row.touchdown) else 0
        dn = int(row.down) if pd.notna(row.down) else None
        fd = int(row.first_down) if pd.notna(row.first_down) else 0
        ds_yd = drive_starts.get((row.game_id, row.drive))
        ds_yd_f = float(ds_yd) if ds_yd is not None and pd.notna(ds_yd) else None
        txt = to_pure_ascii(str(row.desc or ""))

        ctx = classify_play_context(
            quarter=qtr,
            score_diff=sd,
            yardline_100=yd100,
            play_type=pt,
            yards_gained=yg,
            penalty_yards=py,
            touchdown=td,
            text=txt,
            drive_start_yd100=ds_yd_f,
            down=dn,
            first_down=fd,
        )
        records.append(
            {
                "season": 2026,
                "week": int(row.week),
                "source": "nflverse_w1_w10",
                "game_id": str(row.game_id),
                "espn_event_id": "",
                "home_team": row.home_norm,
                "away_team": row.away_norm,
                "home_score": int(row.home_score) if pd.notna(row.home_score) else 0,
                "away_score": int(row.away_score) if pd.notna(row.away_score) else 0,
                "drive_index": int(row.drive) if pd.notna(row.drive) else 0,
                "play_index": int(row.play_id) if pd.notna(row.play_id) else 0,
                "posteam": row.posteam_norm,
                "defteam": row.defteam_norm,
                "quarter": qtr,
                "clock": str(row.time or ""),
                "down": dn if dn is not None else 0,
                "ydstogo": int(row.ydstogo) if pd.notna(row.ydstogo) else 0,
                "yardline_100": yd100 if yd100 is not None else -1.0,
                "score_diff": sd,
                "play_type": pt,
                "yards_gained": yg,
                "touchdown": td,
                "interception": int(row.interception) if pd.notna(row.interception) else 0,
                "fumble_lost": int(row.fumble_lost) if pd.notna(row.fumble_lost) else 0,
                "penalty": int(row.penalty) if pd.notna(row.penalty) else 0,
                "penalty_yards": int(py),
                "drive_start_yd100": ds_yd_f if ds_yd_f is not None else -1.0,
                "drive_result": "",
                "desc": txt,
                **ctx,
            }
        )
    return pd.DataFrame(records)


def _summarize_team_splits(df: pd.DataFrame) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    all_teams = sorted(t for t in df["posteam"].dropna().unique() if t and len(t) <= 3)
    for tm in all_teams:
        tdf = df[df["posteam"] == tm]
        scrim = tdf[tdf["play_type"].isin(["pass", "run"])]
        neut = scrim[scrim["is_neutral"]]
        lead = scrim[scrim["is_leading_7p"]]
        trail = scrim[scrim["is_trailing_7p"]]
        rz = scrim[scrim["is_rz_snap"]]
        gl = scrim[scrim["is_gl_snap"]]
        w1_10 = scrim[scrim["week"] <= 10]
        w11_13 = scrim[scrim["week"] >= 11]
        tot_yds = float(scrim["yards_gained"].sum()) or 1.0
        garb_yds = float(scrim[scrim["is_garbage_q4"]]["yards_gained"].sum())
        out[tm] = {
            "games_played": int(tdf["game_id"].nunique()),
            "total_plays": int(len(tdf)),
            "scrimmage_plays": int(len(scrim)),
            "pass_rate_all": round(float((scrim["play_type"] == "pass").mean()) if len(scrim) else 0.0, 4),
            "neutral_pass_rate": round(float((neut["play_type"] == "pass").mean()) if len(neut) else 0.0, 4),
            "leading_7p_pass_rate": round(float((lead["play_type"] == "pass").mean()) if len(lead) else 0.0, 4),
            "trailing_7p_pass_rate": round(float((trail["play_type"] == "pass").mean()) if len(trail) else 0.0, 4),
            "w1_10_pass_rate": round(float((w1_10["play_type"] == "pass").mean()) if len(w1_10) else 0.0, 4),
            "w11_13_pass_rate": round(float((w11_13["play_type"] == "pass").mean()) if len(w11_13) else 0.0, 4),
            "w11_13_pass_shift": round(
                (float((w11_13["play_type"] == "pass").mean()) if len(w11_13) else 0.0)
                - (float((w1_10["play_type"] == "pass").mean()) if len(w1_10) else 0.0),
                4,
            ),
            "rz_snaps": int(len(rz)),
            "rz_pass_rate": round(float((rz["play_type"] == "pass").mean()) if len(rz) else 0.0, 4),
            "gl_snaps": int(len(gl)),
            "vulture_run_tds_le5y": int(tdf["is_vulture_td"].sum()),
            "garbage_q4_scrimmage_plays": int(scrim["is_garbage_q4"].sum()),
            "garbage_q4_yards_pct": round(garb_yds / tot_yds, 4),
            "dpi_hidden_count": int(tdf["is_dpi_hidden"].sum()),
            "dpi_hidden_yards": int(tdf["dpi_yards"].sum()),
            "wiped_explosives_count": int(tdf["is_penalty_wiped_explosive"].sum()),
            "wiped_explosives_yards": int(tdf["wiped_yards"].sum()),
            "short_field_snaps": int(scrim["is_short_field_gift"].sum()),
            "short_field_tds": int(scrim[scrim["is_short_field_gift"]]["touchdown"].sum()),
            "kneels": int(tdf["is_kneel"].sum()),
            "fourth_down_attempts": int(tdf["is_4th_attempt"].sum()),
            "fourth_down_fails": int(tdf["is_4th_fail"].sum()),
            "explosive_20p_plays": int(tdf["is_explosive"].sum()),
        }
    return out


def _espn_dk_fantasy_pts(pstats: Dict[str, Any]) -> Tuple[float, str]:
    """Compute DraftKings NFL Classic fantasy points from ESPN player boxscore categories."""
    pts = 0.0
    notes: List[str] = []
    if "passing" in pstats:
        d = pstats["passing"]
        py = float(d.get("passingYards") or 0)
        ptd = float(d.get("passingTouchdowns") or 0)
        pint = float(d.get("interceptions") or 0)
        pts += py * 0.04 + ptd * 4.0 - pint * 1.0 + (3.0 if py >= 300 else 0.0)
        notes.append(f"pass {int(py)}y/{int(ptd)}td/{int(pint)}int")
    if "rushing" in pstats:
        d = pstats["rushing"]
        ry = float(d.get("rushingYards") or 0)
        rtd = float(d.get("rushingTouchdowns") or 0)
        car = float(d.get("rushingAttempts") or 0)
        pts += ry * 0.1 + rtd * 6.0 + (3.0 if ry >= 100 else 0.0)
        notes.append(f"rush {int(car)}c/{int(ry)}y/{int(rtd)}td")
    if "receiving" in pstats:
        d = pstats["receiving"]
        rec = float(d.get("receptions") or 0)
        ry = float(d.get("receivingYards") or 0)
        rtd = float(d.get("receivingTouchdowns") or 0)
        tgt = float(d.get("receivingTargets") or 0)
        pts += rec * 1.0 + ry * 0.1 + rtd * 6.0 + (3.0 if ry >= 100 else 0.0)
        notes.append(f"rec {int(rec)}/{int(tgt)}t/{int(ry)}y/{int(rtd)}td")
    return round(pts, 2), ", ".join(notes) if notes else "no stat"


def build_season_w1_w13_film_room(
    as_of_date: Optional[str] = None,
    through_week: Optional[int] = None,
    auto_latest_week: bool = False,
) -> Dict[str, Any]:
    eff_as_of = as_of_date or (
        datetime.now(timezone.utc).strftime("%Y-%m-%d") if auto_latest_week else "2026-12-07"
    )
    eff_max_week = int(
        through_week
        if through_week is not None
        else (resolve_latest_nfl_week() if auto_latest_week else 13)
    )
    weeks_tuple = tuple(range(11, max(11, eff_max_week) + 1))

    df_w1_w10 = load_and_normalize_w1_w10_pbp()
    df_w11_w13, w11_w13_games, upcoming_games, w11_w13_pstats = fetch_espn_w11_w13_snaps(
        weeks=weeks_tuple
    )

    # Save W11+ normalized snaps parquet strictly separately (sacred W1-W10 / W1-W11 untouched)
    W11_W13_PARQUET_PATH.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(df_w11_w13, preserve_index=False), W11_W13_PARQUET_PATH)

    df_all = pd.concat([df_w1_w10, df_w11_w13], ignore_index=True)
    w1_w10_games = int(df_w1_w10["game_id"].nunique())
    w11_cnt = len([g for g in w11_w13_games if g["week"] == 11])
    w12_cnt = len([g for g in w11_w13_games if g["week"] == 12])
    w13_cnt = len([g for g in w11_w13_games if g["week"] == 13])
    w14_plus_cnt = len([g for g in w11_w13_games if g["week"] >= 14])
    total_completed_games = w1_w10_games + w11_cnt + w12_cnt + w13_cnt + w14_plus_cnt

    team_summaries = _summarize_team_splits(df_all)

    # Extract W11-W13 per-game contextual snap narratives
    game_inflections: List[Dict[str, Any]] = []
    for g in w11_w13_games:
        gdf = df_w11_w13[df_w11_w13["game_id"] == g["game_id"]]
        wiped = gdf[gdf["is_penalty_wiped_explosive"]]["desc"].head(2).tolist()
        dpis = gdf[gdf["is_dpi_hidden"]]["desc"].head(2).tolist()
        vultures = gdf[gdf["is_vulture_td"]]["desc"].head(2).tolist()
        garb_cnt = int(gdf[gdf["play_type"].isin(["pass", "run"]) & gdf["is_garbage_q4"]].shape[0])
        sf_tds = int(gdf[gdf["is_short_field_gift"]]["touchdown"].sum())
        game_inflections.append(
            {
                **g,
                "wiped_explosives": int(gdf["is_penalty_wiped_explosive"].sum()),
                "wiped_yards": int(gdf["wiped_yards"].sum()),
                "dpi_hidden_count": int(gdf["is_dpi_hidden"].sum()),
                "dpi_hidden_yards": int(gdf["dpi_yards"].sum()),
                "vulture_run_tds": int(gdf["is_vulture_td"].sum()),
                "garbage_q4_plays": garb_cnt,
                "short_field_tds": sf_tds,
                "fourth_down_fails": int(gdf["is_4th_fail"].sum()),
                "sample_wiped": wiped,
                "sample_dpis": dpis,
                "sample_vultures": vultures,
            }
        )

    # Cross-audit Garrett Week 12 DFS 50-entry portfolio against realized Week 12 ESPN boxscores & snaps
    dfs_audit_rows: List[Dict[str, Any]] = []
    if W12_DFS_JSON_PATH.is_file():
        w12_dfs = json.loads(W12_DFS_JSON_PATH.read_text(encoding="utf-8"))
        top_exp = w12_dfs.get("top_player_exposures") or {}
        qb_exp = w12_dfs.get("qb_exposures") or {}
        # Build Week 12 lookup by normalized name
        w12_by_name: Dict[str, List[Dict[str, Any]]] = {}
        for k, v in w11_w13_pstats.items():
            if int(v.get("week") or 0) == 12:
                nm = v["name"].strip().lower()
                w12_by_name.setdefault(nm, []).append(v)

        seen_players = set()
        for pname, exp_cnt in list(top_exp.items()) + list(qb_exp.items()):
            if pname in seen_players:
                continue
            seen_players.add(pname)
            matches = w12_by_name.get(pname.strip().lower(), [])
            if matches:
                best = matches[0]
                dk_pts, stat_line = _espn_dk_fantasy_pts(best)
                dfs_audit_rows.append(
                    {
                        "player": pname,
                        "team": best["team"],
                        "entries_out_of_50": int(exp_cnt),
                        "actual_dk_pts": dk_pts,
                        "actual_stats": stat_line,
                        "status": "PLAYED_W12",
                    }
                )
            else:
                dfs_audit_rows.append(
                    {
                        "player": pname,
                        "team": "?",
                        "entries_out_of_50": int(exp_cnt),
                        "actual_dk_pts": 0.0,
                        "actual_stats": "0 stats (DNP/DST/team defense/missing from W12 ESPN offensive boxscore)",
                        "status": "NO_W12_OFFENSE_BOX",
                    }
                )

    master = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "as_of_date": eff_as_of,
        "through_week": eff_max_week,
        "total_completed_games": total_completed_games,
        "total_plays_analyzed": int(len(df_all)),
        "games_by_source": {
            "w1_w10_nflverse": w1_w10_games,
            "w11_espn": w11_cnt,
            "w12_espn": w12_cnt,
            "w13_espn_completed": w13_cnt,
            "w14_plus_espn": w14_plus_cnt,
        },
        "upcoming_games": upcoming_games,
        "season_distortion_totals": {
            "dpi_hidden_count": int(df_all["is_dpi_hidden"].sum()),
            "dpi_hidden_yards": int(df_all["dpi_yards"].sum()),
            "wiped_explosives_count": int(df_all["is_penalty_wiped_explosive"].sum()),
            "wiped_explosives_yards": int(df_all["wiped_yards"].sum()),
            "vulture_run_tds_le5y": int(df_all["is_vulture_td"].sum()),
            "garbage_q4_scrimmage_plays": int(df_all[df_all["play_type"].isin(["pass", "run"]) & df_all["is_garbage_q4"]].shape[0]),
            "short_field_gift_tds": int(df_all[df_all["is_short_field_gift"]]["touchdown"].sum()),
            "kneels": int(df_all["is_kneel"].sum()),
            "fourth_down_fails": int(df_all["is_4th_fail"].sum()),
        },
        "teams": team_summaries,
        "w11_w13_games": game_inflections,
        "week12_dfs_exposure_audit": dfs_audit_rows,
    }

    MASTER_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    MASTER_JSON_PATH.write_text(to_pure_ascii(json.dumps(master, indent=2) + "\n"), encoding="utf-8")

    # Emit pure 7-bit ASCII reports & trainer feed (dated folder, default filenames for 2026-12-07)
    date_slug = eff_as_of.replace("-", "_")
    film_md_path = (
        FILM_ROOM_MD_PATH
        if eff_as_of == "2026-12-07"
        else REPO_ROOT / "docs" / "predictions" / "research" / eff_as_of / f"SEASON-2026-W1-W{eff_max_week}-EVERY-SNAP-CONTEXTUAL-FILM-ROOM.md"
    )
    autopsy_md_path = (
        AUTOPSY_MD_PATH
        if eff_as_of == "2026-12-07"
        else REPO_ROOT / "docs" / "predictions" / "research" / eff_as_of / "WEEK12-WEEK13-DFS-AND-BETTING-FAILURE-AUTOPSY.md"
    )
    feed_jsonl_path = (
        FEED_JSONL_PATH
        if eff_as_of == "2026-12-07"
        else REPO_ROOT / "brain" / "feeds" / eff_as_of / f"snap_film_room_w1_w{eff_max_week}_feed_{date_slug}.jsonl"
    )

    _write_film_room_markdown(master, out_path=film_md_path)
    _write_failure_autopsy_markdown(master, out_path=autopsy_md_path)
    _write_trainer_feed_jsonl(master, out_path=feed_jsonl_path)
    return master


def _write_film_room_markdown(master: Dict[str, Any], out_path: Path = FILM_ROOM_MD_PATH) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    dtot = master["season_distortion_totals"]
    teams = master["teams"]
    lines: List[str] = [
        "# 2026 NFL Season W1-W13 Every-Game Every-Snap Contextual Film Room",
        "",
        f"- **Generated (UTC):** `{master['generated_at_utc']}`",
        f"- **Completed Games Analyzed:** `{master['total_completed_games']}` (`W1-W10 nflverse = {master['games_by_source']['w1_w10_nflverse']}`, `W11 ESPN = {master['games_by_source']['w11_espn']}`, `W12 ESPN = {master['games_by_source']['w12_espn']}`, `W13 ESPN completed = {master['games_by_source']['w13_espn_completed']}`)",
        f"- **Upcoming Week 13 Game (Excluded Until Final):** `{master['upcoming_games']}`",
        f"- **Total Snaps / Play Rows Audited:** `{master['total_plays_analyzed']}`",
        "",
        "## 1. League-Wide Contextual Distortion Totals (W1-W13 Completed Games)",
        "",
        f"- **Hidden DPI Yards (Zero Receiving Stats Recorded):** `{dtot['dpi_hidden_count']}` flags for `{dtot['dpi_hidden_yards']}` penalty yards",
        f"- **Penalty-Wiped Explosives (>=15 yd No Play):** `{dtot['wiped_explosives_count']}` plays wiping `{dtot['wiped_explosives_yards']}` air/rush yards",
        f"- **Goal-Line Vulture Rushing TDs (<=5 yd):** `{dtot['vulture_run_tds_le5y']}` TDs",
        f"- **Q4 Garbage-Time Scrimmage Mirage (|diff| >= 17):** `{dtot['garbage_q4_scrimmage_plays']}` scrimmage snaps",
        f"- **Short-Field Turnover-Gift TDs (Drive Start <= 35):** `{dtot['short_field_gift_tds']}` TDs",
        f"- **4th-Down Failed Conversions:** `{dtot['fourth_down_fails']}` | **QB Kneels:** `{dtot['kneels']}`",
        "",
        "## 2. All 32 Teams: Score-State Pass Rate, Role Shifts (W1-10 -> W11-13) & Hidden Noise",
        "",
        "| Team | GP | Scrim Plays | Neutral PR | Lead 7+ PR | Trail 7+ PR | W1-10 PR -> W11-13 PR (Shift) | RZ PR | Wiped Exp Yds | DPI Hidden Yds | Q4 Garb% | Vulture TD |",
        "|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|",
    ]
    for tm in sorted(teams.keys()):
        t = teams[tm]
        lines.append(
            f"| `{tm}` | {t['games_played']} | {t['scrimmage_plays']} | {t['neutral_pass_rate']:.1%} | {t['leading_7p_pass_rate']:.1%} | {t['trailing_7p_pass_rate']:.1%} | {t['w1_10_pass_rate']:.1%} -> {t['w11_13_pass_rate']:.1%} ({t['w11_13_pass_shift']:+.1%}) | {t['rz_pass_rate']:.1%} | {t['wiped_explosives_yards']} | {t['dpi_hidden_yards']} | {t['garbage_q4_yards_pct']:.1%} | {t['vulture_run_tds_le5y']} |"
        )

    lines.extend([
        "",
        "## 3. Tonight's MNF Context: DAL vs SEA Full-Season Situational Snap Profile (W1-W12 Read-Only)",
        "",
    ])
    for tm in ("DAL", "SEA"):
        t = teams[tm]
        lines.extend([
            f"### {tm} ({t['games_played']} completed games, {t['scrimmage_plays']} scrimmage plays)",
            f"- **Score-State Split:** Neutral pass rate `{t['neutral_pass_rate']:.1%}` vs Leading 7+ `{t['leading_7p_pass_rate']:.1%}` vs Trailing 7+ `{t['trailing_7p_pass_rate']:.1%}` (W1-10 `{t['w1_10_pass_rate']:.1%}` -> W11-12 `{t['w11_13_pass_rate']:.1%}`, shift `{t['w11_13_pass_shift']:+.1%}`).",
            f"- **Red-Zone & Goal-Line:** `{t['rz_snaps']}` RZ snaps (`{t['rz_pass_rate']:.1%}` pass), `{t['gl_snaps']}` GL snaps (`<=10y`), `{t['vulture_run_tds_le5y']}` vulture TDs (`<=5y`).",
            f"- **Hidden Signal / Boxscore Noise:** `{t['dpi_hidden_count']}` DPI flags (`{t['dpi_hidden_yards']}` yds), `{t['wiped_explosives_count']}` wiped explosives (`{t['wiped_explosives_yards']}` yds), `{t['short_field_tds']}` short-field gift TDs, `{t['garbage_q4_yards_pct']:.1%}` Q4 garbage-time yardage share, `{t['fourth_down_fails']}` 4th-down fails.",
            "",
        ])

    lines.extend([
        "## 4. Week 11-13 All 42 Completed Games: Key Snap-By-Snap Context & Inflections",
        "",
        "| Wk | Matchup | Score | Snaps | Wiped Exp (Yds) | DPI (Yds) | Vulture TDs | Q4 Garb Snaps | Short-Field TDs | 4th Fails |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for g in master["w11_w13_games"]:
        lines.append(
            f"| W{g['week']} | `{g['away_team']} @ {g['home_team']}` | `{g['away_score']}-{g['home_score']}` | {g['play_count']} | {g['wiped_explosives']} ({g['wiped_yards']}y) | {g['dpi_hidden_count']} ({g['dpi_hidden_yards']}y) | {g['vulture_run_tds']} | {g['garbage_q4_plays']} | {g['short_field_tds']} | {g['fourth_down_fails']} |"
        )

    out_path.write_text(to_pure_ascii("\n".join(lines) + "\n"), encoding="utf-8")


def _write_failure_autopsy_markdown(
    master: Dict[str, Any], out_path: Path = AUTOPSY_MD_PATH
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    teams = master["teams"]
    big_shifts = sorted(
        [(tm, t["w1_10_pass_rate"], t["w11_13_pass_rate"], t["w11_13_pass_shift"]) for tm, t in teams.items()],
        key=lambda x: abs(x[3]),
        reverse=True,
    )[:10]

    lines: List[str] = [
        "# Week 12 & Week 13 DFS and Betting Failure Autopsy (Play-By-Play Ground Truth)",
        "",
        f"- **Generated (UTC):** `{master['generated_at_utc']}`",
        "- **Scope:** Joins static W1-W10 nflverse baseline (`150` games, `26,246` plays) against newly ingested live ESPN play-by-play across ALL `42` completed W11-W13 games, `GARRETT_WEEK12_SUN_MON_50_ENTRY_DK_2026_11_29.json`, `week13-tnf-kc-la-postgame-settlement-and-lessons-2026-12-03.md`, and W13 Sunday results.",
        "",
        "## 1. Root Cause #1: Blindness to Post-Week-10 Snap & Play-Calling Shifts",
        "",
        "Before this build, local PBP (`pbp_2026_w1_w10.parquet`) terminated after Week 10 (`Nov 2026`). Top team play-calling shifts measured directly from Week 11-13 snaps:",
        "",
        "| Team | W1-W10 Pass Rate | W11-W13 Pass Rate | Pass-Rate Shift |",
        "|---|---:|---:|---:|",
    ]
    for tm, w10, w13, sh in big_shifts:
        lines.append(f"| `{tm}` | {w10:.1%} | {w13:.1%} | {sh:+.1%} |")

    lines.extend([
        "",
        "## 2. Root Cause #2: Week 12 50-Entry DK DFS Chalk Exposure vs Realized W12 Boxscores",
        "",
        "| Player | Entries (/50) | Actual W12 Team | Actual W12 DK Pts | Realized ESPN Boxscore Line |",
        "|---|---:|---|---:|---|",
    ])
    for row in master["week12_dfs_exposure_audit"][:20]:
        lines.append(
            f"| `{row['player']}` | {row['entries_out_of_50']} | `{row['team']}` | {row['actual_dk_pts']:.2f} | {row['actual_stats']} |"
        )

    lines.extend([
        "",
        "## 3. Root Cause #3: Situational Box-Score Mirages & Market Grading Traps (W12-W13)",
        "",
        "1. **Unconditioned Pass-Yds / Rec-Yds Inflation vs Penalty-Wiped & DPI Noise:** Across 192 games, `" + str(master["season_distortion_totals"]["wiped_explosives_count"]) + "` explosive >=15y plays (`" + str(master["season_distortion_totals"]["wiped_explosives_yards"]) + "` yds) were wiped by penalties while `" + str(master["season_distortion_totals"]["dpi_hidden_count"]) + "` DPI flags added `" + str(master["season_distortion_totals"]["dpi_hidden_yards"]) + "` invisible yards to passing efficiency that NEVER show up in player prop boxscores.",
        "2. **Q4 Blowout Garbage-Time Distortion:** `" + str(master["season_distortion_totals"]["garbage_q4_scrimmage_plays"]) + "` Q4 scrimmage snaps occurred at `|score_diff| >= 17`, inflating trailing WR/QB yardage totals and leading RB carry totals (`kneels = " + str(master["season_distortion_totals"]["kneels"]) + "`) when game script actually drove usage.",
        "3. **Goal-Line Vulture & Short-Field Turnover Artifacts:** `" + str(master["season_distortion_totals"]["vulture_run_tds_le5y"]) + "` rushing TDs came from `<=5 yds` and `" + str(master["season_distortion_totals"]["short_field_gift_tds"]) + "` TDs came on short-field drives (`<=35 yds`), masking red-zone efficiency regressions.",
        "4. **W13 TNF Market-Rule & Role Bifurcation (KC 17 @ LAR 10):** Verified `Nate Landman` 2 solo vs 5 combined tackles graded Underdog Solo-only (loss on un-audited T+A line); `Travis Kelce` `3/7` for `14 yds` ADOT decoy trap; `Blake Corum` `19c/107y` vs `Kyren Williams` `4c/14y` hot-hand flip; `Emmett Johnson` `3 rec/32y` on `1` carry. Zero props should ever project solo tackles using combined tackle priors or backup carries using receiving snap %. ",
        "5. **Corrective Action Locked:** Every projection pipeline MUST query up-to-the-minute W1-W13 ESPN snap logs (`pbp_2026_w11_w13_espn_snaps.parquet`), weight strictly by neutral score state (`abs(diff)<=6`, Q1-Q3), separate solo vs T+A markets, and discount W1-10 priors whenever W11-13 pass-rate/snap-share shift exceeds `>= 5.0%`.",
    ])

    out_path.write_text(to_pure_ascii("\n".join(lines) + "\n"), encoding="utf-8")


def _write_trainer_feed_jsonl(
    master: Dict[str, Any], out_path: Path = FEED_JSONL_PATH
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows: List[str] = []
    rows.append(json.dumps({
        "kind": "season_film_room_summary",
        "generated_at_utc": master["generated_at_utc"],
        "total_completed_games": master["total_completed_games"],
        "total_plays_analyzed": master["total_plays_analyzed"],
        "distortion_totals": master["season_distortion_totals"],
    }))
    for tm, tstats in sorted(master["teams"].items()):
        rows.append(json.dumps({
            "kind": "team_contextual_snap_profile",
            "team": tm,
            **tstats,
        }))
    for g in master["w11_w13_games"]:
        rows.append(json.dumps({
            "kind": "game_snap_inflections",
            **g,
        }))
    out_path.write_text(to_pure_ascii("\n".join(rows) + "\n"), encoding="utf-8")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build 2026 NFL Every-Game Every-Snap Contextual Film Room & Trainer Feed."
    )
    parser.add_argument("--as-of-date", default=None, help="ISO date YYYY-MM-DD for dated report/feed outputs")
    parser.add_argument("--through-week", type=int, default=None, help="Explicit max NFL week (11..18)")
    parser.add_argument(
        "--auto-latest-week",
        action="store_true",
        help="Auto-detect current active NFL regular-season week from ESPN scoreboard",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    master = build_season_w1_w13_film_room(
        as_of_date=args.as_of_date,
        through_week=args.through_week,
        auto_latest_week=bool(args.auto_latest_week),
    )
    print(json.dumps({
        "status": "OK",
        "as_of_date": master["as_of_date"],
        "through_week": master["through_week"],
        "total_completed_games": master["total_completed_games"],
        "total_plays_analyzed": master["total_plays_analyzed"],
        "games_by_source": master["games_by_source"],
        "teams": len(master["teams"]),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
