# NCAAF / CFB Sovereign Model, Walk-Forward OOS Calibration & 2026-11-28 Rivalry Saturday Card

- **Generated UTC:** `2026-11-29T00:46:39.305628+00:00`
- **Pre-Kickoff Slate Receipt SHA-256:** `7cb9fcf6ed339b4e2807039bd231b917eeac92da94ddcc7f03650be121d7640d`
- **Live FBS Dataset:** `901` total games (`877` completed, `16` scheduled today, `29` ESPN team stat profiles, `8` Action Network multi-book splits matched)
- **Fitted College Parameters (Zero NFL Constants):** `sigma = 15.9508` pts (never NFL 13.45), `HFA = 3.8227` pts, `league_ppg = 26.3666` pts

## 1. Benchmark A -- Expanding 2026 FBS Season Walk-Forward (Weeks 4-13 OOS)

- **OOS Games Evaluated:** `617`
- **OOS Margin MAE / RMSE:** `14.144` / `18.2258` pts (`resid_sd = 18.2212`)
- **OOS Straight-Up Win Accuracy:** `0.641815` (95% Wilson LCB `0.603212`)
- **OOS Brier / Log-Loss / ECE:** `0.217625` / `0.625214` / `0.063793`

## 2. Benchmark B -- 2,034 Real Settled NCAAF Markets Walk-Forward OOS

- **Train <= 2026-11-08 / OOS > 2026-11-08:** `1530` / `504` settled markets
- **Market Fair OOS Brier / ECE:** `0.26751` / `0.135033`
- **GSE NCAAF Calibrated OOS Brier / ECE:** `0.250984` / `0.048286`
- **Brier Improvement / Skill Score:** `0.016526` (`BSS = 0.061777`, beats market = `True`)
- **Flat-1u >= 2.5% Edge OOS Bets:** `100` bets, net `166.325u` (`ROI = 1.66325`)
- **Honest Readiness Gate Verdict:** `TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING` (reasons: `OOS accuracy 0.5456 < NCAAF floor 0.555.; Market family explicitly quarantined by causal calibration head (`eligible_for_play=False`).; Starter / lineup / injury confirmation pending for NCAAF.`)
- **Proper Scoring Corpus Audit:** `Spiegelhalter Z = 1.5368`, `Siegert BSS = 0.061776`, `Merkle-Flores dBrier 95% CI = [0.00597, 0.027082]`, `200-perm Placebo p = 0.00498`

## 3. Rivalry Saturday Pre-Kickoff Evaluations (12 Games Audited, 2 Qualified Edges)

| Matchup | Kickoff UTC | Market | Selection | Model Prob | Pin Fair Prob | Best Price | Edge vs Fair | EV/1u | Decision |
|---|---|---|---|---|---|---|---|---|---|
| TTU @ UTAH | 2026-12-05T01:00 | SPREAD | UTAH +7 | 0.571 | 0.511 | -112 (book_75) | +0.060 | +0.081 | QUALIFIED_EDGE |
| TXST @ USU | 2026-11-29T02:30 | SPREAD | USU +7 | 0.549 | 0.511 | -112 (book_75) | +0.038 | +0.039 | QUALIFIED_EDGE |
