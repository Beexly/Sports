# Galaxy Sports Edge Full-Stack Autonomous Accuracy, DFS, Self-Learning & Revenue Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform Galaxy Sports Edge from siloed one-off scripts and half-wired web surfaces into one unified, 24/7 self-learning, contest-optimal DFS + high-precision prediction + verifiable revenue & grant-ready platform over a disciplined 20-hour, 10-task engineering overhaul.

**Architecture:** Unifies all five broken layers into one closed loop: (1) multi-season (`2019–2026`) purged walk-forward ML market-residual + calibrated physics + snap-by-snap JEV engine eliminating all `14` audited Cycle 16 bugs; (2) contest-aware stochastic DFS field simulator (`50-Man League`, Cash, MME, live-scratch Showdown) exposed via live `gse-ml-service` (Railway) straight into `galaxysportsedge.com/dfs` (killing the fake `$0`-salary `ILLUSTRATIVE_DFS` fallback); (3) automated nightly self-learning loop + 3-leg Challenger-vs-Champion promotion gate across GitHub Actions, Cloudflare Workers/R2, Neon Postgres, Arize, Sentry, and `data/mind_staging/` (for the single-writer Windows trainer); (4) pre-kickoff Neon Merkle proof commitments marching `/record` from `53/200` locked to `200/200` CLV-backed verified picks + real paid-member Sniper/CSV delivery after Stripe/Whop checkout; and (5) live regeneration of Monday Night Football (`CIN @ WAS`) + Thursday's Week 12 Thanksgiving 5-Game Pack (`$14`) + verifiable Proof-API Grant/Investor Packet (`$350k+` non-dilutive cloud credits).

**Tech Stack:** Python 3.12 (`numpy`, `scipy.optimize.milp` HiGHS, `pandas`, `pyarrow`, `lightgbm`, `scikit-learn`, `fastapi`, `pytest`), TypeScript / Next.js (`apps/web`, `packages/prediction-engine`, `packages/mcp-equations-server`, `vitest`), Prisma + Neon PostgreSQL 17 (`pg_cron`), Cloudflare Workers + R2, Railway, Vercel, GitHub Actions, Stripe + Whop, Sentry, Arize, PostHog.

**Spec:** Grounded in verified repo truth from `docs/predictions/research/2026-11-22/WEEK11-SUNDAY-DAYTIME-FORENSIC-AUTOPSY-AND-SNF-CARD-2026-11-22.md`, `AGENTS.md`, `apps/web/lib/ledger/verified-ledger.json`, `apps/web/lib/fantasy/engine-slate.ts`, `gse-ml-service/app/main.py`, `ACTIVATION_COCKPIT.md`, and `GOOGLE_AZURE_LEVERAGE_MAP.md`.

```mermaid
flowchart LR
    D["2019-2026 PBP + FTN + NGS + Live Edge Workers (CF/ESPN/DK/Pinnacle)"] --> M["Pillar 1: Purged Walk-Forward ML + Physics + JEV + Discrete 1Q/1H"]
    M --> G["Sniper Stage-5 Gate (OOF CIR + Divergence Firewall + |rho|<=0.35)"]
    M --> DFS["Pillar 2: 50-Man Field Simulator + Live-Scratch Showdown MILP"]
    G --> MLS["gse-ml-service (Railway) + Neon Merkle Ledger + CF R2 Proofs"]
    DFS --> MLS
    MLS --> WEB["Pillar 4: galaxysportsedge.com (/dfs, /record, /packages, /llms.txt) + Stripe/Whop + Social Funnel"]
    WEB --> LOOP["Pillar 3: Nightly Self-Learning Loop (Grade -> Arize/Sentry/Mind -> 3-Leg Challenger Gate)"]
    LOOP --> M
```

## Five Verified System-Wide Disconnects This Plan Permanently Eliminates

1. **Zero Closed-Loop Self-Learning:** `autonomy-cycle` defaults to `dry-run`; GitHub Actions (`gse-connected-5stage-gameday-orchestrator.yml`, `gse-site-wide-autonomous-fabric.yml`) run `PUBLIC_PICKS_ENABLED="false"` with `contents: read` and discard artifacts into 14-day zips; `gse-ml-service` serves untrained random stubs (`free_energy`, `mps`, `irl`) and uncalibrated `etkf`; weekly slates ran one-off scripts with hardcoded scalars (`0.962 * 0.922`, `0.92 * 0.84`, `50 + 180*edge`).
2. **Broken Live Website Product Surfaces (`/dfs`, `/record`, `/packages`):** `apps/web/app/api/cron/engine-dfs-slate/route.ts` still reports `salary: 0 ("NOT REAL")`, `ownership: 0.5 ("ASSUMED")`, and falls back to fictional `ILLUSTRATIVE_DFS`; `apps/web/lib/ledger/verified-ledger.json` is stuck at `53/200` locked (`pipeline.units: -324.28u`, zero NFL slate commitments); `export_sealed_slate_to_web.py` emits only static Nov 18 `PASS` rows without paid-member Sniper/CSV delivery.
3. **14 Audited Cycle 16 Projection/Prop/Period Code Bugs:** Backup QBs (`Milton $4.7k`, `McCord $4.5k`) inherited `100%` of starter `off_pass_gross` (`pass3:407-412`); hardcoded `-11.3%` RB rush cut (`pass3:779,812`) caused `+11.52y` bias; `<20%` snap exit games shrunk `4–7` GP bell-cows (`Coleman/Hall/Etienne/Barkley`); `Dirichlet(15.5) x Poisson` over-dispersed catches (`77%` in IQR vs `50%` target -> `Tier B` `5-14`); hardcoded `-22.7%` FGA cut (`pass3:433`) broke `fg_made` (`2-6`); `28%` `DNP=0` worlds corrupted `Q`-tag props (props VOID on DNP); missing `+2.6` dome baseline + `0.55/0.50` shrinkage compressed `TEN@DAL` (`48.8` vs `81`); continuous `Dirichlet` `1Q` scores had `0%` mass at `0-0`/`3-0` (`1Q` `4-11-1`); `pass_share` floor `0.44` missed run-heavy leads (`CHI 23 att`, `PHI 21 att`); Stage 5 bypassed `correlated_card_optimizer.py` (`5` correlated `LV` losses = `-5.0u`).
4. **Catastrophic DFS MILP Defects:** Cash/Single-Entry passed `{}` empty covariance & `require_qb_stack=False` (`solve_pass3:64-66`); `min(0.0, 2.0*corr)` actively penalized `Lamb + Pickens (60.0 pts)` double-stacks (`solve_sun_mon:323-324`); zero `50-Man` field simulator; zero live ESPN `Out` gate on Showdown (`Demarcus Robinson` left in `4/10` SNF builds).
5. **Broken Windows MCP Hook Blocking Cloud Connectors:** `jsonhook__soc-gate_PreToolUse_0_0` fails with `'_in' is not recognized`, blocking live `Railway`, `Stripe`, `Supabase`, `Sentry`, `Arize`, `Notion`, and `GCP` MCP calls until diagnosed and fixed cleanly through documented config.

