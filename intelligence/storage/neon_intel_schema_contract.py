"""
Neon PostgreSQL 17 `intel` Schema Isolation, 1-Minute OHLC Rollup Contract & 403/429 Policy.

Rule 92 Governance:
1. Production Prisma tables live in `public`. Research mirrors (`pg_load.py`, `tape.db`,
   `ladders.db`, `rules.db`, Action Network splits) MUST target `intel` (or `intel_*`)
   and NEVER write to `public`, `prisma`, `pg_catalog`, or `information_schema`.
2. Raw 10M-row sub-second tick tapes stay local in SQLite / DuckDB / Parquet. Only
   compact 1-minute OHLC candles, triggered steam events, ladder summaries, and
   verified splits mirror to Neon `intel` so the 4.2 GB OLTP heap stays bloat-free.
3. Respect HTTP 403 blocks (FanDuel / Caesars — never bypass) and apply a 1 RPS
   token-bucket rate governor with exponential backoff on HTTP 429 hosts.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Tuple
from urllib.parse import urlparse

FORBIDDEN_MIRROR_SCHEMAS = frozenset({"public", "prisma", "pg_catalog", "information_schema"})
_SAFE_IDENT_RE = re.compile(r"^[a-z][a-z0-9_]*$")

NEON_INTEL_ROLLUP_TABLES: Tuple[str, ...] = (
    "tape_ohlc_1m",
    "steam_events",
    "ladder_snapshots_summary",
    "action_network_splits",
    "sportsbook_rules_matrix",
    "clv_prekick_snapshots",
)

HERMES_LIVE_NEON_INTEL_TABLES: Dict[str, Dict[str, Any]] = {
    "intel.ladder": {"live_rows": 286010, "previous_snapshot_rows": 228677, "status": "MIRRORED_BY_HERMES_PLUS"},
    "intel.underdog_props": {"live_rows": 11935, "endpoint": "GET /v1/over_under_lines", "status": "MIRRORED_BY_HERMES_PLUS"},
    "intel.steam": {"live_rows": 83, "follow_through_rows": 44, "status": "MIRRORED_BY_HERMES_PLUS"},
    "intel.splits": {"live_rows": 111954, "books": 12, "dates": 42, "sides": 7370, "status": "MIRRORED_BY_HERMES_PLUS"},
    "intel.rule": {"live_rows": 154, "books": 6, "target_rows": 3000, "status": "MIRRORED_5PCT_JS_RENDERED_GAP"},
    "intel.tape": {"live_rows": 0, "local_sqlite_rows": 2292600, "status": "LOCAL_HOT_BUFFER_ROLLUP_ELIGIBLE"},
}

HERMES_PLUS_PR1310_HYGIENE_BLOCKERS: Tuple[Dict[str, str], ...] = (
    {
        "path": "intel/2026-11-27-plus/engines/ud_cookies.txt",
        "severity": "BLOCKING_SECURITY",
        "rule": "RULE_097_ZERO_COOKIES_IN_GIT",
        "action": "Remove session cookies file and scrub git history before merging PR #1310",
    },
    {
        "path": "intel/2026-11-27-plus/engines/tape.db-journal",
        "severity": "BLOCKING_HYGIENE",
        "rule": "RULE_097_NO_SQLITE_JOURNAL_OR_WAL",
        "action": "Remove sqlite rollback journal artifact before merging PR #1310",
    },
)

UNDERDOG_PICKEM_RESEARCH_FEED: Dict[str, Any] = {
    "endpoint": "GET /v1/over_under_lines",
    "discovery_method": "APK RN bundle inspection (web route 404s)",
    "priced_lines_observed": 11935,
    "source_router_clearance": "TIER3_RESEARCH_LEARN_ONLY_CLEARANCE_FALSE",
    "credentials_in_repo_permitted": False,
}

PINNACLE_GUEST_BENCHMARK: Dict[str, Any] = {
    "endpoint": "Undocumented guest API (public key)",
    "matchup_payload_mb": 57.0,
    "moneyline_hold_pct": 5.0,
    "spread_hold_pct": 4.7,
    "steam_regime": "sharp_reference_spreadless_0.001_tick",
}

NJ_DGE107_REVENUE_BENCHMARK: Dict[str, Any] = {
    "brand_months": 90,
    "draftkings_ytd_millions_usd": 225.6,
    "source": "NJ DGE-107 regulatory filings",
}

SURFACE_ACCESS_POLICY: Dict[str, Any] = {
    "audit_sample": {"total_surfaces": 232, "plus_total_surfaces": 462, "http_200": 94, "http_403": 119, "http_429": 10},
    "blocked_403_respect_never_bypass": ["fanduel", "caesars"],
    "rate_governed_429_token_bucket": {
        "max_rps_per_host": 1.0,
        "backoff_base_s": 2.0,
        "backoff_max_s": 60.0,
    },
    "tier1_cleared_production": [
        "espn_public_scoreboard",
        "espn_public_summary_pickcenter",
        "nws_weather",
        "open_meteo",
        "nflverse_parquet",
    ],
    "tier3_research_learn_only_source_router_false": [
        "kalshi_public_tape",
        "polymarket_compliance_hold",
        "action_network_splits_21d",
        "sportsbook_house_rules_matrix",
    ],
    "espn_injury_endpoint_rule": "USE_LEAGUE_WIDE_INJURIES_OR_EVENT_SUMMARY_ONLY_PER_TEAM_RETURNS_EMPTY",
    "steam_120s_empirical_rule": "44/83 (53.0%) follow-through -> WATCH_SIGNAL_ONLY_NOT_ENTRY",
    "action_network_15pp_selectivity": "3/1050 (0.29%) sides clear 15pp divergence",
    "seo_crawl_depth_backlog": {
        "gse_sitemap_urls": 210,
        "caesars_sitemap_urls": 3667,
        "gse_homepage_links": 52,
        "covers_homepage_links": 1065,
        "target_wave4": "programmatic_game_team_promo_pages",
    },
}


def assert_safe_intel_schema(schema_name: str) -> str:
    """Validate that a research mirror targets strictly `intel` or `intel_*`, never `public`."""
    s = str(schema_name or "").strip().lower()
    if s in FORBIDDEN_MIRROR_SCHEMAS:
        raise RuntimeError(
            f"RULE_092_SCHEMA_ISOLATION_VIOLATION: Refusing research mirror into forbidden schema '{s}'. "
            "Use 'intel' to isolate from production Prisma 'public' tables."
        )
    if not _SAFE_IDENT_RE.fullmatch(s) or not (s == "intel" or s.startswith("intel_")):
        raise RuntimeError(
            f"RULE_092_SCHEMA_ISOLATION_VIOLATION: Schema '{schema_name}' must be 'intel' or 'intel_*'."
        )
    return s


def validate_neon_dsn_shape(dsn: str) -> Dict[str, Any]:
    """Validate PostgreSQL/Neon DSN properties without ever returning credentials."""
    raw = str(dsn or "").strip()
    if not raw or "://" not in raw:
        return {
            "valid": False,
            "is_pooled": False,
            "sslmode_required": False,
            "host_redacted": "",
            "target_recommended_schema": "intel",
        }
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    query = (parsed.query or "").lower()
    is_pg = parsed.scheme in ("postgres", "postgresql", "postgresql+psycopg", "postgresql+psycopg2")
    host_suffix = ".".join(host.split(".")[-3:]) if host else ""
    return {
        "valid": bool(is_pg and host and parsed.path and parsed.path != "/"),
        "is_pooled": "-pooler" in host,
        "sslmode_required": "sslmode=require" in query,
        "host_redacted": host_suffix,
        "target_recommended_schema": "intel",
    }


def estimate_rollup_compression(
    raw_tick_rows: int,
    bucket_seconds: int = 60,
    poll_interval_s: float = 2.5,
) -> Dict[str, Any]:
    """Estimate Neon row and byte savings from 1-minute OHLC rollup vs raw tick mirroring."""
    ticks = max(0, int(raw_tick_rows))
    ratio = max(1.0, float(bucket_seconds) / max(0.1, float(poll_interval_s)))
    rolled_rows = int(round(ticks / ratio))
    raw_est_mb = round((ticks * 180.0) / (1024.0 * 1024.0), 2)
    rolled_est_mb = round((rolled_rows * 160.0) / (1024.0 * 1024.0), 2)
    return {
        "raw_tick_rows": ticks,
        "rollup_ohlc_rows": rolled_rows,
        "compression_ratio": round(ratio, 2),
        "raw_est_heap_mb": raw_est_mb,
        "rolled_est_heap_mb": rolled_est_mb,
        "heap_saved_pct": round(100.0 * (1.0 - (1.0 / ratio)), 2),
    }


def build_neon_intel_ddl(schema_name: str = "intel") -> str:
    """Emit idempotent PostgreSQL 17 DDL for all 6 isolated `intel` rollup/summary tables."""
    s = assert_safe_intel_schema(schema_name)
    return f"""-- Auto-generated by intelligence/storage/neon_intel_schema_contract.py (Rule 92)
