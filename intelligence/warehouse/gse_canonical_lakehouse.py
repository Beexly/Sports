"""Canonical 22-table DuckDB / PostgreSQL analytics lakehouse for Galaxy Sports Edge.

Zero-copy views over local nflverse parquet/CSV files combined with canonical
prop markets, player-ID crosswalks, DFS slates/rules, draft factor models,
immutable SHA-256 ledger seals, and calibration verification tables.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Sequence

try:
    import duckdb  # type: ignore

    HAS_DUCKDB = True
except Exception:
    duckdb = None
    HAS_DUCKDB = False


POSTGRES_DDL = """
CREATE TABLE IF NOT EXISTS dim_team (
  team_id INTEGER PRIMARY KEY,
  league TEXT NOT NULL,
  abbr TEXT NOT NULL,
  gsis_abbr TEXT,
  city TEXT,
  nickname TEXT,
  conf TEXT,
  division TEXT,
  colors_json TEXT,
  start_season INTEGER,
  end_season INTEGER
);

CREATE TABLE IF NOT EXISTS dim_player (
  player_id TEXT PRIMARY KEY,
  gsis_id TEXT,
  full_name TEXT NOT NULL,
  first_name TEXT,
  last_name TEXT,
  pos TEXT,
  college TEXT,
  class_yr INTEGER,
  height_in REAL,
  weight_lb REAL,
  birth_date TEXT,
  jersey INTEGER
);

CREATE TABLE IF NOT EXISTS player_id_xref (
  player_id TEXT NOT NULL,
  source TEXT NOT NULL,
  source_id TEXT NOT NULL,
  PRIMARY KEY (player_id, source)
);

CREATE TABLE IF NOT EXISTS fact_schedule (
  season INTEGER NOT NULL,
  week INTEGER NOT NULL,
  game_id TEXT PRIMARY KEY,
  gsis_game_id TEXT,
  home_team TEXT NOT NULL,
  away_team TEXT NOT NULL,
  kickoff_ts TEXT,
  venue_id TEXT,
  roof TEXT,
  surface TEXT
);

CREATE TABLE IF NOT EXISTS fact_weather (
  game_id TEXT NOT NULL,
  fetched_at TEXT NOT NULL,
  temp_f REAL,
  wind_mph REAL,
  precip_in REAL,
  forecast_24h_json TEXT,
  PRIMARY KEY (game_id, fetched_at)
);

CREATE TABLE IF NOT EXISTS fact_team_stats (
  game_id TEXT NOT NULL,
  team_id TEXT NOT NULL,
  stats_json TEXT NOT NULL,
  PRIMARY KEY (game_id, team_id)
);

CREATE TABLE IF NOT EXISTS fact_player_stats (
  game_id TEXT NOT NULL,
  player_id TEXT NOT NULL,
  stats_json TEXT NOT NULL,
  PRIMARY KEY (game_id, player_id)
);

CREATE TABLE IF NOT EXISTS fact_ngs_metrics (
  season INTEGER NOT NULL,
  season_type TEXT NOT NULL,
  player_id TEXT NOT NULL,
  category TEXT NOT NULL,
  metrics_json TEXT NOT NULL,
  PRIMARY KEY (season, season_type, player_id, category)
);

