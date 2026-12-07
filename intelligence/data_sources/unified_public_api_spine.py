"""Unified Lawful Zero-Key Multi-Sport Public API Spine.

Clean-room read-only HTTP spine consolidating 13 public zero-key endpoints across
NFL, NCAAF, NBA, NCAAB, MLB, NHL, MLS, weather, and research-only prediction
markets, with:
- Thread-safe TTL caching (injectable monotonic clock for deterministic tests)
- Per-adapter circuit breakers (closed -> open -> half_open -> closed)
- Strict zero WAF/CAPTCHA bypass policy (honest User-Agent, no header spoofing,
  no retries or evasion on HTTP 403/429 or challenge payloads)
- Hard fail-closed policy locks:
  - Polymarket Gamma is strictly locked to read_only_research=True,
    cleared_for_storefront=False, execution_enabled=False; any trade, order,
    execution, signing, POST, or storefront request raises PolicyError.
  - nflverse GitHub releases explicitly carve out pfr_advstats / advstats_* /
    nextgen_stats from open CC-BY-4.0 automation.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import json
import threading
import time
from typing import Any, NoReturn
import urllib.parse

import httpx


USER_AGENT = (
    "GalaxySportsEdge-PublicSpine/1.0 "
    "(+https://www.galaxysportsedge.com; ops@galaxysportsedge.com)"
)

LAWFUL_PUBLIC_ADAPTER_IDS: tuple[str, ...] = (
    "espn_nfl_scoreboard_summary",
    "espn_multi_sport_scoreboard",
    "nflverse_github_releases",
    "pinnacle_arcadia_guest",
    "draftkings_nash_public",
    "prizepicks_partner_projections",
    "underdog_v2_over_under",
    "open_meteo_stadium_weather",
    "nws_api_weather_gov",
    "nhl_web_api_v1",
    "mlb_statsapi_v1",
    "nba_cdn_live_data",
    "polymarket_gamma_readonly_research",
)

ESPN_SPORT_MAP: dict[str, tuple[str, str]] = {
    "nfl": ("football", "nfl"),
    "ncaaf": ("football", "college-football"),
    "nba": ("basketball", "nba"),
    "ncaab": ("basketball", "mens-college-basketball"),
    "mlb": ("baseball", "mlb"),
    "nhl": ("hockey", "nhl"),
    "mls": ("soccer", "usa.1"),
}

PINNACLE_LEAGUE_IDS: dict[str, int] = {
    "nfl": 889,
    "nba": 487,
    "nhl": 1456,
    "mlb": 246,
    "ncaaf": 880,
    "ncaab": 493,
}

DRAFTKINGS_LEAGUE_IDS: dict[str, int] = {
    "nfl": 88808,
    "nba": 42648,
    "nhl": 42133,
    "mlb": 84240,
    "ncaaf": 87637,
    "ncaab": 92483,
}

PRIZEPICKS_LEAGUE_IDS: dict[str, int] = {
    "nfl": 9,
    "nba": 7,
    "nhl": 8,
    "ncaaf": 15,
    "mlb": 2,
}

UNDERDOG_SPORT_IDS: dict[str, str] = {
    "nfl": "NFL",
    "nba": "NBA",
    "nhl": "NHL",
    "ncaaf": "CFB",
    "mlb": "MLB",
}

_FORBIDDEN_POLYMARKET_TOKENS: tuple[str, ...] = (
    "trade",
    "order",
    "bet",
    "wager",
    "execute",
    "execution",
    "sign",
    "submit",
    "wallet",
    "storefront",
    "publish",
    "commercial_display",
    "public_display",
)

_RESTRICTED_NFLVERSE_PATTERNS: tuple[str, ...] = (
    "pfr_advstats",
    "advstats_",
    "nextgen_stats",
    "pro-football-reference",
    "sports-reference",
)

_WAF_CAPTCHA_MARKERS: tuple[str, ...] = (
    "captcha",
    "recaptcha",
    "hcaptcha",
    "turnstile",
    "cf-mitigated",
    "attention required! cloudflare",
    "just a moment...",
    "perimeterx",
    "datadome",
    "akamai ghost",
    "access denied",
)


class PolicyError(PermissionError):
    """Fail-closed policy violation (subclass of PermissionError)."""


class BlockedSourceError(RuntimeError):
    """Raised when raise_on_block=True and an upstream returns 403/429/WAF."""


@dataclass(frozen=True)
class AdapterSpec:
    adapter_id: str
    display_name: str
    registry_source_id: str | None
    base_url: str
    allowed_hosts: tuple[str, ...]
    sports: tuple[str, ...]
    requires_api_key: bool
    default_ttl_sec: int
    read_only_research: bool
    cleared_for_storefront: bool
    execution_enabled: bool
    waf_bypass_permitted: bool
    attribution_text: str | None
    notes: str


@dataclass(frozen=True)
class TransportResponse:
    status_code: int
    headers: Mapping[str, str]
    body: str | bytes = ""
    payload: Any = None


@dataclass(frozen=True)
class AdapterFetchResult:
    adapter_id: str
    ok: bool
    status: str
    url: str
    http_status: int | None
    data: Any
    from_cache: bool
    blocked: bool
    bypass_attempted: bool
    circuit_state: str
    short_circuited: bool
    fetched_at_epoch: float
    ttl_sec: int
    headers_sent: dict[str, str]
    error: str | None = None


ADAPTER_SPECS: dict[str, AdapterSpec] = {
    "espn_nfl_scoreboard_summary": AdapterSpec(
        adapter_id="espn_nfl_scoreboard_summary",
        display_name="ESPN NFL Scoreboard & Summary",
        registry_source_id="espn-public-api",
        base_url="https://site.api.espn.com/apis/site/v2/sports/football/nfl",
        allowed_hosts=("site.api.espn.com",),
        sports=("nfl",),
        requires_api_key=False,
        default_ttl_sec=120,
        read_only_research=False,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text="Scores data via ESPN",
        notes="Public logged-off ESPN NFL scoreboard and game summary JSON; internal analytics only.",
    ),
    "espn_multi_sport_scoreboard": AdapterSpec(
        adapter_id="espn_multi_sport_scoreboard",
        display_name="ESPN Multi-Sport Scoreboard",
        registry_source_id="espn-public-api",
        base_url="https://site.api.espn.com/apis/site/v2/sports",
        allowed_hosts=("site.api.espn.com",),
        sports=("nfl", "ncaaf", "nba", "ncaab", "mlb", "nhl", "mls"),
        requires_api_key=False,
        default_ttl_sec=120,
        read_only_research=False,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text="Scores data via ESPN",
        notes="Public logged-off ESPN multi-sport scoreboard JSON; internal analytics only.",
    ),
    "nflverse_github_releases": AdapterSpec(
        adapter_id="nflverse_github_releases",
        display_name="nflverse GitHub Releases",
        registry_source_id="nflverse",
        base_url="https://api.github.com/repos/nflverse/nflverse-data/releases",
        allowed_hosts=(
            "api.github.com",
            "github.com",
            "objects.githubusercontent.com",
            "release-assets.githubusercontent.com",
        ),
        sports=("nfl",),
        requires_api_key=False,
        default_ttl_sec=1800,
        read_only_research=False,
        cleared_for_storefront=True,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text="Data from nflverse (https://github.com/nflverse), CC-BY-4.0",
        notes="Open CC-BY-4.0 core releases only; pfr_advstats and nextgen_stats remain carved out.",
    ),
    "pinnacle_arcadia_guest": AdapterSpec(
        adapter_id="pinnacle_arcadia_guest",
        display_name="Pinnacle Arcadia Guest Straight Markets",
        registry_source_id="pinnacle-arcadia-guest",
        base_url="https://guest.api.arcadia.pinnacle.com/0.1",
        allowed_hosts=("guest.api.arcadia.pinnacle.com",),
        sports=("nfl", "nba", "nhl", "mlb", "ncaaf", "ncaab"),
        requires_api_key=False,
        default_ttl_sec=120,
        read_only_research=True,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text=None,
        notes="Unauthenticated Arcadia guest benchmark feed; fail-closed for storefront until granted.",
    ),
    "draftkings_nash_public": AdapterSpec(
        adapter_id="draftkings_nash_public",
        display_name="DraftKings Nash Sportscontent Public Feed",
        registry_source_id="draftkings-nash-public",
        base_url="https://sportsbook-nash.draftkings.com/api/sportscontent/dkusnj/v1",
        allowed_hosts=("sportsbook-nash.draftkings.com",),
        sports=("nfl", "nba", "nhl", "mlb", "ncaaf", "ncaab"),
        requires_api_key=False,
        default_ttl_sec=180,
        read_only_research=True,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text=None,
        notes="Zero-key public Nash sportscontent JSON; rejects 403/WAF cleanly without bypass.",
    ),
    "prizepicks_partner_projections": AdapterSpec(
        adapter_id="prizepicks_partner_projections",
        display_name="PrizePicks Partner Projections",
        registry_source_id="prizepicks-partner-projections",
        base_url="https://partner-api.prizepicks.com/projections",
        allowed_hosts=("partner-api.prizepicks.com",),
        sports=("nfl", "nba", "nhl", "ncaaf", "mlb"),
        requires_api_key=False,
        default_ttl_sec=180,
        read_only_research=True,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text=None,
        notes="Public partner projections board; fail-closed for storefront until registry clearance.",
    ),
    "underdog_v2_over_under": AdapterSpec(
        adapter_id="underdog_v2_over_under",
        display_name="Underdog Fantasy v2 Over/Under Lines",
        registry_source_id="underdog-v2-over-under",
        base_url="https://api.underdogfantasy.com/v2/over_under_lines",
        allowed_hosts=("api.underdogfantasy.com",),
        sports=("nfl", "nba", "nhl", "ncaaf", "mlb"),
        requires_api_key=False,
        default_ttl_sec=180,
        read_only_research=True,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text=None,
        notes="Public v2 over_under_lines feed; fail-closed for storefront until registry clearance.",
    ),
    "open_meteo_stadium_weather": AdapterSpec(
        adapter_id="open_meteo_stadium_weather",
        display_name="Open-Meteo Stadium Forecast",
        registry_source_id="open-meteo",
        base_url="https://api.open-meteo.com/v1/forecast",
        allowed_hosts=("api.open-meteo.com",),
        sports=("nfl", "ncaaf", "mlb", "mls"),
        requires_api_key=False,
        default_ttl_sec=900,
        read_only_research=False,
        cleared_for_storefront=True,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text="Weather data by Open-Meteo.com (CC-BY-4.0)",
        notes="Zero-key hourly forecast for outdoor stadium coordinates.",
    ),
    "nws_api_weather_gov": AdapterSpec(
        adapter_id="nws_api_weather_gov",
        display_name="NOAA / NWS Weather API",
        registry_source_id="nws-weather",
        base_url="https://api.weather.gov",
        allowed_hosts=("api.weather.gov",),
        sports=("nfl", "ncaaf", "mlb", "mls"),
        requires_api_key=False,
        default_ttl_sec=900,
        read_only_research=False,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text="Weather data via NOAA/NWS api.weather.gov (US Government Public Domain)",
        notes="Two-step points -> forecastHourly lookup; fails closed in web registry until row added.",
    ),
    "nhl_web_api_v1": AdapterSpec(
        adapter_id="nhl_web_api_v1",
        display_name="NHL Web API v1",
        registry_source_id="nhl-web-api",
        base_url="https://api-web.nhle.com/v1",
        allowed_hosts=("api-web.nhle.com",),
        sports=("nhl",),
        requires_api_key=False,
        default_ttl_sec=180,
        read_only_research=True,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text=None,
        notes="Public NHL scoreboard JSON; uncleared in source-rights-registry until grant.",
    ),
    "mlb_statsapi_v1": AdapterSpec(
        adapter_id="mlb_statsapi_v1",
        display_name="MLB Stats API v1",
        registry_source_id="mlb-statsapi",
        base_url="https://statsapi.mlb.com/api/v1",
        allowed_hosts=("statsapi.mlb.com",),
        sports=("mlb",),
        requires_api_key=False,
        default_ttl_sec=180,
        read_only_research=True,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text=None,
        notes="permission_required in source-rights-registry; fail-closed for storefront/bulk automation.",
    ),
    "nba_cdn_live_data": AdapterSpec(
        adapter_id="nba_cdn_live_data",
        display_name="NBA CDN LiveData Feed",
        registry_source_id="nba-cdn-live-data",
        base_url="https://cdn.nba.com/static/json/liveData",
        allowed_hosts=("cdn.nba.com",),
        sports=("nba",),
        requires_api_key=False,
        default_ttl_sec=120,
        read_only_research=True,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text=None,
        notes="Optional public liveData scoreboard JSON; fail-closed until registry grant.",
    ),
    "polymarket_gamma_readonly_research": AdapterSpec(
        adapter_id="polymarket_gamma_readonly_research",
        display_name="Polymarket Gamma (Read-Only Research)",
        registry_source_id="polymarket-gamma",
        base_url="https://gamma-api.polymarket.com",
        allowed_hosts=("gamma-api.polymarket.com",),
        sports=("nfl", "ncaaf", "nba", "ncaab", "mlb", "nhl", "mls"),
        requires_api_key=False,
        default_ttl_sec=180,
        read_only_research=True,
        cleared_for_storefront=False,
        execution_enabled=False,
        waf_bypass_permitted=False,
        attribution_text=None,
        notes="COMPLIANCE HOLD: strictly read-only research GET; storefront and order execution locked OFF.",
    ),
}


@dataclass
class _CacheEntry:
    value: Any
    expires_at: float


class TTLCache:
    """Thread-safe in-memory TTL cache with injectable clock."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.RLock()
        self._entries: dict[str, _CacheEntry] = {}

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            if self._clock() >= entry.expires_at:
                self._entries.pop(key, None)
                return None
            return entry.value

    def set(self, key: str, value: Any, ttl_sec: int) -> None:
        if ttl_sec <= 0:
            return
        with self._lock:
            self._entries[key] = _CacheEntry(
                value=value,
                expires_at=self._clock() + float(ttl_sec),
            )

    def invalidate(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._entries.clear()
            else:
                self._entries.pop(key, None)

    def size(self) -> int:
        with self._lock:
            return len(self._entries)


class CircuitBreaker:
    """Per-adapter circuit breaker with closed / open / half_open states."""

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        recovery_timeout_sec: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be >= 1")
        if recovery_timeout_sec < 0:
            raise ValueError("recovery_timeout_sec must be >= 0")
        self.failure_threshold = failure_threshold
        self.recovery_timeout_sec = recovery_timeout_sec
        self._clock = clock
        self._lock = threading.RLock()
        self._state = "closed"
        self._failure_count = 0
        self._opened_at: float | None = None
        self._half_open_probe_inflight = False

    @property
    def state(self) -> str:
        with self._lock:
            self._maybe_transition_to_half_open()
            return self._state

    @property
    def failure_count(self) -> int:
        with self._lock:
            return self._failure_count

    def _maybe_transition_to_half_open(self) -> None:
        if self._state == "open" and self._opened_at is not None:
            if self._clock() - self._opened_at >= self.recovery_timeout_sec:
                self._state = "half_open"
                self._half_open_probe_inflight = False

    def allow_request(self) -> tuple[bool, str]:
        with self._lock:
            self._maybe_transition_to_half_open()
            if self._state == "closed":
                return True, "closed"
            if self._state == "half_open":
                if self._half_open_probe_inflight:
                    return False, "half_open"
                self._half_open_probe_inflight = True
                return True, "half_open"
            return False, "open"

    def record_success(self) -> str:
        with self._lock:
            self._failure_count = 0
            self._opened_at = None
            self._half_open_probe_inflight = False
            self._state = "closed"
            return self._state

    def record_failure(self) -> str:
        with self._lock:
            self._half_open_probe_inflight = False
            if self._state == "half_open":
                self._state = "open"
                self._opened_at = self._clock()
                self._failure_count = self.failure_threshold
                return self._state
            self._failure_count += 1
            if self._failure_count >= self.failure_threshold:
                self._state = "open"
                self._opened_at = self._clock()
            return self._state


def _default_httpx_transport(
    url: str,
    headers: dict[str, str],
    timeout_sec: float,
) -> TransportResponse:
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=timeout_sec) as client:
        resp = client.get(url, headers=headers)
        return TransportResponse(
            status_code=int(resp.status_code),
            headers=dict(resp.headers),
            body=resp.text,
            payload=None,
        )


