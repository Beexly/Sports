"""Read-only verification & nflverse schedule joiner for the 172-game Internet Archive NFL tracking collection indexed by @neilmjohnson (neilball.org).

Posture: RESEARCH_LEARN_ONLY_UNCLEARED (licenseurl: NONE_STATED on Archive.org).
Never bulk-downloads `.7z` archives; only inspects Archive.org JSON metadata and
the public Google Sheets index CSV, then joins game_date_et/away/home against
nflverse schedules to attach canonical `nflverse_game_id` keys.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import urllib.request
from pathlib import Path
from typing import Any

ARCHIVE_METADATA_URL = "https://archive.org/metadata/american-football-player-tracking-data"
NEILBALL_INDEX_CSV_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1sfC0rqqiwRripWY1qXocJufn2gYDTLW31Nf6PaSr-ko/export?format=csv"
)
RIGHTS_POSTURE = "RESEARCH_LEARN_ONLY_UNCLEARED"

_TEAM_ALIASES: dict[str, str] = {
    "LAR": "LA",
    "WSH": "WAS",
    "JAC": "JAX",
    "SD": "LAC",
    "OAK": "LV",
    "STL": "LA",
}


def normalize_nfl_team(code: str) -> str:
    """Normalize team abbreviation to match nflverse schedules_2026.csv conventions."""
    c = (code or "").strip().upper()
    return _TEAM_ALIASES.get(c, c)


def _http_get_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def load_schedule_lookup(schedules_csv_path: Path) -> dict[tuple[str, str, str], dict[str, str]]:
    """Load nflverse schedules CSV into a `(gameday, away, home)` lookup dict."""
    lookup: dict[tuple[str, str, str], dict[str, str]] = {}
    with schedules_csv_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            gd = (row.get("gameday") or "").strip()
            away = normalize_nfl_team(row.get("away_team") or "")
            home = normalize_nfl_team(row.get("home_team") or "")
            if gd and away and home:
                lookup[(gd, away, home)] = row
    return lookup


def match_schedule_row(
    game_date_et: str,
    away: str,
    home: str,
    lookup: dict[tuple[str, str, str], dict[str, str]],
) -> dict[str, str] | None:
    """Match index row to nflverse schedule with +/-1 day UTC/ET tolerance."""
    a = normalize_nfl_team(away)
    h = normalize_nfl_team(home)
    gd_str = (game_date_et or "").strip()[:10]
    if not gd_str:
        return None
    if (gd_str, a, h) in lookup:
        return lookup[(gd_str, a, h)]
    try:
        base = dt.date.fromisoformat(gd_str)
    except ValueError:
        return None
    for delta in (-1, 1):
        cand = ((base + dt.timedelta(days=delta)).isoformat(), a, h)
        if cand in lookup:
            return lookup[cand]
    return None


def fetch_and_verify_neilball_172_index(
    schedules_csv_path: Path,
    out_csv_path: Path,
    out_summary_json_path: Path,
    *,
    metadata_json: dict[str, Any] | None = None,
    index_csv_text: str | None = None,
) -> dict[str, Any]:
    """Verify Archive.org metadata + Google Sheet index and join onto nflverse game IDs."""
    meta = (
        metadata_json
        if metadata_json is not None
        else json.loads(_http_get_text(ARCHIVE_METADATA_URL))
    )
    csv_text = index_csv_text if index_csv_text is not None else _http_get_text(NEILBALL_INDEX_CSV_URL)

    md = meta.get("metadata", {}) or {}
    archive_files = meta.get("files", []) or []
    seven_z_files = [f for f in archive_files if str(f.get("name", "")).endswith(".7z")]
    total_seven_z_bytes = sum(int(f.get("size") or 0) for f in seven_z_files)
    license_url = str(md.get("licenseurl") or "NONE_STATED")

    sched_lookup = load_schedule_lookup(schedules_csv_path)
    raw_rows = list(csv.DictReader(io.StringIO(csv_text)))

    out_csv_path.parent.mkdir(parents=True, exist_ok=True)
    out_summary_json_path.parent.mkdir(parents=True, exist_ok=True)

    joined_rows: list[dict[str, Any]] = []
    matched_count = 0
    playoff_count = 0
    teams_seen: set[str] = set()
    seasons_seen: set[str] = set()
    unmatched: list[dict[str, str]] = []

    for r in raw_rows:
        away_norm = normalize_nfl_team(r.get("away") or "")
        home_norm = normalize_nfl_team(r.get("home") or "")
        gd = (r.get("game_date_et") or "").strip()[:10]
        sched = match_schedule_row(gd, away_norm, home_norm, sched_lookup)
        if sched is not None:
            matched_count += 1
            gtype = (sched.get("game_type") or "").strip()
            if gtype and gtype != "REG":
                playoff_count += 1
            seasons_seen.add(str(sched.get("season") or ""))
        else:
            unmatched.append({"archive_file": str(r.get("archive_file") or ""), "date": gd, "away": away_norm, "home": home_norm})

        if away_norm:
            teams_seen.add(away_norm)
        if home_norm:
            teams_seen.add(home_norm)

        joined_rows.append(
            {
                "archive_file": (r.get("archive_file") or "").strip(),
                "game_date_et": gd,
                "away_norm": away_norm,
                "home_norm": home_norm,
                "source_game_uuid": (r.get("game_id") or "").strip(),
                "nflverse_game_id": (sched or {}).get("game_id", ""),
                "season": (sched or {}).get("season", ""),
                "week": (sched or {}).get("week", ""),
                "game_type": (sched or {}).get("game_type", ""),
                "spread_line": (sched or {}).get("spread_line", ""),
                "total_line": (sched or {}).get("total_line", ""),
                "timestamps": (r.get("timestamps") or "").strip(),
                "11_per_side": (r.get("11_per_side") or "").strip(),
                "11_per_side_pct": (r.get("11_per_side_pct") or "").strip(),
                "median_gap_ms": (r.get("median_gap_ms") or "").strip(),
                "largest_gap_seconds": (r.get("largest_gap_seconds") or "").strip(),
                "invalid_time_rows": (r.get("invalid_time_rows") or "").strip(),
                "status": (r.get("status") or "").strip(),
                "download_url": (r.get("download_url") or "").strip(),
                "rights_posture": RIGHTS_POSTURE,
            }
        )

    if joined_rows:
        fieldnames = list(joined_rows[0].keys())
        with out_csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(joined_rows)

    unique_game_uuids = {r["source_game_uuid"] for r in joined_rows if r["source_game_uuid"]}
    median_gaps = [float(r["median_gap_ms"]) for r in joined_rows if r["median_gap_ms"]]
    dominant_gap_ms = sorted(median_gaps)[len(median_gaps) // 2] if median_gaps else None

    summary: dict[str, Any] = {
        "schema": "gse_neilball_172_tracking_verification_v1",
        "verified_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_article": "https://www.neilball.org/p/free-nfl-player-tracking-data-for-172-games-including-two-super-bowls",
        "archive_collection_url": "https://archive.org/details/american-football-player-tracking-data",
        "index_csv_url": NEILBALL_INDEX_CSV_URL,
        "archive_title": md.get("title"),
        "archive_publicdate": md.get("publicdate"),
        "archive_licenseurl": license_url,
        "rights_posture": RIGHTS_POSTURE,
        "cleared_for_commercial_or_bulk_training": False,
        "rights_warning": "NO_BULK_DOWNLOAD_OR_COMMERCIAL_USE: Archive.org collection carries licenseurl=NONE_STATED and unverified uploader provenance; keep cleared:false in source-router.ts pending legal/terms clearance.",
        "archive_7z_file_count": len(seven_z_files),
        "archive_7z_total_bytes": total_seven_z_bytes,
        "archive_7z_total_gb": round(total_seven_z_bytes / (1024**3), 3),
        "index_row_count": len(joined_rows),
        "unique_source_game_count": len(unique_game_uuids),
        "matched_nflverse_games": matched_count,
        "playoff_games_matched": playoff_count,
        "teams_covered_count": len(teams_seen),
        "seasons_covered": sorted(s for s in seasons_seen if s),
        "median_gap_ms": dominant_gap_ms,
        "sampling_hz_estimate": round(1000.0 / dominant_gap_ms, 2) if dominant_gap_ms else None,
        "date_range_et": [
            min((r["game_date_et"] for r in joined_rows if r["game_date_et"]), default=""),
            max((r["game_date_et"] for r in joined_rows if r["game_date_et"]), default=""),
        ],
        "unmatched_rows": unmatched,
        "out_csv_path": str(out_csv_path),
    }

    with out_summary_json_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary
