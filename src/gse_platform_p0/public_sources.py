"""Registry and helpers for approved free and public sports data sources (Phase P0)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class PublicFeedSpec:
    """Metadata describing an approved zero-cost public or CC-BY upstream feed."""

    source_id: str
    base_url: str
    license_or_terms: str
    auth_mode: str
    env_key_name: str | None
    required_headers: dict[str, str]
    join_key: str
    refresh_cadence: str


APPROVED_PUBLIC_FEEDS: tuple[PublicFeedSpec, ...] = (
    PublicFeedSpec(
        source_id="nflverse",
        base_url="https://github.com/nflverse/nflverse-data/releases",
        license_or_terms="CC-BY-4.0 public parquet releases",
        auth_mode="none",
        env_key_name=None,
        required_headers={},
        join_key="gsis_id",
        refresh_cadence="weekly_and_postgame",
    ),
    PublicFeedSpec(
        source_id="espn_public",
        base_url="https://site.api.espn.com/apis/site/v2/sports",
        license_or_terms="public_unauthenticated_api",
        auth_mode="none",
        env_key_name=None,
        required_headers={"Accept": "application/json"},
        join_key="espn_athlete_id",
        refresh_cadence="daily_and_pregame",
    ),
    PublicFeedSpec(
        source_id="nfl_next_gen_stats",
        base_url="https://nextgenstats.nfl.com/api",
        license_or_terms="public_dashboard_json",
        auth_mode="public_referer",
        env_key_name=None,
        required_headers={
            "Referer": "https://nextgenstats.nfl.com/",
            "Origin": "https://nextgenstats.nfl.com",
            "Accept": "application/json",
        },
        join_key="gsis_id",
        refresh_cadence="weekly",
    ),
    PublicFeedSpec(
        source_id="sleeper_public",
        base_url="https://api.sleeper.app/v1",
        license_or_terms="public_unauthenticated_api",
        auth_mode="none",
        env_key_name=None,
        required_headers={"Accept": "application/json"},
        join_key="sleeper_id",
        refresh_cadence="weekly_players_hourly_trending",
    ),
    PublicFeedSpec(
        source_id="open_meteo",
        base_url="https://api.open-meteo.com/v1/forecast",
        license_or_terms="open_access_no_key",
        auth_mode="none",
        env_key_name=None,
        required_headers={"Accept": "application/json"},
        join_key="stadium_lat_lon",
        refresh_cadence="daily_and_pregame",
    ),
    PublicFeedSpec(
        source_id="cfbd_free",
        base_url="https://api.collegefootballdata.com",
        license_or_terms="free_registered_key",
        auth_mode="free_api_key",
        env_key_name="CFBD_API_KEY",
        required_headers={"Accept": "application/json"},
        join_key="cfbd_id",
        refresh_cadence="weekly",
    ),
    PublicFeedSpec(
        source_id="fantasyfootballers_wp",
        base_url="https://www.fantasyfootballers.com/wp-json",
        license_or_terms="public_wp_rest",
        auth_mode="none",
        env_key_name=None,
        required_headers={"Accept": "application/json"},
        join_key="ffb_player_id",
        refresh_cadence="weekly",
    ),
)


def validate_feed_registry(
    feeds: tuple[PublicFeedSpec, ...] = APPROVED_PUBLIC_FEEDS,
) -> dict[str, object]:
    """Validate that every configured Phase P0 feed respects free/public provenance rules."""
    source_ids = [f.source_id for f in feeds]
    if len(source_ids) != len(set(source_ids)):
        raise ValueError("Duplicate source_id in APPROVED_PUBLIC_FEEDS")

    ngs = next((f for f in feeds if f.source_id == "nfl_next_gen_stats"), None)
    if ngs is None or "Referer" not in ngs.required_headers:
        raise ValueError("NFL NGS public dashboard feed must declare Referer header")

    for spec in feeds:
        if not spec.base_url.startswith("https://"):
            raise ValueError(f"Non-HTTPS base_url for {spec.source_id}")
        if spec.auth_mode not in {"none", "public_referer", "free_api_key"}:
            raise ValueError(f"Gated/paid auth_mode forbidden in Phase P0: {spec.auth_mode}")

    return {
        "feed_count": len(feeds),
        "source_ids": source_ids,
        "env_keys_optional": [f.env_key_name for f in feeds if f.env_key_name],
        "paid_feeds_integrated": 0,
    }


def build_player_xref_record(
    *,
    canonical_player_id: str,
    ids_by_source: Mapping[str, str | int],
) -> list[tuple[str, str, str]]:
    """Expand multi-provider player identifiers into normalized player_id_xref tuples."""
    pid = canonical_player_id.strip()
    if not pid:
        raise ValueError("canonical_player_id cannot be blank")
    rows: list[tuple[str, str, str]] = []
    for source, raw_id in sorted(ids_by_source.items()):
        s_clean = source.strip().lower()
        val_clean = str(raw_id).strip()
        if s_clean and val_clean:
            rows.append((pid, s_clean, val_clean))
    return rows