## Global Constraints

- **Zero Hindsight / Zero Leakage:** Every Week 11 (`2026-11-22`) evaluation trains strictly on `2019–2026 Weeks 1–10`. Week 11 actuals (`incl. SNF MIN@SF`) enter training ONLY after OOS verification passes, to produce MNF (`CIN @ WAS`) & Thanksgiving Week 12 (`Nov 26`).
- **Honest Statistical Contract (`AGENTS.md`):** Never fabricate win rates, never display `%` confidence (integer `XX/100` only), never bet uncalibrated noise; enforce strict `PASS` discipline (`SNIPER` precision over volume) and explicit active-only prop conditioning ($\mathbb{P}(Y \mid \text{ACTIVE})$, `0%` DNP zeros).
- **Zero Cash Burn During Build (`UNCOMPRESSED-INTELLIGENCE ZERO-WASTE`):** Local vectorized NumPy/SciPy/LightGBM + free GitHub Actions / Cloudflare / Neon / OpenRouter free lanes; `$0` cloud GPU spend; never write `brain/mind.jsonl` directly (stage trainer-ready records in `data/mind_staging/`).
- **Zero Public Paywall Leak & Guardrail Parity:** Public web/social surfaces render plain-English game-environment analytics + transparent `PASS` notes only; `node scripts/trust-gate.mjs`, `node apps/mobile/scripts/lint-rules.js`, and `python scripts/guardrails/connected-workflow-dossier-guard.py` must exit `0`.
- **No Unapproved Live Env Flips or Financial Applications:** Never flip `PUBLIC_PICKS_ENABLED` or submit founder-only grant/EIN applications automatically; stage verified packets and dry-run receipts for founder sign-off.

## Review Focus

1. **Returning bell-cow RB (`<= 5` GP with `<20%` snap injury-exit week, e.g., `Jonah Coleman`, `Breece Hall`, `Travis Etienne Jr.`):** Must exclude injury-exit games from active GP denominator and avoid backup shrinkage — pinned in **Task 2 (`test_returning_bellcow_rb_excludes_injury_exit_weeks`)**.
2. **Low-salary spot-starter QB (`<= $5,000`, `< 3` starts, e.g., `Joe Milton III`, `Kyle McCord`):** Must apply backup-QB tier prior instead of inheriting QB1 season averages and be banned from unstacked Cash/50-Man lineups — pinned in **Task 4 (`test_backup_qb_tier_prior_and_naked_ban`)**.
3. **Pre-kickoff active/inactive flip (`Mike Evans` ACTIVE / `Demarcus Robinson` OUT with blank DK CSV `Status=""`):** Props must condition on `active == 1.0` (`0%` DNP zeros), and live ESPN `Out` players must hard-zero (`ub[i] == 0.0`) in Classic & Showdown MILPs — pinned in **Task 2 & Task 4 (`test_prop_worlds_condition_on_active_zero_dnp`, `test_live_espn_inactive_hard_zeroed_in_milp`)**.
4. **High-total dome shootout (`market_total >= 50.0`, e.g., `TEN@DAL 55.5 -> 81`, `CIN@WAS 55.0`) + `1Q` discrete tie/zero mass:** Must include `+2.6` indoor baseline + RZ TD% matchup interaction, positive shootout WR1+WR2 tail synergy, and discrete `{0, 3, 6, 7, 10, 14}` `1Q` atoms with `P(Q1==0) in [0.34, 0.48]` — pinned in **Task 2 (`test_dome_shootout_uncompressed_and_q1_discrete_atoms`)**.
5. **Website `/dfs` or `/packages` failing closed without serving `$0`-salary fiction or leaking paid picks:** `/dfs` must serve real DraftKings salaries from `gse-ml-service` (or explicit empty-unavailable state, never `ILLUSTRATIVE_DFS`), and paid member endpoints must deliver Sniper Cards + CSVs ONLY after verified Whop/Stripe unlock — pinned in **Task 5 & Task 8 (`test_web_dfs_never_serves_zero_salary_fiction`, `test_paid_member_receives_sniper_card_public_redacted`)**.

---

## Pillar 1 — Multi-Season Walk-Forward ML, Prop Calibration & Period Physics (Hours 0–6)

### Task 1: Multi-Season (`2019–2026 W11`) Zero-Leakage Feature Store & Ground-Truth Replay Harness

**Files:**
- Create: `intelligence/audit/multi_season_walkforward_harness.py`
- Create: `data/nflverse/week11_sunday_actuals_2026_11_22.json`
- Test: `tests/audit/test_multi_season_walkforward_harness.py`

**Interfaces:**
- Consumes: `C:\workspace\gse-lab-20260919\data\pbp_2019..2021.csv.gz`, `data/nflverse/games_harness_rows.jsonl`, `data/nflverse/pbp_2026_w1_w10.parquet`, `data/nflverse/ftn_charting_2024..2026_w1_w10.parquet`, `data/nflverse/advstats_week_*`, `data/engine/nov22_sun_mon_jev_pass3_worlds_2026_11_21.npz`, `data/engine/nov22_sun_mon_360_stage5_verdicts_2026_11_21.json`.
- Produces:
  - `load_settled_week11_sunday_ground_truth(repo_root: Path) -> dict[str, Any]`
  - `build_multi_season_feature_frame(repo_root: Path, max_season: int = 2026, max_week: int = 10) -> pd.DataFrame`
  - `evaluate_prop_and_period_calibration(sim_archive: Mapping[str, Any], verdicts: Mapping[str, Any], actuals: Mapping[str, Any]) -> dict[str, Any]`
  - `evaluate_dfs_portfolio_backtest(lineups: Sequence[Mapping[str, Any]], actual_dk_pts: Mapping[str, float], field_scores: np.ndarray) -> dict[str, Any]`

