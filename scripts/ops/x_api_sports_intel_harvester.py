"""Strictly budget-metered, read-only X API v2 harvester for NFL & NBA situational intel.

Designed for X API v2 pay-per-use credit safety:
  - Read-only GET endpoints only (/2/usage/tweets and /2/tweets/search/recent)
  - Hard per-run budget cap (default $2.75 USD, safety ceiling <= $3.50 without override)
  - 24-hour deduplication accounting across post IDs and user IDs
  - Pure 7-bit ASCII normalization and structured signal/target classification
"""

from __future__ import annotations

import argparse
import http.client
import io
import json
import os
import re
import unicodedata
import urllib.error
import urllib.parse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

SportTag = Literal["NFL", "NBA", "CROSS_SPORT"]

X_API_BASE_URL = "https://api.x.com/2"
POST_READ_USD = 0.005
USER_READ_USD = 0.010
DEFAULT_MAX_BUDGET_USD = 2.75
HARD_SAFETY_CEILING_USD = 3.50
MAX_QUERY_CHARS = 512

_NON_ASCII_REPLACEMENTS: dict[str, str] = {
    "\u2014": "-",
    "\u2013": "-",
    "\u2212": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2026": "...",
    "\u00a0": " ",
}

_SEEDED_HANDLES: frozenset[str] = frozenset(
    {
        "nextgenstats",
        "benbbaldwin",
        "rbsdm",
        "tejfbanalytics",
        "throwthedamball",
        "arjunmenon100",
        "kevincole___",
        "nate_tice",
        "sharpfootball",
        "haydenwinks",
        "joshnorris",
        "richhribar",
        "mikeclaynfl",
        "adamlevitan",
        "brandonthornnfl",
        "thehonestnfl",
        "samhoppen",
        "profootballdoc",
        "fbinjurydoc",
        "jeffmuellerpt",
        "stephania_espn",
        "tompelissero",
        "rapsheet",
        "adamschefter",
        "knarsu3",
        "bball_index",
        "automaticnba",
        "crumpledjumper",
        "kirkgoldsberry",
        "tim_nba",
        "johnschuhmann",
        "nba_university",
        "jacobegoldstein",
        "underdog__nba",
        "fantasylabsnba",
        "keithsmithnba",
        "bobbymarks42",
        "inpredict",
        "nbarefstats",
        "jeffstotts",
    }
)

_NFL_TEAM_TOKENS: tuple[str, ...] = (
    "ARI",
    "ATL",
    "BAL",
    "BUF",
    "CAR",
    "CHI",
    "CIN",
    "CLE",
    "DAL",
    "DEN",
    "DET",
    "GB",
    "HOU",
    "IND",
    "JAX",
    "KC",
    "LAC",
    "LAR",
    "LV",
    "MIA",
    "MIN",
    "NE",
    "NO",
    "NYG",
    "NYJ",
    "PHI",
    "PIT",
    "SEA",
    "SF",
    "TB",
    "TEN",
    "WAS",
)

_NBA_TEAM_TOKENS: tuple[str, ...] = (
    "ATL",
    "BOS",
    "BKN",
    "CHA",
    "CHI",
    "CLE",
    "DAL",
    "DEN",
    "DET",
    "GSW",
    "HOU",
    "IND",
    "LAC",
    "LAL",
    "MEM",
    "MIA",
    "MIL",
    "MIN",
    "NOP",
    "NYK",
    "OKC",
    "ORL",
    "PHI",
    "PHX",
    "POR",
    "SAC",
    "SAS",
    "TOR",
    "UTA",
    "WAS",
)

_NBA_ONLY_TOKENS: frozenset[str] = frozenset(
    {
        "BOS", "BKN", "GSW", "LAL", "MEM", "MIL", "NOP", "NYK",
        "OKC", "ORL", "PHX", "POR", "SAC", "SAS", "TOR", "UTA",
    }
)

