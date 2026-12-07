---
name: gsi-jev-5stage-full-board
description: Execute the GSI 5-Stage Situational-First JEV Snap-by-Snap Simulation, 213-Equation Cognitive Router, and 360-Degree Full-Board Market Review for Galaxy Sports Edge (GSE). Use when evaluating NFL/CFB games, props, SGPs, coaching tendencies, biomechanics, or reconciling verified ledger records against apps/web/lib/ledger/public-record.ts.
---
# GSI 5-Stage Situational-First JEV & 360-Degree Full-Board Engine

## Mandatory 5-Stage Execution Sequence (Never Re-Sequence)

1. **Stage 1 - Coaching, Film, Active Injury (`player_gp`) & Situational Ingestion**
   - Extract real PBP & FTN charting tendencies via `intelligence/coaching/*` (`compute_tendencies.py`, `dc_pressure.py`, `pressure_answer.py`, `proe.py`, `redzone.py`, `script_elasticity.py`, `tempo.py`, `trench_pocket_physics.py`, `biomech_kinetic_translation.py`).
   - Always normalize per-player rates by active games played (`player_gp`), never team GP.
   - Load active injuries (`data/nflverse/injuries_2026.csv`), live weather, and rest/travel/elevation differentials.

2. **Stage 2 - Master Situational Reasoning Overlay & 4-Stage Cognitive Router (SITUATIONAL FIRST)**
   - Run `packages/prediction-engine/src/nfl/master-situational-reasoning-aggregator.ts` and `x-situational-80-rules.ts` across all 6 situational families (`pressure`, `weather`, `restFatigue`, `coveragePersonnel`, `qbSkillScript`, `marketMicrostructure`).
   - Execute `packages/mcp-equations-server/src/mcp-cognitive-router.ts` (`buildContextMask` 288-bit mask -> `stageC` Spectral Cluster Orthogonalization -> `stageD` Cross-Equation Jacobian Coupling & Positive-Part James-Stein Shrinkage capped at |delta log-odds| <= 0.35) and `intelligence/models/gse_213_equation_engine.py`.

3. **Stage 3 - Full-Game Snap-by-Snap JEV Simulation + 10,000-World Sinkhorn Trajectory**
   - Step sequentially from `Q1 15:00` through `Q4 0:00` (~150+ snaps) via `jevkit.client.ask()` (`~typesafe/jev-latest`) conditioned on Stage 2 priors for `off_play_call`, `def_shell_call`, `target_carrier`, `snap_outcome`, and `pressure_disruption`.
   - Drive the `10,000 sims x 175 snaps = 1,750,000 snaps` trajectory vectors in `scripts/ops/gse_coach_mind_simulator.py` (`return_vectors=True`) using Sinkhorn-Knopp optimal transport (`sinkhorn_reallocate_weights`). Never use Gaussian (`rng.normal`) shortcuts around static means.

4. **Stage 4 - Conformal Calibration & Covariance Residualization**
   - Apply Barber weighted conformal prediction and FWL market residualization across the 10,000 trajectories against `data/calibration/market_calibration_heads_2026.json`.

5. **Stage 5 - Class B Market De-Vig & Conjunction Gate (`PASS` Discipline)**
   - Compare post-reasoning probabilities LAST against de-vigged lines (`calibration-map.ts`, `sgp-copula.ts`, `no-bet-gate.ts`). Mark any play failing the conjunction gate as `PASS` (`publishAllowed: false`).

## 360-Degree Full-Board Market Review & Ledger Rules
- Review all pages (`page=1..N`) of live props: Quarters & Halves (`1Q-4Q`, `1H/2H`), `1Q`/`1H` Player Props, QB Full-Game Suite, Skill Player Full-Game & Longest Suite, Kicking Suite (`O/U 1.5 FGs`, Kicking Points, PATs), Defense/IDP (`O/U 0.25 Sacks`, Tackles+Assists), and TD Scorers.
- Canonical Official Record: cite ONLY `apps/web/lib/ledger/public-record.ts` / `apps/web/lib/ledger/verified-ledger.json` (currently `38-13-1`, `+22.85u`, `52/200` CLV gate locks win-rate `%` until `200` settled CLV-backed plays). Never cite superseded pre-recompute snapshots or voided batches as standing records.
- Before any deploy: run `node scripts/trust-gate.mjs`, `node apps/mobile/scripts/lint-rules.js`, and `python scripts/guardrails/connected-workflow-dossier-guard.py`.
