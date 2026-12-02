"""Automated Week 13 all-14-games preflight weather & fail-closed environment generator.

Pulls all Week 13 NFL games from nflreadpy, fetches live zero-cost Open-Meteo forecasts
for outdoor/retractable venues using gse-ml-service open_meteo_stadium_ensemble, applies
zero-bookmaker physical deltas, and pins EVERY game to FAIL-CLOSED PASS until live pregame
odds & official injury reports arrive.
"""

from __future__ import annotations

from datetime import datetime
import json
import pathlib
import sys

import nflreadpy as nr

ML_SERVICE = pathlib.Path(r"C:\Users\Garrett\gse-ml-service")
if str(ML_SERVICE) not in sys.path:
    sys.path.insert(0, str(ML_SERVICE))

from app.weather.open_meteo_stadium_ensemble import fetch_open_meteo_stadium_ensemble

WT = pathlib.Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
OUT_JSON = WT / "data" / "engine" / "week13_all14_preflight_environment_2026_12_02.json"
OUT_MD = WT / "docs" / "ops" / "WEEK13_ALL14_PREFLIGHT_WEATHER_AND_ENVIRONMENT_2026-12-02.md"


def parse_kickoff_hour(gametime: str) -> int:
    try:
        return int(str(gametime).split(":")[0])
    except (ValueError, IndexError):
        return 13


def main() -> int:
    sched = nr.load_schedules([2026]).to_pandas()
    w13 = sched[sched["week"] == 13].sort_values(["gameday", "gametime", "game_id"])

    games_out: list[dict] = []
    for _, row in w13.iterrows():
        gid = str(row["game_id"])
        away = str(row["away_team"]).upper()
        home = str(row["home_team"]).upper()
        gameday = str(row["gameday"])
        gametime = str(row.get("gametime") or "13:00")
        hr_local = parse_kickoff_hour(gametime)
        wx = fetch_open_meteo_stadium_ensemble(home, gameday, kickoff_hour_local=hr_local)

        ens = wx.get("ensemble") or {}
        phys = wx.get("physics") or {
            "is_dome": wx.get("roof") == "dome",
            "pass_epa_delta": 0.0,
            "expected_total_points_delta": 0.0,
            "fg_make_prob_delta_over45": 0.0,
            "rush_proe_shift": 0.0,
            "bookmaker_features_count": 0,
        }
        games_out.append({
            "game_id": gid,
            "matchup": f"{away} @ {home}",
            "gameday": gameday,
            "weekday": str(row.get("weekday") or ""),
            "gametime_et": gametime,
            "stadium": wx.get("stadium") or str(row.get("stadium") or ""),
            "roof": wx.get("roof") or str(row.get("roof") or ""),
            "weather_status": wx.get("status"),
            "wind_mph": ens.get("wind_mph"),
            "gust_mph": ens.get("gust_mph"),
            "temp_f": ens.get("temp_f"),
            "precip_pct": ens.get("precip_pct"),
            "physics_delta": phys,
            "market_gate": {
                "decision": "PASS",
                "publishAllowed": False,
                "status": "UNPRICED_PENDING_LIVE_PREGAME_ODDS",
            },
        })

    payload = {
        "schema": "gse_week13_all14_preflight_v1",
        "generated_at_cst": datetime.now().strftime("%Y-%m-%d %H:%M:%S CST"),
        "game_count": len(games_out),
        "bookmaker_features_count": 0,
        "games": games_out,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="ascii")

    lines = [
        "# Week 13 All-14 Games Live Weather & Preflight Environment Brief (2026-12-02)",
        "",
        f"Generated: `{payload['generated_at_cst']}` | Games Scanned: **{len(games_out)}** | Gate State: **FAIL-CLOSED (`PASS` / Unpriced Pending Live Odds & Injury Report)**",
        "",
        "| Game ID | Matchup | Date / ET | Stadium | Roof | Wind p50/p90 (mph) | Temp p50 (F) | Tot Pt Delta | Status |",
        "|---|---|---|---|---|---:|---:|---:|---|",
    ]
    for g in games_out:
        w50 = (g["wind_mph"] or {}).get("p50", "-")
        w90 = (g["wind_mph"] or {}).get("p90", "-")
        t50 = (g["temp_f"] or {}).get("p50", "-")
        td = (g["physics_delta"] or {}).get("expected_total_points_delta", 0.0)
        lines.append(
            f"| `{g['game_id']}` | `{g['matchup']}` | {g['gameday']} {g['gametime_et']} | {g['stadium']} | {g['roof']} | {w50}/{w90} | {t50} | {td:+.2f} | `{g['weather_status']}` |"
        )
    lines.extend([
        "",
        "## Governance & Paywall Lock",
        "- All 14 Week 13 matchups remain fail-closed (`publishAllowed: false`, `decision: PASS`) until verified pre-kickoff injuries and live market prices clear all 5 engine stages.",
        "- All weather physics deltas derive strictly from stadium coordinates and free Open-Meteo ensembles (`bookmaker_features_count = 0`).",
        "",
    ])
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("".join(c if ord(c) < 128 else " " for c in "\n".join(lines)), encoding="ascii")
    print(f"WEEK13_PREFLIGHT_OK: games={len(games_out)} out={OUT_JSON.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
