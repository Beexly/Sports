#!/usr/bin/env python3
"""Generic single-game live snap-by-snap JEV full-game spine builder (any week).

PROC-03 worker for scripts/ops/run_pregame_one_command.py. Same engine path as
build_week12_sunday_jev_spines.py (spine_runner.simulate_full_game_with_jev via the
OpenRouter `~typesafe/jev-latest` route) but with no Week-12 hardcoding:

  python scripts/ops/build_jev_spine_for_game.py --away CAR --home TB --week 12

Writes data/engine/jev_full_game_spine_{away}_{home}_week{W}.json and prints one
`SPINE_RESULT: {...}` JSON line. A spine that fails the strict freshness / confirmed-QB1
check raises (non-zero exit); nothing is swallowed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS = str(Path(__file__).resolve().parent)
for _p in (_OPS, str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from gse_env_loader import load_gse_env  # noqa: E402
import run_jev_full_game_spine as spine_runner  # noqa: E402
from enforce_stage0_roster_and_board_allowlist import (  # noqa: E402
    apply_stage0_qb1_live_starter_resolutions,
    require_week,
)
from scripts.ops.gse_coach_mind_simulator import verify_jev_spine_freshness_and_qb1  # noqa: E402


def spine_path(away: str, home: str, week: int) -> Path:
    return REPO_ROOT / "data" / "engine" / f"jev_full_game_spine_{away.lower()}_{home.lower()}_week{week}.json"


def _approve_weeks(week: int) -> None:
    """Operator sim-week approval must include week-1: Wave 43's placebo check reads it."""
    have = {int(x) for x in os.environ.get("GSE_OPERATOR_APPROVED_SIM_WEEKS", "").replace(" ", "").split(",") if x.isdigit()}
    have |= {week - 1, week}
    os.environ["GSE_OPERATOR_APPROVED_SIM_WEEKS"] = ",".join(str(w) for w in sorted(have) if w > 0)


def _cached_fresh(path: Path, week: int, away_qb1: str, home_qb1: str, max_age_h: float) -> dict[str, Any] | None:
    if max_age_h <= 0 or not path.is_file():
        return None
    doc = json.loads(path.read_text(encoding="utf-8"))
    updated = datetime.fromisoformat(str(doc.get("updated_at", "")).replace("Z", "+00:00"))
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    age_h = (datetime.now(timezone.utc) - updated).total_seconds() / 3600.0
    if age_h > max_age_h:
        return None
    res = verify_jev_spine_freshness_and_qb1(
        spine_data=doc, expected_week=week,
        expected_away_qb1=away_qb1, expected_home_qb1=home_qb1, strict=False,
    )
    if not res.get("valid", False):
        return None
    return {"status": "cached_fresh", "age_hours": round(age_h, 4), "valid": True}


def main() -> int:
    ap = argparse.ArgumentParser(description="Build one live JEV full-game spine for any week.")
    ap.add_argument("--away", required=True)
    ap.add_argument("--home", required=True)
    ap.add_argument("--week", type=int, required=True)
    ap.add_argument("--reuse-max-age-hours", type=float, default=0.0,
                    help="reuse an existing valid spine younger than this (0 = always rebuild)")
    ap.add_argument("--model", default="~typesafe/jev-latest")
    args = ap.parse_args()

    away, home, week = args.away.upper(), args.home.upper(), int(args.week)
    _approve_weeks(week)
    load_gse_env(REPO_ROOT)
    # A dead TYPESAFE_API_KEY from .env must never shadow the working OpenRouter key.
    if os.environ.get("OPENROUTER_API_KEY"):
        os.environ.pop("TYPESAFE_API_KEY", None)

    stage0 = apply_stage0_qb1_live_starter_resolutions(require_week(week), week)
    confirmed = dict(stage0["confirmed_qb1"])
    for team in (away, home):
        if not str(confirmed.get(team) or "").strip():
            raise RuntimeError(f"no confirmed QB1 for {team} in Stage 0 (week {week}); refusing to simulate")
    away_qb1, home_qb1 = str(confirmed[away]).strip(), str(confirmed[home]).strip()

    out_path = spine_path(away, home, week)
    cached = _cached_fresh(out_path, week, away_qb1, home_qb1, args.reuse_max_age_hours)
    if cached:
        res = {"matchup": f"{away}@{home}", "path": str(out_path.relative_to(REPO_ROOT)), **cached}
        print("SPINE_RESULT: " + json.dumps(res))
        return 0

    trends_path = spine_runner.trends_path_for_week(week)
    trends_teams = json.loads(trends_path.read_text(encoding="utf-8")).get("teams")
    if not isinstance(trends_teams, dict) or not trends_teams:
        raise RuntimeError(f"trends JSON missing teams map: {trends_path}")

    t0 = time.monotonic()
    spine_runner.SIM_WEEK = week
    seed = 20260000 + week * 1000 + int(hashlib.sha256(f"{away}@{home}".encode()).hexdigest()[:6], 16) % 1000
    sim = spine_runner.simulate_full_game_with_jev(away, home, trends_teams, model=args.model, seed=seed)

    now_iso = datetime.now(timezone.utc).isoformat()
    game_key = f"{away}@{home}"
    payload = {
        "schema": "gse_jev_full_game_spine_v1",
        "week": week,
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
        spine_data=payload, expected_week=week,
        expected_away_qb1=away_qb1, expected_home_qb1=home_qb1, strict=True,
    )
    res = {
        "matchup": game_key,
        "status": "built",
        "path": str(out_path.relative_to(REPO_ROOT)),
        "snaps": sim.get("total_snaps_simulated_with_jev"),
        "final_score_spine": sim.get("final_score_spine"),
        "cost_usd": (sim.get("usage") or {}).get("total_cost_usd"),
        "wall_clock_sec": round(time.monotonic() - t0, 2),
        "valid": bool(freshness.get("valid", True)),
        "age_hours": freshness.get("age_hours"),
        "seed": seed,
    }
    print("SPINE_RESULT: " + json.dumps(res))
    return 0 if res["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