- [ ] **Step 1: Write the failing test in `tests/audit/test_multi_season_walkforward_harness.py`**
```python
from pathlib import Path
from intelligence.audit.multi_season_walkforward_harness import (
    build_multi_season_feature_frame,
    evaluate_prop_and_period_calibration,
    load_settled_week11_sunday_ground_truth,
)

def test_week11_baseline_reproduces_cycle16_forensics():
    repo = Path(__file__).resolve().parents[2]
    actuals = load_settled_week11_sunday_ground_truth(repo)
    assert len(actuals["games"]) == 11  # 10 daytime + MIN@SF SNF final
    assert actuals["games"]["TEN@DAL"]["actual_total"] == 81
    assert actuals["players"]["Joe Milton III"]["dk_pts"] == 6.3
    report = evaluate_prop_and_period_calibration(actuals["cycle16_npz"], actuals["cycle16_verdicts"], actuals)
    assert abs(report["by_market"]["rush_yds"]["signed_bias"] - 11.52) < 0.5
    assert report["iqr_coverage_pct"] > 0.62

def test_multi_season_feature_frame_zero_leakage():
    repo = Path(__file__).resolve().parents[2]
    df = build_multi_season_feature_frame(repo, max_season=2026, max_week=10)
    assert len(df) >= 500
    assert int(df.loc[df["season"] == 2026, "week"].max()) <= 10
```
- [ ] **Step 2: Run test to verify it fails**
Run: `pytest tests/audit/test_multi_season_walkforward_harness.py -v`
Expected: `FAIL` with `ModuleNotFoundError`.
- [ ] **Step 3: Snapshot final Week 11 Sunday ESPN boxscores (`11` games incl. `MIN @ SF` SNF) to `data/nflverse/week11_sunday_actuals_2026_11_22.json` and implement `intelligence/audit/multi_season_walkforward_harness.py` enforcing strict `(season, week) <= (max_season, max_week)` as-of filters.**
- [ ] **Step 4: Run test to verify it passes**
Run: `pytest tests/audit/test_multi_season_walkforward_harness.py -v`
Expected: `PASS` (`2 passed`).
- [ ] **Step 5: Commit**
```bash
git add intelligence/audit/multi_season_walkforward_harness.py data/nflverse/week11_sunday_actuals_2026_11_22.json tests/audit/test_multi_season_walkforward_harness.py
git commit -m "feat(audit): add multi-season zero-leakage walk-forward benchmark and Week 11 ground-truth fixture"
```

---

### Task 2: Purged Walk-Forward Market-Residual ML Stack, Calibrated Prop Dispersion & Discrete Drive `1Q/1H` Physics

**Files:**
- Create: `intelligence/models/market_residual_ml_stack.py`
- Create: `intelligence/models/prop_distribution_calibrator.py`
- Create: `intelligence/models/period_and_total_engine.py`
- Modify: `scripts/ops/refresh_nov22_sun_mon_all_layers.py:151-265`
- Modify: `scripts/ops/run_nov22_sun_mon_jev_pass3_and_variations.py:296-455,523-610,778-828,1135-1150`
- Test: `tests/models/test_accuracy_overhaul_models.py`

**Interfaces:**
- Consumes: `build_multi_season_feature_frame` (Task 1), `detect_injury_decoy_or_pitch_count_trap` (`week8_forensic_kernels.py`).
- Produces:
  - `train_purged_market_residual_stack(train_df: pd.DataFrame, embargo_weeks: int = 1) -> ResidualModelBundle` (Ridge + LightGBM market-residual total/margin learners trained strictly on purged folds)
  - `compute_healthy_role_usage(pbp_by_week: Mapping[int, Mapping[str, float]], snap_pct_by_week: Mapping[int, float], dk_salary: float, max_pos_salary: float) -> dict[str, float]`
  - `fit_walkforward_dispersion_params(pbp_train: pd.DataFrame) -> dict[str, float]`
  - `simulate_conditional_active_props(team_ctx, players, worlds_team_stats, dispersion_cfg, rng) -> dict[str, np.ndarray]`
  - `simulate_drive_stall_field_goals(team_pts, opp_pts, is_q4_trailing_9plus, rz_conv_prob, fg_priors, rng) -> np.ndarray`
  - `compute_layered_game_expectation(game_ctx, market_layer1, residual_bundle, mode: str = "layered_stack") -> dict[str, float]`
  - `simulate_discrete_period_scores(mu_aw: float, mu_hm: float, q1_share_shift: float, h1_share_shift: float, n_worlds: int, rng) -> dict[str, np.ndarray]`
  - `simulate_correlated_team_volume(team_pts, opp_pts, base_pass_rate, is_indoor, rng) -> dict[str, np.ndarray]`

