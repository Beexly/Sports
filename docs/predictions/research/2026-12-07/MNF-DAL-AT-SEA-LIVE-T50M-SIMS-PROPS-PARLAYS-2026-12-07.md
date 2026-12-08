# Week 13 MNF Live 5-Stage Simulation & 360 Board: DAL @ SEA

- Generated UTC: `2026-12-08T00:43:29Z`
- Schema: `gse.mnf_dal_sea_5stage_integrity_receipt.v1` | Game: `DAL @ SEA` | Kickoff UTC: `2026-12-08T01:15:00Z`
- ESPN Event: `401873108` | Pinnacle Matchup ID: `1640935540` | Markets Evaluated: `118`
- Weather (WeatherNext KBFI): wind `12.62 mph`, precip_prob `0.44`, expected_precip `0.015 in`, totals_delta `-0.419 pts`, passing_epa_delta `-0.0101`, fg45_delta `-0.0238`
- Emanuel Wilson Status: `Active` SEA RB2 (`Active SEA RB2 behind bellcow Zach Charbonnet with Jadarian Price OUT (ACL) and George Holani IR; 0 touches W8-W12 while Price/Holani played, now elevated to ~20-23% RB carry share.`)
- Out/IR Exclusions Enforced: `32` players zeroed/quarantined (Cooper Kupp IR, Jadarian Price OUT, George Holani IR, Abraham Lucas OUT, Anthony Bradford OUT, Jake Ferguson OUT, KaVontae Turpin OUT, Jonathan Mingo OUT, Nick Mullens OUT, Drew Lock OUT)

## 1. Cryptographic Stage 0-5 SHA-256 Chain & Mathematical Integrity

| Input / Stage Artifact | SHA-256 |
|---|---|
| `espn_summary_401873108 (LIVE_HTTP)` | `457c639b29de5ad23e3785cf3a9826f95fe70044284ab803979c941f133a87b3` |
| `pinnacle_league889_matchups (LIVE_HTTP)` | `281bcf18710e336f53a0fb02dc25eea930cd34ad6cd7d370f9479a0c6a586c95` |
| `pinnacle_league889_straight (LIVE_HTTP)` | `c6a7b6a300e1082e04d928633d835426709041fed847d2b384a682f56cf856ed` |
| `pinnacle_1640935540_related (LIVE_HTTP)` | `5d497c2681045c1c76abb82053c2ba08afaf29341df16f1ed0eb2de774cf7706` |
| `week13_espn_stage0_live_cache.json` | `6b7038998403c472282354208e69e072658321e675fe9726ebddcb1177fb0fa6` |
| `stage0_truth_s2026_w13.json` | `0da0c3eb0cef7016c77730b38bb9162b080cb90f882b5ecf95bd47346335dc8a` |
| `snap_counts_2026.parquet` | `d67d94d19caca72e6977fafafc0c073e100bb56bf82561a4f62c043e257bcf77` |
| `stats_player_week_2026.parquet` | `befcb83e76f863bd89598aa210d61976692bc63b66dfeb8298350af2bde26342` |
| `pbp_2026_w11_w13_espn_snaps.parquet` | `71a277f75107235862e3f27b90ca7efb4bcaaf549be9bca0e0c0c2d3478096f6` |
| `snap_film_room_2026_w1_w13_master.json` | `d8bf97672bdd4e8bb213317748cf6ac1d2cabee06bcbeb36daf1f982635f3044` |
| `week13_historic_outdoor_verification_2026_12_07.json` | `97d084d3da207aa3ae3c92656380bf4ae2e7543798d664b6762d483df010f940` |
| `stage_0_1_sha256` | `31dab6071cf3708104c5830d96cd40e3702edd490cdcef6f908145e64635c5cc` |
| `stage_2_sha256` | `51740fb9c2648ba86c92c7495ae51b058a2f667526171c3848da5f502bdce023` |
| `stage_3_sha256` | `d11f0615f5c3b0bf834f02f8c9aaf6e1e8433ebc39eeaf3d52416862e65910cc` |
| `stage_4_sha256` | `91d6a574162a099373c1493e37c4c98f75663a77af0595159403fb2d96fcb0e7` |
| `stage_5_sha256` | `048bb92ec4f1a3df218d38ff752580b2b09c9c1f87de022d6312881cc4344b02` |

## 2. Stage-3 10,000-World Conservation & Calibration Audit

