# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 44.18 / 40.5 | ARI ML (62/100, 0.5u) | ARI ML (62/100) | PASS (58/100) |
| `BAL@CAR` | 46.22 / 43.5 | CAR ML (74/100, 1.0u) | CAR ML (70/100) | CAR ML (64/100) |
| `CIN@WAS` | 50.3 / 55.0 | WAS ML (60/100, 0.5u) | PASS (58/100) | PASS (53/100) |
| `JAX@NYG` | 46.06 / 45.0 | NYG ML (71/100, 1.0u) | NYG ML (63/100) | PASS (59/100) |
| `LV@DEN` | 46.36 / 41.0 | LV ML (85/100, 1.0u) | LV ML (80/100) | LV ML (74/100) |
| `MIA@BUF` | 46.05 / 44.5 | PASS (54/100, 0.0u) | PASS (54/100) | PASS (58/100) |
| `MIN@SF` | 45.15 / 46.0 | SF ML (88/100, 1.0u) | SF ML (84/100) | SF ML (82/100) |
| `NO@CHI` | 46.75 / 48.5 | NO ML (69/100, 1.0u) | NO ML (69/100) | NO ML (69/100) |
| `NYJ@LAC` | 39.77 / 41.5 | PASS (53/100, 0.0u) | PASS (54/100) | PASS (51/100) |
| `PIT@PHI` | 39.28 / 37.5 | PHI ML (60/100, 0.5u) | PASS (54/100) | PASS (51/100) |
| `TB@DET` | 44.05 / 47.5 | PASS (55/100, 0.0u) | PASS (54/100) | PASS (54/100) |
| `TEN@DAL` | 48.78 / 55.5 | DAL ML (65/100, 0.5u) | DAL ML (62/100) | PASS (60/100) |

## 2. Cycle 14 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `2.946` | Spread MAE `3.198` | 1H Total/Spread MAE `1.055` / `1.975` | 1Q Total/Spread MAE `1.545` / `0.923`
- **Game/Period Briers vs Fair:** Full ML `0.00847` | 1H ML `0.00589` | 1Q ML `0.00429` | Spread `0.01186` | Total `0.01604`
- **Overall Prop Brier vs Fair:** `0.01546` | **Murphy (Rel / Res / Unc):** `0.01261` / `0.00177` / `0.24998` | **Prop 4-Bin ECE:** `0.10083` | **Prop MAE vs Line:** `2.929` | **Mean |Prob Gap|:** `0.1008`
- **TD Conservation (`12` games):** max_abs_td_diff `0.0573` | **Positional Bias (med):** `anytime_td:RB` `+0.270` | `rec_yds:RB` `+0.820` | `rec_yds:WR` `+2.020` | `receptions:RB` `+0.005`
- **Gate Selectivity Buckets (n / mean edge):** `50-59`: 0 (+0.0000) | `60-69`: 89 (+0.0869) | `70-79`: 134 (+0.1315) | `80+`: 103 (+0.2133)

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.232 | -0.120 | 0.00832 |
| `fg_made` | 24 | 0.216 | +0.170 | 0.00741 |
| `ints` | 23 | 0.176 | +0.160 | 0.0122 |
| `pass_att` | 23 | 1.943 | +0.740 | 0.01149 |
| `pass_comp` | 23 | 1.223 | +0.200 | 0.01146 |
| `pass_tds` | 23 | 0.312 | -0.140 | 0.00985 |
| `pass_yds` | 23 | 13.59 | +0.470 | 0.01576 |
| `rec_yds` | 134 | 5.171 | +1.315 | 0.01601 |
| `receptions` | 134 | 0.485 | -0.105 | 0.01933 |
| `rush_att` | 35 | 1.864 | +0.380 | 0.01826 |
| `rush_yds` | 65 | 6.488 | +2.220 | 0.02028 |

## 3. Two-Sided Player Props Evaluated (`567` matched, `256` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 8.61 | UNDER 20.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.79 | UNDER 1.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | receptions | 0.5 | 0.58 | UNDER 0.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.48 | UNDER 2.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rec_yds | 9.5 | 4.87 | UNDER 9.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.69 | UNDER 1.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 10.15 | UNDER 14.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 36.61 | UNDER 55.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_yds | 49.5 | 33.39 | UNDER 49.5 | 84/100 | 0.5u |
| `ARI@KC` | Trey McBride (10) | rec_yds | 49.5 | 88.84 | OVER 49.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 2.15 | UNDER 3.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | rec_yds | 14.5 | 9.17 | UNDER 14.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 5.33 | UNDER 6.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_att | 8.5 | 5.55 | UNDER 8.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_att | 13.5 | 9.6 | UNDER 13.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 1.24 | UNDER 2.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_yds | 28.5 | 19.42 | UNDER 28.5 | 84/100 | 0.5u |
| `NO@CHI` | D'Andre Swift (9) | rush_yds | 64.5 | 46.67 | UNDER 64.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 14.28 | UNDER 19.5 | 84/100 | 0.5u |
| `MIN@SF` | Christian McCaffrey (9) | receptions | 3.5 | 2.63 | UNDER 3.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Justin Herbert (9) | ints | 0.5 | 1.07 | OVER 0.5 | 84/100 | 0.5u |
| `ARI@KC` | Tyler Allgeier (10) | rush_yds | 28.5 | 51.69 | OVER 28.5 | 84/100 | 0.5u |
| `BAL@CAR` | Ja'Kobi Lane (5) | rec_yds | 35.5 | 23.84 | UNDER 35.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 9.25 | UNDER 15.5 | 84/100 | 0.5u |
| `BAL@CAR` | Ja'Kobi Lane (5) | receptions | 2.5 | 1.93 | UNDER 2.5 | 84/100 | 0.5u |
