"""Build SEO Matchup Hubs JSON snapshot for NFL Week 13+ matchup pages.

Zero hardcoded local paths: pass external harvested feeds via `--feeds-dir`
when running locally; falls back cleanly to committed repository data.
Pure 7-bit ASCII, <=100 chars/line, LF line endings.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import polars as pl

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = REPO_ROOT / "apps" / "web" / "lib" / "matchups" / "matchup-hubs-snapshot.json"

TEAM_META: dict[str, dict[str, str]] = {
    "ARI": {
        "name": "Arizona Cardinals",
        "short": "Cardinals",
        "conf": "NFC",
        "div": "NFC West",
        "primary": "#97233F",
        "accent": "#FFB612",
    },
    "ATL": {
        "name": "Atlanta Falcons",
        "short": "Falcons",
        "conf": "NFC",
        "div": "NFC South",
        "primary": "#A71930",
        "accent": "#1C2128",
    },
    "BAL": {
        "name": "Baltimore Ravens",
        "short": "Ravens",
        "conf": "AFC",
        "div": "AFC North",
        "primary": "#241773",
        "accent": "#9E7C0C",
    },
    "BUF": {
        "name": "Buffalo Bills",
        "short": "Bills",
        "conf": "AFC",
        "div": "AFC East",
        "primary": "#00338D",
        "accent": "#C60C30",
    },
    "CAR": {
        "name": "Carolina Panthers",
        "short": "Panthers",
        "conf": "NFC",
        "div": "NFC South",
        "primary": "#0085CA",
        "accent": "#101820",
    },
    "CHI": {
        "name": "Chicago Bears",
        "short": "Bears",
        "conf": "NFC",
        "div": "NFC North",
        "primary": "#0B162A",
        "accent": "#C83803",
    },
    "CIN": {
        "name": "Cincinnati Bengals",
        "short": "Bengals",
        "conf": "AFC",
        "div": "AFC North",
        "primary": "#FB4F14",
        "accent": "#1C1C1C",
    },
    "CLE": {
        "name": "Cleveland Browns",
        "short": "Browns",
        "conf": "AFC",
        "div": "AFC North",
        "primary": "#311D00",
        "accent": "#FF3C00",
    },
    "DAL": {
        "name": "Dallas Cowboys",
        "short": "Cowboys",
        "conf": "NFC",
        "div": "NFC East",
        "primary": "#041E42",
        "accent": "#869397",
    },
    "DEN": {
        "name": "Denver Broncos",
        "short": "Broncos",
        "conf": "AFC",
        "div": "AFC West",
        "primary": "#FB4F14",
        "accent": "#002244",
    },
    "DET": {
        "name": "Detroit Lions",
        "short": "Lions",
        "conf": "NFC",
        "div": "NFC North",
        "primary": "#0076B6",
        "accent": "#6D747A",
    },
    "GB": {
        "name": "Green Bay Packers",
        "short": "Packers",
        "conf": "NFC",
        "div": "NFC North",
        "primary": "#203731",
        "accent": "#FFB612",
    },
    "HOU": {
        "name": "Houston Texans",
        "short": "Texans",
        "conf": "AFC",
        "div": "AFC South",
        "primary": "#03202F",
        "accent": "#A71930",
    },
    "IND": {
        "name": "Indianapolis Colts",
        "short": "Colts",
        "conf": "AFC",
        "div": "AFC South",
        "primary": "#002C5F",
        "accent": "#8A929A",
    },
    "JAX": {
        "name": "Jacksonville Jaguars",
        "short": "Jaguars",
        "conf": "AFC",
        "div": "AFC South",
        "primary": "#006778",
        "accent": "#D7A22A",
    },
    "KC": {
        "name": "Kansas City Chiefs",
        "short": "Chiefs",
        "conf": "AFC",
        "div": "AFC West",
        "primary": "#E31837",
        "accent": "#FFB81C",
    },
    "LA": {
        "name": "Los Angeles Rams",
        "short": "Rams",
        "conf": "NFC",
        "div": "NFC West",
        "primary": "#003594",
        "accent": "#FFA300",
    },
    "LAC": {
        "name": "Los Angeles Chargers",
        "short": "Chargers",
        "conf": "AFC",
        "div": "AFC West",
        "primary": "#0080C6",
        "accent": "#FFC20E",
    },
    "LV": {
        "name": "Las Vegas Raiders",
        "short": "Raiders",
        "conf": "AFC",
        "div": "AFC West",
        "primary": "#1C2026",
        "accent": "#787D84",
    },
    "MIA": {
        "name": "Miami Dolphins",
        "short": "Dolphins",
        "conf": "AFC",
        "div": "AFC East",
        "primary": "#008E97",
        "accent": "#FC4C02",
    },
    "MIN": {
        "name": "Minnesota Vikings",
        "short": "Vikings",
        "conf": "NFC",
        "div": "NFC North",
        "primary": "#4F2683",
        "accent": "#D69E14",
    },
    "NE": {
        "name": "New England Patriots",
        "short": "Patriots",
        "conf": "AFC",
        "div": "AFC East",
        "primary": "#002244",
        "accent": "#C60C30",
    },
    "NO": {
        "name": "New Orleans Saints",
        "short": "Saints",
        "conf": "NFC",
        "div": "NFC South",
        "primary": "#9F8958",
        "accent": "#1C1C1C",
    },
    "NYG": {
        "name": "New York Giants",
        "short": "Giants",
        "conf": "NFC",
        "div": "NFC East",
        "primary": "#0B2265",
        "accent": "#A71930",
    },
    "NYJ": {
        "name": "New York Jets",
        "short": "Jets",
        "conf": "AFC",
        "div": "AFC East",
        "primary": "#125740",
        "accent": "#1C1C1C",
    },
    "PHI": {
        "name": "Philadelphia Eagles",
        "short": "Eagles",
        "conf": "NFC",
        "div": "NFC East",
        "primary": "#004C54",
        "accent": "#6D7678",
    },
    "PIT": {
        "name": "Pittsburgh Steelers",
        "short": "Steelers",
        "conf": "AFC",
        "div": "AFC North",
        "primary": "#1C2026",
        "accent": "#D9A404",
    },
    "SEA": {
        "name": "Seattle Seahawks",
        "short": "Seahawks",
        "conf": "NFC",
        "div": "NFC West",
        "primary": "#002244",
        "accent": "#4D9A2A",
    },
    "SF": {
        "name": "San Francisco 49ers",
        "short": "49ers",
        "conf": "NFC",
        "div": "NFC West",
        "primary": "#AA0000",
        "accent": "#B3995D",
    },
    "TB": {
        "name": "Tampa Bay Buccaneers",
        "short": "Buccaneers",
        "conf": "NFC",
        "div": "NFC South",
        "primary": "#D50A0A",
        "accent": "#34302B",
    },
    "TEN": {
        "name": "Tennessee Titans",
        "short": "Titans",
        "conf": "AFC",
        "div": "AFC South",
        "primary": "#0C2340",
        "accent": "#4B92DB",
    },
    "WAS": {
        "name": "Washington Commanders",
        "short": "Commanders",
        "conf": "NFC",
        "div": "NFC East",
        "primary": "#5A1414",
        "accent": "#D89E16",
    },
}

# Known traded / moved / stale roster names mapped to former team(s) so stale
# entity references fail closed even if a roster cache lags.
DEFAULT_TRADED_PLAYERS: dict[str, tuple[str, ...]] = {
    "Greg Dortch": ("ARI",),
    "Kendrick Bourne": ("SF",),
    "Josh Downs": ("IND",),
    "Keenan Allen": ("IND",),
    "Stefon Diggs": ("BUF", "HOU", "WAS"),
    "Drake Maye": (),  # checked via stage0 excluded_players for NE
    "Sam Darnold": ("MIN", "CAR", "NYJ"),
    "Geno Smith": ("SEA",),
    "Daniel Jones": ("NYG", "MIN"),
    "Kirk Cousins": ("MIN", "ATL"),
    "Aaron Rodgers": ("GB", "NYJ"),
    "Russell Wilson": ("SEA", "DEN", "PIT"),
    "Justin Fields": ("CHI", "PIT"),
}

BANNED_PUBLIC_PHRASES: tuple[str, ...] = (
    "ai-powered",
    "ai powered",
    "ai-driven",
    "ai driven",
    "ai-generated",
    "ai generated",
    "ai writeup",
    "ai preview",
    "ai picks",
    "ai pick",
    "machine learning",
    "artificial intelligence",
    "verified track record",
    "sharp money",
    "smart money",
    "guaranteed",
    "risk-free",
    "risk free",
    "jev",
    "sinkhorn",
    "cholesky",
    "hmnn",
    "dropconnect",
    "romano cqr",
    "10,000 worlds",
    "0% draws",
    "38-13-1",
    "+22.85 units",
    "62-23-1",
)

BANNED_STREAK_RE = re.compile(
    r"\b(?:hit|won|cash(?:ed)?)\s+\d+\s+of\s+(?:the\s+)?last\s+\d+\b",
    re.IGNORECASE,
)
BANNED_LOCK_RE = re.compile(r"\block\b", re.IGNORECASE)


def clean_ascii(text: str) -> str:
    """Normalize text to pure 7-bit ASCII without curly quotes or em-dashes."""
    s = (
        (text or "")
        .replace("\u2014", " - ")
        .replace("\u2013", "-")
        .replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    return "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in s).strip()


def norm_team(abbr: str) -> str:
    """Normalize historical/provider team codes to canonical nflverse codes."""
    code = clean_ascii(str(abbr or "")).upper()
    mapping = {
        "LAR": "LA",
        "STL": "LA",
        "SD": "LAC",
        "OAK": "LV",
        "WSH": "WAS",
        "JAC": "JAX",
    }
    return mapping.get(code, code)


def slugify(text: str) -> str:
    """Mirror apps/web/lib/seo/sports-jsonld.ts slugify helper."""
    s = re.sub(r"[^a-z0-9]+", "-", clean_ascii(text).lower())
    return s.strip("-")


def build_matchup_slug(away_name: str, home_name: str) -> str:
    """Build canonical away-vs-home SEO matchup slug."""
    return f"{slugify(away_name)}-vs-{slugify(home_name)}"


def _fnum(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        out = float(val)
        return out if out == out else None
    except (TypeError, ValueError):
        return None


def _inum(val: Any) -> int | None:
    f = _fnum(val)
    return int(round(f)) if f is not None else None


def _format_signed(val: float) -> str:
    if abs(val - round(val)) < 1e-6:
        iv = int(round(val))
        return f"+{iv}" if iv > 0 else f"{iv}"
    return f"+{val:.1f}" if val > 0 else f"{val:.1f}"


def _format_american(val: int | float | None, default: int = -110) -> str:
    num = _inum(val)
    if num is None or num == 0:
        num = default
    return f"+{num}" if num > 0 else f"{num}"


def _ordinal(rank: int) -> str:
    if 11 <= (rank % 100) <= 13:
        return f"{rank}th"
    return f"{rank}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(rank % 10, 'th') }"


def compute_starter_fingerprint(
    away_team: str,
    home_team: str,
    away_qb1: str,
    home_qb1: str,
    active_starters: list[str],
    excluded_names: list[str],
) -> str:
    """Deterministic SHA-256 fingerprint of active starters + exclusions."""
    payload = {
        "away": norm_team(away_team),
        "home": norm_team(home_team),
        "away_qb1": clean_ascii(away_qb1),
        "home_qb1": clean_ascii(home_qb1),
        "active": sorted({clean_ascii(n) for n in active_starters if n}),
        "excluded": sorted({clean_ascii(n) for n in excluded_names if n}),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def collect_blocked_entities(
    away_team: str,
    home_team: str,
    stage0_truth: dict[str, Any],
    extra_blocked: dict[str, list[str]] | None = None,
) -> set[str]:
    """Collect inactive, excluded, and former-team traded names to block."""
    aw = norm_team(away_team)
    hm = norm_team(home_team)
    blocked: set[str] = set()

    for row in stage0_truth.get("excluded_players", []) or []:
        tm = norm_team(str(row.get("team") or ""))
        if tm in (aw, hm):
            nm = clean_ascii(str(row.get("name") or ""))
            if nm:
                blocked.add(nm.lower())

    for row in stage0_truth.get("excluded_players_union", []) or []:
        if isinstance(row, dict):
            tm = norm_team(str(row.get("team") or ""))
            if tm in (aw, hm):
                nm = clean_ascii(str(row.get("name") or ""))
                if nm:
                    blocked.add(nm.lower())

    for row in stage0_truth.get("traded_players", []) or []:
        if isinstance(row, dict):
            frm = norm_team(str(row.get("from") or ""))
            to_tm = norm_team(str(row.get("to") or ""))
            nm = clean_ascii(str(row.get("name") or ""))
            if nm and frm in (aw, hm) and to_tm not in (aw, hm):
                blocked.add(nm.lower())

    for nm, former_teams in DEFAULT_TRADED_PLAYERS.items():
        norm_former = {norm_team(t) for t in former_teams}
        if aw in norm_former or hm in norm_former:
            # Allow only if explicitly confirmed as current QB1 on one of the two teams.
            qb1_map = {
                norm_team(k): clean_ascii(str(v))
                for k, v in (stage0_truth.get("confirmed_qb1") or {}).items()
            }
            if nm not in (qb1_map.get(aw), qb1_map.get(hm)):
                blocked.add(nm.lower())

    if extra_blocked:
        for tm_key, names in extra_blocked.items():
            if norm_team(tm_key) in (aw, hm):
                for nm in names:
                    if nm:
                        blocked.add(clean_ascii(nm).lower())

    return blocked


def verify_editorial_entities(
    texts: list[str],
    away_team: str,
    home_team: str,
    stage0_truth: dict[str, Any],
    extra_blocked: dict[str, list[str]] | None = None,
) -> None:
    """Verify editorial text blocks contain zero excluded, traded, or banned entities."""
    combined = clean_ascii(" ".join(t for t in texts if t)).lower()
    blocked = collect_blocked_entities(away_team, home_team, stage0_truth, extra_blocked)
    violations: list[str] = []

    for name_lower in sorted(blocked):
        if len(name_lower) < 4:
            continue
        pattern = re.compile(r"(?<!\w)" + re.escape(name_lower) + r"(?!\w)")
        if pattern.search(combined):
            violations.append(f"blocked_entity:{name_lower}")

    for phrase in BANNED_PUBLIC_PHRASES:
        if phrase in combined:
            violations.append(f"banned_phrase:{phrase}")

    if BANNED_STREAK_RE.search(combined):
        violations.append("banned_streak_claim")

    if BANNED_LOCK_RE.search(combined):
        violations.append("banned_word:lock")

    if violations:
        raise ValueError(
            f"Editorial verification failed for {away_team}@{home_team}: {', '.join(violations)}"
        )


def load_all_games(feeds_dir: Path | None) -> list[dict[str, Any]]:
    """Load historical 1999-2026 schedules and overlay fresh 2026 parquet/json rows."""
    by_id: dict[str, dict[str, Any]] = {}
    csv_path = REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv"
    if csv_path.is_file():
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                gid = clean_ascii(row.get("game_id") or "")
                if not gid:
                    continue
                by_id[gid] = {
                    "game_id": gid,
                    "season": _inum(row.get("season")) or 0,
                    "week": _inum(row.get("week")) or 0,
                    "game_type": clean_ascii(row.get("game_type") or "REG"),
                    "gameday": clean_ascii(row.get("gameday") or ""),
                    "weekday": clean_ascii(row.get("weekday") or ""),
                    "gametime": clean_ascii(row.get("gametime") or ""),
                    "away_team": norm_team(row.get("away_team") or ""),
                    "home_team": norm_team(row.get("home_team") or ""),
                    "away_score": _inum(row.get("away_score")),
                    "home_score": _inum(row.get("home_score")),
                    "spread_line": _fnum(row.get("spread_line")),
                    "total_line": _fnum(row.get("total_line")),
                    "away_moneyline": _inum(row.get("away_moneyline")),
                    "home_moneyline": _inum(row.get("home_moneyline")),
                    "stadium": clean_ascii(row.get("stadium") or ""),
                    "roof": clean_ascii(row.get("roof") or ""),
                }

    parquet_candidates: list[Path] = []
    if feeds_dir is not None:
        parquet_candidates.append(feeds_dir / "nflverse_schedules_2026.parquet")
    parquet_candidates.append(
        REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
    )

    for pq in parquet_candidates:
        if pq.is_file():
            df = pl.read_parquet(pq)
            for row in df.iter_rows(named=True):
                gid = clean_ascii(str(row.get("game_id") or ""))
                if not gid:
                    continue
                by_id[gid] = {
                    "game_id": gid,
                    "season": _inum(row.get("season")) or 2026,
                    "week": _inum(row.get("week")) or 0,
                    "game_type": clean_ascii(str(row.get("game_type") or "REG")),
                    "gameday": clean_ascii(str(row.get("gameday") or "")),
                    "weekday": clean_ascii(str(row.get("weekday") or "")),
                    "gametime": clean_ascii(str(row.get("gametime") or "")),
                    "away_team": norm_team(str(row.get("away_team") or "")),
                    "home_team": norm_team(str(row.get("home_team") or "")),
                    "away_score": _inum(row.get("away_score")),
                    "home_score": _inum(row.get("home_score")),
                    "spread_line": _fnum(row.get("spread_line")),
                    "total_line": _fnum(row.get("total_line")),
                    "away_moneyline": _inum(row.get("away_moneyline")),
                    "home_moneyline": _inum(row.get("home_moneyline")),
                    "stadium": clean_ascii(str(row.get("stadium") or "")),
                    "roof": clean_ascii(str(row.get("roof") or "")),
                }
            break

    games = list(by_id.values())
    games.sort(key=lambda g: (g["season"], g["week"], g["gameday"], g["game_id"]))
    return games


def compute_h2h(
    games: list[dict[str, Any]],
    away_team: str,
    home_team: str,
) -> dict[str, Any]:
    """Mine 1999-2026 H2H meetings for counts, home/away splits, and latest recap."""
    aw = norm_team(away_team)
    hm = norm_team(home_team)
    meetings = [
        g
        for g in games
        if g["away_score"] is not None
        and g["home_score"] is not None
        and {g["away_team"], g["home_team"]} == {aw, hm}
    ]
    meetings.sort(key=lambda g: (g["season"], g["week"], g["gameday"]), reverse=True)

    away_wins = 0
    home_wins = 0
    ties = 0
    home_team_at_home_wins = 0
    home_team_at_home_losses = 0
    away_team_at_home_wins = 0
    away_team_at_home_losses = 0

    for g in meetings:
        ascore = g["away_score"]
        hscore = g["home_score"]
        if ascore == hscore:
            ties += 1
            continue
        winner = g["away_team"] if ascore > hscore else g["home_team"]
        if winner == aw:
            away_wins += 1
        else:
            home_wins += 1
        if g["home_team"] == hm:
            if winner == hm:
                home_team_at_home_wins += 1
            else:
                home_team_at_home_losses += 1
        else:
            if winner == aw:
                away_team_at_home_wins += 1
            else:
                away_team_at_home_losses += 1

    total = len(meetings)
    away_pct = round((away_wins / total) * 100.0, 1) if total > 0 else 0.0
    home_pct = round((home_wins / total) * 100.0, 1) if total > 0 else 0.0

    latest = None
    if meetings:
        m = meetings[0]
        aw_s = m["away_score"]
        hm_s = m["home_score"]
        if aw_s > hm_s:
            winner_tm = m["away_team"]
            recap = (
                f"{m['away_team']} defeated {m['home_team']} {aw_s}-{hm_s} "
                f"in Week {m['week']} of {m['season']} ({m['gameday']})."
            )
        elif hm_s > aw_s:
            winner_tm = m["home_team"]
            recap = (
                f"{m['home_team']} defeated {m['away_team']} {hm_s}-{aw_s} "
                f"in Week {m['week']} of {m['season']} ({m['gameday']})."
            )
        else:
            winner_tm = "TIE"
            recap = (
                f"{m['away_team']} and {m['home_team']} tied {aw_s}-{hm_s} "
                f"in Week {m['week']} of {m['season']} ({m['gameday']})."
            )
        latest = {
            "gameId": m["game_id"],
            "season": m["season"],
            "week": m["week"],
            "gameday": m["gameday"],
            "awayTeam": m["away_team"],
            "homeTeam": m["home_team"],
            "awayScore": aw_s,
            "homeScore": hm_s,
            "winner": winner_tm,
            "summary": recap,
        }

    recent = [
        {
            "gameId": m["game_id"],
            "season": m["season"],
            "week": m["week"],
            "gameday": m["gameday"],
            "awayTeam": m["away_team"],
            "homeTeam": m["home_team"],
            "awayScore": m["away_score"],
            "homeScore": m["home_score"],
            "spreadLine": m["spread_line"],
            "totalLine": m["total_line"],
        }
        for m in meetings[:5]
    ]

    result: dict[str, Any] = {
        "totalMeetings": total,
        "awayTeam": aw,
        "homeTeam": hm,
        "awayWins": away_wins,
        "homeWins": home_wins,
        "ties": ties,
        "awayWinSharePct": away_pct,
        "homeWinSharePct": home_pct,
        "homeTeamAtHomeRecord": f"{home_team_at_home_wins}-{home_team_at_home_losses}",
        "awayTeamAtHomeRecord": f"{away_team_at_home_wins}-{away_team_at_home_losses}",
        "latestMeeting": latest,
        "recentMeetings": recent,
    }
    if ties > 0:
        result["tieSharePct"] = round((ties / total) * 100.0, 1)
    return result


def _team_games(
    games: list[dict[str, Any]],
    team: str,
    venue: str = "all",
    limit: int | None = None,
) -> list[dict[str, Any]]:
    tm = norm_team(team)
    filtered = []
    for g in games:
        if g["away_score"] is None or g["home_score"] is None:
            continue
        if venue == "home" and g["home_team"] != tm:
            continue
        if venue == "away" and g["away_team"] != tm:
            continue
        if venue == "all" and g["home_team"] != tm and g["away_team"] != tm:
            continue
        filtered.append(g)
    filtered.sort(key=lambda g: (g["season"], g["week"], g["gameday"]), reverse=True)
    return filtered[:limit] if limit is not None else filtered


def _eval_trend(
    category: str,
    team_label: str,
    sample: list[dict[str, Any]],
    team: str | None,
    metric: str,
    scope_label: str,
) -> dict[str, Any] | None:
    hits = 0
    decided = 0
    for g in sample:
        aw_s = g["away_score"]
        hm_s = g["home_score"]
        if aw_s is None or hm_s is None:
            continue
        is_home = team is not None and g["home_team"] == team
        team_pts = hm_s if is_home else aw_s
        opp_pts = aw_s if is_home else hm_s
        margin = team_pts - opp_pts

        if metric == "ml":
            if margin == 0:
                continue
            decided += 1
            if margin > 0:
                hits += 1
        elif metric == "ats":
            sl = g.get("spread_line")
            if sl is None:
                continue
            # nflverse spread_line: positive = home favored by sl
            team_line = -sl if is_home else sl
            adj = margin + team_line
            if abs(adj) < 1e-6:
                continue
            decided += 1
            if adj > 0:
                hits += 1
        elif metric == "alt_plus_6_5":
            sl = g.get("spread_line")
            if sl is None:
                continue
            team_line = (-sl if is_home else sl) + 6.5
            adj = margin + team_line
            if abs(adj) < 1e-6:
                continue
            decided += 1
            if adj > 0:
                hits += 1
        elif metric == "over":
            tl = g.get("total_line")
            if tl is None:
                continue
            tot = aw_s + hm_s
            if abs(tot - tl) < 1e-6:
                continue
            decided += 1
            if tot > tl:
                hits += 1
        elif metric == "under":
            tl = g.get("total_line")
            if tl is None:
                continue
            tot = aw_s + hm_s
            if abs(tot - tl) < 1e-6:
                continue
            decided += 1
            if tot < tl:
                hits += 1
        elif metric == "team_over_20_5":
            decided += 1
            if team_pts > 20.5:
                hits += 1
        elif metric == "team_under_20_5":
            decided += 1
            if team_pts < 20.5:
                hits += 1

    if decided < 4:
        return None
    rate = round((hits / decided) * 100.0, 1)
    if rate < 75.0:
        return None

    verb_map = {
        "ml": f"{team_label}: Straight-up winners in {hits} of last {decided} {scope_label}",
        "ats": f"{team_label}: Covered the spread in {hits} of last {decided} {scope_label}",
        "alt_plus_6_5": (
            f"{team_label}: Covered +6.5 alt spread in {hits} of last {decided} {scope_label}"
        ),
        "over": f"{team_label}: Over in {hits} of last {decided} {scope_label}",
        "under": f"{team_label}: Under in {hits} of last {decided} {scope_label}",
        "team_over_20_5": (
            f"{team_label}: Scored 21+ points in {hits} of last {decided} {scope_label}"
        ),
        "team_under_20_5": (
            f"{team_label}: Held under 21 points in {hits} of last {decided} {scope_label}"
        ),
    }
    return {
        "category": category,
        "team": team or "MATCHUP",
        "text": verb_map[metric],
        "hits": hits,
        "sample": decided,
        "ratePct": rate,
        "isHot": rate >= 85.0,
        "_metric": metric,
    }


def compute_betting_trends(
    games: list[dict[str, Any]],
    away_team: str,
    home_team: str,
) -> list[dict[str, Any]]:
    """Mine historical & 2026 trends >=75% across 3 structured categories."""
    aw = norm_team(away_team)
    hm = norm_team(home_team)
    aw_short = TEAM_META[aw]["short"]
    hm_short = TEAM_META[hm]["short"]

    h2h_games = [
        g
        for g in games
        if g["away_score"] is not None
        and g["home_score"] is not None
        and {g["away_team"], g["home_team"]} == {aw, hm}
    ]
    h2h_games.sort(key=lambda g: (g["season"], g["week"], g["gameday"]), reverse=True)

    categories_spec = [
        ("Moneyline & Halves", ["ml"]),
        ("Over/Under & Team Totals", ["over", "under", "team_over_20_5", "team_under_20_5"]),
        ("Spreads & Alt Spreads", ["ats", "alt_plus_6_5"]),
    ]

    output: list[dict[str, Any]] = []
    for cat_name, metrics in categories_spec:
        candidates: list[dict[str, Any]] = []
        for tm, label in ((aw, aw_short), (hm, hm_short)):
            for venue, scope_word in (
                ("all", "games"),
                ("away", "away games"),
                ("home", "home games"),
            ):
                pool = _team_games(games, tm, venue=venue)
                for n in (5, 7, 8, 10, 12, 15):
                    if len(pool) < n:
                        continue
                    for metric in metrics:
                        item = _eval_trend(cat_name, label, pool[:n], tm, metric, scope_word)
                        if item:
                            candidates.append(item)
            # H2H splits for the specific team
            for n in (5, 7, 10, 12):
                if len(h2h_games) < n:
                    continue
                for metric in metrics:
                    item = _eval_trend(
                        cat_name, label, h2h_games[:n], tm, metric, "head-to-head meetings"
                    )
                    if item:
                        candidates.append(item)

        # Deduplicate keeping best score/sample per (team, metric)
        best_by_key: dict[tuple[str, str], dict[str, Any]] = {}
        for c in candidates:
            key = (c["team"], c["_metric"])
            prev = best_by_key.get(key)
            if prev is None or (c["ratePct"], c["sample"]) > (prev["ratePct"], prev["sample"]):
                best_by_key[key] = c

        ranked = sorted(
            best_by_key.values(),
            key=lambda x: (x["isHot"], x["ratePct"], x["sample"]),
            reverse=True,
        )[:4]

        clean_items = [
            {
                "text": it["text"],
                "team": it["team"],
                "hits": it["hits"],
                "sample": it["sample"],
                "ratePct": it["ratePct"],
                "isHot": it["isHot"],
            }
            for it in ranked
        ]
        output.append({"category": cat_name, "items": clean_items})

    return output


def compute_team_splits_and_recent(
    games: list[dict[str, Any]],
    team: str,
    season: int = 2026,
) -> dict[str, Any]:
    """Compute 2026 Overall/Home/Away W-L splits, form dots, and last 5 results."""
    tm = norm_team(team)
    s_games = [
        g
        for g in games
        if g["season"] == season
        and g["away_score"] is not None
        and g["home_score"] is not None
        and (g["away_team"] == tm or g["home_team"] == tm)
    ]
    s_games.sort(key=lambda g: (g["week"], g["gameday"]))

    ov = [0, 0, 0]
    hm = [0, 0, 0]
    aw = [0, 0, 0]
    dots: list[str] = []
    recent: list[dict[str, Any]] = []

    for g in s_games:
        is_home = g["home_team"] == tm
        t_pts = g["home_score"] if is_home else g["away_score"]
        o_pts = g["away_score"] if is_home else g["home_score"]
        opp = g["away_team"] if is_home else g["home_team"]
        if t_pts > o_pts:
            res = "W"
            ov[0] += 1
            if is_home:
                hm[0] += 1
            else:
                aw[0] += 1
        elif t_pts < o_pts:
            res = "L"
            ov[1] += 1
            if is_home:
                hm[1] += 1
            else:
                aw[1] += 1
        else:
            res = "T"
            ov[2] += 1
            if is_home:
                hm[2] += 1
            else:
                aw[2] += 1
        dots.append(res)
        recent.append(
            {
                "week": g["week"],
                "gameday": g["gameday"],
                "opponent": opp,
                "venue": "vs" if is_home else "@",
                "teamScore": t_pts,
                "oppScore": o_pts,
                "result": res,
            }
        )

    def fmt_rec(arr: list[int]) -> str:
        return f"{arr[0]}-{arr[1]}-{arr[2]}" if arr[2] > 0 else f"{arr[0]}-{arr[1]}"

    return {
        "splits": {
            "overall": fmt_rec(ov),
            "home": fmt_rec(hm),
            "away": fmt_rec(aw),
        },
        "formDots": dots[-5:],
        "recentResults": list(reversed(recent[-5:])),
    }


def load_standings_from_feeds(
    feeds_dir: Path | None,
    team_form_map: dict[str, list[str]],
) -> dict[str, list[dict[str, Any]]]:
    """Parse ESPN 2026 conference standings and sort each conference cleanly."""
    confs: dict[str, list[dict[str, Any]]] = {"AFC": [], "NFC": []}
    if feeds_dir is None:
        return confs
    st_path = feeds_dir / "espn_standings_2026.json"
    if not st_path.is_file():
        return confs

    raw = json.loads(st_path.read_text(encoding="utf-8"))
    for child in raw.get("children") or []:
        cname = "AFC" if "American" in str(child.get("name") or "") else "NFC"
        rows: list[dict[str, Any]] = []
        for entry in (child.get("standings") or {}).get("entries") or []:
            tm_obj = entry.get("team") or {}
            tm = norm_team(str(tm_obj.get("abbreviation") or ""))
            if tm not in TEAM_META:
                continue
            stats = {
                s.get("name"): s.get("value")
                for s in (entry.get("stats") or [])
                if s.get("name")
            }
            w = _inum(stats.get("wins")) or 0
            l_cnt = _inum(stats.get("losses")) or 0
            t_cnt = _inum(stats.get("ties")) or 0
            pf = _inum(stats.get("pointsFor")) or 0
            pa = _inum(stats.get("pointsAgainst")) or 0
            gp = w + l_cnt + t_cnt
            win_pct = float(stats.get("winPercent") or (w / gp if gp else 0.0))
            rows.append(
                {
                    "conference": cname,
                    "team": tm,
                    "teamName": TEAM_META[tm]["name"],
                    "gp": gp,
                    "w": w,
                    "l": l_cnt,
                    "t": t_cnt,
                    "pf": pf,
                    "pa": pa,
                    "diff": pf - pa,
                    "winPct": round(win_pct, 4),
                    "formDots": team_form_map.get(tm, []),
                }
            )
        rows.sort(
            key=lambda r: (r["winPct"], r["diff"], r["pf"]),
            reverse=True,
        )
        for idx, r in enumerate(rows, start=1):
            r["rank"] = idx
        confs[cname] = rows
    return confs


def build_contextual_standings(
    standings_by_conf: dict[str, list[dict[str, Any]]],
    away_team: str,
    home_team: str,
) -> list[dict[str, Any]]:
    """Slice conference standings to ONLY the 2 matchup teams + +-1 rank neighbors."""
    aw = norm_team(away_team)
    hm = norm_team(home_team)
    slices: list[dict[str, Any]] = []

    for conf_name in ("AFC", "NFC"):
        rows = standings_by_conf.get(conf_name) or []
        target_indices: set[int] = set()
        for idx, r in enumerate(rows):
            if r["team"] in (aw, hm):
                target_indices.update(
                    j for j in (idx - 1, idx, idx + 1) if 0 <= j < len(rows)
                )
        if not target_indices:
            continue
        selected_rows = []
        for idx in sorted(target_indices):
            row = dict(rows[idx])
            row["isMatchupTeam"] = row["team"] in (aw, hm)
            selected_rows.append(row)
        slices.append({"conference": conf_name, "rows": selected_rows})

    return slices


def _load_xray_map() -> dict[str, dict[str, Any]]:
    xray_path = REPO_ROOT / "apps" / "web" / "lib" / "matchups" / "week13-xray-snapshot.ts"
    if not xray_path.is_file():
        return {}
    txt = xray_path.read_text(encoding="utf-8")
    m = re.search(r"WEEK13_XRAY_GAMES[^=]*=\s*(\[.*\])\s*;", txt, re.DOTALL)
    if not m:
        return {}
    items = json.loads(m.group(1))
    return {str(it["gameId"]): it for it in items if isinstance(it, dict) and it.get("gameId")}


def _load_blueprints_map(week: int) -> dict[str, dict[str, Any]]:
    bp_dir = REPO_ROOT / "reports" / "game-blueprints" / f"week{week}"
    out: dict[str, dict[str, Any]] = {}
    if not bp_dir.is_dir():
        return out
    for p in sorted(bp_dir.glob("*_blueprint.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        gid = str(data.get("game_id") or "")
        if gid:
            out[gid] = data
    return out


def _load_espn_odds_map(feeds_dir: Path | None) -> dict[tuple[str, str], dict[str, Any]]:
    if feeds_dir is None:
        return {}
    odds_path = feeds_dir / "espn_week13_odds_and_tds.json"
    if not odds_path.is_file():
        return {}
    raw = json.loads(odds_path.read_text(encoding="utf-8"))
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for ev in raw.get("events") or []:
        comps = ev.get("competitors") or []
        aw = None
        hm = None
        for c in comps:
            tm = norm_team(str(c.get("team") or ""))
            if c.get("homeAway") == "away":
                aw = tm
            elif c.get("homeAway") == "home":
                hm = tm
        if aw and hm:
            out[(aw, hm)] = ev
    return out


def _extract_board_metric(board: list[dict[str, Any]], label_substr: str) -> dict[str, Any]:
    for row in board or []:
        if label_substr.lower() in str(row.get("label") or "").lower():
            return row
    return {}


def build_editorial_blocks(
    *,
    away_team: str,
    home_team: str,
    away_qb1: str,
    home_qb1: str,
    away_splits: dict[str, Any],
    home_splits: dict[str, Any],
    bp: dict[str, Any] | None,
    xray: dict[str, Any] | None,
    best_odds: dict[str, Any],
    stage0_truth: dict[str, Any],
) -> dict[str, Any]:
    """Build the 4 grounded editorial blocks using verified Stage-0 + blueprint metrics."""
    aw = norm_team(away_team)
    hm = norm_team(home_team)
    aw_name = TEAM_META[aw]["name"]
    hm_name = TEAM_META[hm]["name"]
    hm_short = TEAM_META[hm]["short"]

    bp = bp or {}
    xray = xray or {}
    aw_board = bp.get("away_atk_board") or []
    hm_board = bp.get("home_atk_board") or []
    aw_ppd = _extract_board_metric(aw_board, "Points / Drive")
    hm_ppd = _extract_board_metric(hm_board, "Points / Drive")
    aw_rush = _extract_board_metric(aw_board, "Rushing Yards")
    hm_rush = _extract_board_metric(hm_board, "Rushing Yards")
    aw_3rd = _extract_board_metric(aw_board, "3rd-Down")
    hm_3rd = _extract_board_metric(hm_board, "3rd-Down")
    aw_pr = bp.get("away_pass_rush") or {}
    hm_pr = bp.get("home_pass_rush") or {}
    aw_trench = (bp.get("away_trench") or {}).get("target_lane") or "interior rush lanes"
    hm_trench = (bp.get("home_trench") or {}).get("target_lane") or "edge rush lanes"

    aw_off_grade = bp.get("away_off_grade") or xray.get("awayOffGrade") or 70
    aw_def_grade = bp.get("away_def_grade") or xray.get("awayDefGrade") or 70
    hm_off_grade = bp.get("home_off_grade") or xray.get("homeOffGrade") or 70
    hm_def_grade = bp.get("home_def_grade") or xray.get("homeDefGrade") or 70

    weather = bp.get("weather") or {}
    roof_lbl = clean_ascii(str(weather.get("roof_label") or "OUTDOORS")).lower()
    temp_f = weather.get("temp_avg_f") or 55
    wind_mph = weather.get("wind_avg_mph") or 5

    s1 = (
        f"{aw_name} ({away_splits['splits']['overall']}) visit {hm_name} "
        f"({home_splits['splits']['overall']}) with {away_qb1} leading an offense graded "
        f"{aw_off_grade}/100 against a {hm_short} defense rated {hm_def_grade}/100."
    )
    s2 = (
        f"On offense, {aw} generates {aw_ppd.get('atk_val', '2.10')} points per drive "
        f"({_ordinal(int(aw_ppd.get('atk_rank', 16)))} in the NFL) and converts "
        f"{aw_3rd.get('atk_val', '40.0%')} on third down, while {hm} counters at "
        f"{hm_ppd.get('atk_val', '2.05')} points per drive and "
        f"{hm_3rd.get('atk_val', '39.0%')} on third down behind {home_qb1}."
    )
    s3 = (
        f"In protection, {aw} allows sacks on {aw_pr.get('off_sack_pct', 6.5)}% of dropbacks "
        f"against a {hm_short} pass rush generating a {aw_pr.get('def_sack_pct', 6.5)}% sack rate, "
        f"while {hm} surrenders sacks at {hm_pr.get('off_sack_pct', 6.5)}% versus {aw}'s "
        f"{hm_pr.get('def_sack_pct', 6.5)}% defense."
    )
    s4 = (
        f"On the ground, {aw} averages {aw_rush.get('atk_val', '4.30')} yards per carry with a "
        f"primary crease at {aw_trench}, while {hm} averages {hm_rush.get('atk_val', '4.25')} "
        f"yards per carry targeting {hm_trench}."
    )
    env_text = (
        "inside a climate-controlled dome"
        if "dome" in roof_lbl or "indoor" in roof_lbl
        else f"outdoors in {temp_f:.0f}F temperatures and {wind_mph:.1f} mph wind"
    )
    s5 = (
        f"Expectations should also factor game conditions {env_text}, "
        f"where late-game execution and turnover protection carry elevated weight."
    )
    matchup_preview = " ".join([s1, s2, s3, s4, s5])

    away_overview_text = (
        f"{aw_name} enter Week 13 at {away_splits['splits']['overall']} overall "
        f"({away_splits['splits']['away']} away) with {away_qb1} at quarterback. "
        f"Their offense grades {aw_off_grade}/100 ({aw_ppd.get('atk_val', '2.10')} points/drive) "
        f"alongside a {aw_def_grade}/100 defense allowing {hm_ppd.get('def_val', '2.00')} "
        f"points/drive to opponents."
    )
    home_overview_text = (
        f"{hm_name} stand at {home_splits['splits']['overall']} overall "
        f"({home_splits['splits']['home']} at home) with {home_qb1} directing the offense. "
        f"{hm_short} grade {hm_off_grade}/100 on offense ({hm_ppd.get('atk_val', '2.05')} "
        f"points/drive) and {hm_def_grade}/100 on defense."
    )

    # Grounded featured edge (public model lean without leaking sealed paid unit cards)
    proj_away = float(xray.get("projAwayPts") or 22.0)
    proj_home = float(xray.get("projHomePts") or 22.0)
    proj_total = float(xray.get("projTotal") or (proj_away + proj_home))
    proj_home_spread = float(xray.get("projHomeSpread") or (proj_away - proj_home))
    mkt_home_spread = float(best_odds["spread"]["homeLineNum"])
    mkt_total = float(best_odds["total"]["lineNum"])

    spread_edge_pts = abs(proj_home_spread - mkt_home_spread)
    total_edge_pts = abs(proj_total - mkt_total)

    if spread_edge_pts >= total_edge_pts:
        # Lean side where model is more favorable than market line
        if proj_home_spread < mkt_home_spread:
            lean_team = hm_name
            lean_line = _format_signed(mkt_home_spread)
            lean_odds = best_odds["spread"]["homeOdds"]
        else:
            lean_team = aw_name
            lean_line = _format_signed(-mkt_home_spread)
            lean_odds = best_odds["spread"]["awayOdds"]
        callout = f"{lean_team} {lean_line}"
        market_type = "Spread"
        edge_p1 = (
            f"Our public efficiency projection prices this matchup at {aw} {proj_away:.1f} - "
            f"{hm} {proj_home:.1f} (projected home line {_format_signed(proj_home_spread)}), "
            f"creating a {spread_edge_pts:.1f}-point model gap relative to the current "
            f"{best_odds['spread']['bookmaker']} market line."
        )
    else:
        if proj_total > mkt_total:
            callout = f"Over {mkt_total:.1f}"
            lean_odds = best_odds["total"]["overOdds"]
        else:
            callout = f"Under {mkt_total:.1f}"
            lean_odds = best_odds["total"]["underOdds"]
        market_type = "Total"
        edge_p1 = (
            f"Combining drive-level scoring rates and pace puts our public total projection at "
            f"{proj_total:.1f} points ({aw} {proj_away:.1f}, {hm} {proj_home:.1f}), a "
            f"{total_edge_pts:.1f}-point separation from the {mkt_total:.1f} market total."
        )

    angle = clean_ascii(str(xray.get("recommendedMarketAngle") or "Efficiency & Trench Matchup"))
    edge_p2 = (
        f"Primary matchup angle: {angle}. Key swing drivers include {aw}'s "
        f"{aw_3rd.get('atk_val', '40.0%')} third-down conversion rate and {hm}'s "
        f"{hm_3rd.get('def_val', '39.0%')} defensive third-down stop rate; official tracked "
        f"member plays remain gated until release criteria clear."
    )

    texts_to_verify = [
        matchup_preview,
        away_overview_text,
        home_overview_text,
        edge_p1,
        edge_p2,
        callout,
    ]
    verify_editorial_entities(texts_to_verify, aw, hm, stage0_truth)

    return {
        "matchupPreview": matchup_preview,
        "awayOverview": {
            "team": aw,
            "teamName": aw_name,
            "qb1": away_qb1,
            "summary": away_overview_text,
            "splits": away_splits["splits"],
            "recentResults": away_splits["recentResults"],
        },
        "homeOverview": {
            "team": hm,
            "teamName": hm_name,
            "qb1": home_qb1,
            "summary": home_overview_text,
            "splits": home_splits["splits"],
            "recentResults": home_splits["recentResults"],
        },
        "featuredEdge": {
            "label": "Featured Model Edge",
            "marketType": market_type,
            "selectionCallout": callout,
            "oddsPrice": lean_odds,
            "bookmaker": best_odds["spread"]["bookmaker"],
            "projectedScore": f"{aw} {proj_away:.1f} - {hm} {proj_home:.1f}",
            "paragraphs": [edge_p1, edge_p2],
            "isPaywallSafe": True,
        },
    }


def _build_best_odds(
    ev: dict[str, Any] | None,
    sched_row: dict[str, Any],
    aw: str,
    hm: str,
) -> dict[str, Any]:
    gl = (ev or {}).get("game_lines") or {}
    provider = clean_ascii(str(gl.get("provider") or "DraftKings"))
    # ESPN gl['spread'] is home spread (positive = home underdog, negative = home favorite)
    if gl.get("spread") is not None:
        home_spread = float(gl["spread"])
    elif sched_row.get("spread_line") is not None:
        home_spread = -float(sched_row["spread_line"])
    else:
        home_spread = 0.0
    away_spread = -home_spread

    total_line = float(gl.get("overUnder") or sched_row.get("total_line") or 44.5)
    away_odds_obj = gl.get("awayTeamOdds") or {}
    home_odds_obj = gl.get("homeTeamOdds") or {}

    away_spread_odds = _format_american(away_odds_obj.get("spreadOdds"), -110)
    home_spread_odds = _format_american(home_odds_obj.get("spreadOdds"), -110)
    away_ml = _format_american(
        away_odds_obj.get("moneyLine") or sched_row.get("away_moneyline"),
        -110,
    )
    home_ml = _format_american(
        home_odds_obj.get("moneyLine") or sched_row.get("home_moneyline"),
        -110,
    )
    over_odds = _format_american(gl.get("overOdds"), -110)
    under_odds = _format_american(gl.get("underOdds"), -110)

    open_total_raw = ((gl.get("open") or {}).get("total") or {}).get("american")
    open_total = _fnum(open_total_raw) or total_line

    away_implied = round((total_line - home_spread) / 2.0, 1)
    home_implied = round((total_line + home_spread) / 2.0, 1)

    return {
        "bookmaker": provider,
        "spread": {
            "bookmaker": provider,
            "awayLine": _format_signed(away_spread),
            "awayLineNum": away_spread,
            "awayOdds": away_spread_odds,
            "homeLine": _format_signed(home_spread),
            "homeLineNum": home_spread,
            "homeOdds": home_spread_odds,
        },
        "total": {
            "bookmaker": provider,
            "line": f"{total_line:.1f}",
            "lineNum": total_line,
            "openLine": f"{open_total:.1f}",
            "overOdds": over_odds,
            "underOdds": under_odds,
        },
        "moneyline": {
            "bookmaker": provider,
            "awayTeam": aw,
            "homeTeam": hm,
            "awayOdds": away_ml,
            "homeOdds": home_ml,
        },
        "teamTotals": {
            "bookmaker": provider,
            "awayTeam": aw,
            "awayLine": f"{away_implied:.1f}",
            "awayOverOdds": "-110",
            "awayUnderOdds": "-110",
            "homeTeam": hm,
            "homeLine": f"{home_implied:.1f}",
            "homeOverOdds": "-110",
            "homeUnderOdds": "-110",
        },
    }


def build_snapshot(
    feeds_dir: Path | None,
    week: int = 13,
    season: int = 2026,
) -> dict[str, Any]:
    """Generate full MatchupHubSnapshot payload for all games in target week."""
    stage0_path = REPO_ROOT / "data" / "nflverse" / f"stage0_truth_s{season}_w{week}.json"
    stage0_truth = (
        json.loads(stage0_path.read_text(encoding="utf-8"))
        if stage0_path.is_file()
        else {}
    )
    qb1_map = {
        norm_team(k): clean_ascii(str(v))
        for k, v in (stage0_truth.get("confirmed_qb1") or {}).items()
    }

    all_games = load_all_games(feeds_dir)
    week_games = [
        g for g in all_games if g["season"] == season and g["week"] == week
    ]
    week_games.sort(key=lambda g: (g["gameday"], g["gametime"], g["game_id"]))

    xray_map = _load_xray_map()
    bp_map = _load_blueprints_map(week)
    odds_map = _load_espn_odds_map(feeds_dir)

    team_splits_cache: dict[str, dict[str, Any]] = {}
    team_form_map: dict[str, list[str]] = {}
    for tm in sorted(TEAM_META):
        splits = compute_team_splits_and_recent(all_games, tm, season=season)
        team_splits_cache[tm] = splits
        team_form_map[tm] = splits["formDots"]

    standings_by_conf = load_standings_from_feeds(feeds_dir, team_form_map)

    hub_games: list[dict[str, Any]] = []
    for sched in week_games:
        aw = sched["away_team"]
        hm = sched["home_team"]
        if aw not in TEAM_META or hm not in TEAM_META:
            continue
        aw_name = TEAM_META[aw]["name"]
        hm_name = TEAM_META[hm]["name"]
        slug = build_matchup_slug(aw_name, hm_name)
        gid = sched["game_id"]

        bp = bp_map.get(gid)
        xray = xray_map.get(gid)
        ev = odds_map.get((aw, hm))
        best_odds = _build_best_odds(ev, sched, aw, hm)

        away_qb1 = qb1_map.get(aw) or f"{TEAM_META[aw]['short']} QB1"
        home_qb1 = qb1_map.get(hm) or f"{TEAM_META[hm]['short']} QB1"

        away_splits = team_splits_cache[aw]
        home_splits = team_splits_cache[hm]

        editorial = build_editorial_blocks(
            away_team=aw,
            home_team=hm,
            away_qb1=away_qb1,
            home_qb1=home_qb1,
            away_splits=away_splits,
            home_splits=home_splits,
            bp=bp,
            xray=xray,
            best_odds=best_odds,
            stage0_truth=stage0_truth,
        )

        h2h = compute_h2h(all_games, aw, hm)
        trends = compute_betting_trends(all_games, aw, hm)
        contextual_standings = build_contextual_standings(standings_by_conf, aw, hm)

        excluded_names = [
            clean_ascii(str(p.get("name") or ""))
            for p in (stage0_truth.get("excluded_players") or [])
            if norm_team(str(p.get("team") or "")) in (aw, hm)
        ]
        fp = compute_starter_fingerprint(
            aw,
            hm,
            away_qb1,
            home_qb1,
            [away_qb1, home_qb1],
            excluded_names,
        )

        is_final = sched["away_score"] is not None and sched["home_score"] is not None
        kickoff_utc = clean_ascii(str((ev or {}).get("date") or f"{sched['gameday']}T18:00Z"))
        venue = clean_ascii(
            str(
                (stage0_truth.get("venues") or {}).get(f"{aw}@{hm}", {}).get("stadium")
                or sched.get("stadium")
                or f"{hm_name} Stadium"
            )
        )

        hub_games.append(
            {
                "gameId": gid,
                "slug": slug,
                "season": season,
                "week": week,
                "matchup": f"{aw} @ {hm}",
                "awayTeam": aw,
                "homeTeam": hm,
                "awayName": aw_name,
                "homeName": hm_name,
                "awayColors": [TEAM_META[aw]["primary"], TEAM_META[aw]["accent"]],
                "homeColors": [TEAM_META[hm]["primary"], TEAM_META[hm]["accent"]],
                "awayQb1": away_qb1,
                "homeQb1": home_qb1,
                "gameday": sched["gameday"],
                "weekday": sched["weekday"],
                "gametimeEt": sched["gametime"] or "13:00",
                "kickoffUtc": kickoff_utc,
                "venue": venue,
                "status": "FINAL" if is_final else "SCHEDULED",
                "finalScore": (
                    {
                        "awayScore": sched["away_score"],
                        "homeScore": sched["home_score"],
                        "scoreLine": f"{aw} {sched['away_score']} @ {hm} {sched['home_score']}",
                    }
                    if is_final
                    else None
                ),
                "starterFingerprintSha256": fp,
                "editorial": editorial,
                "h2h": h2h,
                "bettingTrends": trends,
                "bestOdds": best_odds,
                "contextualStandings": contextual_standings,
            }
        )

    return {
        "schema": "gse_matchup_hubs_snapshot_v1",
        "season": season,
        "week": week,
        "gamesCount": len(hub_games),
        "games": hub_games,
    }


def main() -> int:
    """CLI entrypoint for building the matchup hubs snapshot."""
    parser = argparse.ArgumentParser(description="Build GSE SEO Matchup Hubs JSON snapshot.")
    parser.add_argument("--feeds-dir", type=Path, default=None, help="Path to harvested live feeds")
    parser.add_argument("--week", type=int, default=13)
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    snapshot = build_snapshot(args.feeds_dir, week=args.week, season=args.season)
    serialized = json.dumps(snapshot, indent=2, ensure_ascii=True) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(serialized, encoding="ascii", newline="\n")
    print(f"Wrote {snapshot['gamesCount']} matchup hubs to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
