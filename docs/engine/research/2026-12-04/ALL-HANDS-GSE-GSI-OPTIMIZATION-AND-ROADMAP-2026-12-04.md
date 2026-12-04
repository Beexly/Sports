# All-Hands GSE + GSI Optimization & Roadmap (2026-12-04)

This synthesis consolidates four parallel read-only engineering, revenue, pipeline, and clinical-grant audits completed during the December 4, 2026 autonomous backlog rollout alongside clean-room Phase P6 (`src/gse_platform_p0/pipeline.py`). Zero public copy or consumer pages mix clinical/academic material with consumer sports surfaces.

---

## 1. Executive Priorities (14-Day Revenue, Live Slate Reliability & Clean-Room Architecture)

1. **Unify Checkout & Eliminate Dead-End Bounce Loops (GSE Web):** Replace remaining homepage `LIVE_PACKAGE_CATALOG` Stripe flows (`apps/web/app/page.tsx:61`, `apps/web/components/redline/redline-world.tsx`, `apps/web/components/packages/paywall-reveal-card.tsx:344-353`) with Whop `TWO_DOOR_PACK_OFFERS`, gate `$39` Credit-Back buttons on `gate.checkoutEnabled`, standardize the three-step `Free -> Weekend -> Pro` ladder across `/ev`, `/pricing`, and `/packages`, fix `SHARP20` discount math (`20%` off `$29` = `$5.80` savings -> `$23.20`), clarify `7-day same-tier replacement (not toward $149 ROS; SHARP20 excluded)`, hide `forSale: false` closed Holiday cards, and sync `docs/revenue/REVENUE_OPERATING_LEDGER.md`.
2. **Harden Live NFL W13 & NBA Automation Fail-Closed (Ops):** Replace hardcoded `DEFAULT_STARTER_QBS` and `kc_cost` in `scripts/ops/run_week13_sunday_5stage_jev_prep.py` with `data/nflverse/stage0_truth_s2026_w13.json` (plus runtime `data/engine/week13_unified_stage0_truth.json` where generated locally) and real injury-vacated Sinkhorn weights before Sunday kickoff; separate NBA `prior_game_lake_fallback` from `confirmed_starters_by_game`, unify US/Eastern slate dates, fail closed on `<3`-game causal baselines or missing `games_played`, and schedule daily NBA + `07:25 UTC` Pinnacle-487 settlement execution.
3. **Decouple Clinical GSI Artifacts Before Dec 10 TX-SOS & Dec 16 DOE SBIR:** Remove NFL `week10_*_mae` keys from `data/engine/gsi_wave16_translational_and_datascience_telemetry_2026.json` (`progression_reports`), formalize DiSKO (`2611.17301`) + Organ-Agents (`2508.14357`) safety gates, and isolate local MiniCPM-OCR / Unlimited-OCR + WikiSkill (`2608.27454`) intake from GSE.

---

## 2. GSE 14-Day Revenue & UX Simplification Findings

- **Affiliate-Free Compliance Verified:** Sportsbook/DFS affiliate neutrality is enforced across `apps/web/lib/pledge/affiliate-free.ts:8-14` (`AFFILIATE_FREE_PLEDGE`), `apps/web/lib/cockpit/operator-registry.ts:43-119` (zero `APPROVED_PARTNER` books), and `apps/web/app/go/[slug]/route.ts:71-74` (fail-closed `evaluatePromotionForPublish`). Note: `apps/web/lib/integrations/whop-live-catalog.json:122-195` (`globalAffiliatePct: 30`) reflects Whop creator/member product referrals, not sportsbook operators.
- **Concrete Conversion & Clarity Repairs Queued:**
  - `apps/web/app/api/packages/checkout/route.ts:674-679` redirects closed-gate single-slate GET requests to `/packages?checkout=closed#<anchor>`. Unconditional `$39 Credit-Back` links in `apps/web/components/conversion/TonightPrimetimeFastDoors.tsx:64-77`, `apps/web/components/redline/redline-world.tsx:474-487,571-582`, `apps/web/app/pricing/page.tsx:206-218`, and `apps/web/app/packages/page.tsx:279-290` loop back onto closed checkout when Stage-5 is offline. Gate all Credit-Back CTAs on `gate.checkoutEnabled`, defaulting closed-slate visitors to **Start Free** (`FREE_WAR_ROOM_WHOP_URL` / `/ev`) and **Go Pro** (`plan=founding-monthly`, `requireStage5Play: false`).
  - `apps/web/app/page.tsx:61,75` passes `LIVE_PACKAGE_CATALOG` (`apps/web/lib/packages/catalog.ts:231-606`) into `RedlineWorld` -> `PaywallRevealCard`, exposing legacy Stripe receipt copy (`"Stripe receipt ID"`, `"cs_live_..."`) instead of Whop `TWO_DOOR_PACK_OFFERS`.
  - `apps/web/components/pricing/terminal-v2-pricing-view.tsx:87-91` (`TerminalV2PricingView`) and `apps/web/lib/pricing/terminal-v2-tiers.ts:26-74` link to `/packages?tier=...&interval=year` (`$299/yr`, `$599/yr`), which `apps/web/app/packages/page.tsx` does not read.
  - `apps/web/app/ev/page.tsx:181` displays `"Sunday & Slate Packs - $19-$39"`, diverging from `/pricing` and `/packages`. Align all three routes onto one plain-English ladder (`Start Free -> Try Weekend -> Go Pro`).
  - `apps/web/app/packages/_components/two-door-checkout.tsx:198,246-256`, `apps/web/app/pricing/page.tsx:148`, and `apps/web/app/packages/page.tsx:182`: replace `"Save $6"` / `"Save $6+"` with exact `SHARP20` math (`20%` off `$29` = `$5.80` -> `$23.20`) and filter `offer.forSale !== false` before rendering `TWO_DOOR_PACK_OFFERS` (`apps/web/lib/packages/two-door-offers.ts:146-177`).

