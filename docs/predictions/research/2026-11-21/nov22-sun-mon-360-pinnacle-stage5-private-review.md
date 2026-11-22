# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 44.83 / 41.0 | PASS (51/100, 0.0u) | PASS (51/100) | PASS (54/100) |
| `BAL@CAR` | 47.61 / 43.5 | CAR ML (85/100, 1.0u) | CAR ML (75/100) | CAR ML (72/100) |
| `CIN@WAS` | 51.5 / 55.0 | PASS (52/100, 0.0u) | PASS (52/100) | PASS (50/100) |
| `JAX@NYG` | 47.3 / 45.0 | NYG ML (68/100, 1.0u) | NYG ML (61/100) | PASS (58/100) |
| `LV@DEN` | 48.48 / 41.0 | LV ML (78/100, 1.0u) | LV ML (73/100) | LV ML (70/100) |
| `MIA@BUF` | 47.11 / 44.5 | PASS (57/100, 0.0u) | PASS (58/100) | PASS (55/100) |
| `MIN@SF` | 47.26 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 48.33 / 48.5 | PASS (60/100, 0.0u) | NO ML (64/100) | NO ML (61/100) |
| `NYJ@LAC` | 40.88 / 41.5 | LAC ML (64/100, 0.5u) | LAC ML (63/100) | PASS (59/100) |
| `PIT@PHI` | 40.53 / 37.5 | PASS (56/100, 0.0u) | PASS (53/100) | PASS (52/100) |
| `TB@DET` | 45.33 / 47.5 | DET ML (68/100, 1.0u) | DET ML (65/100) | PASS (59/100) |
| `TEN@DAL` | 50.25 / 55.5 | DAL ML (79/100, 1.0u) | DAL ML (74/100) | DAL ML (68/100) |

## 2. Cycle 11 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `3.027` | Spread MAE `3.421` | 1H Total/Spread MAE `1.081` / `2.109` | 1Q Total/Spread MAE `1.86` / `0.918`
- **Game/Period Briers vs Fair:** Full ML `0.01174` | 1H ML `0.00784` | 1Q ML `0.0059` | Spread `0.02356` | Total `0.01757`
- **Overall Prop Brier vs Fair:** `0.01798` | **Prop 4-Bin ECE:** `0.10803` | **Prop MAE vs Line:** `3.15` | **Mean |Prob Gap|:** `0.108`
- **TD Conservation (`12` games):** max_abs_td_diff `0.0348` | **Positional Bias (med):** `anytime_td:RB` `+0.280` | `rec_yds:RB` `+2.585` | `rec_yds:WR` `+1.470` | `receptions:RB` `-0.230`
- **Gate Selectivity Buckets (n / mean edge):** `50-59`: 0 (+0.0000) | `60-69`: 80 (+0.0894) | `70-79`: 126 (+0.1291) | `80+`: 121 (+0.2279)

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.232 | -0.125 | 0.00737 |
| `ints` | 23 | 0.181 | +0.150 | 0.0123 |
| `pass_att` | 23 | 2.13 | +0.040 | 0.01733 |
| `pass_comp` | 23 | 1.551 | +0.350 | 0.01829 |
| `pass_tds` | 23 | 0.3 | -0.080 | 0.00841 |
| `pass_yds` | 23 | 13.254 | -1.700 | 0.01605 |
| `rec_yds` | 134 | 5.277 | +1.465 | 0.01742 |
| `receptions` | 134 | 0.549 | -0.185 | 0.0227 |
| `rush_att` | 35 | 1.969 | -0.290 | 0.02373 |
| `rush_yds` | 65 | 6.866 | +2.050 | 0.02225 |

## 3. Two-Sided Player Props Evaluated (`543` matched, `250` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 5.13 | UNDER 20.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 8.85 | UNDER 14.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.86 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 10.76 | UNDER 19.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 33.48 | UNDER 55.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_att | 8.5 | 4.81 | UNDER 8.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_att | 13.5 | 8.48 | UNDER 13.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 4.86 | UNDER 6.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.94 | UNDER 1.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_yds | 49.5 | 30.2 | UNDER 49.5 | 84/100 | 0.5u |
| `NO@CHI` | D'Andre Swift (9) | rush_yds | 64.5 | 41.3 | UNDER 64.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 1.85 | UNDER 3.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.61 | UNDER 1.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_yds | 28.5 | 17.36 | UNDER 28.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.63 | UNDER 2.5 | 84/100 | 0.5u |
| `ARI@KC` | Bam Knight (6) | receptions | 1.5 | 1.1 | UNDER 1.5 | 84/100 | 0.5u |
| `NO@CHI` | Colston Loveland (9) | rec_yds | 50.5 | 35.12 | UNDER 50.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_comp | 22.5 | 19.06 | UNDER 22.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_att | 35.5 | 30.36 | UNDER 35.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | receptions | 2.5 | 1.41 | UNDER 2.5 | 84/100 | 0.5u |
| `LV@DEN` | Ashton Jeanty (10) | rush_att | 9.5 | 7.4 | UNDER 9.5 | 84/100 | 0.5u |
| `NO@CHI` | D'Andre Swift (9) | rush_att | 15.5 | 11.08 | UNDER 15.5 | 84/100 | 0.5u |
| `ARI@KC` | Tyler Allgeier (10) | rush_yds | 28.5 | 52.69 | OVER 28.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | rec_yds | 26.5 | 20.22 | UNDER 26.5 | 84/100 | 0.5u |
| `MIN@SF` | T.J. Hockenson (8) | receptions | 4.5 | 3.61 | UNDER 4.5 | 84/100 | 0.5u |
