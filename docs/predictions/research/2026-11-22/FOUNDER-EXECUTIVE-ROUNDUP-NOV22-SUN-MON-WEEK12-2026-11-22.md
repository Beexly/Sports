# FOUNDER EXECUTIVE ROUNDUP -- Sunday-Monday Week 12 Slate (Nov 22-23, 2026)

> **PRIVATE & PAYWALLED EXECUTABLE BRIEF:** Never post publicly and never place under `apps/web/public`. Verified zero `apps/web/public` exposure.

## Provenance Header (Cycle 16 Pushed Outputs Only -- Cycles 1-3 Strictly Excluded)

- **Governing Cycle:** **Cycle 16** (pushed on `Beexly/Sports` `main` & `feat/overnight-goal-2026-11-21` at commit **`f80d4bf2a6157ca445cb82050215e7bda2b14a0e`**; ZERO Cycles 1-3 totals-dependent outputs used)
- **Simulation Timestamp (`SIM_GEN`):** **`2026-11-22T14:43:47Z`** (`2026-11-22T08:43:47-06:00`) -- `1,719` Pass-1 snap-by-snap JEV spines + `40,000` slate worlds (`480,000` game realizations), `max_residual = 7.77e-16`, `td_conservation_audit.max_abs_td_diff = 0.0573`, `used_in_simulation_features = False` (Pinnacle prices applied STRICTLY LAST at Stage 5)
- **Exhaustive 5-Surface Solve Timestamp (`MILP_GEN`):** **`2026-11-22T14:45:07Z`** (`2026-11-22T08:45:07-06:00`) -- Exact HiGHS branch-and-cut (`mip_rel_gap = 0.0`, `sampled_subsets_used = False`, zero sampled subsets)
- **Motif Corpus & Pinnacle 360 Snapshot:** `35` JSONLs ingested from `origin/motif/sweep-ingestion-2026-11-14` (`14,231` raw records, `13,412` deduped unique, `193` trainer-ready feed rows, `24` structured team signals); Pinnacle Arcadia snapshot fetched `2026-11-22T13:26:43Z` (`705` period markets, `574` two-sided player props, `192` game props)
- **Optimal Lineup Counts Per Surface (`80` Total Exact Builds):**
  1. `Sun-Mon 12-Game Classic (dg=156776, 543 active pool)`: **`30`** builds (`3` Cash + `18` Ranked GPP + `3` Evans 100% IN + `3` Evans 0% OUT + `3` Baker 0% OUT)
  2. `Sunday Early-Only Classic (dg=156775, 313 active pool)`: **`14`** builds (`3` Cash + `8` Ranked GPP + `3` Baker 0% OUT)
  3. `Sunday Afternoon-Only Classic (dg=156777, 136 active pool)`: **`11`** builds (`3` Cash + `8` Ranked GPP)
  4. `SNF Showdown MIN@SF (dg=156792, 30 active / 29 Evans-OUT)`: **`15`** builds (`10` Baseline + `5` Evans 0% OUT contingency)
  5. `MNF Showdown CIN@WAS (dg=156793, 28 active)`: **`10`** builds (`6` unique Captains)
- **Remote DK Upload CSV Parity Status:** **`6/6 MATCH`** (verified normalized SHA-256 equality across local disk, `origin/main`, and `origin/feat/overnight-goal-2026-11-21` at `f80d4bf2a6157ca445cb82050215e7bda2b14a0e`)

---

## 1. Full 360-Degree Card (Every Market)

### 1A. 360 Market Availability & Integrity Audit (`07:26 CT` Sunday AM Refresh)
- **Posted & Evaluated Live Markets (`1,279` Pinnacle Period/Prop/Game Objects Evaluated):**
  - **Periods (`705` two-sided quotes across `12` games):** `Full Game`, `1H`, and `1Q` Spreads, Totals, and Moneylines evaluated cleanly against `40,000` Cycle 16 slate worlds.
  - **Player Props (`574` two-sided Pinnacle quotes across `11` categories -> `567` matched / `256` Stage-5 qualified `gp >= 3`, non-`Q`):** `rush_att` (`35`), `rush_yds` (`66`), `receptions` (`137`), `rec_yds` (`137`), `pass_att` (`23`), `pass_comp` (`23`), `pass_yds` (`23`), `pass_tds` (`23`), `ints` (`23`), `fg_made` (`24`), `anytime_td` (`60`).
  - **Game Props (`192` Pinnacle Arcadia props across `12` games):** `Winning Margin Range` (`12`), `Total Points Range` (`12` Full, `12` `1H`, `12` `1Q`), `Total Points Odd/Even` (`12` Full, `12` `1H`), and per-team `Points Range` (`24` Full, `24` `1H`, `24` `1Q`) + `Points Odd/Even` (`24` Full, `24` `1H`).
- **Unposted Pre-Kickoff Sub-Markets (Honest `HONEST_EMPTY_UNPOSTED` -- Zero Fabricated Lines):**
  - `DK` two-sided player prop quotes: `0` pre-kickoff (`all-two-sided priced via Pinnacle Arcadia`).
  - `Referees`: `HONEST_EMPTY_UNPOSTED_PREGAME` on ESPN/live feeds at `07:26 CT` Sunday morning.
  - `Team Totals` (point Over/Under), `2Q / 3Q / 4Q / 2H` individual period lines, `1Q / 1H` Player Props, `Longest Completion / Rush / Reception`, `Defense / IDP` (Sacks, Solo/Total Tackles): `0` live two-sided quotes posted on Pinnacle Arcadia pre-kickoff snapshot (`team_total_away/home` returned `None` across `12/12` games).

### 1B. Full 12-Game Period Card (`Full Game`, `1H`, `1Q`: Spread, Total, Moneyline & Sim Team Totals)
*(Cycle 16 Game-Sim Accuracy vs Pinnacle Fair: `full_total_mae = 2.946`, `full_spread_mae = 3.198`, `full_ml_brier = 0.00847`, `1H` Total/Spread MAE `1.055 / 1.975` (`1H` ML `0.00589`), `1Q` Total/Spread MAE `1.545 / 0.923` (`1Q` ML `0.00429`).)*

| Matchup | Sim Mean (A / H, Tot, H-Spr) | Full Game Verdicts (ML / Spread / Total) | 1H Verdicts (ML / Spread / Total) | 1Q Verdicts (ML / Spread / Total) |
|---|---|---|---|---|
| `ARI@KC` | `17.48 / 27.56` (`45.04`, `+10.08`) | **ARI ML** (`62/100`, `0.5u`, `+0.0567`) / **ARI +16.5** (`77/100`, `1.0u`, `+0.1271`) / **OVER 40.5** (`81/100`, `1.0u`, `+0.1453`) | **ARI ML** (`62/100`, `0.5u`) / **ARI +9.5** (`85/100`, `1.0u`, `+0.1689`) / **OVER 21.0** (`68/100`, `1.0u`) | PASS (`58/100`) / **ARI +3.5** (`70/100`, `1.0u`) / **OVER 7.5** (`86/100`, `1.0u`, `+0.2154`) |
| `BAL@CAR` | `20.90 / 26.33` (`47.24`, `+5.43`) | **CAR ML** (`74/100`, `1.0u`, `+0.1071`) / **CAR -2.5** (`68/100`, `1.0u`) / **OVER 43.5** (`69/100`, `1.0u`) | **CAR ML** (`70/100`, `1.0u`) / **CAR -0.5** (`74/100`, `1.0u`, `+0.1140`) / PASS (`60/100`) | **CAR ML** (`64/100`, `0.5u`) / **CAR -0.5** (`79/100`, `1.0u`, `+0.1365`) / **OVER 7.5** (`86/100`, `1.0u`, `+0.1708`) |
| `CIN@WAS` | `27.66 / 22.88` (`50.55`, `-4.78`) | **WAS ML** (`60/100`, `0.5u`) / PASS (`55/100`) / **UNDER 55.0** (`86/100`, `1.0u`, `+0.1789`) | PASS (`58/100`) / **WAS +3.5** (`65/100`, `0.5u`) / **UNDER 27.0** (`77/100`, `1.0u`, `+0.1275`) | PASS (`53/100`) / **CIN -0.5** (`66/100`, `0.5u`) / **OVER 10.0** (`65/100`, `0.5u`) |
| `JAX@NYG` | `24.60 / 21.87` (`46.48`, `-2.73`) | **NYG ML** (`71/100`, `1.0u`, `+0.0967`) / **NYG +6** (`65/100`, `0.5u`) / PASS (`57/100`) | **NYG ML** (`63/100`, `0.5u`) / **NYG +3.5** (`68/100`, `1.0u`) / PASS (`52/100`) | PASS / PASS / PASS |
| `LV@DEN` | `22.22 / 26.01` (`48.22`, `+3.79`) | **LV ML** (`85/100`, `1.0u`, `+0.1611`) / **LV +10.5** (`86/100`, `1.0u`, `+0.1879`) / **OVER 41.0** (`86/100`, `1.0u`, `+0.1923`) | **LV ML** (`80/100`, `1.0u`) / **LV +4.5** (`81/100`, `1.0u`, `+0.1477`) / **OVER 20.0** (`76/100`, `1.0u`) | **LV ML** (`74/100`, `1.0u`) / **LV +2.5** (`84/100`, `1.0u`, `+0.1632`) / **OVER 7.5** (`86/100`, `1.0u`, `+0.2343`) |
| `MIA@BUF` | `16.94 / 29.93` (`46.87`, `+12.99`) | PASS (`54/100`) / **MIA +17** (`63/100`, `0.5u`) / PASS (`60/100`) | PASS / **MIA +10** (`77/100`, `1.0u`, `+0.1308`) / PASS | PASS / **MIA +4** (`75/100`, `1.0u`, `+0.1198`) / PASS |
| `MIN@SF` | `18.94 / 28.38` (`47.33`, `+9.44`) | **SF ML** (`88/100`, `1.0u`, `+0.1861`) / **SF -3** (`86/100`, `1.0u`, `+0.1971`) / PASS (`59/100`) | **SF ML** (`84/100`, `1.0u`, `+0.1555`) / **SF -2.5** (`77/100`, `1.0u`, `+0.1285`) / PASS | **SF ML** (`82/100`, `1.0u`, `+0.1477`) / **SF -0.5** (`86/100`, `1.0u`, `+0.2199`) / PASS |
| `NO@CHI` | `20.61 / 27.46` (`48.07`, `+6.86`) | **NO ML** (`69/100`, `1.0u`) / **NO +11.5** (`77/100`, `1.0u`, `+0.1274`) / **UNDER 48.5** (`62/100`, `0.5u`) | **NO ML** (`69/100`, `1.0u`) / **NO +7** (`86/100`, `1.0u`, `+0.1838`) / **UNDER 24.0** (`61/100`, `0.5u`) | **NO ML** (`69/100`, `1.0u`) / **NO +3** (`86/100`, `1.0u`, `+0.1713`) / PASS |
| `NYJ@LAC` | `18.95 / 21.90` (`40.86`, `+2.95`) | PASS / PASS / **UNDER 41.5** (`70/100`, `1.0u`) | PASS / PASS / **UNDER 20.0** (`66/100`, `0.5u`) | PASS / **LAC -0.5** (`65/100`, `0.5u`) / PASS |
| `PIT@PHI` | `21.13 / 18.58` (`39.72`, `-2.55`) | **PHI ML** (`60/100`, `0.5u`) / PASS / **OVER 37.5** (`65/100`, `0.5u`) | PASS / **PHI +3** (`61/100`, `0.5u`) / PASS | PASS / **PIT -0.5** (`66/100`, `0.5u`) / **OVER 7.0** (`66/100`, `0.5u`) |
| `TB@DET` | `19.85 / 25.06` (`44.91`, `+5.20`) | PASS / **DET -3.5** (`61/100`, `0.5u`) / **UNDER 47.5** (`79/100`, `1.0u`, `+0.1389`) | PASS / PASS / **UNDER 23.5** (`66/100`, `0.5u`) | PASS / **DET -0.5** (`70/100`, `1.0u`) / PASS |
| `TEN@DAL` | `19.96 / 30.13` (`50.09`, `+10.17`) | **DAL ML** (`65/100`, `0.5u`) / **DAL -8** (`77/100`, `1.0u`, `+0.1277`) / **UNDER 55.5** (`86/100`, `1.0u`, `+0.2279`) | **DAL ML** (`62/100`, `0.5u`) / PASS / **UNDER 27.0** (`82/100`, `1.0u`, `+0.1538`) | PASS / **DAL -0.5** (`78/100`, `1.0u`, `+0.1350`) / PASS |

---

## 2. The Props Package (`256` Qualified Across `11` Live Markets; `567` Matched)

### Stage 4 Prop Calibration vs Pinnacle Fair (`overall_prop_brier = 0.01546`, `prop_ece_4bin = 0.10083`, Murphy `Rel/Res/Unc = 0.01261 / 0.00177 / 0.24998`)
| Market | Evaluated | Qualified | MAE vs Line | Median Diff | Brier vs Fair |
|---|---:|---:|---:|---:|---:|
| `fg_made` (Kicking) | 24 | 10 | 0.216 | +0.170 | 0.00741 |
| `anytime_td` (TD Scorers) | 60 | 24 | 0.232 | -0.120 | 0.00832 |
| `pass_tds` | 23 | 9 | 0.312 | -0.140 | 0.00985 |
| `pass_comp` | 23 | 5 | 1.223 | +0.200 | 0.01146 |
| `pass_att` | 23 | 9 | 1.943 | +0.740 | 0.01149 |
| `ints` (Interceptions) | 23 | 5 | 0.176 | +0.160 | 0.01220 |
| `pass_yds` | 23 | 8 | 13.590 | +0.470 | 0.01576 |
| `rec_yds` | 134 | 70 | 5.171 | +1.315 | 0.01601 |
| `rush_att` | 35 | 17 | 1.864 | +0.380 | 0.01826 |
| `receptions` | 134 | 75 | 0.485 | -0.105 | 0.01933 |
| `rush_yds` | 65 | 24 | 6.488 | +2.220 | 0.02028 |

