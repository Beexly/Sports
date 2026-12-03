#!/usr/bin/env python3
"""Export latest 10 regular/post-season game logs per active NBA player to JSON."""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[2]
PARQUET_PATH = REPO_ROOT / "data" / "nba" / "lake" / "player_box.parquet"
OUTPUT_PATH = REPO_ROOT / "data" / "nba" / "nba_player_l10_logs.json"

SUFFIX_RE = re.compile(r"\s+(?:jr|sr|ii|iii|iv|v)$")
NON_ALNUM_SPACE_RE = re.compile(r"[^a-z0-9\s]")
MULTI_SPACE_RE = re.compile(r"\s+")


def ascii_clean(raw: str) -> str:
    norm = unicodedata.normalize("NFKD", raw or "")
    return norm.encode("ascii", "ignore").decode("ascii").strip()


def normalize_player_key(raw: str) -> str:
    cleaned = ascii_clean(raw).lower()
    cleaned = NON_ALNUM_SPACE_RE.sub("", cleaned)
    cleaned = MULTI_SPACE_RE.sub(" ", cleaned).strip()
    return SUFFIX_RE.sub("", cleaned)


def export_l10_logs(
    parquet_path: Path = PARQUET_PATH,
    output_path: Path = OUTPUT_PATH,
) -> dict[str, object]:
    if not parquet_path.exists():
        raise FileNotFoundError(f"Missing parquet source: {parquet_path}")

    con = duckdb.connect()
    try:
        max_season_row = con.execute(
            "SELECT MAX(season) FROM read_parquet(?)",
            [str(parquet_path)],
        ).fetchone()
        max_season = int(max_season_row[0]) if max_season_row and max_season_row[0] else 2027
        min_active_season = max_season - 1

        query = """
            WITH eligible AS (
                SELECT
                    athlete_id,
                    athlete_display_name,
                    team_abbreviation,
                    opponent_team_abbreviation,
                    CAST(game_date AS VARCHAR) AS game_date,
                    game_id,
                    season,
                    COALESCE(points, 0) AS pts,
                    COALESCE(rebounds, 0) AS reb,
                    COALESCE(assists, 0) AS ast,
                    COALESCE(three_point_field_goals_made, 0) AS tpm,
                    COALESCE(steals, 0) AS stl,
                    COALESCE(blocks, 0) AS blk,
                    ROW_NUMBER() OVER (
                        PARTITION BY athlete_id
                        ORDER BY game_date DESC, game_id DESC
                    ) AS rn
                FROM read_parquet(?)
                WHERE season >= ?
                  AND season_type IN (2, 3)
                  AND COALESCE(did_not_play, FALSE) = FALSE
                  AND COALESCE(minutes, 0) > 0
                  AND athlete_display_name IS NOT NULL
            ),
            active_ids AS (
                SELECT DISTINCT athlete_id
                FROM eligible
                WHERE rn = 1 AND season >= ?
            )
            SELECT
                e.athlete_id,
                e.athlete_display_name,
                e.team_abbreviation,
                e.opponent_team_abbreviation,
                e.game_date,
                e.pts,
                e.reb,
                e.ast,
                e.tpm,
                e.stl,
                e.blk
            FROM eligible e
            INNER JOIN active_ids a ON e.athlete_id = a.athlete_id
            WHERE e.rn <= 10
            ORDER BY e.athlete_display_name ASC, e.game_date DESC, e.game_id DESC
        """
        rows = con.execute(
            query,
            [str(parquet_path), min_active_season, min_active_season],
        ).fetchall()
    finally:
        con.close()

    players: dict[str, dict[str, object]] = {}
    for (
        _athlete_id,
        display_name,
        team_abbr,
        opp_abbr,
        game_date,
        pts,
        reb,
        ast,
        tpm,
        stl,
        blk,
    ) in rows:
        clean_name = ascii_clean(str(display_name))
        key = normalize_player_key(clean_name)
        if not key:
            continue

        pts_i = int(pts)
        reb_i = int(reb)
        ast_i = int(ast)
        tpm_i = int(tpm)
        stl_i = int(stl)
        blk_i = int(blk)

        entry = players.get(key)
        if entry is None:
            entry = {
                "name": clean_name,
                "team": ascii_clean(str(team_abbr or "")).upper(),
                "games": [],
            }
            players[key] = entry

        games = entry["games"]
        if isinstance(games, list) and len(games) < 10:
            games.append(
                {
                    "game_date": ascii_clean(str(game_date))[:10],
                    "opponent": ascii_clean(str(opp_abbr or "")).upper(),
                    "PTS": pts_i,
                    "REB": reb_i,
                    "AST": ast_i,
                    "3PM": tpm_i,
                    "PRA": pts_i + reb_i + ast_i,
                    "STL": stl_i,
                    "BLK": blk_i,
                }
            )

    payload: dict[str, object] = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "data/nba/lake/player_box.parquet",
        "player_count": len(players),
        "players": players,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="ascii") as fh:
        json.dump(payload, fh, ensure_ascii=True, separators=(",", ":"))
        fh.write("\n")

    return payload


if __name__ == "__main__":
    result = export_l10_logs()
    size_kb = OUTPUT_PATH.stat().st_size / 1024.0
    print(
        f"Exported {result['player_count']} active NBA players to {OUTPUT_PATH} ({size_kb:.1f} KB)"
    )