CREATE TABLE IF NOT EXISTS prop_market (
  market_id TEXT PRIMARY KEY,
  game_id TEXT NOT NULL,
  player_id TEXT NOT NULL,
  book TEXT NOT NULL,
  market_type TEXT NOT NULL,
  line REAL NOT NULL,
  over_odds INTEGER,
  under_odds INTEGER,
  captured_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS prop_rating (
  rating_id TEXT PRIMARY KEY,
  market_id TEXT NOT NULL,
  computed_at TEXT NOT NULL,
  prob_over REAL NOT NULL,
  edge_vs_devig REAL,
  composite_score REAL NOT NULL,
  components_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hit_rate_profile (
  player_id TEXT NOT NULL,
  market_type TEXT NOT NULL,
  window_key TEXT NOT NULL,
  hit_pct REAL NOT NULL,
  attempts INTEGER NOT NULL,
  computed_at TEXT NOT NULL,
  PRIMARY KEY (player_id, market_type, window_key)
);

CREATE TABLE IF NOT EXISTS dfs_slate (
  slate_id TEXT PRIMARY KEY,
  source TEXT NOT NULL,
  slate_date TEXT NOT NULL,
  style TEXT NOT NULL,
  salary_cap INTEGER NOT NULL,
  roster_slots TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dfs_salary (
  slate_id TEXT NOT NULL,
  player_id TEXT NOT NULL,
  salary INTEGER NOT NULL,
  proj_pts REAL NOT NULL,
  ceiling REAL NOT NULL,
  floor REAL NOT NULL,
  confidence REAL NOT NULL,
  notes TEXT,
  PRIMARY KEY (slate_id, player_id)
);

CREATE TABLE IF NOT EXISTS dfs_rule_config (
  rule_id TEXT PRIMARY KEY,
  slate_id TEXT NOT NULL,
  rule_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lineup_batch (
  batch_id TEXT PRIMARY KEY,
  slate_id TEXT NOT NULL,
  generated_at TEXT NOT NULL,
  n_lineups INTEGER NOT NULL,
  params_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lineup (
  batch_id TEXT NOT NULL,
  idx INTEGER NOT NULL,
  players_json TEXT NOT NULL,
  total_salary INTEGER NOT NULL,
  proj_pts REAL NOT NULL,
  exposures_json TEXT NOT NULL,
  PRIMARY KEY (batch_id, idx)
);

CREATE TABLE IF NOT EXISTS draft_prospect (
  player_id TEXT PRIMARY KEY,
  draft_class INTEGER NOT NULL,
  school TEXT,
  warp_score REAL,
  board_rank INTEGER,
  adp REAL,
  notes_text TEXT
);

CREATE TABLE IF NOT EXISTS draft_factor (
  draft_id TEXT NOT NULL,
  pick_no INTEGER NOT NULL,
  player_id TEXT NOT NULL,
  board_value REAL NOT NULL,
  need_value REAL NOT NULL,
  pos_value REAL NOT NULL,
  warp_expected REAL NOT NULL,
  PRIMARY KEY (draft_id, pick_no)
);

CREATE TABLE IF NOT EXISTS ledger_seal (
  seal_id TEXT PRIMARY KEY,
  published_at TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  payload_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS calibration_check (
  seal_id TEXT PRIMARY KEY,
  settled_at TEXT NOT NULL,
  predicted_p REAL NOT NULL,
  outcome REAL NOT NULL,
  roi_delta REAL NOT NULL,
  band_low REAL NOT NULL,
  band_high REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS contest_registry (
  contest_id TEXT PRIMARY KEY,
  slate_id TEXT NOT NULL,
  contest_name TEXT NOT NULL,
  entry_fee REAL NOT NULL,
  entry_count INTEGER NOT NULL,
  max_user_entries INTEGER NOT NULL,
  percent_paid REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS narrative_prediction (
  match_id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  market TEXT NOT NULL,
  line REAL,
  value_odd REAL,
  author_id TEXT,
  vars_json TEXT,
  blocks_json TEXT NOT NULL
);
""".strip()

DUCKDB_DDL = POSTGRES_DDL

CANONICAL_TABLES: tuple[str, ...] = (
    "dim_team",
    "dim_player",
    "player_id_xref",
    "fact_schedule",
    "fact_weather",
    "fact_team_stats",
    "fact_player_stats",
    "fact_ngs_metrics",
    "prop_market",
    "prop_rating",
    "hit_rate_profile",
    "dfs_slate",
    "dfs_salary",
    "dfs_rule_config",
    "lineup_batch",
    "lineup",
    "draft_prospect",
    "draft_factor",
    "ledger_seal",
    "calibration_check",
    "contest_registry",
    "narrative_prediction",
)


class GSECanonicalLakehouse:
    """In-process DuckDB analytics mirror with zero-copy parquet views."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        self._conn = duckdb.connect(db_path) if HAS_DUCKDB else None
        self._mem_xref: dict[tuple[str, str], str] = {}
        self._mem_players: dict[str, dict[str, Any]] = {}
        self._mem_ngs: list[dict[str, Any]] = []
        self._registered_views: list[str] = []

    def initialize_schema(self) -> list[str]:
        """Create all canonical schema tables in DuckDB when available."""
        if self._conn is not None:
            for stmt in DUCKDB_DDL.split(";"):
                sql = stmt.strip()
                if sql:
                    self._conn.execute(sql)
            rows = self._conn.execute("SHOW TABLES").fetchall()
            return sorted(str(r[0]) for r in rows)
        return sorted(CANONICAL_TABLES)

    def register_nflverse_views(self, nflverse_dir: str | Path) -> list[str]:
        """Register zero-copy DuckDB views over existing parquet and CSV files."""
        base = Path(nflverse_dir)
        registered: list[str] = []
        if not base.exists():
            return registered
        view_map = {
            "v_pbp_2026": base / "pbp_2026_w1_w10.parquet",
            "v_stats_player_week_2026": base / "stats_player_week_2026.parquet",
            "v_stats_team_week_2026": base / "stats_team_week_2026_w1_w10.parquet",
            "v_roster_2026": base / "roster_2026.parquet",
            "v_snap_counts_2026": base / "snap_counts_2026.parquet",
            "v_ngs_passing": base / "ngs_passing_2025_2026_w1_w10.parquet",
            "v_ngs_receiving": base / "ngs_receiving_2025_2026_w1_w10.parquet",
            "v_ngs_rushing": base / "ngs_rushing_2025_2026_w1_w10.parquet",
            "v_schedules_2026": base / "schedules_2026.csv",
        }
        if self._conn is not None:
            for vname, path in view_map.items():
                if not path.is_file():
                    continue
                p_sql = str(path.resolve()).replace("\\", "/")
                if path.suffix == ".parquet":
                    self._conn.execute(
                        f"CREATE OR REPLACE VIEW {vname} AS SELECT * FROM read_parquet('{p_sql}')"
                    )
                else:
                    self._conn.execute(
                        f"CREATE OR REPLACE VIEW {vname} AS SELECT * FROM read_csv_auto('{p_sql}', header=true)"
                    )
                registered.append(vname)
        self._registered_views = registered
        return registered

    def upsert_players_from_roster_rows(self, rows: Sequence[dict[str, Any]]) -> int:
        """Populate dim_player and nflverse gsis_id xref entries."""
        count = 0
        for row in rows:
            gsis_id = str(row.get("gsis_id") or "").strip()
            full_name = str(row.get("full_name") or row.get("player_name") or "").strip()
            if not gsis_id or not full_name:
                continue
            pid = f"nfl:{gsis_id}"
            pos = str(row.get("position") or row.get("pos") or "")
            self._mem_players[pid] = {
                "player_id": pid,
                "gsis_id": gsis_id,
                "full_name": full_name,
                "pos": pos,
            }
            self._mem_xref[(pid, "nflverse_gsis")] = gsis_id
            if self._conn is not None:
                self._conn.execute(
                    """
                    INSERT OR REPLACE INTO dim_player(player_id, gsis_id, full_name, pos)
                    VALUES (?, ?, ?, ?)
                    """,
                    [pid, gsis_id, full_name, pos],
                )
                self._conn.execute(
                    """
                    INSERT OR REPLACE INTO player_id_xref(player_id, source, source_id)
                    VALUES (?, 'nflverse_gsis', ?)
                    """,
                    [pid, gsis_id],
                )
            count += 1
        return count

    def hydrate_xref_from_nflverse_view(self, limit: int = 5000) -> int:
        """Seed dim_player and player_id_xref directly from registered v_roster_2026 view."""
        if self._conn is None or "v_roster_2026" not in self._registered_views:
            return 0
        rows = self._conn.execute(
            f"""
            SELECT DISTINCT gsis_id, full_name, position, espn_id, sleeper_id
            FROM v_roster_2026
            WHERE gsis_id IS NOT NULL AND full_name IS NOT NULL
            LIMIT {int(limit)}
            """
        ).fetchall()
        xref_records: list[dict[str, Any]] = []
        player_rows: list[dict[str, Any]] = []
        for gsis_id, full_name, pos, espn_id, sleeper_id in rows:
            pid = f"nfl:{gsis_id}"
            player_rows.append({"gsis_id": gsis_id, "full_name": full_name, "position": pos})
            if espn_id:
                xref_records.append({"player_id": pid, "source": "espn", "source_id": str(espn_id)})
            if sleeper_id:
                xref_records.append({"player_id": pid, "source": "sleeper", "source_id": str(sleeper_id)})
        inserted = self.upsert_players_from_roster_rows(player_rows)
        self.upsert_player_xref(xref_records)
        return inserted

    def upsert_player_xref(self, records: Iterable[dict[str, Any]]) -> int:
        """Insert or update source-to-canonical player_id_xref mappings."""
        n = 0
        for rec in records:
            pid = str(rec.get("player_id") or "").strip()
            src = str(rec.get("source") or "").strip()
            sid = str(rec.get("source_id") or "").strip()
            if not pid or not src or not sid:
                continue
            self._mem_xref[(pid, src)] = sid
            if self._conn is not None:
                self._conn.execute(
                    "INSERT OR REPLACE INTO player_id_xref(player_id, source, source_id) VALUES (?, ?, ?)",
                    [pid, src, sid],
                )
            n += 1
        return n

    def xref_coverage_report(self) -> dict[str, Any]:
        """Compute canonical player-ID crosswalk coverage metrics."""
        if self._conn is not None:
            total_players = self._conn.execute("SELECT COUNT(*) FROM dim_player").fetchone()[0]
            linked = self._conn.execute(
                "SELECT COUNT(DISTINCT player_id) FROM player_id_xref"
            ).fetchone()[0]
            by_source_rows = self._conn.execute(
                "SELECT source, COUNT(*) FROM player_id_xref GROUP BY source ORDER BY source"
            ).fetchall()
            by_source = {str(s): int(c) for s, c in by_source_rows}
        else:
            total_players = len(self._mem_players)
            linked = len({pid for pid, _ in self._mem_xref})
            by_source = {}
            for _, src in self._mem_xref:
                by_source[src] = by_source.get(src, 0) + 1
        pct = round((linked / max(1, total_players)) * 100.0, 2) if total_players > 0 else 0.0
        return {
            "total_players": int(total_players),
            "linked_players": int(linked),
            "coverage_pct": pct,
            "meets_95pct_gate": pct >= 95.0 if total_players > 0 else False,
            "by_source": by_source,
        }

    def upsert_ngs_metrics(
        self, season: int, season_type: str, category: str, rows: Sequence[dict[str, Any]]
    ) -> int:
        """Persist Next Gen Stats player metrics keyed by nfl:<gsis_id>."""
        n = 0
        for r in rows:
            gsis = str(r.get("gsis_id") or "").strip()
            if not gsis:
                continue
            pid = f"nfl:{gsis}"
            payload = json.dumps(r, ensure_ascii=True)
            self._mem_ngs.append(
                {
                    "season": int(season),
                    "season_type": str(season_type),
                    "player_id": pid,
                    "category": str(category),
                    "metrics": r,
                }
            )
            if self._conn is not None:
                self._conn.execute(
                    """
                    INSERT OR REPLACE INTO fact_ngs_metrics(season, season_type, player_id, category, metrics_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [int(season), str(season_type), pid, str(category), payload],
                )
            n += 1
        return n

    def query_player_prop_history(
        self,
        player_name: str,
        stat_col: str,
        line: float,
        opponent_team: str | None = None,
    ) -> dict[str, Any]:
        """Compute L5, L10, L20, season, and vs-opponent hit rates from v_stats_player_week_2026."""
        allowed_cols = {
            "passing_yards",
            "passing_tds",
            "attempts",
            "completions",
            "rushing_yards",
            "carries",
            "receiving_yards",
            "receptions",
            "targets",
        }
        if stat_col not in allowed_cols:
            raise ValueError(f"Unsupported stat_col: {stat_col}")
        if self._conn is None or "v_stats_player_week_2026" not in self._registered_views:
            return {
                "player_name": player_name,
                "stat_col": stat_col,
                "line": float(line),
                "games": 0,
                "l5": {"hits": 0, "games": 0, "hit_pct": 0.0, "avg": 0.0},
                "season": {"hits": 0, "games": 0, "hit_pct": 0.0, "avg": 0.0},
                "vs_team": {"hits": 0, "games": 0, "hit_pct": 0.0, "avg": 0.0},
            }
        rows = self._conn.execute(
            f"""
            SELECT week, opponent_team, COALESCE({stat_col}, 0.0) AS val
            FROM v_stats_player_week_2026
            WHERE LOWER(player_display_name) = LOWER(?)
            ORDER BY season DESC, week DESC
            """,
            [player_name.strip()],
        ).fetchall()

        def _summarize(sub: Sequence[tuple[Any, Any, float]]) -> dict[str, Any]:
            if not sub:
                return {"hits": 0, "games": 0, "hit_pct": 0.0, "avg": 0.0}
            vals = [float(x[2]) for x in sub]
            hits = sum(1 for v in vals if v > float(line))
            g = len(vals)
            return {
                "hits": hits,
                "games": g,
                "hit_pct": round((hits / g) * 100.0, 2),
                "avg": round(sum(vals) / g, 2),
            }

        vs_rows = [
            r for r in rows if opponent_team and str(r[1]).upper() == opponent_team.upper()
        ]
        return {
            "player_name": player_name,
            "stat_col": stat_col,
            "line": float(line),
            "games": len(rows),
            "l5": _summarize(rows[:5]),
            "l10": _summarize(rows[:10]),
            "l20": _summarize(rows[:20]),
            "season": _summarize(rows),
            "vs_team": _summarize(vs_rows),
        }

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None
