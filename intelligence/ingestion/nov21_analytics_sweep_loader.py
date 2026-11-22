"""Loader & normalizer for the 2026-11-21 morning analytics sweep CSV tables."""

from __future__ import annotations

import csv
import pathlib
from typing import Any

TEAM_NAME_TO_ABBR = {
    "cardinals": "ARI", "falcons": "ATL", "ravens": "BAL", "bills": "BUF",
    "panthers": "CAR", "bears": "CHI", "bengals": "CIN", "browns": "CLE",
    "cowboys": "DAL", "broncos": "DEN", "lions": "DET", "packers": "GB",
    "texans": "HOU", "colts": "IND", "jaguars": "JAX", "chiefs": "KC",
    "raiders": "LV", "chargers": "LAC", "rams": "LAR", "dolphins": "MIA",
    "vikings": "MIN", "patriots": "NE", "saints": "NO", "giants": "NYG",
    "jets": "NYJ", "eagles": "PHI", "steelers": "PIT", "49ers": "SF",
    "seahawks": "SEA", "buccaneers": "TB", "titans": "TEN", "commanders": "WAS",
}


def _norm_name(name: str) -> str:
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())


def load_nov21_analytics_sweep(repo_root: pathlib.Path) -> dict[str, Any]:
    tables_dir = repo_root / "docs" / "research" / "2026-11-21" / "full-tables"
    if not tables_dir.exists():
        return {"loaded": False, "tables_count": 0, "players": {}, "teams": {}, "raw_tables": {}}

    players: dict[str, dict[str, Any]] = {}
    teams: dict[str, dict[str, Any]] = {}
    raw_tables: dict[str, list[dict[str, str]]] = {}

    def ensure_player(name: str) -> dict[str, Any]:
        key = _norm_name(name)
        if key not in players:
            players[key] = {"display_name": name}
        return players[key]

    for csv_path in sorted(tables_dir.glob("*.csv")):
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        raw_tables[csv_path.name] = rows
        fn = csv_path.name

        for row in rows:
            pname = (row.get("player") or row.get("qb") or "").strip()
            tname = (row.get("team") or "").strip()
            t_abbr = TEAM_NAME_TO_ABBR.get(tname.lower(), tname.upper() if len(tname) <= 3 else "")

            if "hawkblogger-badass-rating" in fn and pname:
                p = ensure_player(pname)
                p["badass_rating"] = float(row["badass_rating"])
                p["yards_after_contact"] = float(row["yards_after_contact"])
                p["yards_before_contact"] = float(row["yards_before_contact"])
                p["missed_tackles_per_10_carries"] = float(row["missed_tackles_per_10_carries"])
                p["yards_per_carry"] = float(row["yards_per_carry"])
            elif "sumersports-edge-expected-sacks" in fn and pname:
                p = ensure_player(pname)
                p["edge_expected_sacks_per_100"] = float(row["expected_sacks_per_100"])
                p["edge_actual_sacks_per_100"] = float(row["actual_sacks_per_100"])
                p["edge_pressure_rate_pct"] = float(row["pressure_rate_pct"])
            elif "sumersports-interior-expected-sacks" in fn and pname:
                p = ensure_player(pname)
                p["idl_expected_sacks_per_100"] = float(row["expected_sacks_per_100"])
                p["idl_actual_sacks_per_100"] = float(row["actual_sacks_per_100"])
                p["idl_pressure_rate_pct"] = float(row["pressure_rate_pct"])
            elif "sumersports-qb-sacks-per-pressure-vs-expected" in fn and pname:
                p = ensure_player(pname)
                p["sacks_per_pressure_vs_expected_pp"] = float(row["sacks_per_pressure_vs_expected_pp"])
            elif "sfdata9ers-accuracy-under-pressure" in fn and pname:
                p = ensure_player(pname)
                p["accuracy_under_pressure_pct"] = float(row["accuracy_pct"])
            elif "sfdata9ers-ball-placement-without-pressure" in fn and pname:
                p = ensure_player(pname)
                p["on_target_clean_pct"] = float(row["on_target_highly_accurate_pct"])
                p["clean_adot"] = float(row["adot"])
            elif "gridironinfo-qb-aggressiveness" in fn and pname:
                p = ensure_player(pname)
                p["qb_aggressiveness_pct"] = float(row["aggressiveness_pct"])
            elif "roundtablesn-turnover-worthy-throw-rate" in fn and pname:
                p = ensure_player(pname)
                p["turnover_worthy_throw_rate_pct"] = float(row["turnover_worthy_throw_rate_pct"])
            elif "pff-highest-route-separation-rates" in fn and pname:
                p = ensure_player(pname)
                p["route_separation_rate_pct"] = float(row["route_separation_rate_pct"])
            elif "fantasyptsdata-separation-win-rate" in fn and pname:
                p = ensure_player(pname)
                p["separation_win_rate_pct"] = float(row["separation_win_rate_pct"])
            elif "pff-most-contested-catches" in fn and pname:
                p = ensure_player(pname)
                p["contested_catches"] = int(float(row["contested_catches"]))
            elif "pff-fewest-yards-per-rec-allowed-cb" in fn and pname:
                p = ensure_player(pname)
                p["cb_yards_per_rec_allowed"] = float(row["yards_per_rec_allowed"])
                if t_abbr:
                    teams.setdefault(t_abbr, {}).setdefault("elite_cb_ypr_allowed", []).append(
                        {"player": pname, "ypr_allowed": float(row["yards_per_rec_allowed"])}
                    )
            elif "dynatyzeff-" in fn and "playoff-sos" in fn and t_abbr:
                pos_key = fn.split("-")[1]  # qb/rb/wr/te
                teams.setdefault(t_abbr, {})[f"playoff_sos_{pos_key}_rank"] = float(row["avg_opponent_rank"])

    return {
        "loaded": True,
        "tables_count": len(raw_tables),
        "players_indexed": len(players),
        "teams_indexed": len(teams),
        "players": players,
        "teams": teams,
        "table_files": sorted(raw_tables.keys()),
    }


def lookup_player_sweep(sweep: dict[str, Any], player_name: str) -> dict[str, Any]:
    players = sweep.get("players") or {}
    merged: dict[str, Any] = {}
    parts = [p for p in (player_name or "").replace(".", " ").split() if p]
    if len(parts) >= 2:
        init_last = _norm_name(parts[0][0] + parts[-1])
        if init_last in players:
            merged.update(players[init_last])
    k = _norm_name(player_name)
    if k in players:
        merged.update(players[k])
    return merged