- [ ] **Step 1: Write the failing tests in `tests/models/test_accuracy_overhaul_models.py`**
```python
import numpy as np
from intelligence.models.prop_distribution_calibrator import (
    compute_healthy_role_usage,
    simulate_conditional_active_props,
    simulate_drive_stall_field_goals,
)
from intelligence.models.period_and_total_engine import (
    compute_layered_game_expectation,
    simulate_discrete_period_scores,
)

def test_returning_bellcow_rb_excludes_injury_exit_weeks():
    # Week 4 injury exit (2 carries, 8% snaps) must not drag down 20-carry healthy rate
    pbp = {4: {"rush_att": 2, "rush_yds": 5}, 8: {"rush_att": 21, "rush_yds": 98}, 9: {"rush_att": 19, "rush_yds": 89}, 10: {"rush_att": 23, "rush_yds": 106}}
    snaps = {4: 0.08, 8: 0.74, 9: 0.71, 10: 0.78}
    out = compute_healthy_role_usage(pbp, snaps, dk_salary=6300.0, max_pos_salary=6300.0)
    assert out["healthy_gp"] == 3
    assert out["rush_att_pg"] >= 19.5

def test_prop_worlds_condition_on_active_zero_dnp():
    rng = np.random.default_rng(7)
    out = simulate_conditional_active_props(
        team_ctx={"team": "SF", "pass_yds_mu": 240.0},
        players=[{"name": "Mike Evans", "position": "WR", "status": "Q", "target_share": 0.24, "catch_rate": 0.63, "ypr": 14.5}],
        worlds_team_stats={"team_pass_att": np.full(5000, 32.0), "team_pass_yds": np.full(5000, 240.0)},
        dispersion_cfg={"target_conc": 42.0, "ypr_shape": 4.2},
        rng=rng,
    )
    # Zero DNP zero-inflation: 0-catch rate should be Poisson/Binomial ~<=5%, never >=28%
    assert float(np.mean(out["receptions"][:, 0] == 0)) < 0.08
    assert float(np.mean(out["rec_yds"][:, 0])) >= 42.0

def test_dome_shootout_uncompressed_and_q1_discrete_atoms():
    rng = np.random.default_rng(11)
    exp = compute_layered_game_expectation(
        {"indoor": True, "off_rz_td_aw": 0.62, "off_rz_td_hm": 0.68, "def_rz_td_aw": 0.66, "def_rz_td_hm": 0.64, "db_out_count": 2, "pace_sec": 25.4},
        market_layer1={"total": 55.5, "home_spread": -8.0},
        residual_bundle=None,
        mode="layered_stack",
    )
    assert 51.5 <= exp["total_mean"] <= 59.5  # Never compressed down to 48.78
    per = simulate_discrete_period_scores(23.5, 31.5, 0.0, 0.0, 10000, rng)
    q1_vals = set(np.unique(per["q1_aw"]).tolist())
    assert q1_vals.issubset({0, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 24, 28})
    p_zero = float(np.mean(per["q1_aw"] == 0))
    assert 0.25 <= p_zero <= 0.55

def test_fg_made_zero_global_deflator():
    rng = np.random.default_rng(19)
    fg = simulate_drive_stall_field_goals(
        team_pts=np.full(5000, 20.0), opp_pts=np.full(5000, 27.0),
        is_q4_trailing_9plus=np.zeros(5000, dtype=bool),
        rz_conv_prob=0.52, fg_priors={"team_eb_fga": 2.15, "p_fg_make": 0.85}, rng=rng,
    )
    assert 1.65 <= float(np.mean(fg)) <= 2.15
```
- [ ] **Step 2: Run test to verify it fails**
Run: `pytest tests/models/test_accuracy_overhaul_models.py -v`
Expected: `FAIL` with `ModuleNotFoundError`.
- [ ] **Step 3: Implement `market_residual_ml_stack.py`, `prop_distribution_calibrator.py`, and `period_and_total_engine.py`, and wire into `refresh_nov22_sun_mon_all_layers.py` & `run_nov22_sun_mon_jev_pass3_and_variations.py` (deleting `0.962*0.922` RB cuts, `0.92*0.84` FG cut, `Dirichlet` `1Q`, and `0.72` Q-DNP prop zeros; persisting all `11` prop arrays to `.npz`; widening `pass_share` floor `0.44 -> 0.34`).**
- [ ] **Step 4: Run unit tests + W1–10 $\to$ W11 OOS benchmark**
Run: `pytest tests/models/test_accuracy_overhaul_models.py -v`
Expected: `PASS` (`4 passed`), AND OOS Nov 22 replay satisfies `rush_yds` bias in `[-2.5, +2.5]` yds, `fg_made` bias in `[-0.15, +0.15]`, overall `.npz` IQR in `[47.0%, 53.5%]`, `80%` coverage in `[77.0%, 83.5%]`.
- [ ] **Step 5: Commit**
```bash
git add intelligence/models/market_residual_ml_stack.py intelligence/models/prop_distribution_calibrator.py intelligence/models/period_and_total_engine.py scripts/ops/refresh_nov22_sun_mon_all_layers.py scripts/ops/run_nov22_sun_mon_jev_pass3_and_variations.py tests/models/test_accuracy_overhaul_models.py
git commit -m "feat(engine): replace Cycle 16 magic cuts with purged walk-forward ML, calibrated dispersion, and discrete 1Q/1H physics"
```

---

### Task 3: Walk-Forward OOF Calibration, Disagreement Anomaly Firewall & Uncorrelated Sniper Card Gate

**Files:**
- Create: `intelligence/gates/sniper_stage5_conjunction_gate.py`
- Modify: `intelligence/portfolio/correlated_card_optimizer.py:93-200`
- Modify: `scripts/ops/run_nov22_sun_mon_jev_pass3_and_variations.py:927-1100`
- Test: `tests/gates/test_sniper_stage5_conjunction_gate.py`

**Interfaces:**
- Consumes: `evaluate_prop_and_period_calibration` (Task 1), `ConformalCalibrator` (`intelligence/gates/conformal_pass_discipline.py`), `oof_logit_temp_calibration.py`, `construct_uncorrelated_game_card` (`correlated_card_optimizer.py`).
- Produces:
  - `calibrate_stage5_probability(raw_prob: float, market_kind: str, healthy_gp: int, oof_calibrator: Mapping[str, Any]) -> tuple[float, int]`
  - `detect_unexplained_market_divergence(sim_mean: float, market_line: float, empirical_sd: float, has_verified_catalyst: bool) -> dict[str, Any]`
  - `build_sniper_and_research_cards(period_cands: Sequence[Mapping[str, Any]], prop_cands: Sequence[Mapping[str, Any]], hit_vectors: Mapping[str, np.ndarray], conformal_advisories: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]`