CREATE SCHEMA IF NOT EXISTS {s};

CREATE TABLE IF NOT EXISTS {s}.tape_ohlc_1m (
    venue TEXT NOT NULL,
    market_id TEXT NOT NULL,
    side TEXT NOT NULL,
    bucket_ts TIMESTAMPTZ NOT NULL,
    open_p DOUBLE PRECISION NOT NULL,
    high_p DOUBLE PRECISION NOT NULL,
    low_p DOUBLE PRECISION NOT NULL,
    close_p DOUBLE PRECISION NOT NULL,
    median_spread DOUBLE PRECISION,
    volume DOUBLE PRECISION NOT NULL DEFAULT 0,
    tick_count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (venue, market_id, side, bucket_ts)
) WITH (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.02);

CREATE TABLE IF NOT EXISTS {s}.steam_events (
    event_id TEXT PRIMARY KEY,
    venue_regime TEXT NOT NULL,
    venue TEXT NOT NULL,
    market_id TEXT NOT NULL,
    side TEXT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    price DOUBLE PRECISION NOT NULL,
    z_score DOUBLE PRECISION NOT NULL,
    vel_bps_per_s DOUBLE PRECISION NOT NULL,
    vel_logit_per_s DOUBLE PRECISION NOT NULL,
    estimated_fee_bps DOUBLE PRECISION NOT NULL DEFAULT 0,
    tradable_after_fees BOOLEAN NOT NULL DEFAULT TRUE,
    calibration_tag TEXT NOT NULL
) WITH (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.02);

