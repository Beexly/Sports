# Stream 16C: NFL Ghosts, Step-and-Turn, Ridge Bradley-Terry Trench Disruption, SuperMimic SHAC, Combine Decay & Week-11+ Compendium Wiring

Date: 2026-12-08 (UTC)
Bucket: `docs/engine/research/2026-12-08/`
Status: WIRED & VERIFIED (Zero Simulation Leaks, Strictly Causal `< target_week`, Pure 7-Bit ASCII)

## 1. Purpose & Live Architecture Bridge (`16b -> 16c -> 16d`)

Previously, `scripts/ops/gse_coach_mind_simulator.py`, `scripts/ops/gse_connected_game_workflow.py`, and `scripts/ops/verify_and_wire_all_layers_before_sim.py` skipped directly from Stream `16b` (`causal_sequencing_trench_punting_engine`) to Stream `16d` (`penalty_discipline_and_defender_coverage_16d`), leaving `intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py` unwired in the pregame causal conditioner graph.

This wave completes Stream `16c` (`stream_16c_spatial_ghosts_step_turn_and_shac`) and bridges all six Wave-2/Bib35 NFL tracking, trench, RL, and compendium entries into live pre-simulation execution:

1. **`2406.17220v2` (Yurko, Nguyen & Pelechrinis - NFL Ghosts):** Multi-dimensional tracking counterfactual YAC containment (`evaluate_nfl_ghosts_counterfactual`) plus team-level causal `< target_week` YAC resilience vs defensive YAC suppression.
2. **`2603.17866v3` (Nguyen, Yurko et al. - NFL Step-and-Turn):** Appendix A monotonic scaled-arcsine step-length transformation:
   - `u = 2 * arcsin(sqrt(clip(s / s_max, 0, 1))) - pi / 2` (`nguyen_yurko_scaled_arcsine_step_transform`)
   - Exact inverse `s = s_max * sin((u + pi / 2) / 2)^2` (`nguyen_yurko_inverse_scaled_arcsine_step`, verified `< 1e-9` round-trip error)
   - Coupled with `vonMises(mu, kappa(s))` directional persistence simulation (`simulate_step_and_turn_hypotheticals`).
3. **`2604.01491v2` (Pipping-Gamon, Gebauer, Lee, Watts & Wyner - Pass Protection & Pass Rush):**
   - Early `< 2.5s` ridge Bradley-Terry win logit with equal-weighted blocker mean: `logit(p_k) = alpha + r_i - (1/m_k) * sum_{j in J_k} b_j + delta * D_k`
   - 4-outcome multinomial disruption `C = {loss, win_only, pressure, sack}` and Table 5 EPA weights `PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS = {loss: 0.0, win_only: 0.009, pressure: 0.103, sack: 1.0}` (`pipping_gamon_multinomial_trench_disruption`).
4. **`2303.05774v1` (Szekely, Sinnott, Halow & Jensen - NFL Scouting Combine):** Reflects empirical RF matriculation classification accuracy (`83%`) vs weak career snap variance explained (`R^2 = 0.17`, `RMSE = 1,210` snaps) via `szekely_combine_decay_rookie_prior`, forcing combine prior weight strictly to `0.0` at `nfl_games_played >= 4`.
5. **`2610.28480v3` (Liao et al. - SuperMimic SHAC):** Sequence EPA trajectory valuation over defensive hazard probabilities via `compute_supermimic_differentiable_survival_shac` and Yerkes-Dodson arousal efficiency via `compute_izof_yerkes_dodson_arousal_modifier`.
6. **`galaxy-sports-edge-2026` (Master Data Compendium):** Causal Week-11+ matchup overlay wired via `get_week11_plus_compendium_matchup_context(team, opp_team, position, stat_family, target_week)` with fail-closed blocking on Weeks `1..10`.

## 2. Conditioners & Invariants Enforced in Layer 4 & Layer 6

- **Fail-Closed Team Validation:** `normalize_nfl_team` rejects any empty or non-NFL team code with `ValueError`.
- **9 Symmetric Stream 16C Conditioner Keys (`151 -> 160` total keys verified in Layer 6):**
  - `stream_16c_away_spatial_step_turn_edge` / `stream_16c_home_spatial_step_turn_edge`
  - `stream_16c_away_trench_bt_edge` / `stream_16c_home_trench_bt_edge`
  - `stream_16c_away_shac_izof_edge` / `stream_16c_home_shac_izof_edge`
  - `stream_16c_away_null_hold_edge` (`0.0`) / `stream_16c_home_null_hold_edge` (`0.0`)
  - `stream_16c_net_spatial_trench_shac_diff` (exact antisymmetry under `(away, home)` swap)
- **Repaired TypeScript Paper Parity Modules (Preserving All `inventory.json` Exports):**
  - `packages/data-ingestion/src/2604-01491v1-tracklet-association.ts` (Pipping-Gamon early `<2.5s` BT, multinomial disruption Q, ridge MLE fit)
  - `packages/data-ingestion/src/1602-08754v2-tracking.ts` (van Bommel & Bornn scorekeeper EB generosity/bias shrinkage & upstream/downstream debiasing)
  - `packages/data-ingestion/src/2501-05873v1-market-feed.ts` (Mendes-Neves Elo shot quantity x shot quality Negative-Binomial/Poisson forecasting)
  - `packages/prediction-engine/src/2409-09884v1-dynamic-quantification-of-player-value.ts` (Rosenof dynamic `H_0` marginal category win-probability weights)
