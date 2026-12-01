#!/usr/bin/env python3
"""Generate data/ops/canonical_process_registry.json (PROC-00..PROC-08 + a label for every scripts/ops file).

Labels (every file under scripts/ops gets exactly one):
  CANONICAL         - named as a step of a PROC in PROCESSES below
  SUPPORTING        - referenced by a CANONICAL script, package.json, or a workflow (evidence lists who)
                      or a generic, undated tool that nothing references yet (evidence says so)
  LEGACY_DEPRECATED - superseded by a CANONICAL script (SUPERSEDED map) or a *.bak / attempt-N copy
  ONE_OFF_ARCHIVE   - week/date/game-specific builder: do not run for a new game
Deterministic: same tree in -> same JSON out (no timestamps in the labels).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] if len(sys.argv) < 2 else Path(sys.argv[1]).resolve()
OPS = ROOT / "scripts" / "ops"

PROCESSES = {
    "PROC-00": {
        "name": "Environment, Credentials, Parquets & Runtime Preflight",
        "owner": "ops", "scripts": ["run_pregame_one_command.py", "gse_env_loader.py", "build_canonical_process_registry.py"],
        "inputs": ["data/ops/parquet_schema_registry.json", "data/nflverse/schedules_2026.csv", "~/.config/jev/credentials-openrouter"],
        "outputs": ["child env (PYTHONPATH, tsx, OPENROUTER_API_KEY, GSE_OPERATOR_APPROVED_SIM_WEEKS)", "7 validated w11_w12_live parquets"],
        "failure_modes": ["tsx shim missing", "dead TYPESAFE_API_KEY shadows OpenRouter key", "games.parquet truncated to 6 cols", "approved sim weeks missing week-1 (Wave 43 placebo)"],
        "hard_gates": ["all 7 parquets match registry schema", "OpenRouter key resolvable", "tsx resolvable"],
    },
    "PROC-01": {
        "name": "Live Market & Multi-Book Odds Assembly",
        "owner": "ops", "scripts": ["build_board_from_dk_live.py", "fetch_pinnacle_360_pricecheck.py", "merge_pinnacle_prices_into_board.py"],
        "inputs": ["DK/ESPN live", "Pinnacle 360 snapshot", "Kalshi snapshot"],
        "outputs": ["data/engine/week{W}_{away}_{home}_dk_live_board.json"],
        "failure_modes": ["DK rebuild overwrites Pinnacle prices back to 0/N", "no Pinnacle snapshot covers the matchup", "stale board"],
        "hard_gates": ["two_sided_coverage >= 0.95", "board_age_hours <= 2.0"],
    },
    "PROC-02": {
        "name": "Official Inactives, Transactions & Stage-0 Roster Gate",
        "owner": "ops", "scripts": ["build_live_stage0_truth.py", "enforce_stage0_roster_and_board_allowlist.py", "preflight_live_roster_injury_gate.py"],
        "inputs": ["ESPN summary + injuries", "official inactives", "injuries_2026.csv"],
        "outputs": ["stage0 live context", "confirmed_qb1 per team", "roster allowlist"],
        "failure_modes": ["no confirmed QB1", "IR/out player enters allowlist"],
        "hard_gates": ["confirmed QB1 for both teams", "zero roster contamination"],
    },
    "PROC-03": {
        "name": "Live Full-Game Snap-by-Snap JEV Spine",
        "owner": "engine", "scripts": ["build_jev_spine_for_game.py", "run_jev_full_game_spine.py"],
        "inputs": ["Stage-0 confirmed QB1", "week trends JSON", "OpenRouter ~typesafe/jev-latest"],
        "outputs": ["data/engine/jev_full_game_spine_{away}_{home}_week{W}.json"],
        "failure_modes": ["stale spine", "QB1 mismatch", "<120 snaps"],
        "hard_gates": ["jev_snaps >= 120", "verify_jev_spine_freshness_and_qb1 strict"],
    },
    "PROC-04": {
        "name": "6-Stage Connected Workflow & Coupled 10,000-World Sinkhorn Engine",
        "owner": "engine", "scripts": ["gse_connected_game_workflow.py"],
        "inputs": ["priced board", "JEV spine", "Stage-0 allowlist"],
        "outputs": ["data/engine/connected_workflow_dossier_{away}_{home}_week{W}.json"],
        "failure_modes": ["l1_prior_shift == 0", "equation accounting leaks", "learned-weights gate fails"],
        "hard_gates": ["jev_l1_prior_shift > 0", "stage1b_js_shrinkage != 0", "msra_streams_skipped == 0", "sinkhorn_conservation_gap < 1e-4"],
    },
    "PROC-05": {
        "name": "Pregame Board, Period Families & Showdown DFS",
        "owner": "ops", "scripts": ["autonomous_pregame_board.py", "eval_period_families.py", "build_mnf_showdown_dfs_audit.py"],
        "inputs": ["fresh Stage-5 dossier (--bundle)", "Pinnacle/Kalshi snapshots", "DK draftables"],
        "outputs": ["data/audits/auto_pregame/*", "period-family evaluation"],
        "failure_modes": ["double simulation", "unpriced board published"],
        "hard_gates": ["bundle matchup == requested matchup"],
    },
    "PROC-06": {
        "name": "Mechanical Verification, Pytest, Guardrails & Secret Hygiene",
        "owner": "qa", "scripts": ["neon_probe.py", "consistency-gate.mjs"],
        "inputs": ["dossier", "repo tree", "Neon (read-only)"],
        "outputs": ["data/audits/pregame_manifest_{away}_{home}_w{W}.json"],
        "failure_modes": ["dossier guard FAIL", "secret hit", "Neon v5.3.0 ghost writer rows"],
        "hard_gates": ["dossier_guard == PASS", "secret_scan == 0", "17/17 gse_data_tests", "neon_probe PASS"],
    },
    "PROC-07": {
        "name": "Postgame Settlement, Grading, Autopsy & Walk-Forward Recalibration",
        "owner": "calibration", "scripts": ["run_post_window_settlement_and_autopsy.py", "post_game_film_autopsy.py", "calibration_analysis.py"],
        "inputs": ["final boxscores / PBP", "graded picks"],
        "outputs": ["graded ledger", "Brier decomposition", "CLV audit", "calibration heads"],
        "failure_modes": ["grading before Final", "citing voided ledgers"],
        "hard_gates": ["game status Final", "walk-forward only"],
    },
    "PROC-08": {
        "name": "Continuous Dark-Matter Archaeology (FIND -> TEST -> WIRE -> ABLATION-PROVE)",
        "owner": "research", "scripts": ["build_dark_matter_inventory.py", "audit_and_extract_all_pdfs_and_books_zero_skip.py", "build_thousand_equation_matrix.py"],
        "inputs": ["PDFs, papers, datasets, equations, situations"],
        "outputs": ["data/ops/dark_matter_inventory_2026.json", "data/mind/feeds/*"],
        "failure_modes": ["declaring an untested asset dead", "cosmetic counters"],
        "hard_gates": ["ablation_l1_delta > 0 before WIRED", "OOS metrics before TESTED_OOS_NEGATIVE"],
    },
}

SUPERSEDED = {
    "build_week12_sunday_jev_spines.py": "build_jev_spine_for_game.py",
    "build_week10_jev_spines.py": "build_jev_spine_for_game.py",
    "build_jev_spine.py": "build_jev_spine_for_game.py",
    "build_week10_game_boards.py": "build_board_from_dk_live.py",
    "build_week10_stage0_config.py": "build_live_stage0_truth.py",
    "build_week12_sunday_pregame_package.py": "run_pregame_one_command.py",
    "build_week12_sunday_pregame_package_and_sealed_props.py": "run_pregame_one_command.py",
    "build_week12_sunday_360_full_package.py": "run_pregame_one_command.py",
    "build_week12_360_props_and_parlays.py": "run_pregame_one_command.py",
    "run_pregame.ts": "run_pregame_one_command.py",
    "build-games-harness-attempt2.py": "build-games-harness.py",
}
ONE_OFF = re.compile(r"(week\d+|_w\d+_|w\d+_w\d+|20\d\d[-_]\d\d[-_]\d\d|thanksgiving|sunday|monday|tnf|mnf|den_pit|jax_bal|car_tb)", re.I)
LEGACY = re.compile(r"(\.bak$|attempt\d|_old\b|_v1\b)", re.I)


def render_doc(reg: dict) -> str:
    L = ["# GSE Canonical Processes", "",
         "Machine-readable twin: `data/ops/canonical_process_registry.json` (regenerate with",
         "`python scripts/ops/build_canonical_process_registry.py`). Do not run a script labelled",
         "`LEGACY_DEPRECATED` or `ONE_OFF_ARCHIVE` for a new game.", "",
         "## The one command", "", "    " + reg["one_command"], "    " + reg["npm"], "",
         "Exit 0 ok | 2 a process failed | 3 checklist failed under --strict-gates. A failed process blocks every later one;",
         "the manifest is `data/audits/pregame_manifest_{AWAY}_{HOME}_w{W}.json`.", "",
         "## Gate order", "", " -> ".join(reg["gate_order"]) + " (PROC-07 postgame, PROC-08 continuous)", ""]
    for pid, p in reg["processes"].items():
        L += [f"### {pid} - {p['name']}", f"Owner: {p['owner']}", "",
              "- Scripts: " + ", ".join(f"`{x}`" for x in p["scripts"]),
              "- Inputs: " + "; ".join(p["inputs"]), "- Outputs: " + "; ".join(p["outputs"]),
              "- Failure modes: " + "; ".join(p["failure_modes"]), "- Hard gates: " + "; ".join(p["hard_gates"]), ""]
    c = reg["script_label_counts"]
    L += ["## scripts/ops labels", "", ", ".join(f"{k}={v}" for k, v in c.items()), "",
          "SUPPORTING with evidence `generic_undated_tool_unreferenced` means nothing in a canonical script,",
          "package.json or a workflow references it yet: it is undated and generic, not proven in use."]
    return chr(10).join(L) + chr(10)


def main() -> int:
    files = sorted(p for p in OPS.rglob("*") if p.is_file() and "__pycache__" not in p.parts and "node_modules" not in p.parts
                   and p.suffix in {".py", ".ts", ".mjs", ".cjs", ".js", ".sh", ".bak"})
    canonical = {s for p in PROCESSES.values() for s in p["scripts"]}
    canon_text = ""
    for s in canonical:
        f = OPS / s
        if f.is_file():
            canon_text += f.read_text(encoding="utf-8", errors="replace") + "\n"
    ref_text = {"package.json": (ROOT / "package.json").read_text(encoding="utf-8", errors="replace") if (ROOT / "package.json").is_file() else ""}
    wf = ROOT / ".github" / "workflows"
    if wf.is_dir():
        for y in wf.glob("*.y*ml"):
            ref_text[f".github/workflows/{y.name}"] = y.read_text(encoding="utf-8", errors="replace")
    labels, counts = {}, {"CANONICAL": 0, "SUPPORTING": 0, "LEGACY_DEPRECATED": 0, "ONE_OFF_ARCHIVE": 0}
    for p in files:
        rel = p.relative_to(OPS).as_posix()
        base, stem = p.name, p.stem
        if base in canonical:
            lab, ev = "CANONICAL", [k for k, v in PROCESSES.items() if base in v["scripts"]]
        elif base in SUPERSEDED:
            lab, ev = "LEGACY_DEPRECATED", f"superseded by {SUPERSEDED[base]}"
        elif LEGACY.search(base):
            lab, ev = "LEGACY_DEPRECATED", "backup/attempt copy"
        elif ONE_OFF.search(base):
            lab, ev = "ONE_OFF_ARCHIVE", "week/date/game-specific"
        else:
            refs = []
            if stem in canon_text or base in canon_text:
                refs.append("imported_or_called_by_canonical")
            refs += [k for k, v in ref_text.items() if base in v]
            if refs:
                lab, ev = "SUPPORTING", refs
            else:
                lab, ev = "SUPPORTING", "generic_undated_tool_unreferenced"
        labels[rel] = {"label": lab, "evidence": ev}
        counts[lab] += 1
    reg = {
        "schema": "gse_canonical_process_registry_v1",
        "one_command": "python scripts/ops/run_pregame_one_command.py --away <AWAY> --home <HOME> --week <W> [--dfs] [--strict-gates]",
        "npm": "npm run gse:pregame -- --away <AWAY> --home <HOME> --week <W>",
        "gate_order": ["PROC-00", "PROC-01", "PROC-02", "PROC-03", "PROC-04", "PROC-05", "PROC-06"],
        "doc": "docs/ops/CANONICAL_PROCESSES.md",
        "processes": PROCESSES,
        "script_label_counts": counts,
        "script_labels": labels,
    }
    out = ROOT / "data" / "ops" / "canonical_process_registry.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(reg, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    docp = ROOT / "docs" / "ops" / "CANONICAL_PROCESSES.md"
    docp.parent.mkdir(parents=True, exist_ok=True)
    docp.write_text(render_doc(reg), encoding="utf-8")
    print(json.dumps({"files": len(files), **counts, "missing_canonical": sorted(c for c in canonical if not (OPS / c).is_file())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