- Worlds: `10000` | Seed: `20261207` | Strict < 1e-6 Conservation Passed: `True`
- Matrix Conservation Residuals: `max_abs_err_pass_yds = 1.705e-13`, `max_abs_err_rush_yds = 8.527e-14`
- Team Score Means: `SEA 27.18` vs `DAL 22.62` | `Total 49.81` | `SEA Margin +4.56` | `SEA Win Prob 0.6610`
- Exported JSON Mean Conservation: `DAL pass 261.591646 vs sum rec 261.591645 (diff 0.00000100)` | `SEA pass 240.620165 vs sum rec 240.620164 (diff 0.00000100)` | `DAL rush 109.954803 vs sum rush 109.954803 (diff 0.00000000)` | `SEA rush 129.913583 vs sum rush 129.913583 (diff 0.00000000)`
- Stage-4 Sequential Causal Calibration (Weeks `1..12`): `OOS Games W4-W12 = 126`, `OOS Brier = 0.24527`, `Outdoor Brier = 0.25445`, `OOS ECE = 0.1033`

## 3. Official Stage-5 Release Verdict

- Official Stage-5 Qualifying Plays: `1`
- **OFFICIAL STAGE-5 PLAY (`OFFICIAL_STAGE5`, `1.0u`):** `TEAM TOTAL SEA Under 29.5` at `-113` (Pinnacle fair `0.5111`, breakeven `0.5305`, raw_prior `0.549728`, sim `0.6357`, calibrated `0.577763`, low_90 `0.5559`, ci_margin `+0.0254`, edge `+6.66%`, EV `+8.91%`, conv `58/100`) - SEA team total drag: Lucas+Bradford OUT + Kupp IR + KBFI wet wind

## 4. Top 10 Ranked Personal Plays (DAL @ SEA)

| Rank | Tier | Market | Selection | Odds | Fair | Raw P | Sim P | Cal P | Low90 | Edge | EV | Conv | Units | Situational Read |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| 1 | OFFICIAL_STAGE5 | TEAM_TOTAL | TEAM TOTAL SEA Under 29.5 | -113 | 0.5111 | 0.5497 | 0.6357 | 0.5778 | 0.5559 | +6.66% | +8.91% | 58/100 | 1.0u | SEA team total drag: Lucas+Bradford OUT + Kupp IR + KBFI wet wind |
| 2 | PERSONAL_POSITIVE_EV_LEAN | RECEPTIONS | CeeDee Lamb Over 7.5 (Receptions) | +108 | 0.4588 | 0.5100 | 0.5607 | 0.5177 | 0.4929 | +5.89% | +7.69% | 52/100 | 0.5u | Ferguson+Mingo+Turpin OUT target consolidation + L4 133.3 rec ypg + DAL 14 hidden DPIs |
| 3 | PERSONAL_POSITIVE_EV_LEAN | RUSH_YDS | Zach Charbonnet Over 75.5 (Rushing Yards) | -109 | 0.4978 | 0.5526 | 0.6283 | 0.5589 | 0.5265 | +6.11% | +7.17% | 56/100 | 0.5u | Price OUT + Holani IR bellcow share (~70%) + SEA leading_7p run rate 59.7% + wet KBFI |
| 4 | PERSONAL_POSITIVE_EV_LEAN | REC_YDS | George Pickens Over 63.5 (Receiving Yards) | -110 | 0.5000 | 0.5312 | 0.6146 | 0.5601 | 0.5348 | +6.01% | +6.93% | 56/100 | 0.5u | Ferguson+Mingo+Turpin OUT perimeter consolidation + 214 DAL hidden DPI yds |
| 5 | PERSONAL_POSITIVE_EV_LEAN | SPREAD | DAL 6.0 | -104 | 0.4977 | 0.5239 | 0.5775 | 0.5405 | 0.5186 | +4.28% | +6.03% | 54/100 | 0.5u | SEA RT/RG out (-0.95 SEA pts) outweighs DAL Ferguson out (-0.35 DAL pts) |
| 6 | PERSONAL_POSITIVE_EV_LEAN | 1H_TOTAL | 1H TOTAL Under 26.5 | -124 | 0.5352 | 0.5710 | 0.6229 | 0.5842 | 0.5624 | +4.90% | +5.53% | 58/100 | 0.5u | KBFI rain/wind (-0.419) + SEA OL & DAL Ferguson absences compress total |
| 7 | PERSONAL_POSITIVE_EV_LEAN | RUSH_ATT | Javonte Williams Over 16.5 (Rush Attempts) | -110 | 0.5000 | 0.5535 | 0.5830 | 0.5511 | 0.5263 | +5.11% | +5.20% | 55/100 | 0.5u | DAL W11-13 pass shift -11.3% + Malik Davis/Goodson IR + L4 77.8 rush ypg (W12 29c/101y) |
| 8 | PERSONAL_POSITIVE_EV_LEAN | MONEYLINE | DAL ML | +231 | 0.2938 | 0.3075 | 0.3390 | 0.3175 | 0.2974 | +2.37% | +5.10% | 35/100 | 0.5u | SEA RT/RG out (-0.95 SEA pts) outweighs DAL Ferguson out (-0.35 DAL pts) |
| 9 | PERSONAL_POSITIVE_EV_LEAN | PASS_COMP | Sam Darnold Under 20.5 (Pass Completions) | -113 | 0.5065 | 0.5600 | 0.6109 | 0.5573 | 0.5249 | +5.08% | +5.05% | 56/100 | 0.5u | Lucas (RT) + Bradford (RG) OUT -> +6.2% pressure-to-sack + Kupp IR + KBFI rain/wind |
| 10 | PERSONAL_POSITIVE_EV_LEAN | TOTAL | TOTAL Under 51.5 | -115 | 0.5193 | 0.5554 | 0.5830 | 0.5573 | 0.5353 | +3.79% | +4.18% | 56/100 | 0.5u | KBFI rain/wind (-0.419) + SEA OL & DAL Ferguson absences compress total |

## 5. Conserved Active Player Projections (Stage 3 Mean / Median)

| Team | Player | DK PPR (Proj / Med / P85) | Pass Yds | Rush Yds (Att) | Rec Yds (Rec) | ATD Prob |
|---|---|---|---:|---:|---:|---:|
| SEA | Jaxon Smith-Njigba | 27.05 / 27.06 / 34.40 | - | - | 121.5 (8.2) | 0.5824 |
| SEA | Zach Charbonnet | 19.83 / 18.30 / 28.10 | - | 85.7 (21.5) | 14.9 (2.0) | 0.7820 |
| SEA | Sam Darnold | 17.41 / 17.00 / 22.13 | 240.6 (med 234.2) | 12.4 (3.1) | - | 0.0500 |
| SEA | Jason Myers | 8.67 / 9.00 / 12.50 | - | - | - | - |
| SEA | AJ Barner | 6.79 / 5.79 / 10.50 | - | - | 27.0 (2.9) | 0.1912 |
| SEA | Tory Horton | 6.35 / 5.31 / 10.14 | - | - | 27.8 (2.3) | 0.1978 |
| SEA | Emanuel Wilson | 5.48 / 4.21 / 9.76 | - | 25.3 (6.3) | 6.7 (0.8) | 0.2157 |
| SEA | Rashid Shaheed | 5.00 / 4.05 / 8.62 | - | - | 21.1 (1.9) | 0.1611 |
| SEA | Eric Saubert | 4.86 / 3.90 / 8.54 | - | - | 21.6 (1.7) | 0.1620 |
| SEA | Other SEA | 0.82 / 0.61 / 0.94 | - | 6.5 (1.6) | - | 0.0280 |
| DAL | CeeDee Lamb | 21.54 / 21.17 / 28.94 | - | - | 98.1 (8.0) | 0.3563 |
| DAL | Javonte Williams | 18.03 / 17.22 / 24.14 | - | 70.3 (17.6) | 16.2 (2.7) | 0.7762 |
| DAL | Dak Prescott | 16.49 / 15.76 / 21.46 | 261.6 (med 256.0) | 12.7 (3.2) | - | 0.0576 |
| DAL | George Pickens | 15.25 / 14.23 / 21.08 | - | - | 72.8 (5.8) | 0.2763 |
| DAL | Brandon Aubrey | 8.60 / 9.00 / 12.50 | - | - | - | - |
| DAL | Ryan Flournoy | 5.06 / 4.38 / 6.82 | - | - | 22.3 (2.2) | 0.1046 |
| DAL | Jashaun Corbin | 4.58 / 3.80 / 5.57 | - | 18.2 (4.5) | 8.4 (1.1) | 0.1272 |
| DAL | Luke Schoonmaker | 3.98 / 3.42 / 5.12 | - | - | 17.0 (1.7) | 0.0879 |
| DAL | Brevyn Spann-Ford | 3.84 / 3.30 / 4.93 | - | - | 15.6 (1.8) | 0.0817 |
| DAL | Other DAL | 2.89 / 2.48 / 3.59 | - | - | 11.2 (1.4) | 0.0595 |
| DAL | Kendre Miller | 1.12 / 0.83 / 1.31 | - | 8.8 (2.2) | - | 0.0400 |

