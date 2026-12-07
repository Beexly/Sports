# PyG Heterogeneous Matchup & Opportunity Redistribution GNN (2026-12-07)

## 1. Objective & Epistemic Quarantine Status

- **Module:** `intelligence/models/pyg_hetero_matchup_redistribution_gnn.py`
- **Tests:** `tests/models/test_pyg_hetero_matchup_redistribution_gnn.py`
- **Trainer Feed:** `brain/feeds/2026-12-07/pyg_hetero_gnn_walkforward_2026_12_07.jsonl`
- **Production Status:** `REJECTED_LOCKED_ZERO_WEIGHT` (`PRODUCTION_WEIGHT = 0.0`, `OOS_GATE_REQUIRED = True`).

This research module evaluates whether a PyTorch Geometric (`HeteroData` + `HeteroConv`) heterogeneous message-passing neural network over NFL player-team-matchup graphs outperforms a strictly causal Empirical Bayes (EB) shrinkage baseline out-of-sample across 2026 Weeks 4-10 (`stats_player_week_2026.parquet` + `snap_counts_2026.parquet`, read-only).

Because the GNN ensemble did **not** strictly beat the EB baseline across every required out-of-sample metric (`gnn_rmse = 6.40688` vs `eb_rmse = 6.35133`, `rmse_delta = -0.05555`, and `paired_brier_eb_lcb = -0.002307 <= 0`), the fail-closed OOS promotion gate wired to `tests/verify_out_of_sample_calibration.py` enforces `production_weight == 0.0`.

---

## 2. Heterogeneous Graph Topology & Causal Leakage Guards

### Node Types (`NODE_TYPES`)
1. `player` (`24` features): strictly causal `< eval_week` player production, snap share (`offense_pct`), snap velocity (`L3 - season`), Empirical Bayes prior expectation, position indicators (`QB`, `RB`, `WR`, `TE`), pre-kickoff `is_home`, and causal recent-teammate vacated PPR/targets.
2. `team` (`12` features): strictly causal `< eval_week` team offensive volume/PPR per game, defensive PPR allowed overall and by position (`QB`, `RB`, `WR`, `TE`, shrunk DvP), and team vacated PPR/targets.
3. `game_context` (`8` features): normalized week index and strictly causal pre-game combined offense/defense expectations for the paired home and away clubs (zero market lines).

### Forward + Reverse Edge Types (`EDGE_TYPES`)
- `("player", "plays_for", "team")` and `("team", "rev_plays_for", "player")`
- `("player", "faces_defense", "team")` and `("team", "rev_faces_defense", "player")`
- `("player", "competes_with", "player")` (bidirectional teammate redistribution edges within `(team, week)`)
- `("team", "plays_in", "game_context")` and `("game_context", "rev_plays_in", "team")`
- `("player", "in_game", "game_context")` and `("game_context", "rev_in_game", "player")`

All constructed `HeteroData` snapshots pass `data.validate(raise_on_error=True)` (including isolated/edge-free single-player subgraphs).

### Model Architecture (`HeteroMatchupRedistributionGNN`)
- Two `HeteroConv` message-passing layers (`SAGEConv((-1, -1), 32)` for bipartite team/game edges and `GATv2Conv((-1, -1), 32, add_self_loops=False)` for `rev_faces_defense` and `competes_with`).
- Explicit per-node-type skip/residual projections via `torch_geometric.nn.Linear(-1, 32)` (`self.skip_lins`), `LayerNorm(32)`, `GELU`, and `Dropout(0.25)`.
- Optimization via `AdamW(lr=0.003, weight_decay=0.002)` after lazy parameter materialization under `torch.no_grad()`.
- **Causal Guarantees:**
  - `validate_causal_split(train_weeks, eval_week)` enforces `w < eval_week` for all training weeks (raises `ValueError` on overlap or future weeks).
  - `EmpiricalBayesShrinkageBaseline` and `CausalHeteroFeatureScaler` fit strictly on `train_weeks < eval_week` only.

---

## 3. Measured Walk-Forward Benchmark (2026 Weeks 4-10, `n = 2,160`)

Configuration: `hidden_channels=32`, `num_layers=2`, `dropout=0.25`, `lr=0.003`, `weight_decay=0.002`, `epochs=22`, `seeds=(7, 17, 29)`, target=`fantasy_points_ppr`, binary event `actual > 0.5 * obs_mean + 0.5 * mu_pos`.

