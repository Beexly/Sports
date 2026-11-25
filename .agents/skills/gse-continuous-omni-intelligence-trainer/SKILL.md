---
name: gse-continuous-omni-intelligence-trainer
description: Execute the GSE Sovereign V21-V49 continuous multi-generation intelligence ingestion (Motif 14,438-corpus + MeMo arXiv:2605.15156 + 20 nflverse tables + 67 NFL sources + 131 bayesRatings multi-sport resources + 260 universal 7-league sports metrics + 36 nfl-farm cycles + 21 clean-room contextual equations + 60 alphaXiv/OpenAlex arXiv/DOI papers + 40 Google/Agent/Quant/Mobile repos + 13 Reference Math/Tracking/Conformal/QRF/CV repos), real R nfl4th 500-play golden parity, Hansen MCS / Giacomini-White CPA / White Reality Check / Czado Discrete PIT, Omega v4.0 Switching-LDS + FTN Ridge Deconv + Harvey N-ACI, Line-Free K01/K07 FWL + Marchenko-Pastur + Lowdin + PID, Closed-Loop 16x12 Revenge RGI, Rams Dime/Blitz-Counter/SumerSports + GB@LA Tale-of-the-Tape, OCR/Cedar/SymPy/ModelOpt governance, and zero-peek 17-Pillar Credal Polytope promotion loop (354 kernels BK-01..BK-354, 62 MCP tools, 80 Mem0 rules, 10,208 equations). Use when adding new datasets or equations, querying https://api.alphaxiv.org/mcp/v1, auditing bitemporal leaks, retraining multi-sport/game/prop/DFS models, or generating zero-bookmaker weekly NFL dossiers.
---

# GSE Continuous Omni-Intelligence Trainer (`V21 -> V49`)

Distilled operational workflow for continuous multi-generation NFL & 7-league (`NFL, NBA, MLB, NHL, CFB, CBB, SOCCER`) game, player prop, kicker, streaming DST, Same-Game Parlay, and DraftKings 200-pt DFS retraining under strict zero-bookmaker Track-1 isolation (`0.0%` market contamination, `0.216715` champion OOS Brier & `0.216662` Pillar-17 shadow rest Brier across `2,913` games, `81.02%` `QRF-CQR` coverage across `11` seasons & `32` franchises, `91.03%` Top-5% Credal win accuracy), Track-2 `Goto-Conversion` closing-line benchmark (`0.210454` Brier, `MCS 90%` superior set `p = 0.9775`), `chmod 0600` air-gapped `https://api.alphaxiv.org/mcp/v1` (`2025-11-25`) quota/IP governance, and `13/13` institutional anti-pattern guards (`AP-01..AP-13`).

## Headless alphaXiv Streamable HTTP MCP v1 Registration (Zero Secrets in Repo)

```bash
export ALPHAXIV_API_KEY="<set-in-env-only>"
codex mcp add alphaxiv --url https://api.alphaxiv.org/mcp/v1 --bearer-token-env-var ALPHAXIV_API_KEY
claude mcp add --transport http alphaxiv https://api.alphaxiv.org/mcp/v1 --header "Authorization: Bearer $ALPHAXIV_API_KEY"
```

## Quick CLI Execution

Run bundled actions via `scripts/omni_trainer_cli.py` using `python3` and write structured JSON outputs directly to a file (`--output`) to preserve context budget:

```bash
# 1. Verify Sovereign V49 readiness, 354 kernels, 62 MCP tools, 80 Mem0 rules, 10,208 equations & Neon sleep-window safety
python3 .agents/skills/gse-continuous-omni-intelligence-trainer/scripts/omni_trainer_cli.py \
  --action status --output /tmp/gse_v49_status.json

# 2. Query V49 17-Pillar Motif 14,438 + MeMo + Rams Dime + GB@LA Tale-of-the-Tape Master Scoreboard
python3 .agents/skills/gse-continuous-omni-intelligence-trainer/scripts/omni_trainer_cli.py \
  --action v49-master-scoreboard --output /tmp/gse_v49_scoreboard.json

# 3. Run Phase 53 60-table bitemporal leak audit & Sheaf Cohomology consistency check
python3 .agents/skills/gse-continuous-omni-intelligence-trainer/scripts/omni_trainer_cli.py \
  --action audit-sheaf --output /tmp/gse_sheaf_audit.json

# 4. Run standalone GSE-Omega v4.0 45-tree JSON parity (< 1e-12) & Boole-Frechet self-test
python3 .agents/skills/gse-continuous-omni-intelligence-trainer/scripts/omni_trainer_cli.py \
  --action omega-v4-selftest --output /tmp/gse_omega_v4_selftest.json

# 5. Query Motif 6-Item X Synthesis Falsification Lab & Week 12 Streaming DST Rankings
python3 .agents/skills/gse-continuous-omni-intelligence-trainer/scripts/omni_trainer_cli.py \
  --action motif-falsifier-lab --output /tmp/gse_motif_falsifier.json
```

