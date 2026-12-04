# Deep Research Report: Correlated SGP Copulas, Multivariate Kelly Sizing & Wiring Drift Control (2026-12-02)

Date: `2026-12-02`
Branch: `feat/antigravity-overnight-deep-extraction-2026-12-02`
Stage Boundary: Pre-Stage-5 copula estimation strictly uses zero bookmaker features (`bookmaker_features_count = 0`); Stage 5 compares Student-t joint probabilities against posted SGP odds with fail-closed `PASS` gating.

---

## 1. Live-Verified Primary Research Bibliography (OpenAlex API)

All 10 Wave 2 citations below were directly resolved and verified against `https://api.openalex.org/works` on `2026-12-02` (`24/24` total verified DOIs in `brain/feeds/2026-12-02/frontier_deep_research_2026_12_02.jsonl`):

| # | Year | Authors | Title | Verified DOI | GSE Subsystem |
|---|---:|---|---|---|---|
| 1 | 2026 | Tepelyan & Lam | Efficient Multivariate Kelly Optimization Reveals Sigmoidal Scaling Laws | `10.48550/arxiv.2604.24723` | `stage5_ev_sizing` |
| 2 | 2026 | Watts | Modeling the Joint Distribution of Box Score Statistics: A Gaussian Copula Approach | `10.48550/arxiv.2611.10152` | `stage2_simulator` |
| 3 | 2025 | Cheng, Vatter & Nagler | Vine Copulas as Differentiable Computational Graphs | `10.48550/arxiv.2506.13318` | `stage5_ev_sizing` |
| 4 | 2021 | Czado & Nagler | Vine Copula Based Modeling | `10.1146/annurev-statistics-040220-101153` | `stage5_ev_sizing` |
| 5 | 2026 | Poluri | How Many Trades Before You Trust Kelly? Fractional Kelly Sizing Under Parameter Uncertainty | `10.2139/ssrn.7549165` | `stage5_ev_sizing` |
| 6 | 2021 | Uhrin, Sir & Hubacek | Optimal sports betting strategies in practice: an experimental review | `10.1093/imaman/dpaa029` | `stage5_ev_sizing` |
| 7 | 2018 | Metel | Kelly Betting on Horse Races with Uncertainty in Probability Estimates | `10.1287/deca.2017.0359` | `stage5_ev_sizing` |
| 8 | 2023 | Ramdas, Grunwald & Vovk | Game-Theoretic Statistics and Safe Anytime-Valid Inference | `10.1214/23-sts894` | `stage1c_calibration` |
| 9 | 2026 | Koning & van Meer | Anytime validity is free: inducing sequential tests | `10.1093/jrsssb/qkag050` | `stage1c_calibration` |
| 10 | 2020 | Andersen, Hassel & Hvattum | In-game betting and the Kelly criterion | `10.13164/ma.2020.06` | `stage5_ev_sizing` |

---

## 2. Mathematical Architecture Implemented Across Repos

### 2.1 Pure-Stdlib Copula & Correlated Kelly Kernels (`Beexly/galaxy-math-core`)
Implemented in `python/galaxy_math_core/copula_kelly.py` with zero external dependencies (`dependencies = []`) and exported in `__init__.py` (`20/20` pytest, `ruff` clean):
1. **Tie-Adjusted Kendall's `tau_b` -> Elliptical Correlation:**
   - Computes rank concordance `(C - D) / sqrt((C + D + T_y)(C + D + T_x))` invariance against monotonic player stat transforms (e.g., passing yards, TD count, carries).
   - Maps elliptical parameter `rho = sin(pi * tau_b / 2)`.
2. **Exact Cholesky PSD Shrinkage:**
   - Symmetrizes pairwise empirical correlation matrix `R` and performs 32-step binary search over `lambda in [0, 1]` on `(1 - lambda) * R + lambda * I - min_eig * I` (`min_eig = 1e-4`), repairing indefinite matrices while leaving well-conditioned SPD matrices untouched (`lambda = 0.0`).
3. **Student-t Copula Joint Probability & Tail Dependence (`df = 6.0`):**
   - Exact pure-stdlib `student_t_cdf`, `student_t_ppf`, and 32-point Gauss-Legendre conditional CDF integration (`bivariate_student_t_joint_prob`), strictly respecting Frechet-Hoeffding bounds `[max(0, p1 + p2 - 1), min(p1, p2)]`.
   - Captures symmetric tail dependence `lambda_t(rho, nu) = 2 * F_{t_{nu+1}}(-sqrt((nu + 1)(1 - rho)/(1 + rho)))`, resolving Gaussian copula underestimation of joint blowup/bust tail events on correlated SGP props.