CREATE INDEX IF NOT EXISTS idx_{s}_steam_ts ON {s}.steam_events (market_id, ts DESC);

CREATE TABLE IF NOT EXISTS {s}.ladder_snapshots_summary (
    snapshot_id TEXT PRIMARY KEY,
    venue TEXT NOT NULL,
    series_id TEXT NOT NULL,
    captured_at TIMESTAMPTZ NOT NULL,
    levels_count INTEGER NOT NULL,
    two_way_hold DOUBLE PRECISION,
    max_implied_gap_pts DOUBLE PRECISION,
    notes TEXT
) WITH (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.02);

CREATE TABLE IF NOT EXISTS {s}.action_network_splits (
    split_key TEXT PRIMARY KEY,
    sport TEXT NOT NULL,
    game_id TEXT NOT NULL,
    market TEXT NOT NULL,
    side TEXT NOT NULL,
    captured_at TIMESTAMPTZ NOT NULL,
    ticket_pct DOUBLE PRECISION NOT NULL,
    money_pct DOUBLE PRECISION NOT NULL,
    handle_ticket_divergence_pp DOUBLE PRECISION NOT NULL,
    line_move_pts DOUBLE PRECISION NOT NULL,
    double_confirmation_rlm BOOLEAN NOT NULL,
    epistemic_status TEXT NOT NULL
) WITH (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.02);

CREATE INDEX IF NOT EXISTS idx_{s}_splits_game ON {s}.action_network_splits (sport, game_id, captured_at DESC);

CREATE TABLE IF NOT EXISTS {s}.sportsbook_rules_matrix (
    rule_key TEXT PRIMARY KEY,
    book TEXT NOT NULL,
    category TEXT NOT NULL,
    rule_value TEXT NOT NULL,
    source_url TEXT,
    verified_date DATE NOT NULL
) WITH (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.02);

CREATE TABLE IF NOT EXISTS {s}.clv_prekick_snapshots (
    pick_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    season INTEGER NOT NULL,
    week INTEGER NOT NULL,
    matchup TEXT NOT NULL,
    market TEXT NOT NULL,
    selection TEXT NOT NULL,
    captured_utc TIMESTAMPTZ NOT NULL,
    posted_line DOUBLE PRECISION,
    shin_p_fair DOUBLE PRECISION NOT NULL,
    ml_implied_home_spread DOUBLE PRECISION,
    PRIMARY KEY (pick_id, phase)
) WITH (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.02);
"""
