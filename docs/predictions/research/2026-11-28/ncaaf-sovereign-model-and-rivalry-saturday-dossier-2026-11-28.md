# NCAAF / CFB Sovereign Model, Walk-Forward OOS Calibration & Pre-Kickoff Slate Dossier

- **Generated UTC:** `2026-11-29T01:52:10.138927+00:00`
- **Pre-Kickoff Slate Receipt SHA-256:** `809513dc38244f4ac8657bc455dccf900dfce13ddb3a11cfb8f5b542b4958964`
- **Live FBS Dataset:** `901` total games (`877` completed, `16` pre-kickoff scheduled, `29` ESPN team stat profiles, `6` Action Network multi-book splits matched)
- **Fitted College Parameters (Zero NFL Constants):** `sigma = 15.9508` pts (never NFL 13.45), `HFA = 3.8227` pts, `league_ppg = 26.3666` pts

## 1. Benchmark A -- Expanding 2026 FBS Season Walk-Forward (Weeks 4-13 OOS)

- **OOS Games Evaluated:** `617`
- **OOS Margin MAE / RMSE:** `14.144` / `18.2258` pts (`resid_sd = 18.236`)
- **OOS Straight-Up Win Accuracy:** `0.641815` (95% Wilson LCB `0.603212`)
- **OOS Brier / Log-Loss / ECE:** `0.219525` / `0.629268` / `0.060991`
- **Gaussian Empirical CRPS / Causal CSP 90% Coverage:** `10.260024` pts / `0.9304` (n=`546`)

## 2. Benchmark B -- Verified ESPN Closing-Line Settled NCAAF Markets Walk-Forward OOS

- **Train <= 2026-11-08 / OOS > 2026-11-08:** `829` / `379` unique settled markets (`event_overlap_count = 0`)
- **Market Fair OOS Brier / ECE:** `0.213751` / `0.056013`
- **GSE NCAAF Calibrated OOS Brier / ECE:** `0.213166` / `0.040495`
- **Brier Improvement / Skill Score:** `0.000585` (`BSS = 0.002737`, beats market = `True`)
- **Flat-1u >= 2.5% Edge OOS Bets:** `1` bets, net `0.893u` (`ROI = 0.893`)
- **Honest Readiness Gate Verdict:** `TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING` (`publish_official_picks_allowed = False`; reasons: `Market family not explicitly eligible in causal calibration head (`eligible_for_play != True`).; Starter / lineup / injury confirmation pending for NCAAF.`)
- **Proper Scoring Corpus Audit (Clustered by game_id):** `Spiegelhalter Z = -0.7931`, `Siegert BSS = 0.002737`, `Merkle-Flores dBrier 95% CI = [-0.000852, 0.002022]`, `Stratified Placebo p = 0.12935`

## 3. Pre-Kickoff Evaluations (13 Games Audited | Published Paid Edges: 0 | Quarantined Paper Candidates: 0)

| Matchup | Kickoff UTC | Market | Selection | Model Prob | Fair Prob | Best Price | Edge vs Fair | EV/1u | Kelly | Publish Allowed | Decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