_TEAM_NAME_HINTS: dict[str, tuple[str, str]] = {
    "cardinals": ("ARI", "NFL"),
    "falcons": ("ATL", "NFL"),
    "ravens": ("BAL", "NFL"),
    "bills": ("BUF", "NFL"),
    "panthers": ("CAR", "NFL"),
    "bears": ("CHI", "NFL"),
    "bengals": ("CIN", "NFL"),
    "browns": ("CLE", "NFL"),
    "cowboys": ("DAL", "NFL"),
    "broncos": ("DEN", "NFL"),
    "lions": ("DET", "NFL"),
    "packers": ("GB", "NFL"),
    "texans": ("HOU", "NFL"),
    "colts": ("IND", "NFL"),
    "jaguars": ("JAX", "NFL"),
    "jags": ("JAX", "NFL"),
    "chiefs": ("KC", "NFL"),
    "raiders": ("LV", "NFL"),
    "chargers": ("LAC", "NFL"),
    "rams": ("LAR", "NFL"),
    "dolphins": ("MIA", "NFL"),
    "vikings": ("MIN", "NFL"),
    "patriots": ("NE", "NFL"),
    "pats": ("NE", "NFL"),
    "saints": ("NO", "NFL"),
    "giants": ("NYG", "NFL"),
    "jets": ("NYJ", "NFL"),
    "eagles": ("PHI", "NFL"),
    "steelers": ("PIT", "NFL"),
    "niners": ("SF", "NFL"),
    "49ers": ("SF", "NFL"),
    "seahawks": ("SEA", "NFL"),
    "buccaneers": ("TB", "NFL"),
    "bucs": ("TB", "NFL"),
    "titans": ("TEN", "NFL"),
    "commanders": ("WAS", "NFL"),
    "hawks": ("ATL", "NBA"),
    "celtics": ("BOS", "NBA"),
    "nets": ("BKN", "NBA"),
    "hornets": ("CHA", "NBA"),
    "bulls": ("CHI", "NBA"),
    "cavaliers": ("CLE", "NBA"),
    "cavs": ("CLE", "NBA"),
    "mavericks": ("DAL", "NBA"),
    "mavs": ("DAL", "NBA"),
    "nuggets": ("DEN", "NBA"),
    "pistons": ("DET", "NBA"),
    "warriors": ("GSW", "NBA"),
    "rockets": ("HOU", "NBA"),
    "pacers": ("IND", "NBA"),
    "clippers": ("LAC", "NBA"),
    "lakers": ("LAL", "NBA"),
    "grizzlies": ("MEM", "NBA"),
    "heat": ("MIA", "NBA"),
    "bucks": ("MIL", "NBA"),
    "timberwolves": ("MIN", "NBA"),
    "wolves": ("MIN", "NBA"),
    "pelicans": ("NOP", "NBA"),
    "pels": ("NOP", "NBA"),
    "knicks": ("NYK", "NBA"),
    "thunder": ("OKC", "NBA"),
    "magic": ("ORL", "NBA"),
    "sixers": ("PHI", "NBA"),
    "76ers": ("PHI", "NBA"),
    "suns": ("PHX", "NBA"),
    "blazers": ("POR", "NBA"),
    "trail blazers": ("POR", "NBA"),
    "kings": ("SAC", "NBA"),
    "spurs": ("SAS", "NBA"),
    "raptors": ("TOR", "NBA"),
    "jazz": ("UTA", "NBA"),
    "wizards": ("WAS", "NBA"),
}


@dataclass(frozen=True)
class QueryLaneSpec:
    """Single read-only X API v2 search lane configuration."""

    lane_id: str
    sport: SportTag
    purpose: str
    query: str
    max_results: int

    def __post_init__(self) -> None:
        """Enforce X API query length limits, bounded page sizes, and read hygiene."""
        if len(self.query) > MAX_QUERY_CHARS:
            raise ValueError(
                f"Lane {self.lane_id!r} query length {len(self.query)} exceeds {MAX_QUERY_CHARS}"
            )
        if "-is:retweet" not in self.query or "-is:reply" not in self.query:
            raise ValueError(f"Lane {self.lane_id!r} must exclude retweets and replies")
        if self.max_results < 10 or self.max_results > 100:
            raise ValueError(
                f"Lane {self.lane_id!r} max_results={self.max_results} must lie in [10, 100]"
            )