### 2A. Kicking Suite (`fg_made` -- `10` Qualified, PBP Hierarchical Logistic + Kicker EB + Altitude/Wind)
- `CIN@WAS`: **Evan McPherson UNDER 2.5** (sim `1.61`, `p=0.7759 vs fair 0.6218`, edge `+0.1541`, `78/100`, `0.5u`)
- `JAX@NYG`: **Cam Little UNDER 1.5** (sim `1.70`, `p=0.5166 vs 0.3962`, edge `+0.1204`, `72/100`, `0.5u`)
- `MIN@SF`: **Eddy Pineiro UNDER 1.5** (sim `1.48`, `p=0.5800 vs 0.4596`, edge `+0.1204`, `72/100`, `0.5u`)
- `LV@DEN`: **Wil Lutz UNDER 1.5** (sim `1.76`, `p=0.5019 vs 0.3846`, edge `+0.1173`, `71/100`, `0.5u`)
- `TEN@DAL`: **Joey Slye UNDER 1.5** (sim `1.40`, `p=0.6056 vs 0.4895`, edge `+0.1161`, `71/100`, `0.5u`)
- `NO@CHI`: **Cairo Santos UNDER 1.5** (sim `1.74`, `p=0.5079 vs 0.3977`, edge `+0.1102`, `70/100`, `0.5u`)
- `PIT@PHI`: **Jake Elliott UNDER 1.5** (sim `1.22`, `p=0.6599 vs 0.5517`, edge `+0.1082`, `69/100`, `0.5u`)
- `ARI@KC`: **Chad Ryland OVER 1.5** (sim `1.60`, `p=0.4545 vs 0.3543`, edge `+0.1002`, `68/100`, `0.5u`)
- `BAL@CAR`: **Riley Patterson UNDER 1.5** (sim `1.55`, `p=0.5655 vs 0.4665`, edge `+0.0990`, `68/100`, `0.5u`) & **Ryan Fitzgerald UNDER 1.5** (sim `1.66`, `p=0.5282 vs 0.4304`, edge `+0.0978`, `68/100`, `0.5u`)

### 2B. QB Passing & Interceptions (`pass_att` `9`, `pass_comp` `5`, `pass_yds` `8`, `pass_tds` `9`, `ints` `5`)
- **Interceptions (`ints`):** **Justin Herbert OVER 0.5** (`NYJ@LAC`, sim `1.07`, `+0.2511`, `84/100`, `0.5u`), **Geno Smith UNDER 0.5** (`NYJ@LAC`, sim `0.41`, `+0.1568`, `78/100`, `0.5u`), **J.J. McCarthy UNDER 0.5** (`JAX@NYG`, sim `0.55`, `+0.1505`, `77/100`, `0.5u`), **Josh Allen OVER 0.5** (`MIA@BUF`, sim `0.75`, `+0.1223`, `72/100`, `0.5u`), **Caleb Williams OVER 0.5** (`NO@CHI`, sim `0.80`, `+0.1216`, `72/100`, `0.5u`).
- **Pass Attempts (`pass_att`):** **Brock Purdy UNDER 30.5** (`MIN@SF`, sim `27.02`, `+0.1990`, `84/100`), **Trevor Lawrence UNDER 30.5** (`JAX@NYG`, sim `27.80`, `+0.1724`, `81/100`), **Bryce Young OVER 32.5** (`BAL@CAR`, sim `35.56`, `+0.1458`, `76/100`), **Tyler Shough OVER 36.5** (`NO@CHI`, sim `38.56`, `+0.1361`, `74/100`), **Aaron Rodgers OVER 32.5** (`PIT@PHI`, sim `34.64`, `+0.1253`, `73/100`), plus `66-68/100` Overs (`Jayden Daniels OVER 31.5`, `Bo Nix OVER 30.5`, `Geno Smith OVER 30.5`) and `J.J. McCarthy UNDER 30.5`.
- **Pass Completions (`pass_comp`):** **Tyler Shough OVER 22.5** (`NO@CHI`, sim `25.50`, `+0.2001`, `84/100`), **Caleb Williams OVER 20.5** (`NO@CHI`, sim `21.90`, `+0.1345`, `74/100`), **Aaron Rodgers OVER 18.5** (`PIT@PHI`, sim `20.99`, `+0.1326`, `74/100`), **J.J. McCarthy UNDER 19.5** (`JAX@NYG`, sim `18.21`, `+0.1205`, `72/100`), **Brock Purdy UNDER 19.5** (`MIN@SF`, sim `18.82`, `+0.0882`, `66/100`).
- **Pass Yards (`pass_yds`):** **Cam Ward UNDER 239.5** (`TEN@DAL`, sim `215.10`, `+0.1797`, `82/100`), **Dak Prescott UNDER 278.5** (`TEN@DAL`, sim `264.93`, `+0.1390`, `75/100`), **Bryce Young OVER 232.5** (`BAL@CAR`, sim `250.72`, `+0.1271`, `73/100`), **Justin Herbert UNDER 203.5** (`NYJ@LAC`, sim `189.69`, `+0.1120`, `70/100`), plus `Geno Smith OVER 217.5` (`67/100`), `Bo Nix UNDER 214.5` (`66/100`), `Brock Purdy UNDER 245.5` (`66/100`), `Aaron Rodgers OVER 209.5` (`65/100`).
- **Pass TDs (`pass_tds`):** **Dak Prescott UNDER 2.5** (sim `1.96`, `+0.1924`, `84/100`), **Jared Goff UNDER 1.5** (sim `1.51`, `+0.1525`, `77/100`), **Joe Burrow UNDER 2.5** (sim `2.13`, `+0.1502`, `77/100`), **Jayden Daniels UNDER 1.5** (sim `1.36`, `+0.1442`, `76/100`), **Geno Smith UNDER 1.5** (sim `0.97`, `+0.1345`, `74/100`), **Bo Nix UNDER 1.5** (`74/100`), `Trevor Lawrence UNDER 1.5` (`71/100`), `Caleb Williams UNDER 2.5` (`70/100`), `Cam Ward UNDER 1.5` (`67/100`).

### 2C. Anytime Touchdown Suite (`anytime_td` -- `24` Qualified)
- **Top Over Anchor:** **Chuba Hubbard OVER 0.5** (`BAL@CAR`, sim `1.28`, `p=0.6519 vs fair 0.5574`, `+0.0945`, `67/100`, `0.5u`).
- **Top Value Unders (Vulture / Market Over-Juice Discipline):** **Justin Jefferson UNDER 0.5** (`MIN@SF`, sim `0.33`, `p=0.7274 vs 0.5643`, `+0.1631`, `79/100`), **Garrett Wilson UNDER 0.5** (`NYJ@LAC`, sim `0.21`, `+0.1572`, `78/100`), **George Pickens UNDER 0.5** (`TEN@DAL`, sim `0.45`, `+0.1571`, `78/100`), **Colston Loveland UNDER 0.5** (`NO@CHI`, sim `0.36`, `+0.1556`, `78/100`), **Amon-Ra St. Brown UNDER 0.5** (`TB@DET`, sim `0.47`, `+0.1550`, `78/100`), **CeeDee Lamb UNDER 0.5** (`TEN@DAL`, sim `0.60`, `+0.1488`, `77/100`), **Rome Odunze UNDER 0.5** (`+0.1431`, `76/100`), **Parker Washington UNDER 0.5** (`+0.1341`, `74/100`), plus `15` additional `66-73/100` `0.5u` TD Unders on secondary receivers and split backfields (`Chase`, `Higgins`, `Pollard`, `Waddle`, `Sutton`, `Flournoy`, `Flowers`, `Aaron Jones`, `LaPorta`, `Swift`, `Diggs`, `Bucky Irving`, `Metcalf`, `Darnell Washington`, `Javonte Williams`).

