#!/usr/bin/env python3
"""
Build Live Snap-by-Snap JEV Spines for all 11 Week 12 Sunday/MNF Matchups.

Writes `data/engine/jev_full_game_spine_{away}_{home}_week12.json` in
`gse_jev_full_game_spine_v1` schema, hydrated with verified 2026-11-29
Stage-0 QB1s and real `~typesafe/jev-latest` Decisions API snap calls.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS = str(Path(__file__).resolve().parent)
if _OPS not in sys.path:
    sys.path.insert(0, _OPS)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from gse_env_loader import load_gse_env  # noqa: E402
import run_jev_full_game_spine as spine_runner  # noqa: E402
from enforce_stage0_roster_and_board_allowlist import (  # noqa: E402
    apply_stage0_qb1_live_starter_resolutions,
    require_week,
)
from scripts.ops.gse_coach_mind_simulator import verify_jev_spine_freshness_and_qb1  # noqa: E402

WEEK = 12
WEEK12_SUNDAY_MNF_MATCHUPS: list[tuple[str, str]] = [
    ("NO", "CIN"),
    ("NYG", "IND"),
    ("NYJ", "MIA"),
    ("ATL", "MIN"),
    ("TEN", "JAX"),
    ("BAL", "HOU"),
    ("NE", "LAC"),
    ("WAS", "ARI"),
    ("SEA", "SF"),
    ("LV", "CLE"),
    ("CAR", "TB"),
]


def _spine_path(away: str, home: str) -> Path:
    return (
        REPO_ROOT
        / "data"
        / "engine"
        / f"jev_full_game_spine_{away.lower()}_{home.lower()}_week{WEEK}.json"
    )


def _load_trends_teams() -> dict[str, Any]:
    path = spine_runner.trends_path_for_week(WEEK)
    payload = json.loads(path.read_text(encoding="utf-8"))
    teams = payload.get("teams")
    if not isinstance(teams, dict) or not teams:
        raise RuntimeError(f"Trends JSON missing teams map: {path}")
    return teams


def _is_fresh_existing(path: Path, away: str, home: str, away_qb1: str, home_qb1: str) -> bool:
    if not path.is_file():
        return False
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        updated = str(doc.get("updated_at") or "")
        if not updated.startswith("2026-11-29"):
            return False
        res = verify_jev_spine_freshness_and_qb1(
            spine_data=doc,
            expected_week=WEEK,
            expected_away_qb1=away_qb1,
            expected_home_qb1=home_qb1,
            strict=False,
        )
        return bool(res.get("valid", False))
    except Exception:
        return False


def _build_one(
    idx: int,
    away: str,
    home: str,
    trends_teams: dict[str, Any],
    confirmed_qb1: dict[str, str],
    *,
    force: bool = False,
) -> dict[str, Any]:
    out_path = _spine_path(away, home)
    away_qb1 = str(confirmed_qb1[away]).strip()
    home_qb1 = str(confirmed_qb1[home]).strip()

    if not force and _is_fresh_existing(out_path, away, home, away_qb1, home_qb1):
        return {
            "matchup": f"{away}@{home}",
            "status": "cached_fresh",
            "path": str(out_path.relative_to(REPO_ROOT)),
        }

    t0 = time.monotonic()
    spine_runner.SIM_WEEK = WEEK
    seed = 20261129 + idx * 101
    sim = spine_runner.simulate_full_game_with_jev(
        away,
        home,
        trends_teams,
        model="~typesafe/jev-latest",
        seed=seed,
    )
    now_iso = datetime.now(timezone.utc).isoformat()
    game_key = f"{away}@{home}"
    payload = {
        "schema": "gse_jev_full_game_spine_v1",
        "week": WEEK,
        "updated_at": now_iso,
        "generated_at_utc": now_iso,
        "total_games": 1,
        "away_qb1": away_qb1,
        "home_qb1": home_qb1,
        "confirmed_qb1": {away: away_qb1, home: home_qb1},
        "total_drives": int(sim.get("total_drives") or 0),
        "games": {game_key: sim},
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    freshness = verify_jev_spine_freshness_and_qb1(
        spine_data=payload,
        expected_week=WEEK,
        expected_away_qb1=away_qb1,
        expected_home_qb1=home_qb1,
        strict=True,
    )
    elapsed = round(time.monotonic() - t0, 2)
    return {
        "matchup": game_key,
        "status": "built",
        "path": str(out_path.relative_to(REPO_ROOT)),
        "snaps": sim.get("total_snaps_simulated_with_jev"),
        "final_score_spine": sim.get("final_score_spine"),
        "cost_usd": (sim.get("usage") or {}).get("total_cost_usd"),
        "wall_clock_sec": elapsed,
        "valid": freshness.get("valid", True),
        "age_hours": freshness.get("age_hours"),
    }


def main() -> None:
    os.environ.setdefault("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")
    load_gse_env(REPO_ROOT)

    parser = argparse.ArgumentParser(description="Build 11 Week 12 Sunday/MNF live JEV spines.")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--games", nargs="*", help="Optional subset like NO@CIN LV@CLE")
    args = parser.parse_args()

    stage0 = apply_stage0_qb1_live_starter_resolutions(require_week(WEEK), WEEK)
    confirmed_qb1 = dict(stage0["confirmed_qb1"])
    trends_teams = _load_trends_teams()

    targets = WEEK12_SUNDAY_MNF_MATCHUPS
    if args.games:
        want = {g.upper().replace(" ", "") for g in args.games}
        targets = [m for m in WEEK12_SUNDAY_MNF_MATCHUPS if f"{m[0]}@{m[1]}" in want]

    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {
            pool.submit(_build_one, i, aw, hm, trends_teams, confirmed_qb1, force=args.force): f"{aw}@{hm}"
            for i, (aw, hm) in enumerate(targets)
        }
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            print(json.dumps(res), flush=True)

    summary = {
        "schema": "w12_sunday_jev_spine_batch_summary_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_games": len(results),
        "results": sorted(results, key=lambda r: r["matchup"]),
    }
    print("BATCH_COMPLETE:", json.dumps({"total": len(results), "built": sum(1 for r in results if r["status"] == "built")}))


if __name__ == "__main__":
    main()