QUERY_LANES: tuple[QueryLaneSpec, ...] = (
    QueryLaneSpec(
        lane_id="nfl_ngs_and_tracking",
        sport="NFL",
        purpose="Next Gen Stats, EPA/CPOE, separation, cushion, RYOE, time to throw",
        query=(
            "(from:NextGenStats OR from:benbbaldwin OR from:rbsdm OR from:tejfbanalytics "
            "OR from:throwthedamball OR from:arjunmenon100 OR from:KevinCole___ OR from:Nate_Tice) "
            "-is:retweet -is:reply"
        ),
        max_results=40,
    ),
    QueryLaneSpec(
        lane_id="nfl_scheme_trench_matchups",
        sport="NFL",
        purpose="OL/DL trench mismatches, target/route shares, PROE, coverage shells",
        query=(
            "(from:SharpFootball OR from:HaydenWinks OR from:JoshNorris OR from:RichHribar "
            "OR from:MikeClayNFL OR from:AdamLevitan OR from:BrandonThornNFL "
            "OR from:TheHonestNFL OR from:SamHoppen) -is:retweet -is:reply"
        ),
        max_results=40,
    ),
    QueryLaneSpec(
        lane_id="nfl_week13_injury_and_beat",
        sport="NFL",
        purpose="DPT/beat-writer Week 13 injury, practice, decoy, and snap-limit context",
        query=(
            "(from:ProFootballDoc OR from:FBInjuryDoc OR from:JeffMuellerPT "
            "OR from:Stephania_ESPN OR from:TomPelissero OR from:RapSheet OR from:AdamSchefter) "
            "(questionable OR doubtful OR inactive OR practice OR knee OR ankle OR hamstring "
            "OR concussion OR snap OR IR) -is:retweet -is:reply"
        ),
        max_results=35,
    ),
    QueryLaneSpec(
        lane_id="nfl_new_analyst_discovery",
        sport="NFL",
        purpose="Discover sharp NFL analytics/NGS voices posting core efficiency metrics",
        query=(
            '("EPA/play" OR "CPOE" OR "RYOE" OR "YPRR" OR "PROE" OR "time to throw" '
            'OR "avg separation" OR "pressure rate") ("NFL" OR "Week 13") '
            "-is:retweet -is:reply lang:en"
        ),
        max_results=35,
    ),
    QueryLaneSpec(
        lane_id="nba_tracking_and_impact_models",
        sport="NBA",
        purpose="NBA impact ratings, Second Spectrum/Synergy, shot profiles, spacing, hustle",
        query=(
            "(from:knarsu3 OR from:bball_index OR from:automaticnba OR from:CrumpledJumper "
            "OR from:kirkgoldsberry OR from:Tim_NBA OR from:johnschuhmann "
            "OR from:NBA_University OR from:JacobEGoldstein) -is:retweet -is:reply"
        ),
        max_results=45,
    ),
    QueryLaneSpec(
        lane_id="nba_live_lineups_injuries_refs",
        sport="NBA",
        purpose="NBA starting lineups, minutes limits, cap/rotation news, referee crew data",
        query=(
            "(from:Underdog__NBA OR from:FantasyLabsNBA OR from:KeithSmithNBA "
            "OR from:BobbyMarks42 OR from:inpredict OR from:NBARefStats OR from:JeffStotts) "
            "-is:retweet -is:reply"
        ),
        max_results=40,
    ),
    QueryLaneSpec(
        lane_id="nba_scheme_and_matchup_discovery",
        sport="NBA",
        purpose="Discover NBA analytical accounts discussing EPM, DARKO, schemes, pace",
        query=(
            '("EPM" OR "DARKO" OR "Second Spectrum" OR "Synergy" OR "drop coverage" '
            'OR "rim frequency" OR "on/off" OR "net rating" OR "pace") "NBA" '
            "-is:retweet -is:reply lang:en"
        ),
        max_results=40,
    ),
    QueryLaneSpec(
        lane_id="nfl_nba_situational_weather_rest",
        sport="CROSS_SPORT",
        purpose="Rest disadvantage/B2B/minutes limit (NBA) and wind/dome/short-week/OL (NFL)",
        query=(
            '(("rest disadvantage" OR "back-to-back" OR "minutes restriction" '
            'OR "altitude") "NBA") OR (("wind" OR "dome" OR "short week" '
            'OR "backup QB" OR "OL" OR "snap count") "NFL") '
            "-is:retweet -is:reply lang:en"
        ),
        max_results=35,
    ),
)


@dataclass
class BudgetLedger:
    """Tracks estimated pay-per-use spend and enforces the run cap before every request."""

    max_budget_usd: float
    seen_post_ids: set[str] = field(default_factory=set)
    seen_user_ids: set[str] = field(default_factory=set)
    raw_posts_returned: int = 0
    raw_users_returned: int = 0
    calls_executed: int = 0

    @property
    def estimated_spend_usd(self) -> float:
        """Compute deduplicated pay-per-use USD spend across posts and unique user profiles."""
        return round(
            (len(self.seen_post_ids) * POST_READ_USD) + (len(self.seen_user_ids) * USER_READ_USD),
            4,
        )

    @property
    def worst_case_gross_usd(self) -> float:
        """Compute conservative upper-bound spend ignoring 24h cross-query deduplication."""
        return round(
            (self.raw_posts_returned * POST_READ_USD) + (self.raw_users_returned * USER_READ_USD),
            4,
        )

    def can_afford_lane(self, lane: QueryLaneSpec) -> bool:
        """Return True iff estimated worst-case marginal cost fits within remaining cap."""
        marginal_worst_case = lane.max_results * (POST_READ_USD + USER_READ_USD)
        return (self.estimated_spend_usd + marginal_worst_case) <= (self.max_budget_usd + 1e-9)

    def record_response(self, post_ids: Sequence[str], user_ids: Sequence[str]) -> None:
        """Update deduplicated and gross resource counters after an API call."""
        self.calls_executed += 1
        self.raw_posts_returned += len(post_ids)
        self.raw_users_returned += len(user_ids)
        self.seen_post_ids.update(pid for pid in post_ids if pid)
        self.seen_user_ids.update(uid for uid in user_ids if uid)


def to_pure_ascii(text: str) -> str:
    """Convert arbitrary Unicode tweet text into clean single-spaced 7-bit ASCII."""
    cleaned = text or ""
    for src, repl in _NON_ASCII_REPLACEMENTS.items():
        cleaned = cleaned.replace(src, repl)
    normalized = unicodedata.normalize("NFKD", cleaned)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", ascii_only).strip()