### 2D. Rushing Suite (`rush_att` `17`, `rush_yds` `24`)
- **Top `rush_att` (`17` qualified):**
  - *Committee/Role Fades (`84/100` `0.5u`):* **Saquon Barkley UNDER 14.5** (`PIT@PHI`, sim `10.15`, `+0.2948`), **Travis Etienne Jr. UNDER 8.5** (`NO@CHI`, sim `5.55`, `+0.2807`), **Breece Hall UNDER 13.5** (`NYJ@LAC`, sim `9.60`, `+0.2800`), **Ashton Jeanty UNDER 9.5** (`LV@DEN`, sim `8.06`, `+0.2189`).
  - *Workhorse Overs:* **Tyler Allgeier OVER 9.5** (`ARI@KC`, sim `14.02`, `+0.2154`, `84/100`), **Emmett Johnson OVER 19.5** (`ARI@KC`, sim `25.56`, `+0.1521`, `77/100`), **Braelon Allen OVER 8.5** (`NYJ@LAC`, sim `11.23`, `+0.0974`, `68/100`), **Chuba Hubbard OVER 18.5** (`BAL@CAR`, sim `22.23`, `+0.0904`, `66/100`).
  - *Remaining Qualified (`69-83/100`):* `D'Andre Swift UNDER 15.5`, `Jordan Mason UNDER 12.5`, `Kyle Monangai UNDER 10.5`, `Omarion Hampton UNDER 15.5`, `Rico Dowdle UNDER 9.5`, `Trevor Lawrence UNDER 3.5`, `Bhayshul Tuten UNDER 16.5`, `Javonte Williams UNDER 18.5`, `Jonah Coleman UNDER 16.5`.
- **Top `rush_yds` (`24` qualified):**
  - *Top Fades (`84/100` `0.5u`):* **Ray Davis UNDER 20.5** (`MIA@BUF`, sim `8.61`, `+0.3612`), **Saquon Barkley UNDER 55.5** (`PIT@PHI`, sim `36.61`, `+0.2919`), **Breece Hall UNDER 49.5** (`NYJ@LAC`, sim `33.39`, `+0.2902`), **Travis Etienne Jr. UNDER 28.5** (`NO@CHI`, sim `19.42`, `+0.2679`), **D'Andre Swift UNDER 64.5** (`NO@CHI`, sim `46.67`, `+0.2650`), **Jaylen Wright UNDER 4.5** (`+0.2370`), **Bryce Young UNDER 7.5** (`BAL@CAR`, sim `5.10`, `+0.2332`), **Jonah Coleman UNDER 71.5** (`+0.2256`), **Omarion Hampton UNDER 62.5** (`+0.2222`), **Rico Dowdle UNDER 40.5** (`+0.2113`).
  - *Top Overs:* **Tyler Allgeier OVER 28.5** (`ARI@KC`, sim `51.69`, `+0.2496`, `84/100`), **Justice Hill OVER 13.5** (`BAL@CAR`, sim `29.80`, `+0.2159`, `84/100`), **Alvin Kamara OVER 6.5** (`NO@CHI`, sim `16.28`, `+0.1955`, `84/100`), **Braelon Allen OVER 33.5** (`+0.1264`, `73/100`), **Mike Washington OVER 24.5** (`+0.1150`, `71/100`), **Ollie Gordon II OVER 52.5** (`+0.1045`, `69/100`), **Emmett Johnson OVER 87.5** (`+0.0858`, `65/100`).

### 2E. Receiving Suite (`receptions` `75`, `rec_yds` `70` -- Top Ranked + Remaining Tail Summary)
- **Top `receptions` (`84/100` `0.5u` unless noted):**
  1. **Saquon Barkley UNDER 1.5** (`PIT@PHI`, sim `0.79`, `+0.3569`)
  2. **Jordan Mason UNDER 0.5** (`MIN@SF`, sim `0.58`, `+0.3358`)
  3. **Ollie Gordon II UNDER 2.5** (`MIA@BUF`, sim `1.48`, `+0.3321`)
  4. **Simi Fehoko UNDER 1.5** (`ARI@KC`, sim `0.69`, `+0.2995`)
  5. **Emmett Johnson UNDER 3.5** (`ARI@KC`, sim `2.15`, `+0.2853`)
  6. **Justin Jefferson UNDER 6.5** (`MIN@SF`, sim `5.33`, `+0.2807`)
  7. **Jauan Jennings UNDER 2.5** (`MIN@SF`, sim `1.24`, `+0.2731`)
  8. **Christian McCaffrey UNDER 3.5** (`MIN@SF`, sim `2.63`, `+0.2525`)
  9. **Ja'Kobi Lane UNDER 2.5** (`BAL@CAR`, sim `1.93`, `+0.2402`)
  10. **Cam Skattebo UNDER 2.5** (`JAX@NYG`, sim `1.48`, `+0.2373`)
  11. **Trey McBride OVER 5.5** (`ARI@KC`, sim `9.51`, `+0.2322`)
  12. **Bam Knight UNDER 1.5** (`ARI@KC`, sim `1.32`, `+0.2232`)
  13. **Aaron Jones UNDER 1.5** (`MIN@SF`, sim `1.50`, `+0.2188`)
  14. **KaVontae Turpin UNDER 0.5** (`+0.2129`), **Brevyn Spann-Ford UNDER 2.5** (`+0.2036`), **Dawson Knox UNDER 1.5** (`+0.1971`), **Tai Felton UNDER 1.5** (`+0.1896`), **Darnell Mooney UNDER 1.5** (`+0.1875`), **Jonah Coleman UNDER 3.5** (`+0.1873`), plus Overs **Myles Price OVER 1.5** (`74/100`), **Elijah Higgins OVER 2.5** (`72/100`), **Tyler Allgeier OVER 1.5** (`70/100`), **Devaughn Vele OVER 2.5** (`66/100`), and `52` additional `65-83/100` `0.5u` reception tickets in `nov22_sun_mon_360_stage5_verdicts_2026_11_21.json`.
