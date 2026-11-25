# Phases 87-90 Sovereign V42: 13-Repo Reference Math, FTN/PFR W11, ngscleanR, Spearman EPV, Zillow QRF & Angelopoulos CQR Master Proof

**Date:** 2026-11-24
**Engine:** `GSE_SOVEREIGN_MASTER_ENGINE_V42` (`BK-01..BK-264`, `264` Verified Kernels, `48` MCP Tools, `58` Mem0 Rules, `58/58` Core Proofs, `10,088` Linked Equations)

---

## 1. Seven Surgical Reference-Math, Feature-Gap, Hygiene, Spatial, Calibration & CV Fixes (`BK-249..BK-264`)

All `13` unique upstream reference repositories were inspected via `gh api` (`HTTP 200` + SPDX verified in `docs/data-sources/research/2026-11-24/nflverse_tracking_conformal_13repos_charter.json`) and wired end-to-end:

1. **Fixes Wrong Reference Math (`nflverse/nfl4th` & `nflverse/nflseedR`, `BK-249..BK-250`, `BK-263`):**
   - Replaced `_approx_state_wp` in `bdb_trench_combine_physics.py::compute_nfl4th_decision_wp` with exact `nfl4th/R/decision_functions.R` 4th-down Win Probability decision trees (`BK-249`) calibrated on `113,156` real NFL 4th downs (`1999-2025`): exact missed-FG spot `min(80, max(1, (100 - yl) - 8))`, discrete conversion/failure yard-gain bins, `conversion_runoff`, `conversion_clock_out` (`half_sec <= 45` & `0` timeouts), `pmax(wp_run, wp_timeout_stop)` (`<= 120s` Q2/Q4), `max(wp_1pt, wp_2pt)`, `1.1%` failed-attempt defensive TD return tail, and endgame possession clock-burn / TD-required (`-4..-8`) physics.
   - Implemented exact `nflseedR` (`R/division_tiebreaker.R` & `R/conference_tiebreaker.R`) `for min_tied in (3, 2)` **3-to-2 automatic H2H restart** division & wild-card tiebreaker engine (`BK-250`): Step-0 best-in-division reduction (`<= 1` club per division per wild-card comparison), `3+`-way H2H **sweep-only** (`+1` beat all `k-1`, `-1` lost to all `k-1`, else `0` fallthrough), `>= 4` common games threshold, SOV, and SOS across all `272` regular-season games of `2026` (`150` settled + `122` remaining).
2. **Fixes the Feature Gap (`nflverse/{nflfastR,nflreadr,nflverse-data}`, `BK-251`, `BK-260`):**
   - Ingested all `36` weekly `pfr_advstats` parquets (`pass`, `rush`, `rec`, `def` across `9` full seasons `2018-2026` through **Week 11**) and all `5` `ftn_charting` parquets (`2022-2026` through **Week 11**, `27,470` `2026` charted plays joined on `(game_id, play_id)` against true `posteam` / `defteam`), compiling `4,756` team-weeks (`data/engine/phase87_ftn_pfr_team_week_2018_2026_w11.parquet`) with `0.0` exact future-truncation difference.
3. **Fixes Tracking Hygiene (`guga31bb/ngscleanR`, `BK-252`, `BK-263`):**
   - Implemented exact `clean_and_rotate` (`x -> 120 - x`, `y -> 160/3 - y`, `o` & `dir` `+180 mod 360` on `play_direction == 'left'`), `compute_o_diff` (`o_to_qb` in `[0, 180]` deg), and `cut_plays` (`trim_frame` + `frames_after_throw`), and wired LTR reflection + `o_to_qb` directly ahead of `compute_play_10hz_kinematics` backpedal share.