def load_bearer_token(env_file: Path | None = None) -> str:
    """Resolve X_BEARER_TOKEN from environment or an explicit .env file without echoing it."""
    env_val = os.environ.get("X_BEARER_TOKEN", "").strip()
    if env_val:
        return env_val
    if env_file is not None and env_file.is_file():
        for raw_line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            if key.strip() == "X_BEARER_TOKEN":
                token = val.strip().strip('"').strip("'")
                if token:
                    return token
    raise RuntimeError("X_BEARER_TOKEN not found in environment or provided --env-file")


def _http_get_json(url: str, bearer_token: str, timeout: int = 20) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "api.x.com":
        raise ValueError(f"Blocked non-X HTTPS URL: {url!r}")
    path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
    conn = http.client.HTTPSConnection("api.x.com", timeout=timeout)
    try:
        conn.request(
            "GET",
            path,
            headers={
                "Authorization": f"Bearer {bearer_token}",
                "User-Agent": "GalaxySportsEdgeIntel/1.0",
            },
        )
        resp = conn.getresponse()
        body = resp.read()
        if resp.status >= 400:
            raise urllib.error.HTTPError(
                url,
                resp.status,
                resp.reason or "HTTP Error",
                resp.headers,
                io.BytesIO(body),
            )
        payload: dict[str, Any] = json.loads(body.decode("utf-8"))
        return payload
    finally:
        conn.close()


def fetch_usage_tweets(bearer_token: str) -> dict[str, Any]:
    """Query X API v2 /2/usage/tweets read-only metering endpoint."""
    return _http_get_json(f"{X_API_BASE_URL}/usage/tweets", bearer_token)


def fetch_recent_search_lane(
    lane: QueryLaneSpec,
    bearer_token: str,
) -> dict[str, Any]:
    """Execute one bounded GET /2/tweets/search/recent page for the specified query lane."""
    params = urllib.parse.urlencode(
        {
            "query": lane.query,
            "max_results": str(lane.max_results),
            "expansions": "author_id",
            "tweet.fields": "created_at,public_metrics,lang,entities,note_tweet",
            "user.fields": "username,name,verified,public_metrics,description",
        }
    )
    url = f"{X_API_BASE_URL}/tweets/search/recent?{params}"
    return _http_get_json(url, bearer_token)


