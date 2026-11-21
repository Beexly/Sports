#!/usr/bin/env python3
"""
Extract & deduplicate Pro-Football-Reference 2026 `.xls` (HTML table) exports
from Downloads into clean UTF-8 CSVs under `data/engine/sources/`.

Strictly Two-Host portable: resolves `--downloads-dir` or `$GSE_DOWNLOADS_DIR` or
`Path.home() / "Downloads"` with zero hardcoded user paths. Normalizes team codes
to the canonical 32 NFL abbreviations (`LA -> LAR`, `LVR -> LV`, `GNB -> GB`,
`KAN -> KC`, `NWE -> NE`, `NOR -> NO`, `SFO -> SF`, `TAM -> TB`, `ARZ -> ARI`,
`BLT -> BAL`, `CLV -> CLE`, `HST -> HOU`, `WSH -> WAS`, `JAC -> JAX`).

NOTE: Season-to-date 2026 PFR tables must ONLY enter week >= 11 causal gates via
`causal_eligible = (target_week >= 11)` — never Weeks 1..10 walk-forward folds.
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "data" / "engine" / "sources"

TEAM_CANON: Dict[str, str] = {
    "ARI": "ARI", "ARZ": "ARI", "Arizona Cardinals": "ARI",
    "ATL": "ATL", "Atlanta Falcons": "ATL",
    "BAL": "BAL", "BLT": "BAL", "Baltimore Ravens": "BAL",
    "BUF": "BUF", "Buffalo Bills": "BUF",
    "CAR": "CAR", "Carolina Panthers": "CAR",
    "CHI": "CHI", "Chicago Bears": "CHI",
    "CIN": "CIN", "Cincinnati Bengals": "CIN",
    "CLE": "CLE", "CLV": "CLE", "Cleveland Browns": "CLE",
    "DAL": "DAL", "Dallas Cowboys": "DAL",
    "DEN": "DEN", "Denver Broncos": "DEN",
    "DET": "DET", "Detroit Lions": "DET",
    "GB": "GB", "GNB": "GB", "Green Bay Packers": "GB",
    "HOU": "HOU", "HST": "HOU", "Houston Texans": "HOU",
    "IND": "IND", "Indianapolis Colts": "IND",
    "JAX": "JAX", "JAC": "JAX", "Jacksonville Jaguars": "JAX",
    "KC": "KC", "KAN": "KC", "Kansas City Chiefs": "KC",
    "LA": "LAR", "LAR": "LAR", "RAM": "LAR", "Los Angeles Rams": "LAR",
    "LAC": "LAC", "SDG": "LAC", "Los Angeles Chargers": "LAC",
    "LV": "LV", "LVR": "LV", "OAK": "LV", "Las Vegas Raiders": "LV",
    "MIA": "MIA", "Miami Dolphins": "MIA",
    "MIN": "MIN", "Minnesota Vikings": "MIN",
    "NE": "NE", "NWE": "NE", "New England Patriots": "NE",
    "NO": "NO", "NOR": "NO", "New Orleans Saints": "NO",
    "NYG": "NYG", "New York Giants": "NYG",
    "NYJ": "NYJ", "New York Jets": "NYJ",
    "PHI": "PHI", "Philadelphia Eagles": "PHI",
    "PIT": "PIT", "Pittsburgh Steelers": "PIT",
    "SEA": "SEA", "Seattle Seahawks": "SEA",
    "SF": "SF", "SFO": "SF", "San Francisco 49ers": "SF",
    "TB": "TB", "TAM": "TB", "Tampa Bay Buccaneers": "TB",
    "TEN": "TEN", "Tennessee Titans": "TEN",
    "WAS": "WAS", "WSH": "WAS", "Washington Commanders": "WAS",
}

NON_TEAM_MARKERS = {"", "Tm", "Team", "Avg Team", "League Total", "Avg/TmG", "2TM", "3TM"}


def _default_downloads_dir() -> Path:
    env_dir = os.environ.get("GSE_DOWNLOADS_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser()
    return Path.home() / "Downloads"


def _canon_team(raw: str) -> str:
    txt = str(raw or "").strip()
    return TEAM_CANON.get(txt, TEAM_CANON.get(txt.upper(), txt.upper()))


def parse_pfr_html_table(xls_path: Path) -> Tuple[List[str], List[Dict[str, str]]]:
    """Parse one PFR HTML-table `.xls` export into deduplicated `(columns, rows)`."""
    raw = xls_path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(raw, "html.parser")
    table = soup.find("table")
    if table is None:
        raise ValueError(f"No <table> found in {xls_path}")

    header_cols: List[str] = []
    parsed_rows: List[Dict[str, str]] = []

    for tr in table.find_all("tr"):
        cls = " ".join(tr.get("class") or [])
        if "over_header" in cls:
            continue
        cells = tr.find_all(["th", "td"])
        if not cells:
            continue
        stats = [c.get("data-stat") or "" for c in cells]
        texts = [c.get_text(" ", strip=True) for c in cells]

        # Skip repeated column-header rows or group-header banners
        if texts[0] in ("Rk", "Player", "Tm", "") and ("name_display" in stats or "team" in stats or "player" in stats):
            if not header_cols and any(s in stats for s in ("name_display", "team", "player")):
                seen: Dict[str, int] = {}
                for idx, st in enumerate(stats):
                    base = st or f"col_{idx}"
                    n = seen.get(base, 0)
                    seen[base] = n + 1
                    header_cols.append(base if n == 0 else f"{base}_{n}")
            continue

        if not header_cols:
            continue
        if len(texts) != len(header_cols):
            continue
        if texts[0] in ("Rk", "Player", "Tm") or texts[1] in ("Player", "Tm", "Avg Team", "League Total", "Avg/TmG"):
            continue
        if any(t in ("League Total", "Avg Team", "Avg/TmG") for t in texts[:3]):
            continue

        row: Dict[str, str] = {}
        for col, val in zip(header_cols, texts):
            clean = val.strip().rstrip("*+") if col in ("name_display", "player") else val.strip()
            if col in ("team", "team_name_abbr") and clean not in NON_TEAM_MARKERS:
                clean = _canon_team(clean)
            row[col] = clean
        if any(row.values()):
            parsed_rows.append(row)

    return header_cols, parsed_rows


def _write_csv(path: Path, cols: Sequence[str], rows: Sequence[Dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(cols), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return len(rows)


def extract_all(downloads_dir: Path | None = None, out_dir: Path = OUT_DIR) -> Dict[str, int]:
    """Extract canonical deduplicated PFR 2026 CSVs from Downloads `.xls` files."""
    dl = downloads_dir or _default_downloads_dir()
    counts: Dict[str, int] = {}

    single_targets = {
        "pfr_2026_player_defense_coverage_rush_tackles.csv": "sportsref_download (38).xls",
        "pfr_2026_player_penalties.csv": "sportsref_download (35).xls",
        "pfr_2026_player_receiving_advanced.csv": "sportsref_download (28).xls",
        "pfr_2026_player_rushing_advanced.csv": "sportsref_download (25).xls",
        "pfr_2026_qb_passing_advanced.csv": "sportsref_download (23).xls",
    }
    for out_name, src_name in single_targets.items():
        cols, rows = parse_pfr_html_table(dl / src_name)
        counts[out_name] = _write_csv(out_dir / out_name, cols, rows)

    # Merge team-level RPO / Play-Action (34) + Punt / Kick Returns (8) on canonical `team`
    cols_rpo, rows_rpo = parse_pfr_html_table(dl / "sportsref_download (34).xls")
    cols_ret, rows_ret = parse_pfr_html_table(dl / "sportsref_download (8).xls")
    ret_by_tm = {r["team"]: r for r in rows_ret if r.get("team") in set(TEAM_CANON.values())}

    merged_cols = list(dict.fromkeys(list(cols_rpo) + [c for c in cols_ret if c not in ("ranker", "team", "g")]))
    merged_rows: List[Dict[str, Any]] = []
    for r in rows_rpo:
        tm = r.get("team", "")
        if tm not in set(TEAM_CANON.values()):
            continue
        combined = dict(r)
        if tm in ret_by_tm:
            for c in cols_ret:
                if c not in ("ranker", "team", "g"):
                    combined[c] = ret_by_tm[tm].get(c, "")
        merged_rows.append(combined)

    counts["pfr_2026_team_rpo_play_action_and_returns.csv"] = _write_csv(
        out_dir / "pfr_2026_team_rpo_play_action_and_returns.csv",
        merged_cols,
        merged_rows,
    )
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--downloads-dir", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    counts = extract_all(downloads_dir=args.downloads_dir, out_dir=args.out_dir)
    for k, v in counts.items():
        print(f"EXTRACTED {k}: rows={v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