- **Top `rec_yds` (`84/100` `0.5u` unless noted):**
  1. **Saquon Barkley UNDER 9.5** (`PIT@PHI`, sim `4.87`, `+0.3094`)
  2. **Trey McBride OVER 49.5** (`ARI@KC`, sim `88.84`, `+0.2898`)
  3. **Ollie Gordon II UNDER 14.5** (`MIA@BUF`, sim `9.17`, `+0.2846`)
  4. **Jauan Jennings UNDER 19.5** (`MIN@SF`, sim `14.28`, `+0.2607`)
  5. **Ja'Kobi Lane UNDER 35.5** (`BAL@CAR`, sim `23.84`, `+0.2455`)
  6. **Simi Fehoko UNDER 15.5** (`ARI@KC`, sim `9.25`, `+0.2411`)
  7. **Justin Jefferson UNDER 84.5** (`MIN@SF`, sim `63.29`, `+0.2369`)
  8. **Jordan Mason UNDER 3.5** (`MIN@SF`, sim `3.81`, `+0.2283`)
  9. **Kenyon Sadiq UNDER 22.5** (`+0.2076`), **Evan Engram UNDER 21.5** (`+0.2071`), **Jaylen Waddle UNDER 42.5** (`+0.2037`), **Christian McCaffrey UNDER 33.5** (`+0.2000`), plus key Overs **Elijah Higgins OVER 13.5** (`ARI@KC`, sim `28.51`, `81/100`), **Tyler Allgeier OVER 7.5** (`ARI@KC`, sim `18.16`, `79/100`), **Myles Price OVER 8.5** (`75/100`), **Khalil Shakir OVER 36.5** (`MIA@BUF`, sim `54.51`, `69/100`), **Chuba Hubbard OVER 18.5** (`BAL@CAR`, sim `29.76`, `68/100`), and `53` additional `65-84/100` `0.5u` rec-yd tickets in `nov22_sun_mon_360_stage5_verdicts_2026_11_21.json`.

---

## 3. Parlays & Same-Game Parlays (`SGPs` Verified Over Cycle 16 `10,000` Joint Worlds)

### 3A. Correlated Same-Game Parlays (`10,000`-World Empirical Joint Probabilities)
1. **`MIN@SF` Passing/Target Consolidation Fade (4-Leg SGP -- `1.40x` Correlation Lift):**
   - Legs: `Brock Purdy pass_yds UNDER 245.5` (`p=0.593`) + `Justin Jefferson receptions UNDER 6.5` (`p=0.687`) + `Justin Jefferson rec_yds UNDER 84.5` (`p=0.731`) + `Jauan Jennings receptions UNDER 2.5` (`p=0.833`)
   - **Joint Probability:** **`0.3476`** vs independent `0.2480` (**`1.40x` positive copula lift**, fair price **`+188`** vs naive `+303`).
2. **`MIN@SF` RB Receiving Suppression Stack (3-Leg SGP -- `1.33x` Correlation Lift):**
   - Legs: `Christian McCaffrey receptions UNDER 3.5` (`p=0.716`) + `Christian McCaffrey rec_yds UNDER 33.5` (`p=0.698`) + `Jordan Mason receptions UNDER 0.5` (`p=0.689`)
   - **Joint Probability:** **`0.4596`** vs independent `0.3445` (**`1.33x` lift**, fair price **`+118`**).
3. **`ARI@KC` Arizona TE Volume Funnel (3-Leg SGP -- `1.20x` Correlation Lift):**
   - Legs: `Trey McBride rec_yds OVER 49.5` (`p=0.786`) + `Trey McBride receptions OVER 5.5` (`p=0.800`) + `Elijah Higgins rec_yds OVER 13.5` (`p=0.624`)
   - **Joint Probability:** **`0.4711`** vs independent `0.3919` (**`1.20x` lift**, fair price **`+112`**).
4. **`NYJ@LAC` Interception + Ground Control Script (3-Leg SGP -- `1.02x` Lift):**
   - Legs: `Justin Herbert ints OVER 0.5` (`p=0.659`) + `Justin Herbert pass_yds UNDER 203.5` (`p=0.620`) + `Breece Hall rush_yds UNDER 49.5` (`p=0.790`)
   - **Joint Probability:** **`0.3283`** vs independent `0.3231` (**fair price `+205`**).

### 3B. Cross-Game Orthogonal Period Parlays (Independent Product Across Separate Games)
1. **3-Leg Apex Chalk-Edge Parlay (`LV@DEN` / `MIN@SF` / `TEN@DAL`):**
   - `LV@DEN OVER 41.0` (`p=0.6980`, `86/100`) x `SF -3` (`p=0.7233`, `86/100`) x `TEN@DAL UNDER 55.5` (`p=0.7529`, `86/100`) -> **Product `p = 0.3801`** (**fair `+163`**, combined fair edge over typical `-110/-110/-110` `+596` book ticket).
2. **3-Leg 1Q Fast-Start / Trench Parlay:**
   - `LV@DEN 1Q OVER 7.5` (`p=0.6884`, `86/100`) x `SF -0.5 1Q` (`p=0.6256`, `86/100`) x `NO +3 1Q` (`p=0.6320`, `86/100`) -> **Product `p = 0.2722`** (**fair `+267`**).
3. **2-Leg Primetime/Afternoon Anchor Parlay (`SF ML` + `CIN@WAS UNDER 55.0`):**
   - `SF ML` (`p=0.7990`, `88/100`) x `CIN@WAS UNDER 55.0` (`p=0.6812`, `86/100`) -> **Product `p = 0.5443`** (**fair `-119`**).

---

## 4. DFS -- Optimal Lineups Per Surface (Latest Exhaustive Cycle 16 Solve `2026-11-22T14:45:07Z`)

> **Optimality & Parity:** HiGHS branch-and-cut (`mip_rel_gap = 0.0`, zero sampled subsets). Private upload CSVs match **`6/6`** on `origin/main` (`f80d4bf2a6157ca445cb82050215e7bda2b14a0e`).

### 4A. Sun-Mon 12-Game Classic (`dg=156776`, `543` active, `315,131,850,493,608,115` combos) -- CSV: `garrett_personal_nov22_sun_mon_pass3_optimal_dk_upload_2026_11_21.csv` (`21` rows)
- **Cash Top 3 (`$50,000/$50,000/$49,900`):**
  1. `PASS3-SUNMON-CASH-1` (`$50,000` | Mean `151.17` | p90 `190.62` | p99 `226.68` | CVaR20 `110.99` | `P>=150 = 0.4981`): **QB** Joe Milton III (`PHI`), **RB1** Chuba Hubbard (`CAR`), **RB2** Tony Pollard (`TEN`), **WR1** Luther Burden III (`CHI`), **WR2** Khalil Shakir (`BUF`), **WR3** Caleb Douglas (`MIA`), **TE** Trey McBride (`ARI`), **FLEX** Emmett Johnson (`KC`), **DST** Cowboys (`DAL`).
  2. `PASS3-SUNMON-CASH-2` (`$50,000` | Mean `149.94` | p90 `189.29` | CVaR20 `110.21`): **QB** Jayden Daniels (`WAS`), **RB1** Chuba Hubbard, **RB2** Tony Pollard, **WR1** Emeka Egbuka (`TB`), **WR2** Jordyn Tyson (`NO`), **WR3** Caleb Douglas, **TE** Trey McBride, **FLEX** Emmett Johnson, **DST** Eagles (`PHI`).
  3. `PASS3-SUNMON-CASH-3` (`$49,900` | Mean `150.57` | p90 `190.31` | CVaR20 `109.95`): **QB** Joe Milton III, **RB1** Chuba Hubbard, **RB2** Tony Pollard, **WR1** DJ Moore (`BUF`), **WR2** Emeka Egbuka, **WR3** Caleb Douglas, **TE** Trey McBride, **FLEX** Emmett Johnson, **DST** 49ers (`SF`).
- **Ranked GPP Top 18 (`gpp_top18`):**
  1. `GPP-1` (`$49,900` | Mean `148.44` | p90 `189.61` | p99 `225.13`): Kyle McCord, Chuba Hubbard, Tony Pollard, Luther Burden III, Khalil Shakir, Caleb Douglas, Trey McBride, Emmett Johnson, 49ers.
  2. `GPP-2` (`$50,000` | Mean `148.81` | p90 `190.43` | p99 `228.22`): Josh Johnson, Chuba Hubbard, Tony Pollard, Caleb Douglas, Elic Ayomanor, Ja'Marr Chase, Trey McBride, Emmett Johnson, Eagles.
  3. `GPP-3` (`$49,800` | Mean `147.36` | p90 `189.04` | p99 `228.10`): Tyler Shough, Chuba Hubbard, Tony Pollard, Luther Burden III, Jordyn Tyson, Elic Ayomanor, Trey McBride, Emmett Johnson, Giants.
  4. `GPP-4` (`$50,000` | Mean `147.51` | p90 `186.67` | p99 `225.19`): Caleb Williams, Chuba Hubbard, Emmett Johnson, Jordyn Tyson, Rome Odunze, Caleb Douglas, Trey McBride, Chase Brown, 49ers.
  5. `GPP-5` (`$50,000` | Mean `147.77` | p90 `188.49` | p99 `226.53`): Josh Johnson, Chuba Hubbard, Tony Pollard, DJ Moore, Emeka Egbuka, Jordyn Tyson, Trey McBride, Emmett Johnson, 49ers.
  6. `GPP-6` (`$50,000` | Mean `146.29` | p90 `188.42` | p99 `230.97`): Cam Ward, Chuba Hubbard, Tony Pollard, George Pickens, Emeka Egbuka, Elic Ayomanor, Trey McBride, Emmett Johnson, Saints.
  7. `GPP-7` (`$49,900` | Mean `134.40` | p90 `174.07`): Jayden Daniels, Tony Pollard, Jonah Coleman, Luther Burden III, Caleb Douglas, Ja'Marr Chase, Chig Okonkwo, Chase Brown, Cardinals.
  8. `GPP-8` (`$50,000` | Mean `129.69` | p90 `168.48`): Caleb Williams, Jonah Coleman, Chase Brown, Luther Burden III, Jordyn Tyson, Rome Odunze, Gunnar Helm, Ja'Marr Chase, 49ers.
  9. `GPP-9` (`$49,800` | Mean `132.16` | p90 `172.11`): Joe Burrow, Tyler Allgeier, Jonah Coleman, Emeka Egbuka, Caleb Douglas, Ja'Marr Chase, Chig Okonkwo, Chase Brown, 49ers.
  10. `GPP-10` (`$49,900` | Mean `130.70` | p90 `169.91`): Tyler Shough, Jonah Coleman, Chase Brown, Luther Burden III, Jordyn Tyson, Caleb Douglas, T.J. Hockenson, Ja'Marr Chase, Cowboys.
  11. `GPP-11` (`$50,000` | Mean `129.61` | p90 `167.89`): Jayden Daniels, Tyler Allgeier, Jonah Coleman, Elic Ayomanor, Ja'Marr Chase, Tee Higgins, Chig Okonkwo, Chase Brown, Panthers.
  12. `GPP-12` (`$49,800` | Mean `126.83` | p90 `166.40`): Dak Prescott, Tyler Allgeier, Jonah Coleman, CeeDee Lamb, George Pickens, Luther Burden III, Gunnar Helm, Elic Ayomanor, 49ers.
  13. `GPP-13` (`$50,000` | Mean `125.87` | p90 `163.55`): Dak Prescott, Jaylen Warren, Tyler Allgeier, CeeDee Lamb, George Pickens, Khalil Shakir, Gunnar Helm, Cam Skattebo, Cardinals.
  14. `GPP-14` (`$50,000` | Mean `125.16` | p90 `163.43`): Dak Prescott, James Cook III, Tyler Allgeier, CeeDee Lamb, George Pickens, Emeka Egbuka, T.J. Hockenson, Elic Ayomanor, Cardinals.
  15. `GPP-15` (`$50,000` | Mean `126.94` | p90 `164.02`): Joe Burrow, Jaylen Warren, Tyler Allgeier, DJ Moore, Emeka Egbuka, Tee Higgins, Chig Okonkwo, Cam Skattebo, Cowboys.
  16. `GPP-16` (`$49,900` | Mean `125.74` | p90 `163.08`): Jayden Daniels, James Cook III, Jaylen Warren, Emeka Egbuka, Jordyn Tyson, Tee Higgins, Chig Okonkwo, Cam Skattebo, Giants.
  17. `GPP-17` (`$50,000` | Mean `124.33` | p90 `163.57`): Jayden Daniels, James Cook III, Jaylen Warren, George Pickens, Khalil Shakir, Rome Odunze, Chig Okonkwo, Tee Higgins, Cardinals.
  18. `GPP-18` (`$50,000` | Mean `124.15` | p90 `162.55`): Josh Allen, Jaylen Warren, Ollie Gordon II, George Pickens, DJ Moore, Khalil Shakir, Gunnar Helm, Cam Skattebo, Panthers.
- **Contingency Branches (`9` builds):** `EVANS-ACTIVE-GPP-1..3` (top Mean `148.99` `Josh Johnson + Trey McBride + Emmett Johnson`), `EVANS-OUT-GPP-1..3` (top Mean `147.88` `Cam Ward + Tony Pollard + Elic Ayomanor` vs `George Pickens`), `BAKER-OUT-GPP-1..3` (top Mean `148.85`, p99 `232.72`).

### 4B. Sunday Early-Only (`dg=156775`, `313` active, `2,123,538,394,854,657` combos) -- CSV: `garrett_personal_nov22_early_dg156775_optimal_dk_upload_2026_11_21.csv` (`11` rows)
- **Cash Top 3:**
  1. `EARLY-CASH-1` (`$50,000` | `151.17` / `p90 190.62`): Joe Milton III, Chuba Hubbard, Tony Pollard, Luther Burden III, Khalil Shakir, Caleb Douglas, Trey McBride, Emmett Johnson, Cowboys.
  2. `EARLY-CASH-2` (`$50,000` | `150.17` / `p90 189.49`): Joe Milton III, Chuba Hubbard, Tony Pollard, DJ Moore, Emeka Egbuka, Caleb Douglas, Trey McBride, Emmett Johnson, Panthers.
  3. `EARLY-CASH-3` (`$50,000` | `150.31` / `p90 189.16`): Joe Milton III, Chuba Hubbard, Tony Pollard, Luther Burden III, Emeka Egbuka, Jordyn Tyson, Trey McBride, Emmett Johnson, Cardinals.
- **GPP Top 8:** `EARLY-GPP-1` (`$50,000` | `148.72` `Josh Johnson` build), `EARLY-GPP-2` (`$50,000` | `145.65` `Caleb Williams` CHI stack), `EARLY-GPP-3` (`$50,000` | `147.17` `Josh Allen + Shakir + Douglas`), `EARLY-GPP-4` (`$49,700` | `146.41` `Tyler Shough + Tyson + Burden`), `EARLY-GPP-5` (`$50,000` | `130.10` `Dak + Lamb + Pickens`), `EARLY-GPP-6` (`$50,000` | `125.34` `Caleb + Burden + Odunze + Loveland`), `EARLY-GPP-7` (`$50,000` | `125.08` `Dak + Lamb + Pickens + Cook + Allgeier`), `EARLY-GPP-8` (`$50,000` | `123.76` `Cam Ward + Lamb + Pickens + St. Brown`), plus **`3` `EARLY-BAKER-OUT-GPP-1..3`** (`148.76 / 147.08 / 125.26`).

### 4C. Sunday Afternoon-Only (`dg=156777`, `136` active, `1,169,547,340,085` combos) -- CSV: `garrett_personal_nov22_afternoon_dg156777_optimal_dk_upload_2026_11_21.csv` (`11` rows)
- **Cash Top 3:**
  1. `AFT-CASH-1` (`$50,000` | `118.46` / `p90 157.65`): J.J. McCarthy, Bhayshul Tuten, Jonah Coleman, Garrett Wilson, Malik Nabers, Pat Bryant, Isaiah Likely, Cam Skattebo, Chargers.
  2. `AFT-CASH-2` (`$49,600` | `117.09` / `p90 153.46`): Fernando Mendoza, Bhayshul Tuten, Jonah Coleman, Garrett Wilson, Tre' Harris, Malik Nabers, Isaiah Likely, Cam Skattebo, Jets.
  3. `AFT-CASH-3` (`$49,800` | `116.36` / `p90 151.94`): Fernando Mendoza, Braelon Allen, Bhayshul Tuten, Garrett Wilson, Malik Nabers, Pat Bryant, Isaiah Likely, Jonah Coleman, Jaguars.
- **GPP Top 8:** `AFT-GPP-1` (`117.21` / `p90 157.74` / `p99 198.16`, `McCarthy + Nabers + Likely + Skattebo + Washington`), `AFT-GPP-2` (`116.78`, `McCarthy + Meyers + Jeanty`), `AFT-GPP-3` (`115.73`, `Mendoza + Tucker + Jeanty`), `AFT-GPP-4` (`113.73`, `Lawrence + Allen + Coleman`), `AFT-GPP-5` (`107.85`, `Mendoza + Bowers`), `AFT-GPP-6` (`102.31`, `Mendoza + Bowers + Hampton + Jeanty`), `AFT-GPP-7` (`97.18`, `Bo Nix + Waddle + Bryant + Bowers`), `AFT-GPP-8` (`89.53`, `Bo Nix + Sutton + Hall + Bowers`).

### 4D. SNF `MIN@SF` Showdown (`dg=156792`) & MNF `CIN@WAS` Showdown (`dg=156793`)
- **SNF `MIN@SF` Baseline (`10` builds, `5` Captains, CSV `garrett_personal_nov22_snf_min_sf_dg156792_showdown_upload_2026_11_21.csv`):** Top Mean **`MIN_SF-SD-1` (`$49,800` | `82.63` / `p90 114.72`): CPT Brock Purdy (`$16,200`, `1.5x = 29.98`)** + Christian McCaffrey, Justin Jefferson, Demarcus Robinson, T.J. Hockenson, 49ers DST; balanced across CPT **Brock Purdy** (`2`), **Christian McCaffrey** (`2`), **Justin Jefferson** (`2`), **Kirk Cousins** (`2`), **T.J. Hockenson** (`2`).
- **SNF `MIN@SF` Mike Evans 0% OUT Contingency (`5` builds, `3` Captains, CSV `garrett_personal_nov22_snf_min_sf_dg156792_evans_out_showdown_upload_2026_11_21.csv`):** Top Mean **`MIN_SF-SD-1` (`$49,800` | `83.96` / `p90 117.33`): CPT Brock Purdy** + Christian McCaffrey (`mu 17.22`), Justin Jefferson, Demarcus Robinson (`mu 5.47`), T.J. Hockenson, 49ers; `SD-4` brings in George Kittle (`mu 10.99`) & Jordan Watkins (`mu 5.53`).
- **MNF `CIN@WAS` (`10` builds, `6` Captains, CSV `garrett_personal_nov23_mnf_cin_was_dg156793_showdown_upload_2026_11_21.csv`):** Top Mean **`CIN_WAS-SD-2` (`$49,700` | `98.87` / `p90 136.84`): CPT Joe Burrow (`$16,500`, `1.5x = 34.76`)** + Ja'Marr Chase, Chase Brown, Jayden Daniels, Drew Sample, Jack Endries; diversified across CPT **Joe Burrow** (`2`), **Ja'Marr Chase** (`2`), **Jayden Daniels** (`2`), **Chig Okonkwo** (`2`), **Chase Brown** (`1`), **Tee Higgins** (`1`).

---

## 5. Highest-Confidence Plays, Ranked, With Specific Reasoning