def _extract_mentions_and_teams(
    ascii_text: str, default_sport: SportTag
) -> tuple[SportTag, list[str], list[str], list[str]]:
    lower = ascii_text.lower()
    upper_words = set(re.findall(r"\b[A-Z]{2,3}\b", ascii_text))

    sport: SportTag = default_sport
    if default_sport == "CROSS_SPORT":
        nba_tokens = (
            "nba",
            "minutes restriction",
            "back-to-back",
            "b2b",
            "rebound",
            "assist",
            "drop coverage",
            "epm",
            "darko",
            "rim",
        )
        nfl_tokens = (
            "nfl",
            "qb",
            "snap count",
            "dropback",
            "epa",
            "yprr",
            "ryoe",
            "touchdown",
            "rushing",
            "receiving",
        )
        nba_hits = sum(
            1 for tok in nba_tokens if re.search(rf"\b{re.escape(tok)}\b", lower)
        )
        nfl_hits = sum(
            1 for tok in nfl_tokens if re.search(rf"\b{re.escape(tok)}\b", lower)
        )
        if nba_hits > nfl_hits:
            sport = "NBA"
        elif nfl_hits > nba_hits:
            sport = "NFL"
        elif upper_words & _NBA_ONLY_TOKENS:
            sport = "NBA"
        else:
            hint_sports = {
                hint_sport
                for hint, (_, hint_sport) in _TEAM_NAME_HINTS.items()
                if re.search(rf"\b{re.escape(hint)}\b", lower)
            }
            if hint_sports == {"NBA"}:
                sport = "NBA"
            elif hint_sports == {"NFL"}:
                sport = "NFL"

    metric_patterns: tuple[tuple[str, str], ...] = (
        (r"epa/play", "EPA_per_play"),
        (r"\bepa\b", "EPA"),
        (r"\bwpa\b|win probability added", "WPA"),
        (r"\bcpoe\b", "CPOE"),
        (r"\bryoe\b|rushing yards over expectation", "RYOE"),
        (r"\byprr\b", "YPRR"),
        (r"\bproe\b", "PROE"),
        (r"\badot\b", "aDOT"),
        (r"time to throw", "TimeToThrow"),
        (r"\bseparation\b", "NGS_Separation"),
        (r"\bcushion\b", "NGS_Cushion"),
        (r"pressure rate", "PressureRate"),
        (r"\bblitz(?:es|ed|ing)?\b", "BlitzRate"),
        (r"\b(pass block(?:ing)?|pass rush|run block(?:ing)?)\b", "TrenchGrading"),
        (r"\bpersonnel\b", "PersonnelGrouping"),
        (r"\bsnaps?\b", "SnapShare"),
        (r"target share", "TargetShare"),
        (r"\broutes?\b", "RouteParticipation"),
        (r"\bepm\b", "NBA_EPM"),
        (r"\bdarko\b", "NBA_DARKO"),
        (r"\blebron\b", "NBA_LEBRON"),
        (r"\bsor\b", "NBA_SOR"),
        (r"second spectrum", "SecondSpectrum"),
        (r"\bsynergy\b", "SynergyPlayType"),
        (r"net rating", "NetRating"),
        (r"efficiency landscape", "EfficiencyLandscape"),
        (r"\brim\b", "RimFrequencyOrDefense"),
        (r"drop coverage|double team|double drag|soft hedge|pre-switch", "DropCoverage"),
        (r"\bminutes\b", "MinutesRotation"),
        (r"back-to-back|\bb2b\b", "B2B_Rest"),
        (r"rest disadvantage|\brest\b", "RestDisadvantage"),
        (r"\bpace\b", "Pace"),
        (r"\bfouls?\b", "RefOrFoulEnv"),
        (r"\bwinds?\b|\bwindy\b", "WeatherWind"),
        (r"\bweather\b", "Weather"),
    )
    metrics = [label for pattern, label in metric_patterns if re.search(pattern, lower)]

    families: list[str] = []
    if re.search(
        r"\b(questionable|doubtful|probable|inactive|injury|decoy|limited|mri|"
        r"concussion|hamstring|ankle|knee|illness)\b|"
        r"\b(?:available|out)\s+(?:tonight|today|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b|"
        r"injured reserve|practice squad|back at practice|return window",
        lower,
    ):
        families.append("injury_decoy_or_snap_cap")
    if re.search(
        r"\b(pressure|sacks?|o-line|trench|blitz|pass block(?:ing)?|pass rush|run d)\b|\bol\b",
        lower,
    ):
        families.append("ol_trench_or_pressure")
    if re.search(r"\b(cpoe|epa|wpa|adot|proe|qb|dropback)\b|time to throw", lower):
        families.append("qb_ngs_or_efficiency")
    if re.search(
        r"\b(yprr|ryoe|routes?|separation|rb|wr|te|personnel)\b|"
        r"target share|rushing yards over expectation",
        lower,
    ):
        families.append("wr_rb_usage_or_yprr")
    if re.search(
        r"\b(winds?|windy|rain|snow|dome|weather|rest|altitude)\b|back-to-back", lower
    ):
        families.append("weather_or_travel_rest")
    if re.search(
        r"\b(starter|gtd)\b|will start|starting lineup|minutes restriction|minutes limit",
        lower,
    ):
        families.append("nba_lineup_or_minutes_limit")
    if re.search(
        r"\b(epm|darko|lebron|sor|synergy|rim)\b|"
        r"second spectrum|drop coverage|double team|double drag|soft hedge|pre-switch|"
        r"efficiency landscape|shot making|on/off",
        lower,
    ):
        families.append("nba_tracking_or_scheme")
    if re.search(r"\b(refs?|referee|fouls?)\b|free throw", lower):
        families.append("nba_ref_or_foul_env")

    if sport == "NBA":
        team_pool = _NBA_TEAM_TOKENS
    elif sport == "CROSS_SPORT":
        team_pool = _NFL_TEAM_TOKENS + _NBA_TEAM_TOKENS
    else:
        team_pool = _NFL_TEAM_TOKENS
    teams: list[str] = sorted(upper_words.intersection(team_pool))
    for hint, (abbr, hint_sport) in _TEAM_NAME_HINTS.items():
        if (
            re.search(rf"\b{re.escape(hint)}\b", lower)
            and (sport == "CROSS_SPORT" or hint_sport == sport)
            and abbr not in teams
        ):
            teams.append(abbr)

    return sport, sorted(set(metrics)), sorted(set(families)), sorted(set(teams))


def _parse_created_at_utc(raw_ts: str) -> datetime | None:
    """Parse an ISO-8601 UTC timestamp string into a timezone-aware datetime."""
    text = raw_ts.strip()
    if not text:
        return None
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _wire_targets_for_post(sport: SportTag, families: Sequence[str]) -> list[str]:
    targets: set[str] = set()
    if sport == "NBA":
        targets.add("scripts/ops/nba_connected_game_workflow.py")
        if "nba_lineup_or_minutes_limit" in families or "injury_decoy_or_snap_cap" in families:
            targets.add("intelligence/nba/nba_stage0_roster_and_lineup_gate.py")
        if "nba_tracking_or_scheme" in families or "weather_or_travel_rest" in families:
            targets.add("intelligence/nba/nba_live_feeds.py")
    elif sport == "NFL":
        targets.add("intelligence/coaching/x_sweep_production_signals.py")
        targets.add("src/gse_platform_p0/pipeline.py")
        if "injury_decoy_or_snap_cap" in families:
            targets.add("intelligence/coaching/x_situational_layer2_compiler.py:LAW_S2")
        if "ol_trench_or_pressure" in families:
            targets.add("intelligence/engine/unified_xsituational_and_settlement_bridge.py")
        if "weather_or_travel_rest" in families:
            targets.add("src/gse_platform_p0/audit_and_narrative.py")
    else:
        targets.add("intelligence/context/x_api_situational_feed.py")
    return sorted(targets)