- [ ] **Step 1: Write the failing tests in `tests/gates/test_sniper_stage5_conjunction_gate.py`**
```python
import numpy as np
from intelligence.gates.sniper_stage5_conjunction_gate import (
    build_sniper_and_research_cards,
    detect_unexplained_market_divergence,
)

def test_unexplained_divergence_quarantines_stale_rb_under():
    res = detect_unexplained_market_divergence(sim_mean=55.9, market_line=71.5, empirical_sd=8.0, has_verified_catalyst=False)
    assert res["publishAllowed"] is False
    assert res["decision"] == "PASS_UNEXPLAINED_DIVERGENCE"

def test_single_game_period_stack_capped_at_one_side():
    rng = np.random.default_rng(3)
    lv_win = (rng.random(2000) < 0.35).astype(float)
    periods = [
        {"id": f"LV_{p}", "matchup": "LV@DEN", "market_family": "side", "period": p, "calibrated_prob": 0.66, "market_fair_prob": 0.50, "wilson_lower_90": 0.62, "edge_vs_market": 0.16, "publishAllowed": True}
        for p in ("full_spread", "full_ml", "1h_spread", "1h_ml", "1q_spread")
    ]
    hvs = {c["id"]: lv_win for c in periods}
    bundle = build_sniper_and_research_cards(periods, [], hvs, {"LV@DEN": {"verdict": "COVERED"}})
    lv_pub = [x for x in bundle["sniper_card"] + bundle["standard_card"] if x["matchup"] == "LV@DEN" and x["publishAllowed"]]
    assert len(lv_pub) == 1
```
- [ ] **Step 2: Run test to verify it fails**
Run: `pytest tests/gates/test_sniper_stage5_conjunction_gate.py -v`
Expected: `FAIL` with `ModuleNotFoundError`.
- [ ] **Step 3: Implement `sniper_stage5_conjunction_gate.py`, extend `correlated_card_optimizer.py` with joint period-side cap (`max 1 side/spread/ML per game`, `max 1 prop per athlete`, `|rho| <= 0.35`), and replace `pass3`'s linear `50 + 180*edge` gate.**
- [ ] **Step 4: Run test + W1–W11 walk-forward ECE check**
Run: `pytest tests/gates/test_sniper_stage5_conjunction_gate.py -v`
Expected: `PASS` (`2 passed`), OOS `4-bin ECE <= 0.035`, monotonic `SNIPER / Tier A > Tier B > Tier C`.
- [ ] **Step 5: Commit**
```bash
git add intelligence/gates/sniper_stage5_conjunction_gate.py intelligence/portfolio/correlated_card_optimizer.py scripts/ops/run_nov22_sun_mon_jev_pass3_and_variations.py tests/gates/test_sniper_stage5_conjunction_gate.py
git commit -m "feat(gates): add OOF Sniper conjunction gate, divergence firewall, and single-side per-game correlation cap"
```

---

## Pillar 2 — Contest-Aware Stochastic DFS Engine & Live Web `/dfs` Unification (Hours 6–10)

### Task 4: Stochastic Contest Field Simulator (`50-Man League`, Cash, MME & Live-Scratch Showdown)

**Files:**
- Create: `intelligence/dfs/contest_field_simulator.py`
- Modify: `C:\Users\Garrett\gse-ml-service\app\models\dfs_v2.py:100-373`
- Modify: `scripts/ops/dfs_stochastic_milp_optimizer.py:145-265`
- Modify: `scripts/ops/solve_nov22_pass3_exhaustive_multisurface_personal_plays.py:43-280`
- Modify: `scripts/ops/solve_nov22_sun_mon_exhaustive_personal_plays.py:298-333`
- Test: `tests/dfs/test_contest_field_simulator.py`

**Interfaces:**
- Consumes: `worlds_dk` (`(N_WORLDS, N_PLAYERS)` from Task 2), live ESPN inactive map.
- Produces:
  - `compute_qb_starter_projection_prior(qb_row: Mapping[str, Any], team_off_pass_gross: float, implied_team_total: float) -> dict[str, float]`
  - `compute_conditional_tail_stack_synergy(worlds_dk: np.ndarray, pool: Sequence[Mapping[str, Any]], game_totals: Mapping[str, float]) -> dict[tuple[int, int], float]`
  - `simulate_opponent_field_lineups(pool: Sequence[Mapping[str, Any]], ownership_probs: np.ndarray, field_size: int = 49, n_fields: int = 250, seed: int = 42) -> np.ndarray`
  - `solve_50man_league_optimal_lineups(pool: Sequence[Mapping[str, Any]], worlds_dk: np.ndarray, opponent_fields: np.ndarray, weekly_1st_weight: float = 0.70, overall_pts_weight: float = 0.30, n_candidates: int = 400, live_espn_out_names: set[str] | None = None) -> list[dict[str, Any]]`
  - `assert_zero_live_inactives_in_csv(csv_path: Path, live_espn_out_names: set[str]) -> None`

- [ ] **Step 1: Write the failing tests in `tests/dfs/test_contest_field_simulator.py`**
```python
import numpy as np
import pytest
from intelligence.dfs.contest_field_simulator import (
    assert_zero_live_inactives_in_csv,
    compute_conditional_tail_stack_synergy,
    compute_qb_starter_projection_prior,
    solve_50man_league_optimal_lineups,
)

def test_backup_qb_tier_prior_and_naked_ban():
    prior = compute_qb_starter_projection_prior(
        {"name": "Joe Milton III", "salary": 4700, "player_gp": 0, "career_starts": 1},
        team_off_pass_gross=245.0,
        implied_team_total=18.5,
    )
    assert prior["pass_yds_mu"] <= 190.0
    assert prior["allow_unstacked_cash_or_se"] is False

def test_wr_double_stack_positive_in_shootout():
    rng = np.random.default_rng(5)
    z = rng.normal(0, 1, 5000)
    qb = np.clip(20 + 7 * z, 0, 50)
    wr1 = np.clip(18 + 6 * z + rng.normal(0, 3, 5000), 0, 50)
    wr2 = np.clip(14 + 5 * z + rng.normal(0, 3, 5000), 0, 50)
    pool = [
        {"name": "Dak", "position": "QB", "team": "DAL", "matchup": "TEN@DAL", "sim_mean": 20.0},
        {"name": "Lamb", "position": "WR", "team": "DAL", "matchup": "TEN@DAL", "sim_mean": 18.0},
        {"name": "Pickens", "position": "WR", "team": "DAL", "matchup": "TEN@DAL", "sim_mean": 14.0},
    ]
    pairs = compute_conditional_tail_stack_synergy(np.column_stack([qb, wr1, wr2]), pool, {"TEN@DAL": 55.5})
    assert pairs[(1, 2)] > 0.0  # Fixes min(0.0, 2.0*corr) penalty

def test_live_espn_inactive_hard_zeroed_in_milp(tmp_path):
    csv_f = tmp_path / "sd.csv"
    csv_f.write_text("CPT,FLEX,FLEX,FLEX,FLEX,FLEX\nBrock Purdy (1),Demarcus Robinson (2),A (3),B (4),C (5),D (6)\n")
    with pytest.raises(ValueError, match="Demarcus Robinson"):
        assert_zero_live_inactives_in_csv(csv_f, {"demarcus robinson"})
```
- [ ] **Step 2: Run test to verify it fails**
Run: `pytest tests/dfs/test_contest_field_simulator.py -v`
Expected: `FAIL` with `ModuleNotFoundError`.
- [ ] **Step 3: Implement `intelligence/dfs/contest_field_simulator.py`, upgrade `gse-ml-service/app/models/dfs_v2.py` (`50-man` + shootout double-stack + live-inactive guard), and patch `dfs_stochastic_milp_optimizer.py` + `solve_nov22_pass3_exhaustive_multisurface_personal_plays.py` (mandatory QB stack + covariance in Cash/SE; zero naked backup QBs; live ESPN `Out` zeroing).**
- [ ] **Step 4: Run test + Nov 22 OOS DFS backtest**
Run: `pytest tests/dfs/test_contest_field_simulator.py -v`
Expected: `PASS` (`3 passed`), AND Nov 22 OOS `50-Man` top build has `0` naked backup QBs, `0` live ESPN inactives, and beats Cycle 16 `Cash #1` (`122.04`) & `Zero-Bias #1` (`~111.0`).
- [ ] **Step 5: Commit**
```bash
git add intelligence/dfs/contest_field_simulator.py scripts/ops/dfs_stochastic_milp_optimizer.py scripts/ops/solve_nov22_pass3_exhaustive_multisurface_personal_plays.py scripts/ops/solve_nov22_sun_mon_exhaustive_personal_plays.py tests/dfs/test_contest_field_simulator.py
git commit -m "feat(dfs): add 50-man stochastic field simulator, backup-QB prior, shootout double-stack synergy, and live ESPN inactive lock"
```

