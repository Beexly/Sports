# Week 12 Sunday & MNF 11-Game Pregame Package & Calibrated Cards (2026-11-29)

- **Generated UTC:** `2026-11-29T15:54:06Z`
- **Calibration Protocol:** Per-Market Split-Conformal (`fit_split_conformal_calibrator` <=2021 train, 2022-2025 conformal block cal, alpha=0.10 90% coverage)
- **Sniper Card Merkle Root:** `17f01b4a1cb70ce0f3a979a41586f3ea051a72ee6deb6852d4ea4d3b00e5a92e` (`published_plays=0`)

## Per-Market Split-Conformal Calibrator Parameters
| Market | Status | Train N | Cal N | Empirical Block Coverage | Slope | Intercept | q_hat (90%) |
|---|---|---:|---:|---:|---:|---:|---:|
| `MONEYLINE` | `CALIBRATED_SPLIT_CONFORMAL` | 3967 | 1084 | 0.9200 | 1.025079 | -0.052933 | 0.1170 |
| `SPREAD` | `CALIBRATED_SPLIT_CONFORMAL` | 3878 | 1058 | 0.9200 | 1.000000 | -0.060608 | 0.1462 |
| `TOTAL` | `CALIBRATED_SPLIT_CONFORMAL` | 3913 | 1079 | 0.9200 | 1.000000 | -0.008387 | 0.0964 |

## 11-Game Sunday & MNF Master Summary Grid
| Matchup | Kickoff (UTC) | Verified QB1s (Away @ Home) | Referee (W12) | Live Weather | 10K-Sim Mean Score | Connected Gate Plays | Sniper Card Cross-Check | Unified Audit |
|---|---|---|---|---|---|---|---|---|
| `NO@CIN` | `2026-11-29T18:00:00Z` | Tyler Shough @ Joe Burrow | Scott Novak (-0.54 O/U) | 49.8F, wind 10.7 mph, precip 0.071 in | `NO 13.8 - CIN 27.8` (Tot `41.5`) | CIN ML | PASS | PASS (CIN -9.5) |
| `NYG@IND` | `2026-11-29T18:00:00Z` | J.J. McCarthy @ Anthony Richardson Sr. | Ron Torbert (+0.73 O/U) | Indoor Dome (70F, calm) | `NYG 27.0 - IND 17.7` (Tot `44.7`) | Over 41.5, NYG ML | PASS | PASS (NYG -4.5) |
| `NYJ@MIA` | `2026-11-29T18:00:00Z` | Geno Smith @ Kyle McCord | Clay Martin (+1.93 O/U) | 76.9F, wind 5.6 mph, precip 0.0 in | `NYJ 24.2 - MIA 13.7` (Tot `37.9`) | Under 39.5, NYJ ML | PASS | PASS (NYJ -6) |
| `ATL@MIN` | `2026-11-29T18:00:00Z` | Michael Penix Jr. @ Kirk Cousins | Shawn Smith (+1.81 O/U) | Indoor Dome (70F, calm) | `ATL 15.4 - MIN 20.5` (Tot `36.0`) | PASS | PASS | PASS (ATL +6.5) |
| `TEN@JAX` | `2026-11-29T18:00:00Z` | Cam Ward @ Trevor Lawrence | Bill Vinovich (+2.36 O/U) | 66.7F, wind 4.8 mph, precip 0.0 in | `TEN 16.6 - JAX 25.5` (Tot `42.1`) | TEN ML | PASS | PASS (JAX -13.5) |
| `BAL@HOU` | `2026-11-29T18:00:00Z` | Jacoby Brissett @ C.J. Stroud | Brad Rogers (-0.75 O/U) | Indoor Dome (70F, calm) | `BAL 21.2 - HOU 23.1` (Tot `44.3`) | PASS | PASS | PASS (BAL +6.5) |
| `NE@LAC` | `2026-11-29T21:05:00Z` | Tommy DeVito @ DJ Uiagalelei | John Hussey (+0.96 O/U) | 66.5F, wind 2.2 mph, precip 0.0 in | `NE 26.3 - LAC 18.4` (Tot `44.7`) | PASS | PASS | PASS (NE -3) |
| `WAS@ARI` | `2026-11-29T21:25:00Z` | Jayden Daniels @ Josh Johnson | Land Clark (+1.35 O/U) | Indoor Dome (70F, calm) | `WAS 25.8 - ARI 17.3` (Tot `43.1`) | WAS -6.5, Over 41.5 | PASS | PASS (WAS -6.5) |
| `SEA@SF` | `2026-11-29T21:25:00Z` | Sam Darnold @ Mac Jones | Carl Cheffers (+0.01 O/U) | 63.8F, wind 14.9 mph, precip 0.0 in | `SEA 17.6 - SF 21.1` (Tot `38.7`) | Under 41.5 | PASS | PASS (SF +1.5) |
| `LV@CLE` | `2026-11-30T01:20:00Z` | Fernando Mendoza @ Deshaun Watson | Craig Wrolstad (+0.87 O/U) | 46.1F, wind 5.2 mph, precip 0.126 in | `LV 15.7 - CLE 24.6` (Tot `40.2`) | CLE -6.0, Over 38.5, CLE ML | PASS | PASS (CLE -6) |
| `CAR@TB` | `2026-12-01T01:15:00Z` | Bryce Young @ Baker Mayfield | Clete Blakeman (-0.43 O/U) | 62.7F, wind 6.5 mph, precip 0.0 in | `CAR 22.1 - TB 20.2` (Tot `42.3`) | CAR +3.0, Under 43.5 | PASS | PASS (CAR +3) |