def compile_harvest_payload(
    *,
    lane_responses: Sequence[tuple[QueryLaneSpec, dict[str, Any]]],
    budget_ledger: BudgetLedger,
    usage_before: Mapping[str, Any],
    usage_after: Mapping[str, Any],
    stopped_reason: str,
    generated_at: str | None = None,
    lane_errors: Sequence[str] | None = None,
    max_post_age_hours: float | None = 168.0,
    reference_utc: datetime | None = None,
    require_classified_signal: bool = True,
) -> dict[str, Any]:
    """Transform raw X API v2 responses into a deduplicated pure-ASCII engine signal pack."""
    ts = generated_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    ref_now = reference_utc or _parse_created_at_utc(ts) or datetime.now(UTC)
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=UTC)
    users_by_id: dict[str, dict[str, Any]] = {}
    records_by_post_id: dict[str, dict[str, Any]] = {}
    lane_summaries: list[dict[str, Any]] = []
    dropped_stale_or_invalid_posts = 0
    quarantined_unclassified_posts = 0

    for lane, raw in lane_responses:
        includes = raw.get("includes") or {}
        for u in includes.get("users") or []:
            uid = str(u.get("id") or "").strip()
            if not uid:
                continue
            umetrics = u.get("public_metrics") or {}
            users_by_id[uid] = {
                "user_id": uid,
                "username": to_pure_ascii(str(u.get("username") or "")),
                "name": to_pure_ascii(str(u.get("name") or "")),
                "followers_count": int(umetrics.get("followers_count", 0) or 0),
                "description": to_pure_ascii(str(u.get("description") or ""))[:180],
                "is_seeded_analyst": str(u.get("username") or "").lower() in _SEEDED_HANDLES,
            }

        tweets = raw.get("data") or []
        lane_summaries.append(
            {
                "lane_id": lane.lane_id,
                "sport": lane.sport,
                "purpose": lane.purpose,
                "returned_posts": len(tweets),
            }
        )
        for tw in tweets:
            pid = str(tw.get("id") or "").strip()
            if not pid:
                continue
            raw_created_at = str(tw.get("created_at") or "").strip()
            created_dt = _parse_created_at_utc(raw_created_at)
            if created_dt is None:
                dropped_stale_or_invalid_posts += 1
                continue
            age_hours = (ref_now - created_dt).total_seconds() / 3600.0
            is_stale = max_post_age_hours is not None and age_hours > max_post_age_hours
            if age_hours < -0.5 or is_stale:
                dropped_stale_or_invalid_posts += 1
                continue
            note_obj = tw.get("note_tweet") or {}
            raw_text = str(note_obj.get("text") or tw.get("text") or "")
            ascii_text = to_pure_ascii(raw_text)
            if not ascii_text:
                continue

            author_id = str(tw.get("author_id") or "").strip()
            user_info = users_by_id.get(author_id, {})
            username = str(user_info.get("username") or "unknown")
            pm = tw.get("public_metrics") or {}
            likes = int(pm.get("like_count", 0) or 0)
            reposts = int(pm.get("retweet_count", 0) or 0)
            replies = int(pm.get("reply_count", 0) or 0)
            bookmarks = int(pm.get("bookmark_count", 0) or 0)
            engagement_score = likes + (2 * reposts) + (2 * bookmarks) + replies

            sport, metrics, families, teams = _extract_mentions_and_teams(ascii_text, lane.sport)
            if require_classified_signal and not metrics and not families:
                quarantined_unclassified_posts += 1
                continue
            wire_targets = _wire_targets_for_post(sport, families)
            is_new_analyst = username.lower() not in _SEEDED_HANDLES
            signal_score = engagement_score + (15 * len(metrics)) + (10 * len(families))

            existing = records_by_post_id.get(pid)
            if existing is not None:
                if lane.lane_id not in existing["lanes"]:
                    existing["lanes"].append(lane.lane_id)
                continue

            entities = tw.get("entities") or {}
            urls = [
                to_pure_ascii(str(u.get("expanded_url") or u.get("url") or ""))
                for u in (entities.get("urls") or [])
                if (u.get("expanded_url") or u.get("url"))
            ]

            records_by_post_id[pid] = {
                "post_id": pid,
                "url": f"https://x.com/{username}/status/{pid}" if username != "unknown" else "",
                "created_at": str(tw.get("created_at") or ""),
                "sport": sport,
                "lanes": [lane.lane_id],
                "author_id": author_id,
                "username": username,
                "author_name": user_info.get("name", ""),
                "followers_count": int(user_info.get("followers_count", 0) or 0),
                "is_newly_discovered_analyst": is_new_analyst,
                "text": ascii_text[:480],
                "metrics_mentioned": metrics,
                "signal_families": families,
                "teams_mentioned": teams,
                "engine_wire_targets": wire_targets,
                "engagement": {
                    "likes": likes,
                    "reposts": reposts,
                    "replies": replies,
                    "bookmarks": bookmarks,
                    "engagement_score": engagement_score,
                },
                "signal_score": signal_score,
                "external_urls": urls[:4],
            }

    signals = sorted(
        records_by_post_id.values(),
        key=lambda item: (-int(item["signal_score"]), item["post_id"]),
    )

    analyst_index: dict[str, dict[str, Any]] = {}
    for sig in signals:
        uname = str(sig["username"])
        entry = analyst_index.get(uname)
        if entry is None:
            u_meta = users_by_id.get(str(sig["author_id"]), {})
            entry = {
                "username": uname,
                "name": sig["author_name"],
                "followers_count": sig["followers_count"],
                "description": u_meta.get("description", ""),
                "is_newly_discovered_analyst": sig["is_newly_discovered_analyst"],
                "sports": [],
                "post_count": 0,
                "total_signal_score": 0,
                "metrics_covered": set(),
            }
            analyst_index[uname] = entry
        if sig["sport"] not in entry["sports"]:
            entry["sports"].append(sig["sport"])
        entry["post_count"] += 1
        entry["total_signal_score"] += int(sig["signal_score"])
        entry["metrics_covered"].update(sig["metrics_mentioned"])

    analysts = []
    for entry in analyst_index.values():
        analysts.append(
            {
                "username": entry["username"],
                "name": entry["name"],
                "followers_count": entry["followers_count"],
                "description": entry["description"],
                "is_newly_discovered_analyst": entry["is_newly_discovered_analyst"],
                "sports": sorted(entry["sports"]),
                "post_count": entry["post_count"],
                "total_signal_score": entry["total_signal_score"],
                "metrics_covered": sorted(entry["metrics_covered"]),
            }
        )
    analysts.sort(key=lambda a: (-int(a["total_signal_score"]), a["username"]))

    u_before = (usage_before.get("data") or {}).get("project_usage")
    u_after = (usage_after.get("data") or {}).get("project_usage")
    cap = (usage_after.get("data") or {}).get("project_cap")

    return {
        "schema_version": "x_api_sports_situational_intel_v1",
        "generated_at": ts,
        "read_only": True,
        "budget_receipt": {
            "max_budget_usd": budget_ledger.max_budget_usd,
            "estimated_dedup_usd": budget_ledger.estimated_spend_usd,
            "worst_case_gross_usd": budget_ledger.worst_case_gross_usd,
            "unique_posts_billed": len(budget_ledger.seen_post_ids),
            "unique_users_billed": len(budget_ledger.seen_user_ids),
            "api_calls_executed": budget_ledger.calls_executed,
            "stopped_reason": stopped_reason,
            "lane_errors": list(lane_errors or []),
            "project_usage_before": u_before,
            "project_usage_after": u_after,
            "project_cap": cap,
        },
        "lane_summaries": lane_summaries,
        "counts": {
            "total_unique_posts": len(signals),
            "nfl_posts": sum(1 for s in signals if s["sport"] == "NFL"),
            "nba_posts": sum(1 for s in signals if s["sport"] == "NBA"),
            "cross_sport_posts": sum(1 for s in signals if s["sport"] == "CROSS_SPORT"),
            "unique_analysts": len(analysts),
            "newly_discovered_analysts": sum(
                1 for a in analysts if a["is_newly_discovered_analyst"]
            ),
            "dropped_stale_or_invalid_posts": dropped_stale_or_invalid_posts,
            "quarantined_unclassified_posts": quarantined_unclassified_posts,
        },
        "analysts": analysts,
        "signals": signals,
    }


