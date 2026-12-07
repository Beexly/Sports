#!/usr/bin/env python3
"""
NBA 2026-27 Every-Game Contextual Film Room, Cadence Audit & RL Autopsy.

Reads `data/nba/lake/pbp/pbp_2027.parquet`, `player_box.parquet`, and `team_box.parquet`
STRICTLY READ-ONLY, incrementally fetches newly completed 2026-27 games from free public
ESPN NBA endpoints (cacheable to `data/nba/lake/espn_2026_27_recent_film_room_*.parquet`),
classifies every play/possession for Q4 garbage time, foul-trouble hooks, clutch/OT tails,
technical/flagrant distortions, and schedule cadence (B2B / 3-in-4 / altitude), joins early
foul-trouble & blowout tags to realized player minutes/points, cross-audits tracked NBA
model health / paper loops, and emits pure 7-bit ASCII reports + daily RL trainer feeds.

Zero sacred mutations. Zero paid API credits. Pure 7-bit ASCII only.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
import time
import unicodedata
import urllib.request
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
LAKE_DIR = REPO_ROOT / "data" / "nba" / "lake"
BASE_PBP_PATH = LAKE_DIR / "pbp" / "pbp_2027.parquet"
BASE_SCHEDULE_PATH = LAKE_DIR / "schedule.parquet"
BASE_TEAM_BOX_PATH = LAKE_DIR / "team_box.parquet"
BASE_PLAYER_BOX_PATH = LAKE_DIR / "player_box.parquet"
RECENT_PBP_CACHE_PATH = LAKE_DIR / "espn_2026_27_recent_film_room_pbp.parquet"
RECENT_PBOX_CACHE_PATH = LAKE_DIR / "espn_2026_27_recent_film_room_player_box.parquet"
MASTER_JSON_PATH = REPO_ROOT / "data" / "engine" / "nba" / "nba_contextual_film_room_2026_27_master.json"
MODEL_HEALTH_PATH = REPO_ROOT / "data" / "calibration" / "nba_model_health.json"
ENGINE_NBA_DIR = REPO_ROOT / "data" / "engine" / "nba"
FEEDS_ROOT = REPO_ROOT / "brain" / "feeds"

ALTITUDE_TEAMS = frozenset({"DEN", "UTA", "UTAH"})
TEAM_ABBR_NORM = {
    "GSW": "GS",
    "GS": "GS",
    "NOP": "NO",
    "NO": "NO",
    "NYK": "NY",
    "NY": "NY",
    "SAS": "SA",
    "SA": "SA",
    "WAS": "WSH",
    "WSH": "WSH",
    "UTA": "UTAH",
    "UTAH": "UTAH",
    "PHO": "PHX",
    "PHX": "PHX",
}


def canon_team(raw: Any) -> str:
    txt = str(raw or "").strip().upper()
    return TEAM_ABBR_NORM.get(txt, txt)


def to_pure_ascii(text: str) -> str:
    cleaned = text.replace("\u2014", "-").replace("\u2013", "-").replace("\u2022", "*")
    cleaned = unicodedata.normalize("NFKD", cleaned)
    return cleaned.encode("ascii", "ignore").decode("ascii")


def parse_clock_seconds(clock_display: Any) -> int:
    s = str(clock_display or "").strip()
    if not s:
        return 720
    if ":" in s:
        parts = s.split(":", 1)
        try:
            mins = int(float(parts[0]))
            secs = float(parts[1])
            return max(0, int(round(mins * 60 + secs)))
        except ValueError:
            return 720
    try:
        return max(0, int(round(float(s))))
    except ValueError:
        return 720


def _parse_made_att(raw: Any) -> Tuple[int, int]:
    s = str(raw or "").strip()
    if "-" in s:
        a, b = s.split("-", 1)
        try:
            return int(float(a)), int(float(b))
        except ValueError:
            return 0, 0
    return 0, 0


def _http_get_json(url: str, timeout: int = 20, retries: int = 3) -> Dict[str, Any]:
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
        except Exception as exc:  # pragma: no cover - network retry path
            last_err = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Failed ESPN request {url}: {last_err}")


def fetch_espn_scoreboard_dates(day: date) -> List[Dict[str, Any]]:
    ymd = day.strftime("%Y%m%d")
    data = _http_get_json(
        f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={ymd}"
    )
    out: List[Dict[str, Any]] = []
    for ev in data.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        completed = bool((comp.get("status") or ev.get("status") or {}).get("type", {}).get("completed"))
        if not completed:
            continue
        comps = comp.get("competitors") or []
        home = next((c for c in comps if c.get("homeAway") == "home"), {})
        away = next((c for c in comps if c.get("homeAway") == "away"), {})
        h_abbr = canon_team((home.get("team") or {}).get("abbreviation"))
        a_abbr = canon_team((away.get("team") or {}).get("abbreviation"))
        if not h_abbr or not a_abbr:
            continue
        try:
            h_score = int(float(home.get("score") or 0))
            a_score = int(float(away.get("score") or 0))
        except ValueError:
            h_score, a_score = 0, 0
        out.append(
            {
                "game_id": str(ev.get("id") or ""),
                "game_date": day.isoformat(),
                "home_team_abbrev": h_abbr,
                "away_team_abbrev": a_abbr,
                "home_team_id": str((home.get("team") or {}).get("id") or ""),
                "away_team_id": str((away.get("team") or {}).get("id") or ""),
                "home_score": h_score,
                "away_score": a_score,
            }
        )
    return out


def fetch_espn_game_summary(meta: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    gid = str(meta["game_id"])
    summary = _http_get_json(
        f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={gid}"
    )
    box = summary.get("boxscore") or {}
    athlete_map: Dict[str, str] = {}
    player_rows: List[Dict[str, Any]] = []
    for team_block in box.get("players") or []:
        t_info = team_block.get("team") or {}
        t_abbr = canon_team(t_info.get("abbreviation"))
        t_id = str(t_info.get("id") or "")
        stats_groups = team_block.get("statistics") or []
        if not stats_groups:
            continue
        grp = stats_groups[0]
        labels = [str(x).upper() for x in (grp.get("labels") or [])]
        for row in grp.get("athletes") or []:
            ath = row.get("athlete") or {}
            aid = str(ath.get("id") or "")
            aname = to_pure_ascii(str(ath.get("displayName") or "").strip())
            if aid and aname:
                athlete_map[aid] = aname
            vals = row.get("stats") or []
            if len(vals) != len(labels):
                continue
            kv = dict(zip(labels, vals))
            try:
                mins = int(float(kv.get("MIN") or 0))
            except ValueError:
                mins = 0
            try:
                pts = int(float(kv.get("PTS") or 0))
                reb = int(float(kv.get("REB") or 0))
                ast = int(float(kv.get("AST") or 0))
                tov = int(float(kv.get("TO") or 0))
                pf = int(float(kv.get("PF") or 0))
            except ValueError:
                pts = reb = ast = tov = pf = 0
            fgm, fga = _parse_made_att(kv.get("FG"))
            fg3m, fg3a = _parse_made_att(kv.get("3PT"))
            ftm, fta = _parse_made_att(kv.get("FT"))
            player_rows.append(
                {
                    "game_id": gid,
                    "game_date": meta["game_date"],
                    "team_abbreviation": t_abbr,
                    "team_id": t_id,
                    "home_team_abbrev": meta["home_team_abbrev"],
                    "away_team_abbrev": meta["away_team_abbrev"],
                    "athlete_id": aid,
                    "athlete_display_name": aname,
                    "starter": bool(row.get("starter", False)),
                    "minutes": mins,
                    "points": pts,
                    "rebounds": reb,
                    "assists": ast,
                    "turnovers": tov,
                    "fouls": pf,
                    "field_goals_made": fgm,
                    "field_goals_attempted": fga,
                    "three_point_field_goals_made": fg3m,
                    "three_point_field_goals_attempted": fg3a,
                    "free_throws_made": ftm,
                    "free_throws_attempted": fta,
                    "home_score": int(meta["home_score"]),
                    "away_score": int(meta["away_score"]),
                }
            )

    pbp_rows: List[Dict[str, Any]] = []
    for idx, p in enumerate(summary.get("plays") or [], start=1):
        p_type = (p.get("type") or {}).get("text") or ""
        p_parts = p.get("participants") or []
        aid1 = str(((p_parts[0].get("athlete") or {}) if p_parts else {}).get("id") or "")
        aname1 = athlete_map.get(aid1, "")
        pbp_rows.append(
            {
                "game_id": gid,
                "game_date": meta["game_date"],
                "sequence_number": int(p.get("sequenceNumber") or idx),
                "period_number": int((p.get("period") or {}).get("number") or 1),
                "clock_display_value": str((p.get("clock") or {}).get("displayValue") or "0:00"),
                "away_score": int(p.get("awayScore") or 0),
                "home_score": int(p.get("homeScore") or 0),
                "scoring_play": bool(p.get("scoringPlay", False)),
                "score_value": int(p.get("scoreValue") or 0),
                "shooting_play": bool(p.get("shootingPlay", False)),
                "points_attempted": int(p.get("pointsAttempted") or 0),
                "type_text": to_pure_ascii(str(p_type)),
                "text": to_pure_ascii(str(p.get("text") or "")),
                "team_id": str((p.get("team") or {}).get("id") or ""),
                "home_team_id": str(meta["home_team_id"]),
                "away_team_id": str(meta["away_team_id"]),
                "home_team_abbrev": meta["home_team_abbrev"],
                "away_team_abbrev": meta["away_team_abbrev"],
                "athlete_id_1": aid1,
                "athlete_name_1": aname1,
            }
        )
    return pbp_rows, player_rows


def classify_pbp_contextual_flags(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    out = df.copy()
    out["period_number"] = pd.to_numeric(out["period_number"], errors="coerce").fillna(1).astype(int)
    out["home_score"] = pd.to_numeric(out["home_score"], errors="coerce").fillna(0).astype(int)
    out["away_score"] = pd.to_numeric(out["away_score"], errors="coerce").fillna(0).astype(int)
    out["score_diff"] = out["home_score"] - out["away_score"]
    out["abs_diff"] = out["score_diff"].abs()
    out["clock_sec_rem"] = out["clock_display_value"].map(parse_clock_seconds)

    tt = out["type_text"].fillna("").astype(str).str.lower()
    txt = out["text"].fillna("").astype(str).str.lower()
    shooting = out["shooting_play"].fillna(False).astype(bool)

    out["is_garbage_q4"] = (out["period_number"] == 4) & (
        (out["abs_diff"] >= 18) | ((out["clock_sec_rem"] <= 360) & (out["abs_diff"] >= 15))
    )
    out["is_clutch"] = ((out["period_number"] == 4) & (out["clock_sec_rem"] <= 300) & (out["abs_diff"] <= 5)) | (
        out["period_number"] >= 5
    )
    out["is_foul"] = tt.str.contains("foul", regex=False)
    out["is_tech_flagrant"] = tt.str.contains("technical", regex=False) | tt.str.contains("flagrant", regex=False)
    out["is_free_throw"] = tt.str.contains("free throw", regex=False)
    out["is_turnover"] = tt.str.contains("turnover", regex=False)
    out["is_fga"] = shooting & (~out["is_free_throw"])
    pts_att = pd.to_numeric(out.get("points_attempted"), errors="coerce").fillna(0)
    out["is_three_att"] = out["is_fga"] & ((pts_att == 3) | txt.str.contains("three point", regex=False))
    return out


def compute_early_foul_trouble_keys(pbp_df: pd.DataFrame) -> set[Tuple[str, str]]:
    """Return {(game_id, normalized_player_name)} for players hitting >=2 PF in Q1 or >=3 PF in Q1-Q2."""
    if pbp_df.empty:
        return set()
    fouls = pbp_df[pbp_df["is_foul"] & (pbp_df["period_number"] <= 2)].copy()
    if fouls.empty:
        return set()
    fouls["player_norm"] = (
        fouls["athlete_name_1"].fillna("").astype(str).str.strip().str.lower().map(to_pure_ascii)
    )
    fouls = fouls[(fouls["player_norm"] != "") & (~fouls["is_tech_flagrant"])]
    if fouls.empty:
        return set()
    q1 = fouls[fouls["period_number"] == 1].groupby(["game_id", "player_norm"]).size()
    h1 = fouls.groupby(["game_id", "player_norm"]).size()
    flagged: set[Tuple[str, str]] = set()
    for key, cnt in q1.items():
        if int(cnt) >= 2:
            flagged.add((str(key[0]), str(key[1])))
    for key, cnt in h1.items():
        if int(cnt) >= 3:
            flagged.add((str(key[0]), str(key[1])))
    return flagged


def _load_paper_and_health_audit(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    health: Dict[str, Any] = {}
    hp = repo_root / "data" / "calibration" / "nba_model_health.json"
    if hp.is_file():
        try:
            health = json.loads(hp.read_text(encoding="utf-8"))
        except Exception:
            health = {}

    settled_total = 0
    settled_wins = 0
    settled_losses = 0
    settled_pushes = 0
    feeds_root = repo_root / "brain" / "feeds"
    if feeds_root.is_dir():
        for fp in sorted(feeds_root.glob("*/nba_pinnacle_487_closing_settled.jsonl")):
            for line in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                res = str(rec.get("result") or rec.get("outcome") or "").upper()
                if res in ("WIN", "W"):
                    settled_wins += 1
                    settled_total += 1
                elif res in ("LOSS", "L"):
                    settled_losses += 1
                    settled_total += 1
                elif res in ("PUSH", "P"):
                    settled_pushes += 1
                    settled_total += 1

    pg = health.get("promotion_gate") or {}
    return {
        "readiness_tier": health.get("readiness_tier") or "UNKNOWN",
        "publish_official_picks_allowed": bool(health.get("publish_official_picks_allowed", False)),
        "live_pinnacle_487_paper_n": int(pg.get("live_pinnacle_487_paper_n") or settled_total),
        "walkforward_fused_brier_ml": pg.get("walkforward_fused_brier_ml"),
        "walkforward_market_brier_ml": pg.get("walkforward_market_brier_ml"),
        "paper_settled_records": {
            "total": settled_total,
            "wins": settled_wins,
            "losses": settled_losses,
            "pushes": settled_pushes,
        },
    }


def _sync_recent_espn_nba(
    max_lake_date: date,
    as_of_date: date,
    cache_pbp_path: Path,
    cache_pbox_path: Path,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    existing_pbp = pd.read_parquet(cache_pbp_path) if cache_pbp_path.is_file() else pd.DataFrame()
    existing_pbox = pd.read_parquet(cache_pbox_path) if cache_pbox_path.is_file() else pd.DataFrame()
    cached_ids = set(existing_pbp["game_id"].astype(str).unique()) if not existing_pbp.empty else set()

    # Look back up to 14 days from as_of_date (and start right after max_lake_date)
    start_day = max_lake_date + timedelta(days=1)
    end_day = as_of_date - timedelta(days=1)
    if end_day < start_day:
        return existing_pbp, existing_pbox

    day_list: List[date] = []
    cur = start_day
    while cur <= end_day:
        day_list.append(cur)
        cur += timedelta(days=1)

    events: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(fetch_espn_scoreboard_dates, d) for d in day_list]
        for fut in as_completed(futs):
            try:
                events.extend(fut.result())
            except Exception as exc:
                sys.stderr.write(f"[nba-film-room] ESPN scoreboard sync warning: {exc}\n")
                continue

    missing_events = [e for e in events if e["game_id"] and e["game_id"] not in cached_ids]
    if missing_events:
        new_pbp_rows: List[Dict[str, Any]] = []
        new_pbox_rows: List[Dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(fetch_espn_game_summary, meta) for meta in missing_events]
            for fut in as_completed(futs):
                try:
                    pbp_r, pbox_r = fut.result()
                    new_pbp_rows.extend(pbp_r)
                    new_pbox_rows.extend(pbox_r)
                except Exception as exc:
                    sys.stderr.write(f"[nba-film-room] ESPN summary sync warning: {exc}\n")
                    continue
        if new_pbp_rows:
            df_new_pbp = pd.DataFrame(new_pbp_rows)
            existing_pbp = (
                pd.concat([existing_pbp, df_new_pbp], ignore_index=True)
                if not existing_pbp.empty
                else df_new_pbp
            )
            existing_pbp = existing_pbp.drop_duplicates(subset=["game_id", "sequence_number"], keep="last")
            cache_pbp_path.parent.mkdir(parents=True, exist_ok=True)
            existing_pbp.to_parquet(cache_pbp_path, index=False)
        if new_pbox_rows:
            df_new_pbox = pd.DataFrame(new_pbox_rows)
            existing_pbox = (
                pd.concat([existing_pbox, df_new_pbox], ignore_index=True)
                if not existing_pbox.empty
                else df_new_pbox
            )
            existing_pbox = existing_pbox.drop_duplicates(
                subset=["game_id", "team_abbreviation", "athlete_display_name"],
                keep="last",
            )
            cache_pbox_path.parent.mkdir(parents=True, exist_ok=True)
            existing_pbox.to_parquet(cache_pbox_path, index=False)

    return existing_pbp, existing_pbox


def build_nba_contextual_film_room(
    as_of_date_str: Optional[str] = None,
    *,
    offline: bool = False,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    ref_day = date.fromisoformat(as_of_date_str) if as_of_date_str else datetime.now(timezone.utc).date()
    lake = repo_root / "data" / "nba" / "lake"
    base_pbp_path = lake / "pbp" / "pbp_2027.parquet"
    base_pbox_path = lake / "player_box.parquet"
    cache_pbp_path = lake / "espn_2026_27_recent_film_room_pbp.parquet"
    cache_pbox_path = lake / "espn_2026_27_recent_film_room_player_box.parquet"

    pbp_base = pd.read_parquet(base_pbp_path)
    pbp_base["game_id"] = pbp_base["game_id"].astype(str)
    pbp_base["game_date"] = pbp_base["game_date"].astype(str).str.slice(0, 10)
    pbp_base["home_team_abbrev"] = pbp_base["home_team_abbrev"].map(canon_team)
    pbp_base["away_team_abbrev"] = pbp_base["away_team_abbrev"].map(canon_team)
    max_lake_date = date.fromisoformat(str(pbp_base["game_date"].max()))

    pbox_all = pd.read_parquet(base_pbox_path)
    if "season" in pbox_all.columns:
        pbox_all = pbox_all[pbox_all["season"] == 2027].copy()
    pbox_all["game_id"] = pbox_all["game_id"].astype(str)
    pbox_all["game_date"] = pbox_all["game_date"].astype(str).str.slice(0, 10)
    if "team_abbreviation" in pbox_all.columns:
        pbox_all["team_abbreviation"] = pbox_all["team_abbreviation"].map(canon_team)
    elif "team_short_display_name" in pbox_all.columns:
        pbox_all["team_abbreviation"] = pbox_all["team_short_display_name"].astype(str).str.upper()

    recent_pbp = pd.DataFrame()
    recent_pbox = pd.DataFrame()
    if not offline:
        recent_pbp, recent_pbox = _sync_recent_espn_nba(
            max_lake_date=max_lake_date,
            as_of_date=ref_day,
            cache_pbp_path=cache_pbp_path,
            cache_pbox_path=cache_pbox_path,
        )
    elif cache_pbp_path.is_file():
        recent_pbp = pd.read_parquet(cache_pbp_path)
        if cache_pbox_path.is_file():
            recent_pbox = pd.read_parquet(cache_pbox_path)

    pbp_cols = [
        "game_id",
        "game_date",
        "sequence_number",
        "period_number",
        "clock_display_value",
        "away_score",
        "home_score",
        "scoring_play",
        "score_value",
        "shooting_play",
        "points_attempted",
        "type_text",
        "text",
        "team_id",
        "home_team_id",
        "away_team_id",
        "home_team_abbrev",
        "away_team_abbrev",
        "athlete_id_1",
        "athlete_name_1",
    ]
    base_slice = pbp_base[[c for c in pbp_cols if c in pbp_base.columns]].copy()
    base_slice["source"] = "nba_lake_pbp_2027"
    frames = [base_slice]
    if not recent_pbp.empty:
        rec_slice = recent_pbp[[c for c in pbp_cols if c in recent_pbp.columns]].copy()
        rec_slice["game_id"] = rec_slice["game_id"].astype(str)
        rec_slice["source"] = "espn_recent_sync"
        frames.append(rec_slice)

    df_pbp = pd.concat(frames, ignore_index=True)
    df_pbp = df_pbp.drop_duplicates(subset=["game_id", "sequence_number"], keep="last")
    df_pbp = classify_pbp_contextual_flags(df_pbp)

    # Combine player boxes
    pbox_keep = [
        "game_id",
        "game_date",
        "team_abbreviation",
        "athlete_display_name",
        "starter",
        "minutes",
        "points",
        "rebounds",
        "assists",
        "turnovers",
        "fouls",
        "field_goals_attempted",
        "three_point_field_goals_made",
        "three_point_field_goals_attempted",
        "free_throws_attempted",
    ]
    pbox_frames = []
    p1 = pbox_all.copy()
    if "rebounds" not in p1.columns and "offensive_rebounds" in p1.columns and "defensive_rebounds" in p1.columns:
        p1["rebounds"] = pd.to_numeric(p1["offensive_rebounds"], errors="coerce").fillna(0) + pd.to_numeric(
            p1["defensive_rebounds"], errors="coerce"
        ).fillna(0)
    for col in pbox_keep:
        if col not in p1.columns:
            p1[col] = 0 if col not in ("starter", "game_id", "game_date", "team_abbreviation", "athlete_display_name") else ""
    pbox_frames.append(p1[pbox_keep])
    if not recent_pbox.empty:
        p2 = recent_pbox.copy()
        p2["game_id"] = p2["game_id"].astype(str)
        for col in pbox_keep:
            if col not in p2.columns:
                p2[col] = 0
        pbox_frames.append(p2[pbox_keep])
    df_pbox = pd.concat(pbox_frames, ignore_index=True)
    df_pbox["game_id"] = df_pbox["game_id"].astype(str)
    df_pbox = df_pbox.drop_duplicates(subset=["game_id", "team_abbreviation", "athlete_display_name"], keep="last")
    df_pbox["minutes"] = pd.to_numeric(df_pbox["minutes"], errors="coerce").fillna(0.0)
    df_pbox["points"] = pd.to_numeric(df_pbox["points"], errors="coerce").fillna(0.0)
    df_pbox["rebounds"] = pd.to_numeric(df_pbox["rebounds"], errors="coerce").fillna(0.0)
    df_pbox["assists"] = pd.to_numeric(df_pbox["assists"], errors="coerce").fillna(0.0)
    df_pbox["starter"] = df_pbox["starter"].fillna(False).astype(bool)
    df_pbox["player_norm"] = df_pbox["athlete_display_name"].fillna("").astype(str).str.strip().str.lower().map(to_pure_ascii)

    # Game-level table from PBP
    df_pbp_sorted = df_pbp.sort_values(["game_date", "game_id", "period_number", "sequence_number"])
    game_agg = (
        df_pbp_sorted.groupby("game_id", sort=False)
        .agg(
            game_date=("game_date", "first"),
            home_team=("home_team_abbrev", "first"),
            away_team=("away_team_abbrev", "first"),
            home_score=("home_score", "last"),
            away_score=("away_score", "last"),
            max_period=("period_number", "max"),
            play_count=("sequence_number", "count"),
            garbage_q4_plays=("is_garbage_q4", "sum"),
            clutch_plays=("is_clutch", "sum"),
            tech_flagrant_fouls=("is_tech_flagrant", "sum"),
            fga_plays=("is_fga", "sum"),
            three_att_plays=("is_three_att", "sum"),
            ft_events=("is_free_throw", "sum"),
            turnovers=("is_turnover", "sum"),
            source=("source", "first"),
        )
        .reset_index()
    )
    game_agg["margin_abs"] = (game_agg["home_score"] - game_agg["away_score"]).abs()
    game_agg["is_blowout_game"] = (game_agg["margin_abs"] >= 18) | (game_agg["garbage_q4_plays"] >= 20)
    game_agg["has_ot"] = game_agg["max_period"] >= 5
    game_agg["has_clutch"] = game_agg["clutch_plays"] > 0

    blowout_gids = set(game_agg[game_agg["is_blowout_game"]]["game_id"].astype(str))
    foul_trouble_keys = compute_early_foul_trouble_keys(df_pbp)

    # Compute schedule cadence per team (B2B vs rested)
    team_games: Dict[str, List[Dict[str, Any]]] = {}
    for row in game_agg.sort_values(["game_date", "game_id"]).to_dict("records"):
        gd = date.fromisoformat(str(row["game_date"]))
        for side, opp_side in (("home", "away"), ("away", "home")):
            tm = canon_team(row[f"{side}_team"])
            opp = canon_team(row[f"{opp_side}_team"])
            pts_for = int(row[f"{side}_score"])
            pts_ag = int(row[f"{opp_side}_score"])
            hist = team_games.setdefault(tm, [])
            rest_days = (gd - date.fromisoformat(hist[-1]["game_date"])).days if hist else 3
            is_b2b = rest_days == 1
            is_alt_road = (side == "away") and (opp in ALTITUDE_TEAMS)
            hist.append(
                {
                    "game_id": row["game_id"],
                    "game_date": row["game_date"],
                    "side": side,
                    "opp": opp,
                    "pts_for": pts_for,
                    "pts_ag": pts_ag,
                    "rest_days": rest_days,
                    "is_b2b": is_b2b,
                    "is_alt_road": is_alt_road,
                    "is_blowout": bool(row["is_blowout_game"]),
                    "has_ot": bool(row["has_ot"]),
                    "garbage_q4_plays": int(row["garbage_q4_plays"]),
                    "clutch_plays": int(row["clutch_plays"]),
                }
            )

    team_summaries: Dict[str, Any] = {}
    b2b_pts_list: List[float] = []
    rested_pts_list: List[float] = []
    alt_road_pts_list: List[float] = []
    for tm, rows in sorted(team_games.items()):
        df_t = pd.DataFrame(rows)
        b2b_df = df_t[df_t["is_b2b"]]
        rest_df = df_t[~df_t["is_b2b"]]
        alt_df = df_t[df_t["is_alt_road"]]
        b2b_pts_list.extend(b2b_df["pts_for"].tolist())
        rested_pts_list.extend(rest_df["pts_for"].tolist())
        alt_road_pts_list.extend(alt_df["pts_for"].tolist())
        team_summaries[tm] = {
            "games_played": int(len(df_t)),
            "avg_pts": round(float(df_t["pts_for"].mean()), 2),
            "avg_pts_allowed": round(float(df_t["pts_ag"].mean()), 2),
            "b2b_games": int(len(b2b_df)),
            "b2b_avg_pts": round(float(b2b_df["pts_for"].mean()), 2) if not b2b_df.empty else None,
            "rested_avg_pts": round(float(rest_df["pts_for"].mean()), 2) if not rest_df.empty else None,
            "blowout_games": int(df_t["is_blowout"].sum()),
            "blowout_rate": round(float(df_t["is_blowout"].mean()), 4),
            "ot_games": int(df_t["has_ot"].sum()),
            "avg_garbage_q4_plays": round(float(df_t["garbage_q4_plays"].mean()), 1),
        }

    # Starter boxscore audit: clean normal games vs blowout bench-clear vs early foul trouble
    starters = df_pbox[(df_pbox["starter"]) & (df_pbox["minutes"] >= 8)].copy()
    starters["in_blowout"] = starters["game_id"].isin(blowout_gids)
    starters["in_foul_trouble"] = [
        (gid, pn) in foul_trouble_keys
        for gid, pn in zip(starters["game_id"].astype(str), starters["player_norm"].astype(str))
    ]

    clean_starters = starters[(~starters["in_blowout"]) & (~starters["in_foul_trouble"])]
    blow_starters = starters[starters["in_blowout"] & (~starters["in_foul_trouble"])]
    foul_starters = starters[starters["in_foul_trouble"]]

    clean_min = float(clean_starters["minutes"].mean()) if not clean_starters.empty else 32.0
    blow_min = float(blow_starters["minutes"].mean()) if not blow_starters.empty else clean_min
    foul_min = float(foul_starters["minutes"].mean()) if not foul_starters.empty else clean_min

    clean_pts = float(clean_starters["points"].mean()) if not clean_starters.empty else 16.0
    blow_pts = float(blow_starters["points"].mean()) if not blow_starters.empty else clean_pts
    foul_pts = float(foul_starters["points"].mean()) if not foul_starters.empty else clean_pts

    b2b_avg = sum(b2b_pts_list) / len(b2b_pts_list) if b2b_pts_list else 0.0
    rested_avg = sum(rested_pts_list) / len(rested_pts_list) if rested_pts_list else 0.0
    alt_avg = sum(alt_road_pts_list) / len(alt_road_pts_list) if alt_road_pts_list else 0.0

    rl_signals = {
        "blowout_starter_minutes_delta": round(blow_min - clean_min, 2),
        "blowout_starter_points_delta": round(blow_pts - clean_pts, 2),
        "blowout_minutes_haircut_mult": round(blow_min / max(1.0, clean_min), 4),
        "early_foul_trouble_starter_minutes_delta": round(foul_min - clean_min, 2),
        "early_foul_trouble_starter_points_delta": round(foul_pts - clean_pts, 2),
        "early_foul_trouble_hook_events": int(len(foul_starters)),
        "b2b_vs_rested_team_pts_delta": round(b2b_avg - rested_avg, 2) if b2b_pts_list and rested_pts_list else 0.0,
        "altitude_away_vs_rested_pts_delta": round(alt_avg - rested_avg, 2) if alt_road_pts_list and rested_pts_list else 0.0,
        "league_blowout_game_rate": round(float(game_agg["is_blowout_game"].mean()), 4),
        "league_clutch_game_rate": round(float(game_agg["has_clutch"].mean()), 4),
        "league_ot_game_rate": round(float(game_agg["has_ot"].mean()), 4),
    }

    master: Dict[str, Any] = {
        "schema": "gse_nba_contextual_film_room_2026_27_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "as_of_date": ref_day.isoformat(),
        "total_completed_games": int(len(game_agg)),
        "total_plays_analyzed": int(len(df_pbp)),
        "games_by_source": {
            "nba_lake_pbp_2027": int((game_agg["source"] == "nba_lake_pbp_2027").sum()),
            "espn_recent_sync": int((game_agg["source"] == "espn_recent_sync").sum()),
        },
        "season_distortion_totals": {
            "blowout_games": int(game_agg["is_blowout_game"].sum()),
            "garbage_q4_plays": int(df_pbp["is_garbage_q4"].sum()),
            "clutch_games": int(game_agg["has_clutch"].sum()),
            "clutch_plays": int(df_pbp["is_clutch"].sum()),
            "ot_games": int(game_agg["has_ot"].sum()),
            "tech_flagrant_fouls": int(df_pbp["is_tech_flagrant"].sum()),
            "early_foul_trouble_starter_games": int(len(foul_starters)),
        },
        "starter_minute_audit": {
            "clean_normal_games_n": int(len(clean_starters)),
            "clean_avg_min": round(clean_min, 2),
            "clean_avg_pts": round(clean_pts, 2),
            "blowout_games_n": int(len(blow_starters)),
            "blowout_avg_min": round(blow_min, 2),
            "blowout_avg_pts": round(blow_pts, 2),
            "early_foul_trouble_n": int(len(foul_starters)),
            "early_foul_trouble_avg_min": round(foul_min, 2),
            "early_foul_trouble_avg_pts": round(foul_pts, 2),
        },
        "cadence_splits": {
            "b2b_team_games": len(b2b_pts_list),
            "b2b_avg_pts": round(b2b_avg, 2),
            "rested_team_games": len(rested_pts_list),
            "rested_avg_pts": round(rested_avg, 2),
            "altitude_away_team_games": len(alt_road_pts_list),
            "altitude_away_avg_pts": round(alt_avg, 2),
        },
        "rl_policy_signals": rl_signals,
        "paper_and_health_audit": _load_paper_and_health_audit(repo_root=repo_root),
        "teams": team_summaries,
        "recent_games": game_agg.sort_values(["game_date", "game_id"], ascending=[False, True]).head(25).to_dict("records"),
    }

    master_out = repo_root / "data" / "engine" / "nba" / "nba_contextual_film_room_2026_27_master.json"
    master_out.parent.mkdir(parents=True, exist_ok=True)
    master_out.write_text(to_pure_ascii(json.dumps(master, indent=2) + "\n"), encoding="utf-8")

    md_path = (
        repo_root
        / "docs"
        / "predictions"
        / "research"
        / ref_day.isoformat()
        / "NBA-2026-27-CONTEXTUAL-FILM-ROOM-AND-RL-AUTOPSY.md"
    )
    _write_nba_markdown_report(master, md_path)

    feed_slug = ref_day.isoformat().replace("-", "_")
    feed_path = repo_root / "brain" / "feeds" / ref_day.isoformat() / f"nba_contextual_film_room_rl_feed_{feed_slug}.jsonl"
    _write_nba_trainer_feed(master, feed_path)

    master["artifact_paths"] = {
        "master_json": str(master_out.relative_to(repo_root)),
        "markdown_report": str(md_path.relative_to(repo_root)),
        "trainer_feed": str(feed_path.relative_to(repo_root)),
    }
    return master


def _write_nba_markdown_report(master: Dict[str, Any], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    dt = master["season_distortion_totals"]
    sa = master["starter_minute_audit"]
    cs = master["cadence_splits"]
    rl = master["rl_policy_signals"]
    ph = master["paper_and_health_audit"]

    lines: List[str] = [
        "# NBA 2026-27 Every-Game Contextual Film Room, Cadence & RL Autopsy",
        "",
        f"- **Generated (UTC):** `{master['generated_at_utc']}`",
        f"- **As-Of Date:** `{master['as_of_date']}`",
        f"- **Completed Games Analyzed:** `{master['total_completed_games']}` (`lake={master['games_by_source']['nba_lake_pbp_2027']}`, `espn_recent={master['games_by_source']['espn_recent_sync']}`)",
        f"- **Total Play-By-Play Rows Audited:** `{master['total_plays_analyzed']}`",
        f"- **Model Readiness Gate:** `{ph['readiness_tier']}` (`publish_official_picks_allowed={ph['publish_official_picks_allowed']}`, `live_487_paper_n={ph['live_pinnacle_487_paper_n']}`)",
        "",
        "## 1. Contextual Distortion & Rotation-Shock Summary",
        "",
        f"- **Blowout Games (|Margin| >= 18 or >= 20 Q4 Garbage Plays):** `{dt['blowout_games']}` (`{rl['league_blowout_game_rate']:.1%}` of all games, `{dt['garbage_q4_plays']}` garbage-time plays)",
        f"- **Clutch Games (Q4 <= 5:00 & |Diff| <= 5 or OT):** `{dt['clutch_games']}` (`{rl['league_clutch_game_rate']:.1%}`, `OT games={dt['ot_games']}`, `{dt['clutch_plays']}` clutch plays)",
        f"- **Early Foul-Trouble Starter Hooks (2+ PF Q1 or 3+ PF 1H):** `{dt['early_foul_trouble_starter_games']}` starter games",
        f"- **Technical / Flagrant Free-Throw Distortions:** `{dt['tech_flagrant_fouls']}` plays",
        "",
        "## 2. Empirical RL Calibration Signals (Why NBA Props Win or Lose)",
        "",
        "| Contextual Bucket | Sample N | Avg Starter Min | Avg Starter PTS | RL Delta vs Clean Normal |",
        "|---|---:|---:|---:|---|",
        f"| Clean Normal Games | {sa['clean_normal_games_n']} | {sa['clean_avg_min']:.2f} | {sa['clean_avg_pts']:.2f} | Baseline |",
        f"| Blowout Games (Q4 Bench Clear) | {sa['blowout_games_n']} | {sa['blowout_avg_min']:.2f} | {sa['blowout_avg_pts']:.2f} | {rl['blowout_starter_minutes_delta']:+.2f} min / {rl['blowout_starter_points_delta']:+.2f} pts (mult {rl['blowout_minutes_haircut_mult']:.3f}) |",
        f"| Early Foul Trouble (2PF Q1 / 3PF 1H) | {sa['early_foul_trouble_n']} | {sa['early_foul_trouble_avg_min']:.2f} | {sa['early_foul_trouble_avg_pts']:.2f} | {rl['early_foul_trouble_starter_minutes_delta']:+.2f} min / {rl['early_foul_trouble_starter_points_delta']:+.2f} pts |",
        "",
        "### Cadence Timing Splits (Schedule Fatigue)",
        f"- **Rested Team Games (`rest >= 2d`):** `{cs['rested_team_games']}` games -> `{cs['rested_avg_pts']:.2f}` team PPG",
        f"- **Back-to-Back (`B2B`) Team Games:** `{cs['b2b_team_games']}` games -> `{cs['b2b_avg_pts']:.2f}` team PPG (`delta={rl['b2b_vs_rested_team_pts_delta']:+.2f}` pts)",
        f"- **High-Altitude Away (`@DEN/@UTA`):** `{cs['altitude_away_team_games']}` games -> `{cs['altitude_away_avg_pts']:.2f}` team PPG (`delta={rl['altitude_away_vs_rested_pts_delta']:+.2f}` pts)",
        "",
        "## 3. All Teams Situational Profile (2026-27 Season)",
        "",
        "| Team | GP | Avg PTS | Allowed | B2B GP | B2B PPG | Rested PPG | Blowout Rate | Avg Q4 Garb Plays |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for tm, t in sorted(master["teams"].items()):
        b2b_s = f"{t['b2b_avg_pts']:.1f}" if t["b2b_avg_pts"] is not None else "n/a"
        rest_s = f"{t['rested_avg_pts']:.1f}" if t["rested_avg_pts"] is not None else "n/a"
        lines.append(
            f"| `{tm}` | {t['games_played']} | {t['avg_pts']:.1f} | {t['avg_pts_allowed']:.1f} | {t['b2b_games']} | {b2b_s} | {rest_s} | {t['blowout_rate']:.1%} | {t['avg_garbage_q4_plays']:.1f} |"
        )

    lines.extend([
        "",
        "## 4. Most Recent Completed NBA Games (Contextual Log)",
        "",
        "| Date | Matchup | Final Score | Plays | Q4 Garb Plays | Clutch Plays | Blowout | OT |",
        "|---|---|---|---:|---:|---:|---|---|",
    ])
    for g in master["recent_games"]:
        lines.append(
            f"| `{g['game_date']}` | `{g['away_team']} @ {g['home_team']}` | `{g['away_score']}-{g['home_score']}` | {g['play_count']} | {g['garbage_q4_plays']} | {g['clutch_plays']} | {g['is_blowout_game']} | {g['has_ot']} |"
        )

    out_path.write_text(to_pure_ascii("\n".join(lines) + "\n"), encoding="utf-8")


def _write_nba_trainer_feed(master: Dict[str, Any], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows: List[str] = [
        json.dumps(
            {
                "kind": "nba_season_film_room_rl_summary",
                "generated_at_utc": master["generated_at_utc"],
                "as_of_date": master["as_of_date"],
                "total_completed_games": master["total_completed_games"],
                "total_plays_analyzed": master["total_plays_analyzed"],
                "rl_policy_signals": master["rl_policy_signals"],
                "starter_minute_audit": master["starter_minute_audit"],
                "cadence_splits": master["cadence_splits"],
            }
        )
    ]
    for tm, tstats in sorted(master["teams"].items()):
        rows.append(
            json.dumps(
                {
                    "kind": "nba_team_contextual_profile",
                    "as_of_date": master["as_of_date"],
                    "team": tm,
                    **tstats,
                }
            )
        )
    out_path.write_text(to_pure_ascii("\n".join(rows) + "\n"), encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build 2026-27 NBA Every-Game Contextual Film Room & RL Autopsy."
    )
    parser.add_argument("--as-of-date", default=None, help="ISO YYYY-MM-DD override (default UTC today)")
    parser.add_argument("--offline", action="store_true", help="Skip live ESPN fetch and use lake + cache only")
    args = parser.parse_args(argv)

    master = build_nba_contextual_film_room(
        as_of_date_str=args.as_of_date,
        offline=bool(args.offline),
    )
    print(
        json.dumps(
            {
                "status": "OK",
                "as_of_date": master["as_of_date"],
                "total_completed_games": master["total_completed_games"],
                "total_plays_analyzed": master["total_plays_analyzed"],
                "games_by_source": master["games_by_source"],
                "rl_policy_signals": master["rl_policy_signals"],
                "artifact_paths": master["artifact_paths"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