---

### Task 5: Production `gse-ml-service` (Railway) $\leftrightarrow$ `galaxysportsedge.com` (`/dfs` & Ensemble Client) Unification

**Files:**
- Modify: `C:\Users\Garrett\gse-ml-service\app\main.py:180-310`
- Create: `C:\Users\Garrett\gse-ml-service\app\tests\test_dfs_and_slate_api.py`
- Modify: `packages/prediction-engine/src/ensemble/remote-model-client.ts:115-210`
- Modify: `apps/web/lib/fantasy/engine-slate.ts:64-160`
- Modify: `apps/web/app/api/cron/engine-dfs-slate/route.ts:55-132`
- Test: `apps/web/lib/fantasy/__tests__/engine-slate-live-salary.test.ts`

**Interfaces:**
- Consumes: `dfs_v2.py` + `contest_field_simulator.py` (Task 4), `market_residual_ml_stack.py` (Task 2), live DraftKings public salary CSV feed.
- Produces:
  - `POST /predict/nfl-slate` (calibrated game probabilities + Sniper eligibility from trained market-residual + calibrated `ETKF`; untrained `free_energy`/`mps`/`irl` explicitly quarantined)
  - `POST /dfs/optimize` (`contest_mode: "50man" | "cash" | "gpp" | "showdown"`, returning HiGHS-optimal correlated lineups + simulated `win_prob` + `zero_inactive_verified: true`)
  - `fetchLiveDraftKingsSalaryMap(draftGroupId: string) -> Promise<Record<string, number>>` in `apps/web/lib/fantasy/engine-slate.ts` (kills `salary: 0 ("NOT REAL")` and `ILLUSTRATIVE_DFS` fallback).

- [ ] **Step 1: Write failing tests in `gse-ml-service/app/tests/test_dfs_and_slate_api.py` and `apps/web/lib/fantasy/__tests__/engine-slate-live-salary.test.ts`**
```typescript
// apps/web/lib/fantasy/__tests__/engine-slate-live-salary.test.ts
import { describe, it, expect } from "vitest";
import { buildEngineSlate } from "../engine-slate";

describe("web DFS live salary contract", () => {
  it("test_web_dfs_never_serves_zero_salary_fiction", async () => {
    const report = await buildEngineSlate({
      season: 2026,
      week: 11,
      now: "2026-11-22T17:00:00Z",
      salaryByPlayerId: { p1: 7500, p2: 6000 },
    });
    expect(report.salaryIsReal).toBe(true);
    for (const p of report.players) {
      expect(p.salary).toBeGreaterThan(0);
    }
  });
});
```
- [ ] **Step 2: Run tests to verify failure**
Run: `pytest C:\Users\Garrett\gse-ml-service\app\tests\test_dfs_and_slate_api.py -v` and `npx vitest run apps/web/lib/fantasy/__tests__/engine-slate-live-salary.test.ts`
Expected: `FAIL`.
- [ ] **Step 3: Wire `POST /predict/nfl-slate` and `POST /dfs/optimize` into `gse-ml-service/app/main.py`, add typed client calls in `remote-model-client.ts`, and wire live DK salary ingestion + `gse-ml-service` call into `engine-slate.ts` & `/api/cron/engine-dfs-slate` (failing closed with honest empty state rather than fictional `ILLUSTRATIVE_DFS` if feed unavailable).**
- [ ] **Step 4: Run tests to verify PASS**
Run: `pytest C:\Users\Garrett\gse-ml-service\app\tests\ -v` and `npx vitest run apps/web/lib/fantasy/__tests__/engine-slate-live-salary.test.ts`
Expected: `PASS` (`0` failures).
- [ ] **Step 5: Commit in `gse-ml-service` and `Sports` repos.**

---

## Pillar 3 — 24/7 Self-Learning Closed Loop & Multi-Cloud Platform Automation (Hours 10–14)

### Task 6: Nightly Automated Self-Learning Loop & 3-Leg Challenger Promotion Gate

**Files:**
- Create: `scripts/ops/nightly_self_learning_loop.py`
- Create: `.github/workflows/gse-nightly-self-learning.yml`
- Test: `tests/ops/test_nightly_self_learning_loop.py`

**Interfaces:**
- Consumes: Task 1 (`evaluate_prop_and_period_calibration`), Task 2 (`train_purged_market_residual_stack`, `fit_walkforward_dispersion_params`), Task 3 (`calibrate_stage5_probability`).
- Produces:
  - `evaluate_three_leg_promotion_gate(champion_metrics: Mapping[str, float], challenger_metrics: Mapping[str, float]) -> dict[str, Any]` (requires Challenger to beat Champion on **all 3 legs**: OOS Brier, OOS CLV/ROI, AND empirical IQR error `|iqr - 0.50|` — never promoting noise or re-labeling history)
  - `run_nightly_self_learning_cycle(repo_root: Path, dry_run: bool = False) -> dict[str, Any]` (grades new ESPN finals, stages trainer-ready JSONL into `data/mind_staging/` for the single-writer Windows trainer, emits Arize + Sentry telemetry JSON, and runs the 3-Leg Challenger Promotion Gate).

