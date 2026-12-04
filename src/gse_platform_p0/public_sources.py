"""Registry and helpers for approved free and public sports data sources (Phase P0)."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping
from urllib.parse import urlparse


@dataclass(frozen=True)
class PublicFeedSpec:
    """Metadata describing an approved zero-cost public or CC-BY upstream feed."""

    source_id: str
    base_url: str
    license_or_terms: str
    auth_mode: str
    env_key_name: str | None
    required_headers: Mapping[str, str]
    join_key: str
    refresh_cadence: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "required_headers",
            MappingProxyType(dict(self.required_headers)),
        )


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
        source_id="nws_weather",
        base_url="https://api.weather.gov",
        license_or_terms="public_domain_us_govt",
        auth_mode="none",
        env_key_name=None,
        required_headers={
            "Accept": "application/geo+json",
            "User-Agent": "GalaxySportsEdge/1.0",
        },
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

_APPROVED_FEED_INDEX: dict[str, PublicFeedSpec] = {
    spec.source_id: spec for spec in APPROVED_PUBLIC_FEEDS
}


def validate_feed_registry(
    feeds: tuple[PublicFeedSpec, ...] = APPROVED_PUBLIC_FEEDS,
) -> dict[str, object]:
    """Validate that every configured Phase P0 feed respects free/public provenance rules."""
    if not feeds:
        raise ValueError("Feed registry cannot be empty")

    source_ids = [f.source_id for f in feeds]
    if len(source_ids) != len(set(source_ids)):
        raise ValueError("Duplicate source_id in APPROVED_PUBLIC_FEEDS")

    ngs = next((f for f in feeds if f.source_id == "nfl_next_gen_stats"), None)
    if ngs is None or "Referer" not in ngs.required_headers:
        raise ValueError("NFL NGS public dashboard feed must declare Referer header")

    for spec in feeds:
        if spec.auth_mode not in {"none", "public_referer", "free_api_key"}:
            raise ValueError(f"Gated/paid auth_mode forbidden in Phase P0: {spec.auth_mode}")

        approved = _APPROVED_FEED_INDEX.get(spec.source_id)
        if approved is None:
            raise ValueError(f"Unapproved source_id for Phase P0: {spec.source_id!r}")

        parsed = urlparse(spec.base_url)
        expected_parsed = urlparse(approved.base_url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError(f"Invalid HTTPS base_url for {spec.source_id}: {spec.base_url!r}")
        if parsed.netloc != expected_parsed.netloc:
            raise ValueError(f"Unapproved host {parsed.netloc!r} for {spec.source_id!r}")
        if spec.auth_mode != approved.auth_mode or spec.license_or_terms != approved.license_or_terms:
            raise ValueError(f"Mismatched provenance/auth metadata for {spec.source_id!r}")
        if not spec.join_key.strip():
            raise ValueError(f"Blank join_key for {spec.source_id!r}")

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
    seen_sources: set[str] = set()
    for source, raw_id in sorted(ids_by_source.items()):
        s_clean = source.strip().lower()
        val_clean = str(raw_id).strip()
        if not s_clean or not val_clean:
            continue
        if s_clean in seen_sources:
            raise ValueError(f"Duplicate normalized xref source {s_clean!r} for {pid!r}")
        seen_sources.add(s_clean)
        rows.append((pid, s_clean, val_clean))
    return rows
