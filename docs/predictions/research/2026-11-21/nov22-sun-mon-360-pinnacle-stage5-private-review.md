# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 44.05 / 41.0 | PASS (52/100, 0.0u) | PASS (52/100) | PASS (55/100) |
| `BAL@CAR` | 46.14 / 43.5 | CAR ML (88/100, 1.0u) | CAR ML (80/100) | CAR ML (72/100) |
| `CIN@WAS` | 50.51 / 55.0 | PASS (57/100, 0.0u) | PASS (55/100) | PASS (56/100) |
| `JAX@NYG` | 45.95 / 45.0 | PASS (59/100, 0.0u) | PASS (51/100) | PASS (51/100) |
| `LV@DEN` | 46.29 / 41.0 | LV ML (77/100, 1.0u) | LV ML (73/100) | LV ML (68/100) |
| `MIA@BUF` | 45.95 / 44.5 | PASS (60/100, 0.0u) | BUF ML (63/100) | BUF ML (61/100) |
| `MIN@SF` | 45.1 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 47.08 / 48.5 | PASS (54/100, 0.0u) | PASS (59/100) | PASS (57/100) |
| `NYJ@LAC` | 39.83 / 41.5 | PASS (58/100, 0.0u) | PASS (59/100) | PASS (58/100) |
| `PIT@PHI` | 39.1 / 37.5 | PASS (51/100, 0.0u) | PASS (54/100) | PASS (54/100) |
| `TB@DET` | 44.1 / 47.5 | DET ML (72/100, 1.0u) | DET ML (68/100) | DET ML (63/100) |
| `TEN@DAL` | 48.78 / 55.5 | DAL ML (82/100, 1.0u) | DAL ML (79/100) | DAL ML (71/100) |

## 2. Cycle 14 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `2.798` | Spread MAE `3.174` | 1H Total/Spread MAE `1.277` / `1.942` | 1Q Total/Spread MAE `1.548` / `0.963`
- **Game/Period Briers vs Fair:** Full ML `0.01339` | 1H ML `0.01` | 1Q ML `0.00715` | Spread `0.0232` | Total `0.01487`
- **Overall Prop Brier vs Fair:** `0.01696` | **Murphy (Rel / Res / Unc):** `0.01396` / `0.00169` / `0.24992` | **Prop 4-Bin ECE:** `0.10666` | **Prop MAE vs Line:** `3.071` | **Mean |Prob Gap|:** `0.1067`
- **TD Conservation (`12` games):** max_abs_td_diff `0.0758` | **Positional Bias (med):** `anytime_td:RB` `+0.240` | `rec_yds:RB` `+2.640` | `rec_yds:WR` `+1.140` | `receptions:RB` `-0.200`
- **Gate Selectivity Buckets (n / mean edge):** `50-59`: 0 (+0.0000) | `60-69`: 88 (+0.0903) | `70-79`: 113 (+0.1288) | `80+`: 127 (+0.2175)

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.238 | -0.125 | 0.00872 |
| `ints` | 23 | 0.178 | +0.140 | 0.01196 |
| `pass_att` | 23 | 1.786 | -0.120 | 0.01109 |
| `pass_comp` | 23 | 1.243 | -0.300 | 0.01215 |
| `pass_tds` | 23 | 0.308 | -0.130 | 0.01022 |
| `pass_yds` | 23 | 13.817 | -2.950 | 0.01662 |
| `rec_yds` | 134 | 5.209 | +1.460 | 0.01713 |
| `receptions` | 134 | 0.51 | -0.205 | 0.0215 |
| `rush_att` | 35 | 1.887 | +0.200 | 0.02061 |
| `rush_yds` | 65 | 6.495 | +2.140 | 0.02096 |

## 3. Two-Sided Player Props Evaluated (`543` matched, `256` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 5.89 | UNDER 20.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 1.82 | UNDER 3.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 11.36 | UNDER 19.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.97 | UNDER 2.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.97 | UNDER 1.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_att | 8.5 | 5.08 | UNDER 8.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.67 | UNDER 1.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 5.1 | UNDER 6.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.63 | UNDER 2.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_yds | 49.5 | 32.15 | UNDER 49.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_att | 13.5 | 9.06 | UNDER 13.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_yds | 28.5 | 18.09 | UNDER 28.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 10.27 | UNDER 14.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 37.34 | UNDER 55.5 | 84/100 | 0.5u |
| `ARI@KC` | Bam Knight (6) | receptions | 1.5 | 1.26 | UNDER 1.5 | 84/100 | 0.5u |
| `MIN@SF` | Christian McCaffrey (9) | receptions | 3.5 | 2.51 | UNDER 3.5 | 84/100 | 0.5u |
| `MIA@BUF` | Dawson Knox (9) | receptions | 1.5 | 1.39 | UNDER 1.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | receptions | 2.5 | 1.4 | UNDER 2.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | rec_yds | 20.5 | 13.63 | UNDER 20.5 | 84/100 | 0.5u |
| `NO@CHI` | Colston Loveland (9) | rec_yds | 50.5 | 37.01 | UNDER 50.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | rec_yds | 84.5 | 61.25 | UNDER 84.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | rec_yds | 26.5 | 21.02 | UNDER 26.5 | 84/100 | 0.5u |
| `ARI@KC` | Trey McBride (10) | rec_yds | 49.5 | 83.44 | OVER 49.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 8.88 | UNDER 15.5 | 84/100 | 0.5u |
| `NO@CHI` | D'Andre Swift (9) | rush_yds | 64.5 | 48.08 | UNDER 64.5 | 84/100 | 0.5u |
