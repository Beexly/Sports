#!/usr/bin/env python3
"""Run the full connected workflow for one game with an explicit board.

Prints every game-line evaluation (not just the cleared ones), the priced props
with calibrated probabilities, and writes the raw bundle for audit.

Usage:
  python scripts/ops/run_game_full_workflow.py --away LV --home CLE --week 12 \
      --board data/engine/week12_lv_cle_dk_full_board_2026_11_06_pinnacle_merged.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for p in (str(REPO_ROOT), str(Path(__file__).resolve().parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")

from gse_env_loader import load_gse_env  # noqa: E402

load_gse_env(REPO_ROOT)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--away", required=True)
    ap.add_argument("--home", required=True)
    ap.add_argument("--week", type=int, default=12)
    ap.add_argument("--board", default="")
    ap.add_argument("--sims", type=int, default=10000)
    args = ap.parse_args()

    from scripts.ops.gse_connected_game_workflow import execute_connected_game_workflow

    t0 = time.monotonic()
    bundle = execute_connected_game_workflow(
        away=args.away,
        home=args.home,
        week=args.week,
        pure_coach_first=True,
        n_sims=args.sims,
        persist_outputs=False,
        **({"board_rel_path": args.board} if args.board else {}),
    )
    elapsed = round(time.monotonic() - t0, 1)
    tag = f"{args.away}_{args.home}"
    out_dir = REPO_ROOT / "data" / "audits" / "full_workflow"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{tag}_w{args.week}_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M')}.json"
    out.write_text(json.dumps(bundle, default=str), encoding="utf-8")

    s2 = bundle.get("stage2_jev_spine_and_10k_simulation") or {}
    s5 = bundle.get("stage5_360_conjunction_gate") or {}
    br = s2.get("branch_a_tuten_out_primary") or {}
    spine = s2.get("jev_full_game_spine") or {}

    print(f"[FULL] {tag} elapsed={elapsed}s engine={(bundle.get('execution_receipt') or {}).get('engine_version')}")
    print(f"[FULL] spine {spine.get('spine_file')} freshness={(spine.get('freshness_verification') or {}).get('reason')} "
          f"snaps={spine.get('total_snaps_ingested')} drives={spine.get('total_drives')}")
    print(f"[FULL] sim away={br.get('away_score', {}).get('mean')} home={br.get('home_score', {}).get('mean')} "
          f"total={br.get('total_points', {}).get('mean')} p10={br.get('total_points', {}).get('p10')} "
          f"p50={br.get('total_points', {}).get('p50')} p90={br.get('total_points', {}).get('p90')}")
    print(f"[FULL] circuit={s5.get('circuit_breaker_status')} publishAllowed={s5.get('publishAllowed')}")

    print("\n[FULL] GAME LINES (all evaluations)")
    for g in s5.get("game_line_evaluations") or []:
        cal = g.get("stage4_calibration") or {}
        print(f"  {str(g.get('selection')):16s} odds={str(g.get('american_odds')):>5} p={g.get('post_sim_prob')} "
              f"mkt={g.get('market_prob_devig')} edge={g.get('net_edge')} conf={g.get('confidence_score')} "
              f"pub={g.get('publishAllowed')} skill_gate={cal.get('skill_gate_passed')} :: {str(g.get('gate_reason'))[:70]}")

    props = s5.get("core_prop_evaluations") or []
    pub = [p for p in props if p.get("publishAllowed")]
    print(f"\n[FULL] PROPS evaluated={len(props)} publishable={len(pub)}")
    for p in pub:
        print(f"  PUBLISH {p['athlete']:20s} {str(p['market'])[:30]:30s} {p['line']:>6} {p['model_lean']:5s} "
              f"p={p['win_prob_on_lean']:.3f} conf={p['confidence_score']} k={p.get('recommended_kelly_units')}")
    top = sorted([p for p in props if p.get("win_prob_on_lean")],
                 key=lambda r: -float(r["win_prob_on_lean"]))[:12]
    print("\n[FULL] TOP PROP PROBABILITIES (calibrated)")
    for p in top:
        print(f"  {p['athlete'][:20]:20s} {str(p['market'])[:30]:30s} {str(p.get('line')):>6} {p['model_lean']:5s} "
              f"p={p['win_prob_on_lean']:.3f} mean={p.get('post_sim_mean')} std={p.get('post_sim_std')} "
              f"priced={p.get('has_two_sided_price')} :: {str(p.get('gate_reason'))[:44]}")
    print(f"\n[FULL] bundle -> {out.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