- [ ] **Step 1: Write failing tests in `tests/ops/test_nightly_self_learning_loop.py`** asserting: (a) a Challenger that improves Brier slightly while worsening IQR coverage (`0.66` vs `0.51`) is **REJECTED** by `evaluate_three_leg_promotion_gate`, (b) a Challenger improving all 3 legs is **PROMOTED**, and (c) `run_nightly_self_learning_cycle` never touches `brain/mind.jsonl` directly (writes strictly to `data/mind_staging/`).
- [ ] **Step 2: Run `pytest tests/ops/test_nightly_self_learning_loop.py -v`** — Expected: `FAIL`.
- [ ] **Step 3: Implement `scripts/ops/nightly_self_learning_loop.py` and `.github/workflows/gse-nightly-self-learning.yml` (`cron: "0 6 * * *"` daily 6:00 AM UTC + `workflow_dispatch`).**
- [ ] **Step 4: Run `pytest tests/ops/test_nightly_self_learning_loop.py -v`** — Expected: `PASS`.
- [ ] **Step 5: Commit.**

---

### Task 7: Cross-Platform Connector Repair, Neon Merkle Commitment (`53/200 -> 200/200`) & CI Persistence

**Files:**
- Create: `scripts/ops/platform_health_and_hook_doctor.py`
- Create: `scripts/ops/commit_sniper_slate_to_neon_and_r2.py`
- Modify: `.github/workflows/gse-connected-5stage-gameday-orchestrator.yml:37-135`
- Modify: `apps/web/app/api/cron/autonomy-cycle/route.ts:104-165`
- Test: `tests/ops/test_platform_health_and_commit.py`

**Interfaces:**
- Consumes: `SNIPER_CARD` bundle (Task 3), `DATABASE_URL` (Neon), Cloudflare R2 (`gse-proof-exports`).
- Produces:
  - `diagnose_platform_connectors_and_hooks() -> dict[str, Any]` (inspects Windows `PreToolUse` hook config causing `jsonhook__soc-gate_PreToolUse_0_0` `'_in' is not recognized`, plus checks Railway/Vercel/Neon/Stripe/Whop/Cloudflare/Sentry/Arize readiness — read-only secret-name checks, NEVER printing secret values or bypassing security controls)
  - `build_merkle_slate_commitment(sniper_plays: Sequence[Mapping[str, Any]], frozen_at_utc: str) -> dict[str, Any]` (computes exact `sha256('leaf:' + pickId + ':' + canonical)` matching `apps/web/lib/ledger/verified-ledger.json` schema so every verified NFL Sniper pick commits pre-kickoff to Neon `picks` + `pick_proof_receipts` + `slate_commitments` + R2 proof bundle, marching `/record` cleanly from `53/200` to `200/200`!).

- [ ] **Step 1: Write failing tests in `tests/ops/test_platform_health_and_commit.py`** verifying deterministic Merkle leaf hashing matches `apps/web/lib/ledger/verify-math.ts`, `frozen_at_utc < kickoff_utc` pre-kickoff enforcement (rejecting post-kickoff rows), and secret-free connector health output.
- [ ] **Step 2: Run `pytest tests/ops/test_platform_health_and_commit.py -v`** — Expected: `FAIL`.
- [ ] **Step 3: Implement `platform_health_and_hook_doctor.py` and `commit_sniper_slate_to_neon_and_r2.py`, wire pregame artifact persistence in `gse-connected-5stage-gameday-orchestrator.yml`, and surface `gse-ml-service` + `nightly-self-learning` health in `autonomy-cycle/route.ts`.**
- [ ] **Step 4: Run `pytest tests/ops/test_platform_health_and_commit.py -v` + `npx vitest run apps/web/lib/ledger/verify-math.test.ts`** — Expected: `PASS`.
- [ ] **Step 5: Commit.**

---

## Pillar 4 — Revenue Engine, Post-Checkout Delivery, Thanksgiving Launch & Grant Proof Pack (Hours 14–17.5)

### Task 8: Real Paid-Member Delivery & End-to-End Checkout Conversion Verification

**Files:**
- Modify: `scripts/ops/export_sealed_slate_to_web.py:147-389`
- Modify: `apps/web/lib/packages/post-checkout-receipt.ts`
- Modify: `apps/web/app/api/packages/checkout/route.ts:66-200`
- Test: `apps/web/lib/packages/__tests__/member-delivery.test.ts`

**Interfaces:**
- Consumes: Task 3 (`SNIPER_CARD`), Task 4 (verified DK Classic & Showdown CSVs), Whop/Stripe unlock verification (`verify-purchase.ts`).
- Produces:
  - `export_dual_surface_slate(source_path: Path, public_out: Path, member_out: Path) -> dict[str, Any]` (exports strictly redacted `PASS`/environment analytics to `apps/web/lib/slate/current-sealed-slate.json` AND server-gated calibrated Sniper Cards + downloadable DFS CSV payload for authenticated/unlocked members!)
  - PostHog conversion-funnel event emitters (`pricing_view -> checkout_started -> unlock_verified -> csv_downloaded`).

- [ ] **Step 1: Write failing test `test_paid_member_receives_sniper_card_public_redacted` in `apps/web/lib/packages/__tests__/member-delivery.test.ts`** asserting unauthenticated requests NEVER see `publishAllowed: true` legs or paid selections (`0` leaks), while verified Whop/Stripe unlocked members receive the calibrated Sniper Card + DFS CSV download handle.
- [ ] **Step 2: Run `npx vitest run apps/web/lib/packages/__tests__/member-delivery.test.ts`** — Expected: `FAIL`.
- [ ] **Step 3: Implement dual-surface export in `export_sealed_slate_to_web.py` and wire server-gated member payload rendering + PostHog funnel telemetry in `post-checkout-receipt.ts` and `checkout/route.ts`.**
- [ ] **Step 4: Run `npx vitest run apps/web/lib/packages/__tests__/ apps/web/lib/packages/stage5-gate.test.ts apps/web/lib/packages/two-door-offers.test.ts` + `node scripts/trust-gate.mjs`** — Expected: `PASS` (`0` banned phrases, `0` paywall leaks).
- [ ] **Step 5: Commit.**

---

### Task 9: Automated Traffic Funnel (`@GalaxySportsHQ` / SEO / IndexNow) & Non-Dilutive Grant/Investor Proof Pack

