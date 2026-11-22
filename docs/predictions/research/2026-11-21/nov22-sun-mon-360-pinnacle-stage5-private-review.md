# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 45.21 / 41.0 | PASS (50/100, 0.0u) | PASS (50/100) | PASS (54/100) |
| `BAL@CAR` | 47.19 / 43.5 | CAR ML (85/100, 1.0u) | CAR ML (77/100) | CAR ML (69/100) |
| `CIN@WAS` | 51.52 / 55.0 | PASS (52/100, 0.0u) | PASS (52/100) | PASS (51/100) |
| `JAX@NYG` | 47.43 / 45.0 | NYG ML (69/100, 1.0u) | NYG ML (60/100) | PASS (59/100) |
| `LV@DEN` | 48.65 / 41.0 | LV ML (77/100, 1.0u) | LV ML (74/100) | LV ML (68/100) |
| `MIA@BUF` | 47.08 / 44.5 | PASS (57/100, 0.0u) | PASS (58/100) | PASS (57/100) |
| `MIN@SF` | 47.31 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 47.86 / 48.5 | PASS (59/100, 0.0u) | NO ML (62/100) | PASS (60/100) |
| `NYJ@LAC` | 41.09 / 41.5 | LAC ML (61/100, 0.5u) | LAC ML (61/100) | LAC ML (60/100) |
| `PIT@PHI` | 40.14 / 37.5 | PASS (54/100, 0.0u) | PASS (52/100) | PASS (50/100) |
| `TB@DET` | 45.19 / 47.5 | DET ML (64/100, 0.5u) | DET ML (63/100) | PASS (58/100) |
| `TEN@DAL` | 49.95 / 55.5 | DAL ML (77/100, 1.0u) | DAL ML (72/100) | DAL ML (69/100) |

## 2. Cycle 10 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `3.075` | Spread MAE `3.394` | 1H Total/Spread MAE `1.13` / `2.089` | 1Q Total/Spread MAE `1.845` / `0.913`
- **Game/Period Briers vs Fair:** Full ML `0.01151` | 1H ML `0.00833` | 1Q ML `0.00597` | Spread `0.02349` | Total `0.01806`
- **Overall Prop Brier vs Fair:** `0.02495` | **Prop 4-Bin ECE:** `0.12581` | **Prop MAE vs Line:** `3.472` | **Mean |Prob Gap|:** `0.1258`
- **Gate Selectivity Buckets (n / mean edge):** `50-59`: 0 (+0.0000) | `60-69`: 83 (+0.0879) | `70-79`: 116 (+0.1314) | `80+`: 156 (+0.2371)

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.356 | -0.075 | 0.01735 |
| `ints` | 23 | 0.179 | +0.160 | 0.01205 |
| `pass_att` | 23 | 2.446 | +0.840 | 0.02054 |
| `pass_comp` | 23 | 1.668 | +0.840 | 0.01839 |
| `pass_tds` | 23 | 0.303 | +0.050 | 0.00641 |
| `pass_yds` | 23 | 13.378 | -1.960 | 0.0157 |
| `rec_yds` | 134 | 6.339 | +0.440 | 0.02574 |
| `receptions` | 134 | 0.598 | -0.110 | 0.03019 |
| `rush_att` | 35 | 2.177 | +0.130 | 0.03728 |
| `rush_yds` | 65 | 6.843 | +2.040 | 0.03116 |

## 3. Two-Sided Player Props Evaluated (`543` matched, `277` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 5.19 | UNDER 20.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.17 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 8.26 | UNDER 19.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.68 | UNDER 1.5 | 84/100 | 0.5u |
| `MIA@BUF` | Josh Allen (9) | rush_att | 5.5 | 7.38 | OVER 5.5 | 84/100 | 0.5u |
| `ARI@KC` | Trey McBride (10) | rec_yds | 49.5 | 89.6 | OVER 49.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.79 | UNDER 2.5 | 84/100 | 0.5u |
| `NO@CHI` | Alvin Kamara (8) | rush_yds | 6.5 | 18.98 | OVER 6.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 9.52 | UNDER 14.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | rec_yds | 84.5 | 55.86 | UNDER 84.5 | 84/100 | 0.5u |
| `BAL@CAR` | Justice Hill (10) | receptions | 2.5 | 1.47 | UNDER 2.5 | 84/100 | 0.5u |
| `BAL@CAR` | Ja'Kobi Lane (5) | rec_yds | 35.5 | 19.98 | UNDER 35.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | rush_yds | 71.5 | 47.5 | UNDER 71.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | receptions | 0.5 | 0.53 | UNDER 0.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | rush_att | 12.5 | 8.04 | UNDER 12.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.72 | UNDER 1.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 5.32 | UNDER 6.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | receptions | 3.5 | 2.04 | UNDER 3.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 37.35 | UNDER 55.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 2.22 | UNDER 3.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | receptions | 2.5 | 1.36 | UNDER 2.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 7.54 | UNDER 15.5 | 84/100 | 0.5u |
| `PIT@PHI` | Rico Dowdle (6) | receptions | 1.5 | 1.34 | UNDER 1.5 | 84/100 | 0.5u |
| `MIA@BUF` | Kevin Coleman (8) | rec_yds | 4.5 | 16.23 | OVER 4.5 | 84/100 | 0.5u |
| `ARI@KC` | Tyler Allgeier (10) | rec_yds | 7.5 | 21.66 | OVER 7.5 | 84/100 | 0.5u |