## Mandatory 6-Stage Workflow

1. **Bitemporal & Sheaf Hygiene (`Phase 53`, `BK-117..BK-120`):**
   - Subtract any post-TNF/in-week score contamination from pre-Sunday standings snapshots (`AP-12`).
   - Run `bk118_k18_zero_drift_table_assertion_gate` (`[0,1]` vs `[0,100]` Wasserstein/KS scale gate + Spearman polarity `>= +0.85`) and `bk117_sheaf_cohomology_multisource_reconciler` before wiring any external table.
   - Quarantine out-of-domain slugs (`e7dyx`) and apply `bk119` Romano-Wolf cherry-pick shrinkage (`2.59 sigma` at `M=192`).
2. **Switching-LDS & Zero-Peek State Space (`Phase 54`, `BK-121..BK-126`):**
   - Enforce `0.64` offseason / `0.972` weekly QB play forgetting, `+2.8` Kalman / `+3.2` TrueSkill variance spikes on QB/coach switches, and `0.58x` downward roster-update damping on short-term backup (`<130` plays) losses.
   - Select L2 and feature subsets strictly inside `< eval_season` via 3-week embargoed `CPCV` (`BK-122`).
3. **Physics, Biomechanics & SUTVA Spatial Reallocation (`Phase 55`, `BK-127..BK-132`):**
   - Enforce `AP-04` Cox-Weibull weak-link pocket survival (`S_pocket <= mean^5`), `K16` Buck-Dalton + `dt=0.01s` 3D RK4 stadium ballistics, `AP-07` 12-cell Sinkhorn-VMLS target reallocation with zero `OTHER_TEAM_*` orphan sinks, and `AP-06` `0.0` public DFS chalk Jacobian in Stages 1-3.
4. **2026 Rulebook, Referee Hidden-DPI & 26 Reasoning Layers (`Phase 56`, `BK-133..BK-138`):**
   - Enforce `AP-02` all 26 layers (`L01..L26`, `L26 = 0.0` on Track 1), `AP-13` zero-stat Rule 8-5 spot-foul DPI accounting + `-1.2` yds/kneel Q4 QB rush deduction, and `AP-08` 2nd-order Hessian mutual defensive spine attrition.
5. **RQMC, Entropic Tilting & Heteroskedastic `N-ACI` Props + Dual-Track Market/DFS (`Phases 57-58`, `BK-139..BK-146`):**
   - Couple pre-kickoff team QB EPA, opponent defense allowance, game script, and `Spatial_WOPR` into all prop markets with multiplicative heteroskedastic `N-ACI` / `TA-CQR` intervals.
   - Keep Track-2 market surface (`Shin`, `SCOP` monotone spline, `FWL`/`Lowdin`, `[U_inj, U_steam]` commutator) strictly isolated from Track 1, and include real DST variance + `ROV_FLEX` late-swap option value in 9-man DraftKings optimization.
6. **`pymoo` `NSGA-III` Pareto, Holm-Bonferroni & Ville Martingale Gate (`Phase 59`, `BK-147..BK-148`):**
   - Promote challenger ensembles strictly when constrained `NSGA-III` (`Mondrian Dome/Outdoor ECE <= 0.030`), `Pingouin` / `Holm-Bonferroni` multiplicity checks, zero-luck 16-coalition Shapley (`d(w)/d(luck) == 0.0`), and Ville `aGRAPA` martingale wealth `W_t` pass (`13/13` `AP-01..AP-13`).

## Operational Rate-Limit & Sleep-Window Guardrails

- **Neon Sleep Window (`08:30-12:30 UTC` / `02:30-06:30 America/Chicago`):** Zero PostgreSQL wakeups during the sleep window; all offline retraining reads local parquet/CSV/JSON artifacts.
- **Sacred Files:** Never modify `pbp_2026_w1_w10.parquet`, `pbp_2026_w1_w11.parquet`, `brain/mind.jsonl`, `apps/web/**`, or `workers/**` from autonomous model-training runs.