4. **Baker-McHale Multivariate Correlated Kelly Allocator (`correlated_multivariate_kelly`):**
   - Shrinks excess expectation by `(edge^2) / (edge^2 + prob_se^2)` and fails closed (`pass_mask = True`, fraction `0.0`) whenever `edge <= 0` or `edge <= prob_se`.
   - Builds exact binary-payoff return covariance `Sigma_ij = rho_psd_ij * d_i * d_j * sqrt(p_i(1 - p_i) p_j(1 - p_j))` and solves `max_f mu^T f - 0.5 f^T Sigma f` via projected gradient ascent over `{0 <= f_i <= max_single / fractional, sum(f) <= max_total / fractional}`.
   - Mirrored identically in TypeScript (`packages/prediction-engine/src/nfl/omega-v56-shadow4-fusion.ts`, `10/10` `tsx --test` passing).

---

## 3. Empirical 2026 NFL Same-Game Prop Copula Receipt (`gse-ml-service`)

Executed `python -m app.calibration.sgp_correlated_kelly_audit` on live `nflreadpy.load_player_stats([2026])` regular-season team-games (`n_team_games = 357`, `bookmaker_features_count = 0`), saved to `docs/engine/research/2026-12-02/sgp_copula_kelly_2026_empirical_receipt.json`:

| Pair | Kendall `tau_b` | Elliptical `rho_psd` | Student-t (`df=6`) Tail Dep `lambda_t` | Direction |
|---|---:|---:|---:|---|
| `qb_passing_yards` vs `wr1_receiving_yards` | `0.441028` | `0.638667` | `0.254097` | Strong positive co-movement |
| `qb_passing_yards` vs `qb_attempts` | `0.458030` | `0.658988` | `0.269342` | Volume-driven positive |
| `qb_passing_yards` vs `qb_passing_tds` | `0.350621` | `0.523331` | `0.182416` | Positive scoring stack |
| `qb_attempts` vs `rb1_carries` | `-0.122996` | `-0.192003` | `0.014785` | Negative game-script substitution |

- **PSD Shrinkage Required:** `0.0` (matrix naturally SPD on 357 team-games).
- **Stage-5 Joint Pricing Example (`p1 = p2 = 0.525`, `rho = 0.638667`, `df = 6`):**
  - Independent product: `0.275625`
  - Student-t copula joint probability: `0.385575` (`correlation_lift = +0.109950`)
  - Against illustrative book SGP price `3.35` (`0.298507` implied): `edge = +0.087068`, `shrunk_kelly_fraction = 0.025781`.

---

## 4. Monorepo Wiring & Morning Operations Receipts

1. **High-Signal Orphan Reduction (`packages/prediction-engine/src/index.ts`):**
   - Exported 7 verified, collision-free pure TS modules (`logOddsPool`, `research/weighting`, `research/types`, `backtest/grading`, `backtest/validate`, `edge-lab/kernel/numeric` special functions, and `meetsCrossNightConfirmation`).
   - Re-ran `scripts/ops/audit_monorepo_wiring_2026_12_02.py`:
     - Total audited modules: `1,520`
     - `A_WIRED_ACTIVE`: **952** (up from `942`)
     - `B_HIGH_SIGNAL_ORPHAN`: **465** (down from `474`)
     - `C_SCRIPT_OR_OFFLINE`: `33`
     - `D_SUPERSEDED_OR_STUB`: `70`
   - Enforced permanently by `scripts/ops/check_wiring_drift.py` (`--max-orphans 465`).
2. **Read-Only Neon Morning Audit (`docs/ops/neon_morning_health_audit_2026_12_02.json`):**
   - `public.odds` latest `fetchedAt`: `2026-12-02 13:48:07.027000` (`39,968` rows in last 48h).
   - `public.picks` last 7d: all `v5.3.1` rows remain unpublished (`isPublished = false`); latest published entries remain the MNF Week 12 founder-verified picks (`GSE_SOVEREIGN_V69_FOUNDER_OVERRIDE`, `2026-12-01`).
   - `public.picks_snapshot`: `7` snapshots in last 7d (`6` current), latest `2026-12-01 01:08:42 UTC`.