def write_ascii_outputs(
    pack: Mapping[str, Any],
    *,
    json_out: Path,
    feed_out: Path,
) -> None:
    """Write strictly 7-bit ASCII, LF-terminated JSON and JSONL artifacts."""
    json_out.parent.mkdir(parents=True, exist_ok=True)
    feed_out.parent.mkdir(parents=True, exist_ok=True)

    json_text = json.dumps(pack, indent=2, ensure_ascii=True) + "\n"
    json_out.write_bytes(json_text.encode("ascii"))

    lines = []
    for sig in pack.get("signals") or []:
        row = {
            "ts": pack["generated_at"],
            "feed": "x_api_nfl_nba_situational_intel",
            "post_id": sig["post_id"],
            "sport": sig["sport"],
            "username": sig["username"],
            "is_newly_discovered_analyst": sig["is_newly_discovered_analyst"],
            "teams": sig["teams_mentioned"],
            "metrics": sig["metrics_mentioned"],
            "families": sig["signal_families"],
            "wire_targets": sig["engine_wire_targets"],
            "signal_score": sig["signal_score"],
            "text": sig["text"],
        }
        lines.append(json.dumps(row, ensure_ascii=True, separators=(",", ":")))
    feed_payload = ("\n".join(lines) + "\n") if lines else ""
    feed_out.write_bytes(feed_payload.encode("ascii"))