1. **`MIN@SF` SF ML (`88/100`, `1.0u`) & `SF -3` (`86/100`, `1.0u`) & `SF -0.5 1Q` (`86/100`, `1.0u`)** -- Edges `+0.1861`, `+0.1971`, `+0.2199` (`p=0.7990 / 0.7233 / 0.6256` vs fair `0.6129 / 0.5262 / 0.4057`). *Reasoning:* `40,000`-world JEV simulation gives San Francisco a `28.38 - 18.94` (`+9.44` margin) structural trench, pressure, and efficiency edge over Minnesota in Mexico City (`7,218ft`) with `SF` `Q/1H/Full` pass protection holding cleanly even under Mike Evans `Q` (`72%`) variance; Pinnacle sits several points below fair value across `1Q`, `1H`, and full game.
2. **`LV@DEN` `OVER 7.5 1Q` (`86/100`, `1.0u`), `OVER 41.0` (`86/100`, `1.0u`), `LV +10.5` (`86/100`, `1.0u`), `LV ML` (`85/100`, `1.0u`)** -- Edges `+0.2343`, `+0.1923`, `+0.1879`, `+0.1611`. *Reasoning:* Altitude + early script explosiveness drive `48.22` mean total vs `41.0` market (`+7.22` pt total gap) and `+3.79` competitive Denver margin vs `-10.5` market (`LV +10.5` clears in `68.32%` of worlds vs `49.54%` fair).
3. **`TEN@DAL` `UNDER 55.5` (`86/100`, `1.0u`) & `1H UNDER 27.0` (`82/100`, `1.0u`)** -- Edges `+0.2279`, `+0.1538` (`p=0.7529` vs `0.5250`). *Reasoning:* Even with Dallas favorite efficiency (`DAL 30.13`, `TEN 19.96`), simulated total sits `50.09` (`-5.41` pts under an inflated `55.5` peak number), reinforced by `Dak Prescott pass_tds UNDER 2.5` (`1.96`, `84/100`) and `Cam Ward pass_yds UNDER 239.5` (`215.10`, `82/100`).
4. **`ARI@KC` `1Q OVER 7.5` (`86/100`, `1.0u`), `OVER 40.5` (`81/100`, `1.0u`), `1H ARI +9.5` (`85/100`, `1.0u`)** -- Edges `+0.2154`, `+0.1453`, `+0.1689`. *Reasoning:* Market compressed total (`40.5` / `7.5 1Q`) overreacts to Kansas City defensive reputation while Kenneth Walker III (`OUT`) shifts Arizona/KC backfields into efficient early-down scripts (`Trey McBride 9.51 rec / 88.84 yds`, `Allgeier 51.69 rush yds`), lifting sim `1Q` total to `10.12` and full game to `45.04`.
5. **`NO@CHI` `1H NO +7` (`86/100`, `1.0u`) & `1Q NO +3` (`86/100`, `1.0u`) & `Tyler Shough pass_comp OVER 22.5` (`84/100`, `0.5u`)** -- Edges `+0.1838`, `+0.1713`, `+0.2001`. *Reasoning:* New Orleans passes aggressively (`38.56` att / `25.50` comp vs `22.5` line) regardless of trailing script, compressing `1Q/1H` variance and holding margin (`20.61 - 27.46`, `-6.86`) inside double-digit pre-halftime spreads.
6. **`BAL@CAR` `1Q OVER 7.5` (`86/100`, `1.0u`) & `CAR ML` (`74/100`, `1.0u`)** -- Edges `+0.1708`, `+0.1071` (`p=0.6847 vs 0.5776`). *Reasoning:* Carolina controls home line-of-scrimmage (`Chuba Hubbard 22.23 att / 1.28 TDs / 29.76 rec yds`) with `Bryce Young OVER 232.5` passing yds (`250.72`), projecting `CAR 26.33 - BAL 20.90` (`47.24` total vs `43.5`).
7. **`CIN@WAS` `UNDER 55.0` (`86/100`, `1.0u`) & `Evan McPherson fg_made UNDER 2.5` (`78/100`, `0.5u`)** -- Edges `+0.1789`, `+0.1541`. *Reasoning:* Market `55.0` outpaces our `50.55` JEV mean (`-4.45` pts) as both offenses convert red-zone efficiency without unsustainable explosive variance (`Burrow pass_tds UNDER 2.5` `2.13`, `Daniels rush_yds UNDER 41.5` `33.80`), cutting field-goal attempts below `2.5` (`McPherson 1.61`).
8. **`MIA@BUF` `Ray Davis rush_yds UNDER 20.5` (`84/100`, `0.5u`, `+0.3612`, #1 Prop Edge)** -- *Reasoning:* Buffalo workload consolidates onto James Cook III (`$7,900`, `19.25 DK`), while active L4/W10 PBP carry weights (`ewma 2.8` att/g) cap Ray Davis at `8.61` rushing yards (`88.02%` Under vs `51.90%` fair).
9. **`PIT@PHI` `Saquon Barkley UNDER 1.5 rec / 9.5 rec_yds / 14.5 rush_att / 55.5 rush_yds` (`84/100`, `0.5u` each)** -- Edges `+0.3569` to `+0.2919`. *Reasoning:* Philadelphia's `23.3` W1-10/L4 team rush attempts split across Jalen Hurts' QB run share and Rico Dowdle committee rotation leave Barkley at `10.15` carries, `36.61` rushing yards, and `0.79` catches (`4.87` rec yds) against tough Pittsburgh front efficiency.
10. **`MIA@BUF` `Ollie Gordon II UNDER 2.5 rec / 14.5 rec_yds` (`84/100`, `0.5u`, `+0.3321` / `+0.2846`)** -- *Reasoning:* While Gordon clears early rushing work (`70.35` rush yds), `eb_ypr` and Miami target share concentration onto wideouts leave Gordon at `1.48` catches and `9.17` receiving yards (`78.5%` Under).
11. **`NYJ@LAC` `Breece Hall rush_yds UNDER 49.5` & `rush_att UNDER 13.5` (`84/100`, `0.5u`, `+0.2902` / `+0.2800`) + `Justin Herbert ints OVER 0.5` (`84/100`, `0.5u`, `+0.2511`)** -- *Reasoning:* Braelon Allen (`10` GP, `11.23` att / `49.05` yds) captures near-equal NYJ backfield volume ahead of returning Breece Hall (`5` GP, `9.60` att / `33.39` yds); separately, Jets secondary pressure lifts Herbert to `1.07` INT (`65.9%` OVER `0.5` vs `40.8%` market).
12. **`ARI@KC` `Trey McBride rec_yds OVER 49.5` (`84/100`, `0.5u`, `+0.2898`) & `receptions OVER 5.5` (`84/100`, `0.5u`, `+0.2322`) + `Tyler Allgeier rush_yds OVER 28.5` (`84/100`, `0.5u`, `+0.2496`)** -- *Reasoning:* McBride leads Arizona's compressed receiving tree (`9.51` catches / `88.84` yds, nearly double `49.5` line), while Allgeier's L4 carry rate (`10.25/g`) drives `14.02` att / `51.69` rush yds + `18.16` rec yds.
13. **`MIN@SF` Receiving Contraction (`Justin Jefferson UNDER 6.5 rec / 84.5 rec_yds`, `Jauan Jennings UNDER 2.5 rec / 19.5 rec_yds`, `Christian McCaffrey UNDER 3.5 rec`, `Jordan Mason UNDER 0.5 rec` -- all `84/100`, `0.5u`)** -- *Reasoning:* Driven directly by San Francisco's run-heavy closing control and Purdy volume ceiling (`27.02` pass att / `232.77` pass yds), yielding `1.40x` and `1.33x` verified copula lift on SGP stacks.
14. **`NO@CHI` Backfield Compression (`Travis Etienne Jr. UNDER 8.5 att / 28.5 yds` & `D'Andre Swift UNDER 64.5 yds` -- `84/100`, `0.5u`)** -- *Reasoning:* Multi-back committees (`Alvin Kamara` + `Etienne`, and `Monangai` + `Roschon Johnson` alongside `Swift`) compress individual rushing medians cleanly below `28.5` (`19.42`) and `64.5` (`46.67`).
15. **Tier-2 Value Anchors (`79-82/100`, `0.5u`):** `Cam Ward rush/pass UNDERS` (`pass_yds UNDER 239.5` `82/100`), `Elijah Higgins OVER 13.5 rec_yds` (`81/100`, `28.51` sim), `Trevor Lawrence UNDER 30.5 pass_att` (`81/100`, `27.80` sim), `Justin Jefferson anytime_td UNDER 0.5` (`79/100`, `+0.1631`), `Tyler Allgeier rec_yds OVER 7.5` (`79/100`, `18.16` sim).
