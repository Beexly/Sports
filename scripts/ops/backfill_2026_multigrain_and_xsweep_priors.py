#!/usr/bin/env python3
"""Backfill 2026 NFL multi-grain (snap -> play -> game) priors & X-sweep profiles across all 32 teams.

Strict chronological ordering:
  1. Weeks 1-10 PBP + FTN charting (`pbp_2026_w1_w10.parquet` + `ftn_charting_2026_w1_w10.parquet`)
  2. Completed Week 11 & Week 12 live ESPN /summary drives via `run_post_window_settlement_and_autopsy`
  3. Trainer feed emitted into `brain/feeds/2026-11-28/full_32team_multigrain_ftn_xsweep_2026.jsonl`
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.engine.continuous_multigrain_learning_loop import (
    DEFAULT_MULTIGRAIN_PRIORS_PATH,
    DEFAULT_XSWEEP_REFEREE_PROFILES_PATH,
    grade_nflverse_pbp_and_ftn_2026_chronologically,
)
from scripts.ops.run_post_window_settlement_and_autopsy import (
    run_post_window_settlement_and_autopsy,
)


def run_full_32team_backfill(
    *,
    repo_root: Path = REPO_ROOT,
    date_str: str = "2026-11-28",
    reset: bool = True,
) -> Dict[str, Any]:
    pbp_p = repo_root / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
    ftn_p = repo_root / "data" / "nflverse" / "ftn_charting_2026_w1_w10.parquet"
    off_p = repo_root / "data" / "nflverse" / "officials_through_2026_w10.parquet"
    sched_p = repo_root / "data" / "nflverse" / "schedules_2026.csv"
    priors_p = DEFAULT_MULTIGRAIN_PRIORS_PATH if repo_root == REPO_ROOT else (repo_root / "data" / "calibration" / "multigrain_snap_play_game_priors_2026.json")
    prof_p = DEFAULT_XSWEEP_REFEREE_PROFILES_PATH if repo_root == REPO_ROOT else (repo_root / "data" / "calibration" / "x_sweep_and_referee_team_profiles_2026.json")

    wf = grade_nflverse_pbp_and_ftn_2026_chronologically(
        pbp_p,
        ftn_p,
        priors_p,
        officials_path=off_p,
        schedules_path=sched_p,
        profiles_out_path=prof_p,
        reset_priors=reset,
    )

    # Re-apply Week 11 & Week 12 completed ESPN games on top of W1-10 priors chronologically
    w11_res = run_post_window_settlement_and_autopsy(
        season=2026, week=11, window="all", date_str=date_str, repo_root=repo_root,
        scoreboard_path=repo_root / "data" / "engine" / "espn_2026_week11_scoreboard.json",
        live_refresh=False, fetch_boxscore=True, sync_grading_corpus=True,
    )
    w12_res = run_post_window_settlement_and_autopsy(
        season=2026, week=12, window="all", date_str=date_str, repo_root=repo_root,
        scoreboard_path=repo_root / "data" / "engine" / "espn_2026_week12_scoreboard.json",
        live_refresh=False, fetch_boxscore=True, sync_grading_corpus=True,
    )

    priors_doc = json.loads(priors_p.read_text(encoding="utf-8"))
    prof_doc = json.loads(prof_p.read_text(encoding="utf-8"))

    feed_path = repo_root / "brain" / "feeds" / date_str / "full_32team_multigrain_ftn_xsweep_2026.jsonl"
    if "mind.jsonl" in str(feed_path).replace("\\", "/"):
        raise RuntimeError("Direct-to-mind doctrine: never write brain/mind.jsonl")
    feed_path.parent.mkdir(parents=True, exist_ok=True)
    with feed_path.open("w", encoding="utf-8") as fh:
        for tm in sorted((priors_doc.get("teams") or {}).keys()):
            post = priors_doc["teams"][tm]
            xprof = (prof_doc.get("teams") or {}).get(tm) or {}
            rec = {
                "schema": "gse-32team-multigrain-ftn-xsweep-v1",
                "team": tm,
                "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "multigrain_posterior": post,
                "x_sweep_and_ftn_profile": xprof,
                "trainer_prompt": (
                    f"Synthesize 2026 snap/play/game posterior and X-sweep/FTN profile for NFL team {tm}: "
                    f"snaps={post.get('snaps_graded')}, pass_rate_delta={post.get('pass_rate_delta')}, "
                    f"explosive_delta={post.get('explosive_delta')}, disruption_delta={post.get('disruption_delta')}, "
                    f"lev_epa={xprof.get('leverage_adjusted_non_garbage_epa')}."
                ),
                "trainer_completion": (
                    f"{tm} calibrated across {post.get('games')} games ({post.get('snaps_graded')} snaps), "
                    f"mean_snap_brier={post.get('mean_snap_playcall_brier')}, "
                    f"motion_rate={(xprof.get('ftn_charting') or {}).get('motion_rate')}."
                ),
            }
            fh.write(json.dumps(rec, separators=(",", ":")) + "\n")

    return {
        "status": "OK",
        "teams_count": len(priors_doc.get("teams") or {}),
        "total_games_graded": int(priors_doc.get("games_graded") or 0),
        "total_snaps_graded": int(priors_doc.get("total_snaps_graded") or 0),
        "walkforward_playcall_brier": wf["walkforward_playcall_brier"],
        "w11_completed": w11_res["completed_games_graded"],
        "w12_completed": w12_res["completed_games_graded"],
        "referees_count": int(prof_doc.get("referees_count") or 0),
        "feed_path": str(feed_path),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Backfill 32-team 2026 multigrain & X-sweep priors")
    ap.add_argument("--date", default="2026-11-28")
    ap.add_argument("--no-reset", action="store_true")
    args = ap.parse_args()
    out = run_full_32team_backfill(date_str=args.date, reset=not args.no_reset)
    print(json.dumps(out, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