## Detailed Per-Game Pregame Cards, Calibrated Probabilities & Reasoning Trails

### `NO@CIN` -- Tyler Shough @ Joe Burrow
- **Kickoff / Venue / Weather:** `2026-11-29T18:00:00Z` | Paycor Stadium | 49.8F, Wind 10.7 mph
- **Referee Crew:** `Scott Novak` (O/U delta `-0.54`, Over `47.8%`, Home ATS `42.0%`)
- **Master Bundle SHA-256:** `57044a35fd9038627ee5fbc511bf3c5decd0133692b2a781d3ea0450cd2a091c` | **10K Sim Fair Score:** `NO 13.76 - CIN 27.77` (`Total P50: 41.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-NO-AT-CIN-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **NO +9.5** | `-106` | `49.24%` | `33.31%` | **`31.98%`** | `[0.1736, 0.4660]` | `1.000 / -0.061` | `-17.26%` | `51/100` | **`PASS`** |
| Spread | **CIN -9.5** | `-113` | `50.76%` | `66.69%` | **`65.33%`** | `[0.5071, 0.7995]` | `1.000 / -0.061` | `+14.57%` | `72/100` | **`PASS`** |
| Total | **Over 48.5** | `-106` | `49.24%` | `26.84%` | **`26.68%`** | `[0.1703, 0.3632]` | `1.000 / -0.008` | `-22.56%` | `51/100` | **`PASS`** |
| Total | **Under 48.5** | `-113` | `50.76%` | `73.16%` | **`72.99%`** | `[0.6335, 0.8264]` | `1.000 / -0.008` | `+22.23%` | `72/100` | **`PASS`** |
| Moneyline | **NO ML** | `+409` | `18.88%` | `13.12%` | **`13.18%`** | `[0.0148, 0.2488]` | `1.025 / -0.053` | `-5.70%` | `51/100` | **`PASS`** |
| Moneyline | **CIN ML** | `-541` | `81.12%` | `86.37%` | **`86.29%`** | `[0.7459, 0.9799]` | `1.025 / -0.053` | `+5.17%` | `69/100` | **`PLAY`** |

### `NYG@IND` -- J.J. McCarthy @ Anthony Richardson Sr.
- **Kickoff / Venue / Weather:** `2026-11-29T18:00:00Z` | Lucas Oil Stadium | Indoor Dome
- **Referee Crew:** `Ron Torbert` (O/U delta `+0.73`, Over `45.6%`, Home ATS `48.5%`)
- **Master Bundle SHA-256:** `363bd6466c3418188f93066a1ef95dc9ee736acb2e4baa41fc9c249f476d275a` | **10K Sim Fair Score:** `NYG 27.03 - IND 17.70` (`Total P50: 44.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-NYG-AT-IND-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **NYG -4.5** | `-114` | `50.98%` | `64.68%` | **`63.28%`** | `[0.4866, 0.7790]` | `1.000 / -0.061` | `+12.30%` | `72/100` | **`PASS`** |
| Spread | **IND +4.5** | `-105` | `49.02%` | `35.32%` | **`33.95%`** | `[0.1933, 0.4857]` | `1.000 / -0.061` | `-15.07%` | `51/100` | **`PASS`** |
| Total | **Over 41.5** | `-112` | `50.55%` | `59.75%` | **`59.55%`** | `[0.4991, 0.6919]` | `1.000 / -0.008` | `+9.00%` | `72/100` | **`PLAY`** |
| Total | **Under 41.5** | `-107` | `49.45%` | `40.25%` | **`40.05%`** | `[0.3041, 0.4969]` | `1.000 / -0.008` | `-9.40%` | `51/100` | **`PASS`** |
| Moneyline | **NYG ML** | `-254` | `68.92%` | `75.42%` | **`76.89%`** | `[0.6519, 0.8859]` | `1.025 / -0.053` | `+7.97%` | `71/100` | **`PLAY`** |
| Moneyline | **IND ML** | `+209` | `31.08%` | `23.89%` | **`22.43%`** | `[0.1073, 0.3413]` | `1.025 / -0.053` | `-8.65%` | `51/100` | **`PASS`** |

### `NYJ@MIA` -- Geno Smith @ Kyle McCord
- **Kickoff / Venue / Weather:** `2026-11-29T18:00:00Z` | Hard Rock Stadium | 76.9F, Wind 5.6 mph
- **Referee Crew:** `Clay Martin` (O/U delta `+1.93`, Over `54.4%`, Home ATS `48.5%`)
- **Master Bundle SHA-256:** `ec30f6551c506ddc3d7a38e0025af62c64fa26db601f057c2e93524e8aa5a21b` | **10K Sim Fair Score:** `NYJ 24.19 - MIA 13.70` (`Total P50: 37.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-NYJ-AT-MIA-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **NYJ -6.0** | `-108` | `49.67%` | `64.90%` | **`63.51%`** | `[0.4889, 0.7813]` | `1.000 / -0.061` | `+13.84%` | `72/100` | **`PASS`** |
| Spread | **MIA +6.0** | `-111` | `50.33%` | `31.96%` | **`30.66%`** | `[0.1604, 0.4528]` | `1.000 / -0.061` | `-19.67%` | `51/100` | **`PASS`** |
| Total | **Over 39.5** | `-116` | `51.30%` | `42.67%` | **`42.46%`** | `[0.3282, 0.5211]` | `1.000 / -0.008` | `-8.84%` | `51/100` | **`PASS`** |
| Total | **Under 39.5** | `-104` | `48.70%` | `57.33%` | **`57.12%`** | `[0.4748, 0.6677]` | `1.000 / -0.008` | `+8.42%` | `72/100` | **`PLAY`** |
| Moneyline | **NYJ ML** | `-278` | `70.63%` | `79.65%` | **`81.03%`** | `[0.6933, 0.9272]` | `1.025 / -0.053` | `+10.40%` | `72/100` | **`PLAY`** |
| Moneyline | **MIA ML** | `+227` | `29.37%` | `19.58%` | **`18.23%`** | `[0.0653, 0.2992]` | `1.025 / -0.053` | `-11.14%` | `51/100` | **`PASS`** |

### `ATL@MIN` -- Michael Penix Jr. @ Kirk Cousins
- **Kickoff / Venue / Weather:** `2026-11-29T18:00:00Z` | U.S. Bank Stadium | Indoor Dome
- **Referee Crew:** `Shawn Smith` (O/U delta `+1.81`, Over `46.2%`, Home ATS `58.5%`)
- **Master Bundle SHA-256:** `a901c43951de2a8c02700cf962b0f2c203a303693f362cb32d65363134954bfd` | **10K Sim Fair Score:** `ATL 15.45 - MIN 20.52` (`Total P50: 36.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-ATL-AT-MIN-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **ATL +6.5** | `-104` | `48.80%` | `52.62%` | **`51.11%`** | `[0.3649, 0.6573]` | `1.000 / -0.061` | `+2.31%` | `66/100` | **`PASS`** |
| Spread | **MIN -6.5** | `-115` | `51.20%` | `47.38%` | **`45.87%`** | `[0.3125, 0.6049]` | `1.000 / -0.061` | `-5.33%` | `51/100` | **`PASS`** |
| Total | **Over 41.5** | `-104` | `48.80%` | `29.11%` | **`28.94%`** | `[0.1930, 0.3858]` | `1.000 / -0.008` | `-19.86%` | `51/100` | **`PASS`** |
| Total | **Under 41.5** | `-115` | `51.20%` | `70.89%` | **`70.72%`** | `[0.6108, 0.8036]` | `1.000 / -0.008` | `+19.52%` | `72/100` | **`PASS`** |
| Moneyline | **ATL ML** | `+252` | `27.30%` | `34.24%` | **`35.07%`** | `[0.2337, 0.4677]` | `1.025 / -0.053` | `+7.77%` | `72/100` | **`PASS`** |
| Moneyline | **MIN ML** | `-311` | `72.70%` | `64.88%` | **`64.02%`** | `[0.5232, 0.7572]` | `1.025 / -0.053` | `-8.68%` | `51/100` | **`PASS`** |

### `TEN@JAX` -- Cam Ward @ Trevor Lawrence
- **Kickoff / Venue / Weather:** `2026-11-29T18:00:00Z` | EverBank Stadium | 66.7F, Wind 4.8 mph
- **Referee Crew:** `Bill Vinovich` (O/U delta `+2.36`, Over `51.5%`, Home ATS `35.3%`)
- **Master Bundle SHA-256:** `36e50ebe9042094a0ce079d9b8a008904adad1bf7d4c8f0845c09cbe10449ce9` | **10K Sim Fair Score:** `TEN 16.59 - JAX 25.48` (`Total P50: 42.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-TEN-AT-JAX-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **TEN +13.5** | `-104` | `48.80%` | `63.73%` | **`62.32%`** | `[0.4770, 0.7694]` | `1.000 / -0.061` | `+13.52%` | `72/100` | **`PASS`** |
| Spread | **JAX -13.5** | `-115` | `51.20%` | `36.27%` | **`34.88%`** | `[0.2026, 0.4950]` | `1.000 / -0.061` | `-16.32%` | `51/100` | **`PASS`** |
| Total | **Over 47.5** | `-116` | `51.30%` | `30.53%` | **`30.35%`** | `[0.2071, 0.3999]` | `1.000 / -0.008` | `-20.95%` | `51/100` | **`PASS`** |
| Total | **Under 47.5** | `-104` | `48.70%` | `69.47%` | **`69.29%`** | `[0.5965, 0.7893]` | `1.000 / -0.008` | `+20.59%` | `72/100` | **`PASS`** |
| Moneyline | **TEN ML** | `+630` | `13.17%` | `23.22%` | **`23.63%`** | `[0.1193, 0.3533]` | `1.025 / -0.053` | `+10.46%` | `72/100` | **`PLAY`** |
| Moneyline | **JAX ML** | `-930` | `86.83%` | `76.07%` | **`75.63%`** | `[0.6393, 0.8733]` | `1.025 / -0.053` | `-11.20%` | `51/100` | **`PASS`** |

### `BAL@HOU` -- Jacoby Brissett @ C.J. Stroud
- **Kickoff / Venue / Weather:** `2026-11-29T18:00:00Z` | Reliant Stadium | Indoor Dome
- **Referee Crew:** `Brad Rogers` (O/U delta `-0.75`, Over `45.6%`, Home ATS `52.9%`)
- **Master Bundle SHA-256:** `5b3ddb5b600eeaad6456a077ca6d4d11bf38009aeeff300e4b0d0b352c4a23e2` | **10K Sim Fair Score:** `BAL 21.21 - HOU 23.11` (`Total P50: 44.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-BAL-AT-HOU-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **BAL +6.5** | `-110` | `50.00%` | `62.47%` | **`61.04%`** | `[0.4642, 0.7566]` | `1.000 / -0.061` | `+11.04%` | `72/100` | **`PASS`** |
| Spread | **HOU -6.5** | `-110` | `50.00%` | `37.53%` | **`36.12%`** | `[0.2150, 0.5074]` | `1.000 / -0.061` | `-13.88%` | `51/100` | **`PASS`** |
| Total | **Over 47.5** | `-108` | `49.67%` | `36.96%` | **`36.76%`** | `[0.2712, 0.4641]` | `1.000 / -0.008` | `-12.91%` | `51/100` | **`PASS`** |
| Total | **Under 47.5** | `-111` | `50.33%` | `63.04%` | **`62.84%`** | `[0.5320, 0.7249]` | `1.000 / -0.008` | `+12.51%` | `72/100` | **`PASS`** |
| Moneyline | **BAL ML** | `+253` | `27.24%` | `43.55%` | **`44.69%`** | `[0.3300, 0.5639]` | `1.025 / -0.053` | `+17.45%` | `72/100` | **`PASS`** |
| Moneyline | **HOU ML** | `-311` | `72.76%` | `55.54%` | **`54.37%`** | `[0.4267, 0.6607]` | `1.025 / -0.053` | `-18.39%` | `51/100` | **`PASS`** |

### `NE@LAC` -- Tommy DeVito @ DJ Uiagalelei
- **Kickoff / Venue / Weather:** `2026-11-29T21:05:00Z` | SoFi Stadium | 66.5F, Wind 2.2 mph
- **Referee Crew:** `John Hussey` (O/U delta `+0.96`, Over `50.7%`, Home ATS `58.2%`)
- **Master Bundle SHA-256:** `f3bbcb73a176216a4f1a176ad60fcab81721f07dda512e65cc50be0679b1abb2` | **10K Sim Fair Score:** `NE 26.26 - LAC 18.40` (`Total P50: 44.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-NE-AT-LAC-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **NE -3.0** | `-118` | `51.74%` | `62.03%` | **`60.59%`** | `[0.4597, 0.7521]` | `1.000 / -0.061` | `+8.85%` | `72/100` | **`PASS`** |
| Spread | **LAC +3.0** | `-102` | `48.26%` | `32.03%` | **`30.73%`** | `[0.1611, 0.4535]` | `1.000 / -0.061` | `-17.53%` | `51/100` | **`PASS`** |
| Total | **Over 36.5** | `-104` | `48.70%` | `74.42%` | **`74.26%`** | `[0.6462, 0.8390]` | `1.000 / -0.008` | `+25.56%` | `72/100` | **`PASS`** |
| Total | **Under 36.5** | `-116` | `51.30%` | `25.58%` | **`25.42%`** | `[0.1578, 0.3506]` | `1.000 / -0.008` | `-25.88%` | `51/100` | **`PASS`** |
| Moneyline | **NE ML** | `-178` | `61.55%` | `71.10%` | **`72.63%`** | `[0.6093, 0.8433]` | `1.025 / -0.053` | `+11.08%` | `72/100` | **`PASS`** |
| Moneyline | **LAC ML** | `+150` | `38.45%` | `28.22%` | **`26.70%`** | `[0.1500, 0.3840]` | `1.025 / -0.053` | `-11.75%` | `51/100` | **`PASS`** |

### `WAS@ARI` -- Jayden Daniels @ Josh Johnson
- **Kickoff / Venue / Weather:** `2026-11-29T21:25:00Z` | State Farm Stadium | Indoor Dome
- **Referee Crew:** `Land Clark` (O/U delta `+1.35`, Over `51.5%`, Home ATS `38.2%`)
- **Master Bundle SHA-256:** `a14379215fc09e7f3efbdc0168d81200c68c2baf769f78f929400a9a9bbaa37a` | **10K Sim Fair Score:** `WAS 25.79 - ARI 17.34` (`Total P50: 43.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-WAS-AT-ARI-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **WAS -6.5** | `-116` | `51.42%` | `57.64%` | **`56.15%`** | `[0.4153, 0.7077]` | `1.000 / -0.061` | `+4.73%` | `70/100` | **`PLAY`** |
| Spread | **ARI +6.5** | `-103` | `48.58%` | `42.36%` | **`40.89%`** | `[0.2627, 0.5551]` | `1.000 / -0.061` | `-7.69%` | `51/100` | **`PASS`** |
| Total | **Over 41.5** | `-113` | `50.76%` | `54.28%` | **`54.07%`** | `[0.4443, 0.6371]` | `1.000 / -0.008` | `+3.31%` | `65/100` | **`PLAY`** |
| Total | **Under 41.5** | `-106` | `49.24%` | `45.72%` | **`45.51%`** | `[0.3587, 0.5515]` | `1.000 / -0.008` | `-3.73%` | `51/100` | **`PASS`** |
| Moneyline | **WAS ML** | `-332` | `73.83%` | `74.68%` | **`76.16%`** | `[0.6447, 0.8786]` | `1.025 / -0.053` | `+2.33%` | `60/100` | **`PASS`** |
| Moneyline | **ARI ML** | `+267` | `26.17%` | `24.63%` | **`23.16%`** | `[0.1146, 0.3486]` | `1.025 / -0.053` | `-3.01%` | `55/100` | **`PASS`** |

### `SEA@SF` -- Sam Darnold @ Mac Jones
- **Kickoff / Venue / Weather:** `2026-11-29T21:25:00Z` | Levi's Stadium | 63.8F, Wind 14.9 mph
- **Referee Crew:** `Carl Cheffers` (O/U delta `+0.01`, Over `50.7%`, Home ATS `58.2%`)
- **Master Bundle SHA-256:** `90fbaff85365338cb8ed697bdc5b66c95cc0c4f8b8ffd41a30c6a063d39e53b3` | **10K Sim Fair Score:** `SEA 17.61 - SF 21.13` (`Total P50: 38.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-SEA-AT-SF-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **SEA -1.5** | `-112` | `50.55%` | `35.47%` | **`34.10%`** | `[0.1948, 0.4872]` | `1.000 / -0.061` | `-16.45%` | `51/100` | **`PASS`** |
| Spread | **SF +1.5** | `-107` | `49.45%` | `64.53%` | **`63.13%`** | `[0.4851, 0.7775]` | `1.000 / -0.061` | `+13.68%` | `72/100` | **`PASS`** |
| Total | **Over 41.5** | `-103` | `48.58%` | `38.99%` | **`38.79%`** | `[0.2915, 0.4843]` | `1.000 / -0.008` | `-9.79%` | `51/100` | **`PASS`** |
| Total | **Under 41.5** | `-116` | `51.42%` | `61.01%` | **`60.81%`** | `[0.5117, 0.7045]` | `1.000 / -0.008` | `+9.39%` | `72/100` | **`PLAY`** |
| Moneyline | **SEA ML** | `-125` | `53.37%` | `37.93%` | **`38.89%`** | `[0.2719, 0.5059]` | `1.025 / -0.053` | `-14.48%` | `51/100` | **`PASS`** |
| Moneyline | **SF ML** | `+106` | `46.63%` | `61.13%` | **`60.14%`** | `[0.4844, 0.7184]` | `1.025 / -0.053` | `+13.51%` | `72/100` | **`PASS`** |

### `LV@CLE` -- Fernando Mendoza @ Deshaun Watson
- **Kickoff / Venue / Weather:** `2026-11-30T01:20:00Z` | Huntington Bank Field | 46.1F, Wind 5.2 mph
- **Referee Crew:** `Craig Wrolstad` (O/U delta `+0.87`, Over `52.2%`, Home ATS `49.3%`)
- **Master Bundle SHA-256:** `290c24817ee9727fb7858ccaf84d8d27781b5691a9092929aea9a69f864b81f0` | **10K Sim Fair Score:** `LV 15.65 - CLE 24.58` (`Total P50: 40.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-LV-AT-CLE-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **LV +6.0** | `-109` | `49.89%` | `36.75%` | **`35.35%`** | `[0.2073, 0.4997]` | `1.000 / -0.061` | `-14.54%` | `51/100` | **`PASS`** |
| Spread | **CLE -6.0** | `-110` | `50.11%` | `59.73%` | **`58.26%`** | `[0.4364, 0.7288]` | `1.000 / -0.061` | `+8.15%` | `72/100` | **`PLAY`** |
| Total | **Over 38.5** | `-109` | `49.89%` | `54.74%` | **`54.53%`** | `[0.4489, 0.6417]` | `1.000 / -0.008` | `+4.64%` | `68/100` | **`PLAY`** |
| Total | **Under 38.5** | `-110` | `50.11%` | `45.26%` | **`45.05%`** | `[0.3541, 0.5469]` | `1.000 / -0.008` | `-5.06%` | `51/100` | **`PASS`** |
| Moneyline | **LV ML** | `+216` | `30.42%` | `22.83%` | **`23.23%`** | `[0.1153, 0.3493]` | `1.025 / -0.053` | `-7.19%` | `51/100` | **`PASS`** |
| Moneyline | **CLE ML** | `-262` | `69.58%` | `76.54%` | **`76.12%`** | `[0.6442, 0.8782]` | `1.025 / -0.053` | `+6.54%` | `72/100` | **`PLAY`** |

### `CAR@TB` -- Bryce Young @ Baker Mayfield
- **Kickoff / Venue / Weather:** `2026-12-01T01:15:00Z` | Raymond James Stadium | 62.7F, Wind 6.5 mph
- **Referee Crew:** `Clete Blakeman` (O/U delta `-0.43`, Over `45.6%`, Home ATS `51.5%`)
- **Master Bundle SHA-256:** `257f52199a6f66ed25e5d8073f684dcce8a60acc36f96a7f46a3858dbe41a8ce` | **10K Sim Fair Score:** `CAR 22.12 - TB 20.21` (`Total P50: 42.0`)
- **Dossier Links:** `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-CAR-AT-TB-DOSSIER-2026-11-29.md` | Sniper Cross-Check: `PASS` | Unified Audit: `PASS`

| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| Spread | **CAR +3.0** | `-107` | `49.45%` | `59.77%` | **`58.30%`** | `[0.4368, 0.7292]` | `1.000 / -0.061` | `+8.85%` | `72/100` | **`PLAY`** |
| Spread | **TB -3.0** | `-112` | `50.55%` | `33.95%` | **`32.60%`** | `[0.1798, 0.4722]` | `1.000 / -0.061` | `-17.95%` | `51/100` | **`PASS`** |
| Total | **Over 43.5** | `-110` | `50.11%` | `44.64%` | **`44.43%`** | `[0.3479, 0.5407]` | `1.000 / -0.008` | `-5.68%` | `51/100` | **`PASS`** |
| Total | **Under 43.5** | `-109` | `49.89%` | `55.36%` | **`55.15%`** | `[0.4551, 0.6479]` | `1.000 / -0.008` | `+5.26%` | `69/100` | **`PLAY`** |
| Moneyline | **CAR ML** | `+140` | `40.04%` | `55.27%` | **`56.70%`** | `[0.4501, 0.6840]` | `1.025 / -0.053` | `+16.66%` | `72/100` | **`PASS`** |
| Moneyline | **TB ML** | `-166` | `59.96%` | `43.76%` | **`42.31%`** | `[0.3061, 0.5401]` | `1.025 / -0.053` | `-17.65%` | `51/100` | **`PASS`** |