def _decode_json_body(resp: TransportResponse) -> Any:
    if resp.payload is not None:
        return resp.payload
    raw = resp.body.decode("utf-8", errors="replace") if isinstance(resp.body, bytes) else resp.body
    if not raw or not str(raw).strip():
        return {}
    return json.loads(raw)


def _detect_waf_or_rate_limit(resp: TransportResponse) -> str | None:
    if resp.status_code == 429:
        return "rate_limited"
    header_items = " ".join(f"{k}:{v}".lower() for k, v in resp.headers.items())
    if "cf-mitigated" in header_items and "challenge" in header_items:
        return "blocked_waf"
    raw_body = (
        resp.body.decode("utf-8", errors="replace")
        if isinstance(resp.body, bytes)
        else str(resp.body or "")
    )
    body_low = raw_body[:4096].lower()
    if resp.status_code == 403:
        return "blocked_waf"
    if any(marker in body_low or marker in header_items for marker in _WAF_CAPTCHA_MARKERS):
        return "blocked_waf"
    return None


class UnifiedPublicApiSpine:
    """Lawful zero-key public API spine with caching, circuit breakers, and policy locks."""

    def __init__(
        self,
        *,
        transport: Callable[[str, dict[str, str], float], TransportResponse] | None = None,
        clock: Callable[[], float] = time.monotonic,
        failure_threshold: int = 3,
        recovery_timeout_sec: float = 60.0,
        timeout_sec: float = 12.0,
    ) -> None:
        self._transport = transport or _default_httpx_transport
        self._clock = clock
        self._timeout_sec = timeout_sec
        self._cache = TTLCache(clock=clock)
        self._breakers: dict[str, CircuitBreaker] = {
            adapter_id: CircuitBreaker(
                failure_threshold=failure_threshold,
                recovery_timeout_sec=recovery_timeout_sec,
                clock=clock,
            )
            for adapter_id in LAWFUL_PUBLIC_ADAPTER_IDS
        }

    def list_adapters(self) -> tuple[AdapterSpec, ...]:
        return tuple(ADAPTER_SPECS[aid] for aid in LAWFUL_PUBLIC_ADAPTER_IDS)

    def get_spec(self, adapter_id: str) -> AdapterSpec:
        if adapter_id not in ADAPTER_SPECS:
            raise KeyError(f"Unknown adapter_id: {adapter_id!r}")
        return ADAPTER_SPECS[adapter_id]

    def circuit_state(self, adapter_id: str) -> str:
        if adapter_id not in self._breakers:
            raise KeyError(f"Unknown adapter_id: {adapter_id!r}")
        return self._breakers[adapter_id].state

    def invalidate_cache(self) -> None:
        self._cache.invalidate()

    def assert_lawful_request(
        self,
        adapter_id: str,
        *,
        method: str = "GET",
        intent: str = "research",
        purpose: str | None = None,
        action: str | None = None,
        storefront: bool = False,
        cleared_for_storefront: bool | None = None,
        tag_or_asset: str | None = None,
    ) -> None:
        spec = self.get_spec(adapter_id)
        method_u = str(method or "GET").strip().upper()
        if method_u != "GET":
            raise PolicyError(
                f"Adapter {adapter_id} only allows read-only GET requests; rejected method={method_u}"
            )

        if adapter_id == "polymarket_gamma_readonly_research":
            if not spec.read_only_research or spec.cleared_for_storefront or spec.execution_enabled:
                raise PolicyError("Polymarket spec invariant violated; refusing request.")
            if storefront or cleared_for_storefront is True:
                raise PolicyError(
                    "polymarket_gamma_readonly_research has cleared_for_storefront=False; "
                    "storefront exposure is prohibited."
                )
            for field_name, val in (("intent", intent), ("purpose", purpose), ("action", action)):
                if val is None:
                    continue
                low = str(val).strip().lower()
                if any(tok in low for tok in _FORBIDDEN_POLYMARKET_TOKENS):
                    raise PolicyError(
                        f"polymarket_gamma_readonly_research is read_only_research=True and "
                        f"execution_enabled=False; rejected {field_name}={val!r}"
                    )

        if adapter_id == "nflverse_github_releases" and tag_or_asset:
            low_target = tag_or_asset.strip().lower()
            if any(pat in low_target for pat in _RESTRICTED_NFLVERSE_PATTERNS):
                raise PolicyError(
                    f"nflverse carve-out: {tag_or_asset!r} requires separate rights clearance "
                    "and is not covered by open CC-BY-4.0 automation."
                )

    def execute_polymarket_order(self, *args: Any, **kwargs: Any) -> NoReturn:
        del args, kwargs
        raise PolicyError(
            "polymarket_gamma_readonly_research is read_only_research=True, "
            "execution_enabled=False; trade/order execution is prohibited."
        )

    def publish_polymarket_to_storefront(self, *args: Any, **kwargs: Any) -> NoReturn:
        del args, kwargs
        raise PolicyError(
            "polymarket_gamma_readonly_research has cleared_for_storefront=False; "
            "storefront publishing is prohibited."
        )

    def _validate_url_host(self, spec: AdapterSpec, url: str) -> None:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https":
            raise PolicyError(f"Only HTTPS endpoints allowed for {spec.adapter_id}; got {url!r}")
        if parsed.netloc not in spec.allowed_hosts:
            raise PolicyError(
                f"Host {parsed.netloc!r} not in allowlist {spec.allowed_hosts} for {spec.adapter_id}"
            )

    def _build_url(
        self,
        adapter_id: str,
        *,
        sport: str = "nfl",
        event_id: str | None = None,
        release_tag: str = "latest",
        asset: str | None = None,
        lat: float = 39.0489,
        lon: float = -94.4839,
        date: str = "2026-12-07",
        game_id: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> str:
        spec = self.get_spec(adapter_id)
        sport_l = str(sport).strip().lower()

        if adapter_id == "espn_nfl_scoreboard_summary":
            if event_id:
                url = f"{spec.base_url}/summary?event={urllib.parse.quote(str(event_id))}"
            else:
                url = f"{spec.base_url}/scoreboard"
        elif adapter_id == "espn_multi_sport_scoreboard":
            if sport_l not in ESPN_SPORT_MAP:
                raise ValueError(f"Unsupported ESPN sport: {sport!r}")
            sport_seg, league_seg = ESPN_SPORT_MAP[sport_l]
            url = f"{spec.base_url}/{sport_seg}/{league_seg}/scoreboard"
        elif adapter_id == "nflverse_github_releases":
            if asset and release_tag != "latest":
                url = (
                    "https://github.com/nflverse/nflverse-data/releases/download/"
                    f"{urllib.parse.quote(release_tag)}/{urllib.parse.quote(asset)}"
                )
            elif release_tag != "latest":
                url = f"{spec.base_url}/tags/{urllib.parse.quote(release_tag)}"
            else:
                url = f"{spec.base_url}/latest"
        elif adapter_id == "pinnacle_arcadia_guest":
            if sport_l not in PINNACLE_LEAGUE_IDS:
                raise ValueError(f"Unsupported Pinnacle sport: {sport!r}")
            lid = PINNACLE_LEAGUE_IDS[sport_l]
            url = f"{spec.base_url}/leagues/{lid}/markets/straight"
        elif adapter_id == "draftkings_nash_public":
            if event_id:
                url = f"{spec.base_url}/events/{urllib.parse.quote(str(event_id))}/categories"
            else:
                if sport_l not in DRAFTKINGS_LEAGUE_IDS:
                    raise ValueError(f"Unsupported DraftKings sport: {sport!r}")
                lid = DRAFTKINGS_LEAGUE_IDS[sport_l]
                url = f"{spec.base_url}/leagues/{lid}"
        elif adapter_id == "prizepicks_partner_projections":
            if sport_l not in PRIZEPICKS_LEAGUE_IDS:
                raise ValueError(f"Unsupported PrizePicks sport: {sport!r}")
            lid = PRIZEPICKS_LEAGUE_IDS[sport_l]
            url = f"{spec.base_url}?league_id={lid}"
        elif adapter_id == "underdog_v2_over_under":
            if sport_l not in UNDERDOG_SPORT_IDS:
                raise ValueError(f"Unsupported Underdog sport: {sport!r}")
            sid = UNDERDOG_SPORT_IDS[sport_l]
            url = f"{spec.base_url}?product=fantasy&sport_id={urllib.parse.quote(sid)}"
        elif adapter_id == "open_meteo_stadium_weather":
            url = (
                f"{spec.base_url}?latitude={float(lat):.4f}&longitude={float(lon):.4f}"
                "&hourly=temperature_2m,wind_speed_10m,wind_gusts_10m,precipitation"
                "&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch"
            )
        elif adapter_id == "nws_api_weather_gov":
            url = f"{spec.base_url}/points/{float(lat):.4f},{float(lon):.4f}"
        elif adapter_id == "nhl_web_api_v1":
            url = f"{spec.base_url}/score/{urllib.parse.quote(str(date))}"
        elif adapter_id == "mlb_statsapi_v1":
            url = (
                f"{spec.base_url}/schedule?sportId=1"
                f"&date={urllib.parse.quote(str(date))}&hydrate=linescore"
            )
        elif adapter_id == "nba_cdn_live_data":
            if game_id:
                url = f"{spec.base_url}/boxscore/boxscore_{urllib.parse.quote(str(game_id))}.json"
            else:
                url = f"{spec.base_url}/scoreboard/todaysScoreboard_00.json"
        elif adapter_id == "polymarket_gamma_readonly_research":
            url = f"{spec.base_url}/markets?closed=false&limit=100"
        else:
            raise KeyError(f"Unhandled adapter_id: {adapter_id!r}")

        if params:
            extra_qs = urllib.parse.urlencode(sorted((str(k), str(v)) for k, v in params.items()))
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}{extra_qs}"

        self._validate_url_host(spec, url)
        return url

    def _build_headers(self, adapter_id: str) -> dict[str, str]:
        accept = "application/geo+json" if adapter_id == "nws_api_weather_gov" else "application/json"
        return {
            "User-Agent": USER_AGENT,
            "Accept": accept,
        }

    def fetch(
        self,
        adapter_id: str,
        *,
        sport: str = "nfl",
        event_id: str | None = None,
        release_tag: str = "latest",
        asset: str | None = None,
        lat: float = 39.0489,
        lon: float = -94.4839,
        date: str = "2026-12-07",
        game_id: str | None = None,
        params: Mapping[str, Any] | None = None,
        method: str = "GET",
        intent: str = "research",
        purpose: str | None = None,
        action: str | None = None,
        storefront: bool = False,
        cleared_for_storefront: bool | None = None,
        use_cache: bool = True,
        ttl_sec: int | None = None,
        raise_on_block: bool = False,
    ) -> AdapterFetchResult:
        spec = self.get_spec(adapter_id)
        tag_or_asset = f"{release_tag}/{asset or ''}".strip("/")
        self.assert_lawful_request(
            adapter_id,
            method=method,
            intent=intent,
            purpose=purpose,
            action=action,
            storefront=storefront,
            cleared_for_storefront=cleared_for_storefront,
            tag_or_asset=tag_or_asset,
        )

        url = self._build_url(
            adapter_id,
            sport=sport,
            event_id=event_id,
            release_tag=release_tag,
            asset=asset,
            lat=lat,
            lon=lon,
            date=date,
            game_id=game_id,
            params=params,
        )
        effective_ttl = spec.default_ttl_sec if ttl_sec is None else int(ttl_sec)
        headers = self._build_headers(adapter_id)
        cache_key = f"{adapter_id}:{url}"
        now = self._clock()

        if use_cache:
            cached_payload = self._cache.get(cache_key)
            if cached_payload is not None:
                return AdapterFetchResult(
                    adapter_id=adapter_id,
                    ok=True,
                    status="cached",
                    url=url,
                    http_status=200,
                    data=cached_payload,
                    from_cache=True,
                    blocked=False,
                    bypass_attempted=False,
                    circuit_state=self._breakers[adapter_id].state,
                    short_circuited=False,
                    fetched_at_epoch=now,
                    ttl_sec=effective_ttl,
                    headers_sent=headers,
                )

        breaker = self._breakers[adapter_id]
        allowed, pre_state = breaker.allow_request()
        if not allowed:
            return AdapterFetchResult(
                adapter_id=adapter_id,
                ok=False,
                status="circuit_open",
                url=url,
                http_status=None,
                data=None,
                from_cache=False,
                blocked=False,
                bypass_attempted=False,
                circuit_state=pre_state,
                short_circuited=True,
                fetched_at_epoch=now,
                ttl_sec=effective_ttl,
                headers_sent=headers,
                error=f"Circuit breaker is {pre_state} for {adapter_id}",
            )

        try:
            resp = self._transport(url, headers, self._timeout_sec)
        except Exception as exc:
            post_state = breaker.record_failure()
            return AdapterFetchResult(
                adapter_id=adapter_id,
                ok=False,
                status="network_error",
                url=url,
                http_status=None,
                data=None,
                from_cache=False,
                blocked=False,
                bypass_attempted=False,
                circuit_state=post_state,
                short_circuited=False,
                fetched_at_epoch=self._clock(),
                ttl_sec=effective_ttl,
                headers_sent=headers,
                error=f"{type(exc).__name__}: {exc}",
            )

        block_status = _detect_waf_or_rate_limit(resp)
        if block_status is not None:
            post_state = breaker.record_failure()
            result = AdapterFetchResult(
                adapter_id=adapter_id,
                ok=False,
                status=block_status,
                url=url,
                http_status=resp.status_code,
                data=None,
                from_cache=False,
                blocked=True,
                bypass_attempted=False,
                circuit_state=post_state,
                short_circuited=False,
                fetched_at_epoch=self._clock(),
                ttl_sec=effective_ttl,
                headers_sent=headers,
                error=f"Upstream rejected request cleanly ({block_status}, HTTP {resp.status_code}); zero bypass attempted.",
            )
            if raise_on_block:
                raise BlockedSourceError(result.error or block_status)
            return result

        if resp.status_code < 200 or resp.status_code >= 300:
            post_state = breaker.record_failure()
            return AdapterFetchResult(
                adapter_id=adapter_id,
                ok=False,
                status="http_error",
                url=url,
                http_status=resp.status_code,
                data=None,
                from_cache=False,
                blocked=False,
                bypass_attempted=False,
                circuit_state=post_state,
                short_circuited=False,
                fetched_at_epoch=self._clock(),
                ttl_sec=effective_ttl,
                headers_sent=headers,
                error=f"HTTP {resp.status_code} from {adapter_id}",
            )

        try:
            decoded = _decode_json_body(resp)
        except Exception as exc:
            post_state = breaker.record_failure()
            return AdapterFetchResult(
                adapter_id=adapter_id,
                ok=False,
                status="parse_error",
                url=url,
                http_status=resp.status_code,
                data=None,
                from_cache=False,
                blocked=False,
                bypass_attempted=False,
                circuit_state=post_state,
                short_circuited=False,
                fetched_at_epoch=self._clock(),
                ttl_sec=effective_ttl,
                headers_sent=headers,
                error=f"JSON decode error: {exc}",
            )

        # Two-step NOAA/NWS points -> forecastHourly resolution
        if adapter_id == "nws_api_weather_gov" and isinstance(decoded, Mapping):
            props = decoded.get("properties")
            if isinstance(props, Mapping) and isinstance(props.get("forecastHourly"), str):
                hourly_url = str(props["forecastHourly"])
                self._validate_url_host(spec, hourly_url)
                try:
                    hourly_resp = self._transport(hourly_url, headers, self._timeout_sec)
                except Exception as exc:
                    post_state = breaker.record_failure()
                    return AdapterFetchResult(
                        adapter_id=adapter_id,
                        ok=False,
                        status="network_error",
                        url=hourly_url,
                        http_status=None,
                        data=None,
                        from_cache=False,
                        blocked=False,
                        bypass_attempted=False,
                        circuit_state=post_state,
                        short_circuited=False,
                        fetched_at_epoch=self._clock(),
                        ttl_sec=effective_ttl,
                        headers_sent=headers,
                        error=f"{type(exc).__name__}: {exc}",
                    )
                hourly_block = _detect_waf_or_rate_limit(hourly_resp)
                if hourly_block is not None:
                    post_state = breaker.record_failure()
                    result = AdapterFetchResult(
                        adapter_id=adapter_id,
                        ok=False,
                        status=hourly_block,
                        url=hourly_url,
                        http_status=hourly_resp.status_code,
                        data=None,
                        from_cache=False,
                        blocked=True,
                        bypass_attempted=False,
                        circuit_state=post_state,
                        short_circuited=False,
                        fetched_at_epoch=self._clock(),
                        ttl_sec=effective_ttl,
                        headers_sent=headers,
                        error=f"NWS hourly endpoint rejected cleanly ({hourly_block}, HTTP {hourly_resp.status_code}).",
                    )
                    if raise_on_block:
                        raise BlockedSourceError(result.error or hourly_block)
                    return result
                if hourly_resp.status_code < 200 or hourly_resp.status_code >= 300:
                    post_state = breaker.record_failure()
                    return AdapterFetchResult(
                        adapter_id=adapter_id,
                        ok=False,
                        status="http_error",
                        url=hourly_url,
                        http_status=hourly_resp.status_code,
                        data=None,
                        from_cache=False,
                        blocked=False,
                        bypass_attempted=False,
                        circuit_state=post_state,
                        short_circuited=False,
                        fetched_at_epoch=self._clock(),
                        ttl_sec=effective_ttl,
                        headers_sent=headers,
                        error=f"HTTP {hourly_resp.status_code} from NWS forecastHourly",
                    )
                try:
                    hourly_data = _decode_json_body(hourly_resp)
                except Exception as exc:
                    post_state = breaker.record_failure()
                    return AdapterFetchResult(
                        adapter_id=adapter_id,
                        ok=False,
                        status="parse_error",
                        url=hourly_url,
                        http_status=hourly_resp.status_code,
                        data=None,
                        from_cache=False,
                        blocked=False,
                        bypass_attempted=False,
                        circuit_state=post_state,
                        short_circuited=False,
                        fetched_at_epoch=self._clock(),
                        ttl_sec=effective_ttl,
                        headers_sent=headers,
                        error=f"NWS forecastHourly JSON error: {exc}",
                    )
                decoded = {
                    "points": decoded,
                    "forecast_hourly": hourly_data,
                    "hourly_url": hourly_url,
                }

        post_state = breaker.record_success()
        if use_cache and effective_ttl > 0:
            self._cache.set(cache_key, decoded, effective_ttl)

        return AdapterFetchResult(
            adapter_id=adapter_id,
            ok=True,
            status="ok",
            url=url,
            http_status=resp.status_code,
            data=decoded,
            from_cache=False,
            blocked=False,
            bypass_attempted=False,
            circuit_state=post_state,
            short_circuited=False,
            fetched_at_epoch=self._clock(),
            ttl_sec=effective_ttl,
            headers_sent=headers,
        )


__all__ = [
    "ADAPTER_SPECS",
    "AdapterFetchResult",
    "AdapterSpec",
    "BlockedSourceError",
    "CircuitBreaker",
    "DRAFTKINGS_LEAGUE_IDS",
    "ESPN_SPORT_MAP",
    "LAWFUL_PUBLIC_ADAPTER_IDS",
    "PINNACLE_LEAGUE_IDS",
    "PRIZEPICKS_LEAGUE_IDS",
    "PolicyError",
    "TTLCache",
    "TransportResponse",
    "UNDERDOG_SPORT_IDS",
    "USER_AGENT",
    "UnifiedPublicApiSpine",
]