### Pooled Out-of-Sample Summary (`n_eval_obs = 2,160`)

| Model / Seed | RMSE | MAE | Log-Loss | Brier | CRPS | ECE (10-bin) |
|---|---:|---:|---:|---:|---:|---:|
| Empirical Bayes Shrinkage Baseline | 6.35133 | 4.76346 | 0.68295 | 0.24476 | 0.24476 | 0.12620 |
| GNN Seed 7 | 6.51094 | 4.63391 | 0.66834 | 0.23574 | 0.23574 | - |
| GNN Seed 17 | 6.48736 | 4.56305 | 0.66427 | 0.23208 | 0.23208 | - |
| GNN Seed 29 | 6.45915 | 4.64285 | 0.66587 | 0.23335 | 0.23335 | - |
| GNN 3-Seed Ensemble | 6.40688 | 4.55428 | 0.64824 | 0.22725 | 0.22725 | 0.07642 |

### Per-Week Breakdown (EB Baseline vs 3-Seed GNN Ensemble)

| Week | N | EB RMSE | GNN RMSE | EB MAE | GNN MAE | EB Log-Loss | GNN Log-Loss | EB Brier | GNN Brier |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 338 | 6.71273 | 6.37260 | 4.92995 | 4.52848 | 0.69800 | 0.61813 | 0.25229 | 0.21450 |
| 5 | 320 | 6.74285 | 6.60960 | 5.05410 | 4.76792 | 0.69133 | 0.68653 | 0.24905 | 0.24202 |
| 6 | 297 | 5.69908 | 5.80286 | 4.45736 | 4.31489 | 0.67934 | 0.67224 | 0.24304 | 0.23633 |
| 7 | 293 | 6.01683 | 6.23454 | 4.61832 | 4.52219 | 0.67887 | 0.69723 | 0.24270 | 0.24608 |
| 8 | 289 | 6.58044 | 6.88310 | 4.92887 | 4.77901 | 0.67433 | 0.64252 | 0.24050 | 0.22591 |
| 9 | 319 | 5.83090 | 6.09798 | 4.35998 | 4.26180 | 0.68009 | 0.60482 | 0.24316 | 0.21124 |
| 10 | 304 | 6.72280 | 6.78968 | 4.97751 | 4.71616 | 0.67607 | 0.62176 | 0.24130 | 0.21694 |

### OOS Calibration Gate Verdict (`verify_out_of_sample_calibration`)
- `log_loss_delta`: `+0.03471` (`0.68295 -> 0.64824`)
- `brier_delta`: `+0.01751` (`0.24476 -> 0.22725`)
- `crps_delta`: `+0.01751` (`0.24476 -> 0.22725`)
- `ece_delta`: `+0.04978` (`0.12620 -> 0.07642`)
- `equal_mass_ece`: `0.20926 -> 0.18047`
- `paired_brier_eb_lcb`: `-0.002307`
- `rmse_delta`: `-0.05555` (`6.35133 -> 6.40688`, GNN worse on squared tail error)
- `strictly_beats_eb`: `False`
- `production_weight`: `0.0` (`REJECTED_LOCKED_ZERO_WEIGHT`)

### Scientific Diagnosis
The Huber/Smooth-L1 regression objective plus joint BCE head improved median-oriented `MAE` (`-0.20918`) and binary over-line calibration (`Log-Loss`, `Brier`, `ECE`), particularly in Weeks 4, 5, 9, and 10, while under-predicting rare high-variance tail PPR weeks relative to Empirical Bayes (`RMSE` `+0.05555`). Because strict dominance across all OOS metrics (`RMSE`, `Log-Loss`, `Brier`, `CRPS`) and positive Empirical-Bernstein LCB were not achieved on the 10-week 2026 sample, the module stays quarantined at `production_weight = 0.0`. Future iterations should test multi-season 2024-2026 training windows and MSE/heteroscedastic variance heads before re-submitting to the promotion gate.

---

## 4. References

- Fey, M., & Lenssen, J. E. (2019). Fast Graph Representation Learning with PyTorch Geometric. `arXiv:1903.02428`. https://arxiv.org/abs/1903.02428
- Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. `arXiv:2609.00065`. https://doi.org/10.48550/arXiv.2609.00065
