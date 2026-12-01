# GSE Canonical Processes

Machine-readable twin: `data/ops/canonical_process_registry.json` (regenerate with
`python scripts/ops/build_canonical_process_registry.py`). Do not run a script labelled
`LEGACY_DEPRECATED` or `ONE_OFF_ARCHIVE` for a new game.

## The one command

    python scripts/ops/run_pregame_one_command.py --away <AWAY> --home <HOME> --week <W> [--dfs] [--strict-gates]
    npm run gse:pregame -- --away <AWAY> --home <HOME> --week <W>

Exit 0 ok | 2 a process failed | 3 checklist failed under --strict-gates. A failed process blocks every later one;
the manifest is `data/audits/pregame_manifest_{AWAY}_{HOME}_w{W}.json`.

## Gate order

PROC-00 -> PROC-01 -> PROC-02 -> PROC-03 -> PROC-04 -> PROC-05 -> PROC-06 (PROC-07 postgame, PROC-08 continuous)

### PROC-00 - Environment, Credentials, Parquets & Runtime Preflight
Owner: ops

- Scripts: `run_pregame_one_command.py`, `gse_env_loader.py`, `build_canonical_process_registry.py`
- Inputs: data/ops/parquet_schema_registry.json; data/nflverse/schedules_2026.csv; ~/.config/jev/credentials-openrouter
- Outputs: child env (PYTHONPATH, tsx, OPENROUTER_API_KEY, GSE_OPERATOR_APPROVED_SIM_WEEKS); 7 validated w11_w12_live parquets
- Failure modes: tsx shim missing; dead TYPESAFE_API_KEY shadows OpenRouter key; games.parquet truncated to 6 cols; approved sim weeks missing week-1 (Wave 43 placebo)
- Hard gates: all 7 parquets match registry schema; OpenRouter key resolvable; tsx resolvable

### PROC-01 - Live Market & Multi-Book Odds Assembly
Owner: ops

- Scripts: `build_board_from_dk_live.py`, `fetch_pinnacle_360_pricecheck.py`, `merge_pinnacle_prices_into_board.py`
- Inputs: DK/ESPN live; Pinnacle 360 snapshot; Kalshi snapshot
- Outputs: data/engine/week{W}_{away}_{home}_dk_live_board.json
- Failure modes: DK rebuild overwrites Pinnacle prices back to 0/N; no Pinnacle snapshot covers the matchup; stale board
- Hard gates: two_sided_coverage >= 0.95; board_age_hours <= 2.0

### PROC-02 - Official Inactives, Transactions & Stage-0 Roster Gate
Owner: ops

- Scripts: `build_live_stage0_truth.py`, `enforce_stage0_roster_and_board_allowlist.py`, `preflight_live_roster_injury_gate.py`
- Inputs: ESPN summary + injuries; official inactives; injuries_2026.csv
- Outputs: stage0 live context; confirmed_qb1 per team; roster allowlist
- Failure modes: no confirmed QB1; IR/out player enters allowlist
- Hard gates: confirmed QB1 for both teams; zero roster contamination

### PROC-03 - Live Full-Game Snap-by-Snap JEV Spine
Owner: engine

- Scripts: `build_jev_spine_for_game.py`, `run_jev_full_game_spine.py`
- Inputs: Stage-0 confirmed QB1; week trends JSON; OpenRouter ~typesafe/jev-latest
- Outputs: data/engine/jev_full_game_spine_{away}_{home}_week{W}.json
- Failure modes: stale spine; QB1 mismatch; <120 snaps
- Hard gates: jev_snaps >= 120; verify_jev_spine_freshness_and_qb1 strict

### PROC-04 - 6-Stage Connected Workflow & Coupled 10,000-World Sinkhorn Engine
Owner: engine

- Scripts: `gse_connected_game_workflow.py`
- Inputs: priced board; JEV spine; Stage-0 allowlist
- Outputs: data/engine/connected_workflow_dossier_{away}_{home}_week{W}.json
- Failure modes: l1_prior_shift == 0; equation accounting leaks; learned-weights gate fails
- Hard gates: jev_l1_prior_shift > 0; stage1b_js_shrinkage != 0; msra_streams_skipped == 0; sinkhorn_conservation_gap < 1e-4

### PROC-05 - Pregame Board, Period Families & Showdown DFS
Owner: ops

- Scripts: `autonomous_pregame_board.py`, `eval_period_families.py`, `build_mnf_showdown_dfs_audit.py`
- Inputs: fresh Stage-5 dossier (--bundle); Pinnacle/Kalshi snapshots; DK draftables
- Outputs: data/audits/auto_pregame/*; period-family evaluation
- Failure modes: double simulation; unpriced board published
- Hard gates: bundle matchup == requested matchup

### PROC-06 - Mechanical Verification, Pytest, Guardrails & Secret Hygiene
Owner: qa

- Scripts: `neon_probe.py`, `consistency-gate.mjs`
- Inputs: dossier; repo tree; Neon (read-only)
- Outputs: data/audits/pregame_manifest_{away}_{home}_w{W}.json
- Failure modes: dossier guard FAIL; secret hit; Neon v5.3.0 ghost writer rows
- Hard gates: dossier_guard == PASS; secret_scan == 0; 17/17 gse_data_tests; neon_probe PASS

### PROC-07 - Postgame Settlement, Grading, Autopsy & Walk-Forward Recalibration
Owner: calibration

- Scripts: `run_post_window_settlement_and_autopsy.py`, `post_game_film_autopsy.py`, `calibration_analysis.py`
- Inputs: final boxscores / PBP; graded picks
- Outputs: graded ledger; Brier decomposition; CLV audit; calibration heads
- Failure modes: grading before Final; citing voided ledgers
- Hard gates: game status Final; walk-forward only

### PROC-08 - Continuous Dark-Matter Archaeology (FIND -> TEST -> WIRE -> ABLATION-PROVE)
Owner: research

- Scripts: `build_dark_matter_inventory.py`, `audit_and_extract_all_pdfs_and_books_zero_skip.py`, `build_thousand_equation_matrix.py`
- Inputs: PDFs, papers, datasets, equations, situations
- Outputs: data/ops/dark_matter_inventory_2026.json; data/mind/feeds/*
- Failure modes: declaring an untested asset dead; cosmetic counters
- Hard gates: ablation_l1_delta > 0 before WIRED; OOS metrics before TESTED_OOS_NEGATIVE

## scripts/ops labels

CANONICAL=23, SUPPORTING=462, LEGACY_DEPRECATED=11, ONE_OFF_ARCHIVE=79

SUPPORTING with evidence `generic_undated_tool_unreferenced` means nothing in a canonical script,
package.json or a workflow references it yet: it is undated and generic, not proven in use.