---

## 3. Live NFL Week 13 & NBA Pipeline Hardening

### Verified Current Receipts
- **NFL W13 Stage-0 Truth (`data/nflverse/stage0_truth_s2026_w13.json` in repo; local untracked snapshot `data/engine/week13_unified_stage0_truth.json`, `2026-12-03T07:15:29Z`):** 14 events, 32 `confirmed_qb1`, 58 excluded, 96 questionable, 140 ESPN injuries, 44 inactives, 0 `book_pulled_star_alerts`, 0 `qb1_ban_conflicts`.
- **NFL W13 Roster Gate (`data/engine/week13_roster_gate_slate_audit_2026_12_03.json`):** 14 cards audited, 0 mismatches.
- **NFL W13 5-Stage Prep (`data/engine/week13_sunday_snf_mnf_5stage_jev_2026_12_04.json`):** TNF `KC 17 @ LAR 10` (`FINAL`), 13 upcoming games (`BUF @ NE` 115 snaps, `HOU @ PIT` 114, `DAL @ SEA` 114, 10 games at 0 snaps; `sinkhorn_mass_moved: 0.0`, all Stage-5 `PASS`, `publishAllowed: False`).
- **NBA Receipts (stale from Dec 2-3; 0 Dec 4 receipts yet):** `data/nba/live_feeds_health_receipt.json` (18/18 HTTP 200, `pinnacle_game_markets: 99`, `pinnacle_player_props: 0`), `data/nba/stage0_truth_latest.json` (`slate_date: "2026-12-02"`, 11 games, 112 scratched, 0 `confirmed_starters_by_game`), `data/nba/nba_sim_verification_receipt.json` (`DEN@PHI`, `n_worlds: 10000`, `conservation_max_abs_err: 0.0`), `data/nba/nba_dk_dfs_verification_receipt.json` (3,470 contests, 186 clean / 34 excluded, 6 classic + 5 showdown lineups), `data/engine/nba/nba_pretipoff_gate_latest.json` (`TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING`, `live_pinnacle_487_paper_n: 0/150`).

### Exact Code Hazards Flagged for Fix
1. `scripts/ops/run_week13_sunday_5stage_jev_prep.py:125-136,260-261,699-706,817-820`: uses hardcoded `DEFAULT_STARTER_QBS` (producing 5/13 wrong QBs vs Stage-0 truth), passes `kc_cost` + empty lists to `sinkhorn_reallocate_weights`, and hardcodes Stage-5 `PASS`.
2. `intelligence/nba/nba_stage0_roster_and_lineup_gate.py:1541-1544` vs `scripts/ops/nba_connected_game_workflow.py:168-171`: UTC vs `UTC-5` date drift after 19:00 ET.
3. `intelligence/nba/nba_live_feeds.py:1632-1652,1994-2010` and `intelligence/nba/nba_stage0_roster_and_lineup_gate.py:1259-1274,1788-1791`: `prior_game_lake_fallback` enters `confirmed_starters_by_game` without checking `starters_source`; props omit `is_alternate`.
4. `scripts/ops/nba_connected_game_workflow.py:802-825,894,1223,1246-1249,1738-1739`: falls back to sim `arr` when causal logs `<3` games (breaking Dotan Model Combo independence), defaults missing `games_played` to `20`, hardcodes `seed=20261204`, and reads `quotes[0]` without period/alternate filters.
5. `scripts/ops/run_nba_pretipoff_consistency_gate.py:203-220` and `intelligence/gates/sniper_stage5_conjunction_gate.py:181-183`: historical dossier fallback when today's files are missing; `or 0.5` maps `0.0` floor probability.

---

## 4. Ring-Fenced GSI Translational Clinical & Grant Roadmap (`21 CFR 866.5830(b)(2)`)

