#!/usr/bin/env python3
"""T-35min fresh re-execution of the connected 5-stage workflow for the late window.

Runs Stage 0 -> 1A -> 1B -> Stage 2 (JEV spine + 10,000 worlds) -> Stage 3/4 (Sinkhorn
conservation) -> Stage 5 (360 conjunction gate) for SEA@SF, LV@CLE, CAR@TB.

persist_outputs=False so the sealed dossiers that back the Merkle-committed card are
NOT overwritten. Raw bundles are written to data/audits/t35_late_window_rerun/.
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS = str(Path(__file__).resolve().parent)
for p in (str(REPO_ROOT), _OPS):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ["GSE_OPERATOR_APPROVED_SIM_WEEKS"] = "12"

from gse_env_loader import load_gse_env  # noqa: E402

load_gse_env(REPO_ROOT)

from scripts.ops.gse_connected_game_workflow import (  # noqa: E402
    execute_connected_game_workflow,
)

MATCHUPS = [("SEA", "SF"), ("LV", "CLE"), ("CAR", "TB")]
OUT_DIR = REPO_ROOT / "data" / "audits" / "t35_late_window_rerun"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def dig(obj, keys):
    cur = obj
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def summarize(bundle):
    s0 = bundle.get("stage0_roster_and_board_allowlist") or {}
    s1a = bundle.get("stage1a_coaching_mind_and_schemes") or {}
    s1b = bundle.get("stage1b_5367_equations_pre_sim_review") or {}
    s2 = bundle.get("stage2_jev_spine_and_10k_simulation") or {}
    s34 = bundle.get("stage3_4_conserved_post_sim_projections") or {}
    s5 = bundle.get("stage5_360_conjunction_gate") or {}
    br = s2.get("branch_a_tuten_out_primary") or {}
    return {
        "qb1": s0.get("confirmed_qb1"),
        "stage0_excluded_n": len(s0.get("excluded_players") or []),
        "stage0_allowed_n": len(s0.get("allowed_players") or []),
        "stage1a_keys": sorted(s1a.keys())[:20],
        "stage1b": {
            "equations_reviewed": s1b.get("equations_reviewed")
            or s1b.get("equations_reviewed_stage1b")
            or dig(s1b, ["summary", "equations_reviewed"]),
            "keys": sorted(s1b.keys())[:20],
        },
        "stage2": {
            "spine_final_score": br.get("final_score_spine") or dig(s2, ["final_score_spine"]),
            "snaps": br.get("total_snaps_simulated_with_jev") or s2.get("total_snaps_simulated_with_jev"),
            "n_sims": br.get("n_sims") or s2.get("n_sims"),
            "away_mean": dig(br, ["away_score", "mean"]),
            "home_mean": dig(br, ["home_score", "mean"]),
            "total_mean": dig(br, ["total_points", "mean"]),
            "total_p10": dig(br, ["total_points", "p10"]),
            "total_p50": dig(br, ["total_points", "p50"]),
            "total_p90": dig(br, ["total_points", "p90"]),
            "win_prob": br.get("win_probability") or br.get("home_win_prob"),
            "keys": sorted(s2.keys())[:20],
        },
        "stage3_4_keys": sorted(s34.keys())[:20],
        "stage5": {
            "game_line_evaluations": [
                {k: gl.get(k) for k in ("market", "line", "selection", "publishAllowed", "decision", "edge_vs_market", "ev_units", "gate_reason")}
                for gl in (s5.get("game_line_evaluations") or [])
            ],
            "player_prop_n": len(s5.get("player_prop_evaluations") or s5.get("prop_evaluations") or []),
            "keys": sorted(s5.keys())[:20],
        },
        "master_sha256": bundle.get("master_bundle_sha256"),
        "generated_at_utc": bundle.get("generated_at_utc"),
    }


def main():
    receipt = {
        "schema": "gse_t35_late_window_rerun_receipt_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "matchups": [],
    }
    for away, home in MATCHUPS:
        t0 = time.monotonic()
        tag = f"{away}_{home}"
        row = {"matchup": f"{away}@{home}"}
        try:
            bundle = execute_connected_game_workflow(
                away=away,
                home=home,
                week=12,
                pure_coach_first=True,
                n_sims=10000,
                persist_outputs=False,
            )
            (OUT_DIR / f"{tag}.json").write_text(json.dumps(bundle, default=str), encoding="utf-8")
            row.update(status="executed", **summarize(bundle))
        except Exception as exc:  # noqa: BLE001
            row.update(status="FAILED", error=f"{type(exc).__name__}: {exc}", tb=traceback.format_exc()[-1500:])
        row["elapsed_sec"] = round(time.monotonic() - t0, 2)
        receipt["matchups"].append(row)
        print(f"[T35] {json.dumps(row, default=str)[:1200]}", flush=True)
    (OUT_DIR / "receipt.json").write_text(json.dumps(receipt, indent=2, default=str), encoding="utf-8")
    print("T35_RERUN_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