def run_harvest(
    *,
    env_file: Path | None,
    max_budget_usd: float,
    allow_higher_budget: bool,
    dry_run: bool,
    json_out: Path,
    feed_out: Path,
) -> dict[str, Any]:
    """Run dry-run check or live budget-metered X API v2 harvest."""
    if max_budget_usd <= 0.0:
        raise ValueError("max_budget_usd must be > 0")
    if max_budget_usd > HARD_SAFETY_CEILING_USD and not allow_higher_budget:
        raise ValueError(
            f"max_budget_usd={max_budget_usd} exceeds safety ceiling {HARD_SAFETY_CEILING_USD}; "
            "pass --allow-higher-budget to override"
        )

    ledger = BudgetLedger(max_budget_usd=max_budget_usd)
    if dry_run:
        projected_worst = sum(
            lane.max_results * (POST_READ_USD + USER_READ_USD) for lane in QUERY_LANES
        )
        return {
            "mode": "dry_run",
            "lane_count": len(QUERY_LANES),
            "max_budget_usd": max_budget_usd,
            "projected_worst_case_usd": round(projected_worst, 4),
            "lanes": [
                {
                    "lane_id": lane.lane_id,
                    "sport": lane.sport,
                    "query_len": len(lane.query),
                    "max_results": lane.max_results,
                }
                for lane in QUERY_LANES
            ],
        }

    bearer_token = load_bearer_token(env_file)
    usage_before = fetch_usage_tweets(bearer_token)

    lane_responses: list[tuple[QueryLaneSpec, dict[str, Any]]] = []
    lane_errors: list[str] = []
    stopped_reason = "all_lanes_completed"
    pack: dict[str, Any] = {}

    try:
        for lane in QUERY_LANES:
            if not ledger.can_afford_lane(lane):
                stopped_reason = f"budget_cap_reached_before_{lane.lane_id}"
                break
            try:
                raw = fetch_recent_search_lane(lane, bearer_token)
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="ignore")[:200]
                msg = f"http_{exc.code}_on_{lane.lane_id}:{to_pure_ascii(err_body)}"
                lane_errors.append(msg)
                if exc.code in (401, 402, 403, 429):
                    stopped_reason = msg
                    break
                continue
            except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as exc:
                lane_errors.append(f"network_or_parse_error_on_{lane.lane_id}:{type(exc).__name__}")
                continue
            post_ids = [str(item.get("id") or "") for item in (raw.get("data") or [])]
            user_ids = [
                str(item.get("id") or "")
                for item in ((raw.get("includes") or {}).get("users") or [])
            ]
            ledger.record_response(post_ids, user_ids)
            lane_responses.append((lane, raw))
            if ledger.estimated_spend_usd >= max_budget_usd:
                stopped_reason = f"budget_cap_reached_after_{lane.lane_id}"
                break
    finally:
        usage_after: dict[str, Any] = {}
        try:
            usage_after = fetch_usage_tweets(bearer_token)
        except Exception:
            usage_after = {}
        pack = compile_harvest_payload(
            lane_responses=lane_responses,
            budget_ledger=ledger,
            usage_before=usage_before,
            usage_after=usage_after,
            stopped_reason=stopped_reason,
            lane_errors=lane_errors,
        )
        if lane_responses or ledger.calls_executed > 0 or lane_errors:
            write_ascii_outputs(pack, json_out=json_out, feed_out=feed_out)
    return pack


def main() -> int:
    """CLI entrypoint for metered NFL + NBA X API v2 situational harvesting."""
    now_utc = datetime.now(UTC)
    date_tag_us = now_utc.strftime("%Y_%m_%d")
    date_tag_iso = now_utc.strftime("%Y-%m-%d")
    parser = argparse.ArgumentParser(
        description="Budget-metered read-only X API v2 NFL & NBA situational intel harvester."
    )
    parser.add_argument("--env-file", type=Path, default=None, help="Optional .env file path.")
    parser.add_argument(
        "--max-budget-usd",
        type=float,
        default=DEFAULT_MAX_BUDGET_USD,
        help=f"Hard spend cap in USD (default {DEFAULT_MAX_BUDGET_USD}).",
    )
    parser.add_argument(
        "--allow-higher-budget",
        action="store_true",
        help=f"Allow budget above {HARD_SAFETY_CEILING_USD} USD.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate query lanes and print projected worst-case cost without calling X API.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=Path(f"data/engine/x_api_nfl_nba_situational_intel_{date_tag_us}.json"),
    )
    parser.add_argument(
        "--feed-out",
        type=Path,
        default=Path(f"brain/feeds/{date_tag_iso}/x_api_nfl_nba_situational_intel_{date_tag_us}.jsonl"),
    )
    args = parser.parse_args()
    result = run_harvest(
        env_file=args.env_file,
        max_budget_usd=args.max_budget_usd,
        allow_higher_budget=args.allow_higher_budget,
        dry_run=args.dry_run,
        json_out=args.json_out,
        feed_out=args.feed_out,
    )
    if args.dry_run:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        print(
            json.dumps(
                {
                    "budget_receipt": result["budget_receipt"],
                    "counts": result["counts"],
                    "lane_summaries": result["lane_summaries"],
                },
                indent=2,
                ensure_ascii=True,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