- **Deadlines:** `Dec 10` TX-SOS filing; `Dec 16` DOE SBIR submission.
- **Verified Sandbox & Biomarker Assets:**
  - `research/gsi_sandbox/physics_biophysics_and_oncology_21_repo_sandbox.py`: preserves `RESEARCH_SANDBOX_ONLY = True`, `CLINICAL_OR_DIAGNOSTIC_USE_PERMITTED = False`, `SPORTS_SPINE_IMPORT_PERMITTED = False`, `JoltXpbdAndCcdCollisionKinematicsEngine.resolve_ccd_collision_and_hic15`, `NeuroConstruct3dMorphologyAndCableRoutingEngine`, `JaxleyDifferentiableHodgkinHuxleyMotorUnitEngine`, `HandrightStrokePerturbationAndOcrRobustnessEngine`, and `MockDeterministicSchemaAndAntiPotemkinGate.verify_production_slate_purity`.
  - `data/engine/gsi_wave16_translational_and_datascience_telemetry_2026.json`: covers `UCHL1` (`P09936`, `DOID:0081292` TBI), `GFAP` (`P14136`, `intrinsically_disordered_warning: true`), and `MMP13` (`P45452`, `CHEMBL280` CV R2 `0.558` vs holdout R2 `-0.027`) under `rule_in_only_doctrine: true`, plus 785 concussion / 915 tendinopathy trials.
  - **Action Required:** Split NFL `week10_team_pass_yds_mae` / `week10_player_yds_game_mae` out of `progression_reports` into a dedicated GSE telemetry file before `Dec 10`.
- **Dual-Lens Paper Integration:**
  - `DiSKO` (`arXiv:2611.17301` + `intelligence/calibration/disko_gelbrich_cvar_gate.py`): closed-loop Gelbrich ambiguity propagation + CVaR worst-case loss bounds + Koopman `L_var`/`L_stab` checks for neuro-physiological trajectory safety.
  - `Organ-Agents` (`arXiv:2508.14357`): 9-organ multi-agent simulator pattern (`125` variables, `MSE < 0.16`) mapped onto ring-fenced TBI trajectory modeling (`hic_15`, `Jaxley`, `neuroConstruct`).
  - `Unlimited-OCR` (MIT) / `MiniCPM-OCR` (Apache-2.0) + `WikiSkill` (`arXiv:2608.27454`): local zero-cost document parsing and isolated GSI R&D knowledge separation.

---

## 5. Clean-Room Phase P6 (`src/gse_platform_p0/pipeline.py`) & Open Datasets

`src/gse_platform_p0/pipeline.py` connects all clean-room modules into `run_end_to_end_platform_cycle` backed by DuckDB (`warehouse.py`) and SHA-256 immutable receipts:

1. **Intake & Xref Gate (`P0` + `P1`):** `validate_feed_registry(APPROVED_PUBLIC_FEEDS)` -> `resolve_player_xrefs(..., require_p1_gate=True)` -> `ingest_roster_and_xrefs`.
2. **Prop Evaluation & Quantiles (`P0` + `P1`):** `compute_composite_prop_rating` + `compute_prop_quantiles` + `compute_edge_and_quarter_kelly` (`+-0.20` clamp, quarter-Kelly cap).
3. **Gelbrich-Wasserstein CVaR Shift Gate (`P6`):** `assess_distribution_shift` computes `worst_case_prob_lower = max(0, 1 - (mean_loss + sqrt((1-delta)/delta)*prob_std + sqrt((rho_initial + rho_disturbance)/delta)))`, clearing a market only when `worst_case_prob_lower >= market_devig_prob + min_buffer` (`status = "CLEAR"` vs `"QUARANTINED_SHIFT"`).
4. **DFS MILP Optimizer (`P3`):** `generate_dfs_lineups` + `export_lineups_to_dk_csv`, persisting `dfs_slate`, `dfs_salary`, `dfs_rule_config`, `lineup_batch`, and `lineup`.
5. **Settled-Only Calibration & Plain-English Cards (`P5`):** `compute_settled_accuracy` (settled-record calibration -> `calibration_check`), `parse_nws_hourly_forecast` -> `fact_weather`, `build_plain_english_prop_card` (`XX/100` plain copy), and `seal_ledger_payload_sha256` (`ledger_seal` over `CLEAR` picks only) + optional `export_tables_to_parquet`.

### Top 5 Free Open Datasets Mapped to the 20 DuckDB Tables
1. **HF `ran-codes/nfl_pbp_all`** (MIT, Parquet) -> `dim_team`, `dim_player`, `fact_schedule`, `fact_team_stats`, `fact_player_stats`.
2. **HF `dismalnow/nfl-stats-2021-2025`** (CC-BY-4.0, Parquet) -> `player_id_xref`, `fact_team_stats`, `fact_player_stats`, `fact_ngs_metrics`, `hit_rate_profile`, `draft_prospect`, `draft_factor`.
3. **HF `minmaxxxer/nfl-odds-2026`** -> `prop_market`, `prop_rating`, `ledger_seal`, `calibration_check`.
4. **HF `pennydata/nfl-2026-player-stats-injuries`** (CC-BY-4.0) -> `dim_player`, `dfs_slate`, `dfs_salary`, `dfs_rule_config`, `lineup_batch`, `lineup`.
5. **Kaggle `tobycrabtree/nfl-scores-and-betting-data`** -> `fact_schedule`, `fact_weather`, `prop_market`, `calibration_check`.