**Files:**
- Modify: `workers/content-publishing/src/index.ts`
- Create: `scripts/ops/build_investor_and_grant_proof_pack.py`
- Create: `docs/ops/FOUNDER_GRANT_AND_REVENUE_PLAYBOOK_2026_11_22.md`
- Test: `tests/ops/test_investor_and_grant_proof_pack.py`

**Interfaces:**
- Consumes: `apps/web/lib/ledger/verified-ledger.json`, `apps/web/app/llms.txt/route.ts`, Task 1 OOS walk-forward report, `two-door-offers.ts` (Week 12 Thanksgiving `$14` Pack).
- Produces:
  - `build_verified_grant_and_investor_packet(repo_root: Path) -> dict[str, Any]` (generates exact audited metrics, working `/llms.txt` + `/api/proof/ledger` + live `/dfs` citations, and paste-ready answers for `AWS Activate $1k–$5k`, `Google for Startups AI Cloud $2k–$350k`, `Azure Founders Hub $150k`, `PostHog $50k`, and `NVIDIA Inception` right after Monday `7:00 AM CT` free EIN)
  - Automated plain-English Thanksgiving 5-Game Pack + daily free-analytics content templates in `workers/content-publishing/src/index.ts` (strictly passing `trust-gate.mjs` & paywall protection).

- [ ] **Step 1: Write failing test in `tests/ops/test_investor_and_grant_proof_pack.py`** verifying zero banned internal jargon (`JEV`, `Sinkhorn`, `Cholesky`, `10,000 worlds`, `62-23-1`), zero leaked paid picks, and valid citations only to live `HTTP 200` routes (`/llms.txt`, `/api/proof/ledger`, `/pricing`, `/packages`).
- [ ] **Step 2: Run `pytest tests/ops/test_investor_and_grant_proof_pack.py -v`** — Expected: `FAIL`.
- [ ] **Step 3: Implement `build_investor_and_grant_proof_pack.py`, update `workers/content-publishing/src/index.ts`, and generate `docs/ops/FOUNDER_GRANT_AND_REVENUE_PLAYBOOK_2026_11_22.md`.**
- [ ] **Step 4: Run `pytest tests/ops/test_investor_and_grant_proof_pack.py -v` + `npm --prefix workers/content-publishing test` + `node scripts/trust-gate.mjs`** — Expected: `PASS`.
- [ ] **Step 5: Commit.**

---

## Pillar 5 — Full Out-of-Sample Proof, Live MNF (`CIN @ WAS`), Thanksgiving Week 12 Launch & Sign-Off (Hours 17.5–20)

### Task 10: Out-of-Sample Nov 22 Verification, Live MNF `CIN @ WAS` + Week 12 Thanksgiving Pack & Walkthrough

**Files:**
- Modify: `scripts/ops/gse_connected_game_workflow.py` (wire Tasks 2, 3, 4 into canonical chain so ad-hoc scripts can never bypass them)
- Create: `scripts/ops/run_calibrated_slate_and_mnf_card.py`
- Create: `C:\Users\Garrett\Downloads\MNF_CIN_WAS_SNIPER_AND_SHOWDOWN_2026_11_23.csv`
- Create: `C:\Users\Garrett\.gemini\antigravity-cli\brain\01a1dfd6-ae15-49de-ad49-29b9bdd3d5a0\walkthrough.md`

- [ ] **Step 1: Wire `market_residual_ml_stack`, `prop_distribution_calibrator`, `period_and_total_engine`, `sniper_stage5_conjunction_gate`, and `contest_field_simulator` into `scripts/ops/gse_connected_game_workflow.py`.**
- [ ] **Step 2: Run full out-of-sample Nov 22 replay (`Train 2019–2026 W10 -> Test W11 Nov 22`) and assert hard acceptance gates:**
  - `rush_yds` bias inside `[-2.5, +2.5]` (from `+11.52`)
  - `fg_made` bias inside `[-0.15, +0.15]` (from `+0.55`)
  - `.npz` `p25–p75` IQR in `[47.0%, 53.5%]` (from `65.7%`) and `p10–p90` in `[77.0%, 83.5%]` (from `90.9%`)
  - `4-bin ECE <= 0.035`, monotonic `SNIPER / Tier A > Tier B > Tier C`
  - `0` games with `> 1` side period bet, `0` naked backup QBs, `0` live ESPN `Out` Showdown rows, and higher `50-Man` realized points & simulated `P(1st of 50)` than Cycle 16.
- [ ] **Step 3: Fit updated `2019–2026 W11` (incl. Sunday Nov 22 + SNF `MIN @ SF` finals) and run `scripts/ops/run_calibrated_slate_and_mnf_card.py` to generate:**
  1. Debiased **MNF `CIN @ WAS` (`Nov 23, 7:15 PM CT`) Sniper Card** (resolving `UNDER 55.0` compression!) + live ESPN-verified `dg=156793` Showdown CSV (`Rachaad White Q` branches) + `50-Man` MNF Late-Swap,
  2. Early-access **Week 12 Thanksgiving 5-Game Pack (`Thu Nov 26`: `GB@LAR`, `CHI@DET`, `PHI@DAL`, `KC@BUF`, `DEN@PIT`)** storefront export ready to sell Tue–Thu!
- [ ] **Step 4: Run complete verification & guardrail suite:**
```powershell
pytest tests/audit/test_multi_season_walkforward_harness.py tests/models/test_accuracy_overhaul_models.py tests/gates/test_sniper_stage5_conjunction_gate.py tests/dfs/test_contest_field_simulator.py tests/ops/test_nightly_self_learning_loop.py tests/ops/test_platform_health_and_commit.py tests/ops/test_investor_and_grant_proof_pack.py -v
pytest C:\Users\Garrett\gse-ml-service\app\tests\ -v
npx vitest run apps/web/lib/fantasy/__tests__/engine-slate-live-salary.test.ts apps/web/lib/packages/__tests__/member-delivery.test.ts apps/web/lib/ledger/verify-math.test.ts
node scripts/trust-gate.mjs
node apps/mobile/scripts/lint-rules.js
python scripts/guardrails/connected-workflow-dossier-guard.py
```
- [ ] **Step 5: Push verified commits to `Beexly/Sports`, `gse-ml-service`, and `Beexly/agent-bus` (`DIRECT-TO-MIND/ENGINE`), and write `walkthrough.md` with complete Cycle 16 vs Cycle 17 before-and-after tables.**

<!-- AGENTS.md Section 4: never cite voided_nov_5_batch -->
