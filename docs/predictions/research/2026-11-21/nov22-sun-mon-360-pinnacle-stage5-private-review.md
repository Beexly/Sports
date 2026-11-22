# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 45.32 / 41.0 | PASS (50/100, 0.0u) | PASS (50/100) | PASS (52/100) |
| `BAL@CAR` | 47.42 / 43.5 | CAR ML (84/100, 1.0u) | CAR ML (75/100) | CAR ML (69/100) |
| `CIN@WAS` | 51.39 / 55.0 | PASS (50/100, 0.0u) | PASS (51/100) | PASS (51/100) |
| `JAX@NYG` | 47.21 / 45.0 | NYG ML (68/100, 1.0u) | PASS (60/100) | PASS (58/100) |
| `LV@DEN` | 48.47 / 41.0 | LV ML (78/100, 1.0u) | LV ML (75/100) | LV ML (68/100) |
| `MIA@BUF` | 47.14 / 44.5 | PASS (57/100, 0.0u) | PASS (58/100) | PASS (55/100) |
| `MIN@SF` | 47.33 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 48.18 / 48.5 | NO ML (61/100, 0.5u) | NO ML (64/100) | NO ML (61/100) |
| `NYJ@LAC` | 41.04 / 41.5 | LAC ML (63/100, 0.5u) | LAC ML (62/100) | LAC ML (60/100) |
| `PIT@PHI` | 40.29 / 37.5 | PASS (52/100, 0.0u) | PASS (51/100) | PASS (51/100) |
| `TB@DET` | 45.13 / 47.5 | DET ML (66/100, 0.5u) | DET ML (65/100) | DET ML (60/100) |
| `TEN@DAL` | 50.02 / 55.5 | DAL ML (77/100, 1.0u) | DAL ML (72/100) | DAL ML (66/100) |

## 2. Cycle 11 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `3.077` | Spread MAE `3.383` | 1H Total/Spread MAE `1.122` / `2.071` | 1Q Total/Spread MAE `1.84` / `0.929`
- **Game/Period Briers vs Fair:** Full ML `0.01144` | 1H ML `0.00786` | 1Q ML `0.00545` | Spread `0.02309` | Total `0.01828`
- **Overall Prop Brier vs Fair:** `0.0189` | **Prop 4-Bin ECE:** `0.112` | **Prop MAE vs Line:** `3.192` | **Mean |Prob Gap|:** `0.112`
- **TD Conservation (`12` games):** max_abs_td_diff `0.0751` | **Positional Bias (med):** `anytime_td:RB` `+0.340` | `rec_yds:RB` `+2.745` | `rec_yds:WR` `+1.420` | `receptions:RB` `-0.190`
- **Gate Selectivity Buckets (n / mean edge):** `50-59`: 0 (+0.0000) | `60-69`: 99 (+0.0895) | `70-79`: 125 (+0.1313) | `80+`: 124 (+0.2215)

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.237 | -0.110 | 0.00755 |
| `ints` | 23 | 0.178 | +0.160 | 0.01257 |
| `pass_att` | 23 | 2.412 | +0.720 | 0.02017 |
| `pass_comp` | 23 | 1.658 | +0.840 | 0.01844 |
| `pass_tds` | 23 | 0.3 | -0.080 | 0.0084 |
| `pass_yds` | 23 | 13.236 | -2.190 | 0.01579 |
| `rec_yds` | 134 | 5.336 | +1.475 | 0.01735 |
| `receptions` | 134 | 0.544 | -0.155 | 0.02121 |
| `rush_att` | 35 | 2.147 | +0.130 | 0.02574 |
| `rush_yds` | 65 | 6.874 | +2.050 | 0.03088 |

## 3. Two-Sided Player Props Evaluated (`543` matched, `269` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 5.13 | UNDER 20.5 | 84/100 | 0.5u |
| `NO@CHI` | Alvin Kamara (8) | rush_yds | 6.5 | 19.27 | OVER 6.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | rush_yds | 71.5 | 47.16 | UNDER 71.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 10.43 | UNDER 19.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.86 | UNDER 2.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 9.63 | UNDER 14.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.94 | UNDER 1.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.63 | UNDER 1.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 4.95 | UNDER 6.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 1.91 | UNDER 3.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | rush_att | 12.5 | 8.02 | UNDER 12.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 37.79 | UNDER 55.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.66 | UNDER 2.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_att | 35.5 | 30.23 | UNDER 35.5 | 84/100 | 0.5u |
| `ARI@KC` | Tyler Allgeier (10) | rush_yds | 28.5 | 49.4 | OVER 28.5 | 84/100 | 0.5u |
| `NO@CHI` | Colston Loveland (9) | rec_yds | 50.5 | 35.15 | UNDER 50.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | rush_yds | 43.5 | 31.7 | UNDER 43.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | receptions | 2.5 | 1.42 | UNDER 2.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | rec_yds | 26.5 | 20.27 | UNDER 26.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Justin Herbert (9) | ints | 0.5 | 1.1 | OVER 0.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | rec_yds | 20.5 | 13.78 | UNDER 20.5 | 84/100 | 0.5u |
| `CIN@WAS` | Chig Okonkwo (7) | rec_yds | 43.5 | 30.05 | UNDER 43.5 | 84/100 | 0.5u |
| `MIN@SF` | T.J. Hockenson (8) | receptions | 4.5 | 3.66 | UNDER 4.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 8.93 | UNDER 15.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_comp | 22.5 | 19.48 | UNDER 22.5 | 84/100 | 0.5u |