## 6. Top 3 Correlated DAL @ SEA SGPs (PERSONAL_FOUNDER_RESEARCH_ONLY)

> Stage-5 Law: Parlays/SGPs are banned from official public cards and reported strictly as `PERSONAL_FOUNDER_RESEARCH_ONLY`.

### SGP 1: SEA Ground-Control + Red-Zone Consolidation (Price OUT + Holani IR)
- Thesis: SEA covers -6.0 at home while leading score-state shifts SEA to 59.7% run rate, lifting Zach Charbonnet >75.5 rush yds & Anytime TD.
- Legs: `SEA -6.0` | `Zach Charbonnet OVER 75.5 Rush Yds` | `Zach Charbonnet Anytime TD`
- World Joint Prob: `0.3277` vs Independent Product: `0.2076` | Corr Lift: `1.5786x` | Avg Rho: `0.2878` | Fair Odds: `+205` | Min Playable Book Odds (+3.5% EV): `+216`

### SGP 2: DAL Pass-Funnel + Alpha Target Consolidation (Ferguson OUT)
- Thesis: In high-pass DAL scripts, Dak Prescott OVER 23.5 pass completions correlates positively with CeeDee Lamb >82.5 rec yds and George Pickens >63.5 rec yds.
- Legs: `Dak Prescott OVER 23.5 Pass Completions` | `CeeDee Lamb OVER 82.5 Rec Yds` | `George Pickens OVER 63.5 Rec Yds`
- World Joint Prob: `0.3575` vs Independent Product: `0.2336` | Corr Lift: `1.5302x` | Avg Rho: `0.2894` | Fair Odds: `+180` | Min Playable Book Odds (+3.5% EV): `+190`

### SGP 3: Lumen Field Rain/Wind + SEA OL Collapse Under Script
- Thesis: Wet wind (KBFI) + Lucas/Bradford OUT depresses SEA scoring & completions, positively linking Game Total UNDER 51.5 + SEA Team Total UNDER 29.5 + Sam Darnold UNDER 20.5 Pass Completions.
- Legs: `Game Total UNDER 51.5` | `SEA Team Total UNDER 29.5` | `Sam Darnold UNDER 20.5 Pass Completions`
- World Joint Prob: `0.2769` vs Independent Product: `0.2264` | Corr Lift: `1.2230x` | Avg Rho: `0.0752` | Fair Odds: `+261` | Min Playable Book Odds (+3.5% EV): `+274`

## 7. Unstarted Tonight NBA Games (>= 01:00Z Tip) & PrizePicks +EV Legs

- Snapshot UTC: `2026-12-08T00:43:29Z` | Cutoff UTC: `2026-12-08T00:45:00Z` | Eligible Games: `2` (`BKN @ CHI` 01:00Z, `GS @ NO` 01:00Z) | Excluded Started: `2` (`MIA @ IND`, `CHA @ TOR`)
- GSE Live API `/api/ev` edges: `8` (sha256 `6bfd4fe20dd11e7410bc500b11fc5382772adb8cb57ad74d0c112a2b54551721`) | PP Late NBA Scanned: `362` | Pinnacle Late Matched: `77`

| Matchup | Player (Team) | Market | Dir | PP Line | Pinnacle Line (O/U) | Fair Prob | EV vs 5/6-Flex | Tipoff UTC |
|---|---|---|---|---:|---|---:|---:|---|
| Brooklyn Nets @ Chicago Bulls | Michael Porter Jr. (BKN) | REB | UNDER | 7.0 | 7.5 (124/-166) | 0.5605 | +3.39% | 2026-12-08T01:10:00Z |
| Golden State Warriors @ New Orleans Pelicans | Saddiq Bey (NOP) | REB | UNDER | 4.0 | 4.5 (122/-163) | 0.5566 | +2.68% | 2026-12-08T01:10:00Z |