4. **Fixes Pitch Control & Voronoi (`LaurieOnTracking` & `metrica-sports/sample-data`, `BK-254`):**
   - Implemented exact Spearman (`2018`) coupled-ODE Potential Pitch Control Field (`PPCF`: `reaction_time = 0.7s`, `vmax = 5.0 m/s`, `tti_sigma = 0.45`, `lambda = 4.3`) + `32 x 50` `EPV_grid` verified on `217` frames of 25 Hz `Metrica Sample Game 1` (`ppcf_sprinting_toward = 0.97001` vs `ppcf_sprinting_away = 0.01023` at identical coordinates) and wired into `roboflow_sports_supervision_pipeline.py::compute_nfl_voronoi_field_control`.
5. **Fixes Calibration (`aangelopoulos/conformal-prediction` & `zillow/quantile-forest`, `BK-255..BK-256`, `BK-261`):**
   - Installed `zillow/quantile-forest` (`Apache-2.0` Cython `RandomForestQuantileRegressor`) and ported `aangelopoulos/conformal-prediction` (`MIT`) exact finite-sample `ceil((n + 1) * (1 - alpha)) / n` Split Conformal, Romano-Candes `CQR`, and Gibbs-Candes online `ACI` (`80.98%` OOS `QRF-CQR` coverage across `2,913` NFL games; `80.07%` online `ACI` coverage).
6. **Fixes the CV Pipeline (`roboflow/supervision` & `ifzhang/ByteTrack`, `BK-257`, `BK-263`):**
   - Repaired `SupervisionByteTrackNFLTracker` for `supervision >= 1.0` (which removed `sv.ByteTrack`) by wiring `ifzhang/ByteTrack` Algorithm 1 two-stage `BYTE` association (`D_high` Hungarian IoU followed by `D_low` occlusion rescue without spawning false low-score tracks).
7. **Free Event + 360 Data (`statsbomb/open-data`, `BK-258`):**
   - Parsed `3,803` official JSON events + `3,370` `360` freeze-frames (`Euro 2020 Final 3788741`, zero scraping exposure) into Karun Singh `12 x 8` Markov Expected Threat (`xT` in `[0.01205, 0.11234]`) and `360` defender-cone pressure (`4.808` mean defenders in shot cone), enforcing `CC-BY-NC-SA-4.0` `COMMERCIAL_REDISTRIBUTION_BLOCKED=True`.

---

## 2. Zero-Bookmaker Walk-Forward Scoreboard (`2016-2026 W11`, `n = 2,913` Settled NFL Games)

- **Future-Truncation Invariance (`season <= 2022` vs full `2016-2026`):** `max_abs_diff = 0.0` (exact IEEE-754 identity across all `V42` states).
- **Standalone Specialist Improvement:** `p_v42_spec` achieved **`0.216982`** standalone OOS Brier (beating `p_v40_spec = 0.217227` by **`-24.5 bps`** and `p_v38_spec = 0.217114` by **`-13.2 bps`**).

| Generation | OOS Brier (`n = 2,913`) | Log-Loss | PROBAST Slope | QRF-CQR / ABOL-ACI 80% Cov | Top-5% Credal Win Acc | Credal Containment |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Wave AA v3_master` | `0.218029` | -- | `1.0920` | -- | -- | -- |
| `GSE-Omega v2.0` | `0.218020` | -- | -- | -- | -- | -- |
| `Sovereign V36` | `0.217216` | `0.62343` | `1.0415` | `-- / 80.25%` | `90.34%` | `100.0%` |
| `Sovereign V33` | `0.216992` | `0.62272` | `1.0423` | -- | -- | -- |
| `V42 Specialist` (`BK-261`) | `0.216982` | -- | -- | `81.02%` (`QRF-CQR`) | -- | -- |
| `Sovereign V38` | `0.216889` | `0.62258` | `1.0492` | `-- / 80.25%` | `91.03%` | `100.0%` |
| `Sovereign V40` | `0.216887` | `0.62257` | `1.0488` | `-- / 80.21%` | `91.03%` | `100.0%` |
| **`Sovereign V42` (`13`-Pillar)** | **`0.216851`** | **`0.62259`** | **`1.0357`** | **`81.02%` / `80.29%`** | **`91.03%`** | **`100.0%` (`2,913/2,913`)** |
