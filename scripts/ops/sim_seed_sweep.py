#!/usr/bin/env python3
"""Monte Carlo stability sweep: run the connected workflow across seeds.

Answers one question before a card is signed: is the projected total and the
per-player redistribution stable, or is it seed noise? Runs n seeds in one warm
process so the marginal cost is small.

Usage: python scripts/ops/sim_seed_sweep.py --away LV --home CLE --week 12 \
          --board data/engine/week12_lv_cle_dk_live_board.json --seeds 0,101,202
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for p in (str(REPO_ROOT), str(Path(__file__).resolve().parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")

from gse_env_loader import load_gse_env  # noqa: E402

load_gse_env(REPO_ROOT)

WATCH = ("Deshaun Watson", "Fernando Mendoza", "Dylan Sampson", "Ashton Jeanty",
         "Jerry Jeudy", "Quinshon Judkins", "Harold Fannin Jr.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--away", required=True)
    ap.add_argument("--home", required=True)
    ap.add_argument("--week", type=int, default=12)
    ap.add_argument("--board", default="")
    ap.add_argument("--seeds", default="0,101,202")
    ap.add_argument("--sims", type=int, default=10000)
    args = ap.parse_args()

    from scripts.ops.gse_connected_game_workflow import execute_connected_game_workflow

    seeds = [int(s) for s in args.seeds.split(",")]
    rows = []
    for seed in seeds:
        t0 = time.monotonic()
        b = execute_connected_game_workflow(
            away=args.away, home=args.home, week=args.week,
            pure_coach_first=True, n_sims=args.sims, seed_offset=seed,
            persist_outputs=False,
            **({"board_rel_path": args.board} if args.board else {}),
        )
        br = (b.get("stage2_jev_spine_and_10k_simulation") or {}).get("branch_a_tuten_out_primary") or {}
        ap_ = (b.get("stage3_4_conserved_post_sim_projections") or {}).get("athlete_post_sim_projections") or {}
        row = {
            "seed": seed,
            "secs": round(time.monotonic() - t0, 1),
            "away": (br.get("away_score") or {}).get("mean"),
            "home": (br.get("home_score") or {}).get("mean"),
            "total": (br.get("total_points") or {}).get("mean"),
            "p10": (br.get("total_points") or {}).get("p10"),
            "p90": (br.get("total_points") or {}).get("p90"),
            "players": {},
        }
        for nm in WATCH:
            pr = ((ap_.get(nm) or {}).get("projections") or {})
            row["players"][nm] = {
                s: round(float((pr.get(s) or {}).get("mean") or 0), 2)
                for s in ("carries", "rush_yds", "receptions", "rec_yds") if pr.get(s)
            }
        rows.append(row)
        print(f"[seed {seed}] {row['secs']}s away={row['away']} home={row['home']} total={row['total']} "
              f"p10={row['p10']} p90={row['p90']}", flush=True)

    totals = [r["total"] for r in rows if r["total"]]
    if totals:
        print(f"\n[TOTAL] mean={sum(totals)/len(totals):.2f} spread={max(totals)-min(totals):.2f} "
              f"min={min(totals)} max={max(totals)}")
    print("\n[PLAYERS] across seeds")
    for nm in WATCH:
        vals = [r["players"].get(nm) or {} for r in rows]
        for stat in ("carries", "rush_yds", "receptions", "rec_yds"):
            xs = [v.get(stat) for v in vals if v.get(stat) is not None]
            if len(xs) >= 2:
                print(f"  {nm:20s} {stat:10s} " + " ".join(f"{x:7.2f}" for x in xs) +
                      f"   spread={max(xs)-min(xs):.2f}")

    out = REPO_ROOT / "data" / "audits" / f"seed_sweep_{args.away}_{args.home}.json"
    out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"\n[seed-sweep] wrote {out.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
