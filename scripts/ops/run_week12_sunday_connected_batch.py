#!/usr/bin/env python3
"""
Execute Full Connected 5-Stage Workflow (10,000-World Sinkhorn + Coach-First + Live Weather/Refs)
for all 11 Week 12 Sunday/MNF Matchups sequentially inside one warm process.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
_OPS = str(Path(__file__).resolve().parent)
if _OPS not in sys.path:
    sys.path.insert(0, _OPS)

from gse_env_loader import load_gse_env  # noqa: E402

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


def main() -> None:
    os.environ["GSE_OPERATOR_APPROVED_SIM_WEEKS"] = "12"
    load_gse_env(REPO_ROOT)
    from scripts.ops.gse_connected_game_workflow import (
        execute_connected_game_workflow,
        render_connected_master_call_sheet_markdown,
    )

    out_dir = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-29"
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    t_all = time.monotonic()

    for idx, (away, home) in enumerate(WEEK12_SUNDAY_MNF_MATCHUPS, start=1):
        t0 = time.monotonic()
        md_path = out_dir / f"WEEK12-SUNDAY-{away}-AT-{home}-DOSSIER-2026-11-29.md"
        dossier_rel = f"data/engine/connected_workflow_dossier_{away.lower()}_{home.lower()}_week12.json"
        dossier_abs = REPO_ROOT / dossier_rel
        cached_bundle = None
        if dossier_abs.is_file() and md_path.is_file():
            try:
                _cand = json.loads(dossier_abs.read_text(encoding="utf-8"))
                _gen = str(_cand.get("generated_at_utc") or "")
                if _gen >= "2026-11-29T15:10:30" and _cand.get("master_bundle_sha256"):
                    cached_bundle = _cand
            except Exception:
                cached_bundle = None
        if cached_bundle is not None:
            bundle = cached_bundle
            status_tag = "cached_fresh"
        else:
            bundle = execute_connected_game_workflow(
                away=away,
                home=home,
                week=12,
                pure_coach_first=True,
                n_sims=10000,
            )
            s0 = bundle.get("stage0_roster_and_board_allowlist") or {}
            s1a = bundle.get("stage1a_coaching_mind_and_schemes") or {}
            s1b = bundle.get("stage1b_5367_equations_pre_sim_review") or {}
            s2_top = bundle.get("stage2_jev_spine_and_10k_simulation") or {}
            s3_4 = bundle.get("stage3_4_conserved_post_sim_projections") or {}
            s5 = bundle.get("stage5_360_conjunction_gate") or {}
            md_text = render_connected_master_call_sheet_markdown(s0, s1a, s1b, s2_top, s3_4, s5)
            md_path.write_text(md_text, encoding="utf-8")
            status_tag = "executed"
        s0 = bundle.get("stage0_roster_and_board_allowlist") or {}
        s2_top = bundle.get("stage2_jev_spine_and_10k_simulation") or {}
        s5 = bundle.get("stage5_360_conjunction_gate") or {}
        s2 = s2_top.get("branch_a_tuten_out_primary") or {}
        elapsed = round(time.monotonic() - t0, 2)
        row = {
            "idx": idx,
            "status": status_tag,
            "matchup": f"{away}@{home}",
            "away_qb1": (s0.get("confirmed_qb1") or {}).get(away),
            "home_qb1": (s0.get("confirmed_qb1") or {}).get(home),
            "away_mean": round(float((s2.get("away_score") or {}).get("mean", 0.0)), 2),
            "home_mean": round(float((s2.get("home_score") or {}).get("mean", 0.0)), 2),
            "total_mean": round(float((s2.get("total_points") or {}).get("mean", 0.0)), 2),
            "master_sha256": bundle.get("master_bundle_sha256"),
            "dossier_json": f"data/engine/connected_workflow_dossier_{away.lower()}_{home.lower()}_week12.json",
            "dossier_md": str(md_path.relative_to(REPO_ROOT)),
            "plays": [
                gl.get("selection")
                for gl in (s5.get("game_line_evaluations") or [])
                if gl.get("publishAllowed")
            ],
            "elapsed_sec": elapsed,
        }
        results.append(row)
        print(f"[{idx}/11] {json.dumps(row)}", flush=True)

    receipt = {
        "schema": "gse_w12_sunday_connected_batch_receipt_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_games": len(results),
        "total_elapsed_sec": round(time.monotonic() - t_all, 2),
        "games": results,
    }
    receipt_path = REPO_ROOT / "data" / "engine" / "week12_sunday_connected_batch_receipt_2026_11_29.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("CONNECTED_BATCH_COMPLETE:", len(results), f"({receipt['total_elapsed_sec']}s)", flush=True)


if __name__ == "__main__":
    main()
