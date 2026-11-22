# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 45.0 / 41.0 | PASS (51/100, 0.0u) | PASS (51/100) | PASS (54/100) |
| `BAL@CAR` | 47.62 / 43.5 | CAR ML (86/100, 1.0u) | CAR ML (76/100) | CAR ML (70/100) |
| `CIN@WAS` | 51.53 / 55.0 | PASS (50/100, 0.0u) | PASS (50/100) | PASS (52/100) |
| `JAX@NYG` | 47.28 / 45.0 | NYG ML (70/100, 1.0u) | NYG ML (61/100) | PASS (59/100) |
| `LV@DEN` | 48.46 / 41.0 | LV ML (79/100, 1.0u) | LV ML (74/100) | LV ML (70/100) |
| `MIA@BUF` | 47.01 / 44.5 | PASS (57/100, 0.0u) | PASS (58/100) | PASS (56/100) |
| `MIN@SF` | 47.24 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 48.21 / 48.5 | PASS (58/100, 0.0u) | NO ML (64/100) | NO ML (61/100) |
| `NYJ@LAC` | 40.88 / 41.5 | LAC ML (63/100, 0.5u) | LAC ML (61/100) | PASS (60/100) |
| `PIT@PHI` | 40.33 / 37.5 | PASS (54/100, 0.0u) | PASS (52/100) | PASS (52/100) |
| `TB@DET` | 45.33 / 47.5 | DET ML (68/100, 1.0u) | DET ML (62/100) | PASS (58/100) |
| `TEN@DAL` | 50.2 / 55.5 | DAL ML (81/100, 1.0u) | DAL ML (75/100) | DAL ML (69/100) |

## 2. Cycle 11 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `3.024` | Spread MAE `3.451` | 1H Total/Spread MAE `1.083` / `2.133` | 1Q Total/Spread MAE `1.852` / `0.922`
- **Game/Period Briers vs Fair:** Full ML `0.01247` | 1H ML `0.00819` | 1Q ML `0.006` | Spread `0.02435` | Total `0.01756`
- **Overall Prop Brier vs Fair:** `0.01885` | **Prop 4-Bin ECE:** `0.11033` | **Prop MAE vs Line:** `3.175` | **Mean |Prob Gap|:** `0.1103`
- **TD Conservation (`12` games):** max_abs_td_diff `0.0559` | **Positional Bias (med):** `anytime_td:RB` `+0.290` | `rec_yds:RB` `+2.590` | `rec_yds:WR` `+1.530` | `receptions:RB` `-0.180`
- **Gate Selectivity Buckets (n / mean edge):** `50-59`: 0 (+0.0000) | `60-69`: 83 (+0.0889) | `70-79`: 121 (+0.1290) | `80+`: 128 (+0.2241)

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.236 | -0.120 | 0.00725 |
| `ints` | 23 | 0.18 | +0.150 | 0.01221 |
| `pass_att` | 23 | 2.447 | +0.850 | 0.02057 |
| `pass_comp` | 23 | 1.667 | +0.830 | 0.0184 |
| `pass_tds` | 23 | 0.3 | -0.090 | 0.00823 |
| `pass_yds` | 23 | 13.289 | -1.730 | 0.01602 |
| `rec_yds` | 134 | 5.26 | +1.565 | 0.01726 |
| `receptions` | 134 | 0.538 | -0.125 | 0.02102 |
| `rush_att` | 35 | 1.831 | -0.780 | 0.03445 |
| `rush_yds` | 65 | 7.034 | +1.820 | 0.02663 |

## 3. Two-Sided Player Props Evaluated (`543` matched, `254` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 5.24 | UNDER 20.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_att | 8.5 | 4.01 | UNDER 8.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 8.47 | UNDER 14.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_att | 13.5 | 7.96 | UNDER 13.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_yds | 28.5 | 15.62 | UNDER 28.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_yds | 49.5 | 29.31 | UNDER 49.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.89 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 10.88 | UNDER 19.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 4.9 | UNDER 6.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.95 | UNDER 1.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.63 | UNDER 1.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 1.9 | UNDER 3.5 | 84/100 | 0.5u |
| `ARI@KC` | Bam Knight (6) | receptions | 1.5 | 1.11 | UNDER 1.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.67 | UNDER 2.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 35.43 | UNDER 55.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | rush_yds | 71.5 | 49.33 | UNDER 71.5 | 84/100 | 0.5u |
| `NO@CHI` | D'Andre Swift (9) | rush_yds | 64.5 | 44.56 | UNDER 64.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_att | 35.5 | 30.18 | UNDER 35.5 | 84/100 | 0.5u |
| `NO@CHI` | Colston Loveland (9) | rec_yds | 50.5 | 35.41 | UNDER 50.5 | 84/100 | 0.5u |
| `PIT@PHI` | Rico Dowdle (6) | rush_att | 9.5 | 6.74 | UNDER 9.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | rush_att | 12.5 | 8.69 | UNDER 12.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | receptions | 2.5 | 1.45 | UNDER 2.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | rec_yds | 26.5 | 20.32 | UNDER 26.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | rec_yds | 84.5 | 60.68 | UNDER 84.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | rec_yds | 20.5 | 14.01 | UNDER 20.5 | 84/100 | 0.5u |
