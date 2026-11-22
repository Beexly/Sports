# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 44.18 / 40.5 | ARI ML (63/100, 0.5u) | ARI ML (61/100) | PASS (58/100) |
| `BAL@CAR` | 46.13 / 43.5 | CAR ML (74/100, 1.0u) | CAR ML (69/100) | CAR ML (63/100) |
| `CIN@WAS` | 50.45 / 55.0 | PASS (58/100, 0.0u) | PASS (56/100) | PASS (54/100) |
| `JAX@NYG` | 46.08 / 45.0 | NYG ML (70/100, 1.0u) | NYG ML (62/100) | PASS (59/100) |
| `LV@DEN` | 46.47 / 41.0 | LV ML (88/100, 1.0u) | LV ML (82/100) | LV ML (75/100) |
| `MIA@BUF` | 45.84 / 44.5 | PASS (53/100, 0.0u) | PASS (54/100) | PASS (57/100) |
| `MIN@SF` | 45.11 / 46.0 | SF ML (88/100, 1.0u) | SF ML (86/100) | SF ML (85/100) |
| `NO@CHI` | 47.2 / 48.5 | NO ML (68/100, 1.0u) | NO ML (70/100) | NO ML (66/100) |
| `NYJ@LAC` | 39.95 / 41.5 | PASS (54/100, 0.0u) | PASS (54/100) | PASS (53/100) |
| `PIT@PHI` | 39.25 / 37.5 | PASS (58/100, 0.0u) | PASS (55/100) | PASS (54/100) |
| `TB@DET` | 44.03 / 47.5 | PASS (58/100, 0.0u) | PASS (55/100) | PASS (53/100) |
| `TEN@DAL` | 48.81 / 55.5 | DAL ML (67/100, 1.0u) | DAL ML (63/100) | DAL ML (61/100) |

## 2. Cycle 14 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `2.867` | Spread MAE `3.292` | 1H Total/Spread MAE `1.056` / `2.019` | 1Q Total/Spread MAE `1.563` / `0.952`
- **Game/Period Briers vs Fair:** Full ML `0.00904` | 1H ML `0.0062` | 1Q ML `0.00457` | Spread `0.0131` | Total `0.01554`
- **Overall Prop Brier vs Fair:** `0.01572` | **Murphy (Rel / Res / Unc):** `0.01281` / `0.0018` / `0.24998` | **Prop 4-Bin ECE:** `0.10134` | **Prop MAE vs Line:** `2.896` | **Mean |Prob Gap|:** `0.1013`
- **TD Conservation (`12` games):** max_abs_td_diff `0.0818` | **Positional Bias (med):** `anytime_td:RB` `+0.280` | `rec_yds:RB` `+0.850` | `rec_yds:WR` `+2.230` | `receptions:RB` `+0.015`
- **Gate Selectivity Buckets (n / mean edge):** `50-59`: 0 (+0.0000) | `60-69`: 82 (+0.0887) | `70-79`: 128 (+0.1314) | `80+`: 109 (+0.2138)

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.225 | -0.125 | 0.00819 |
| `fg_made` | 24 | 0.208 | +0.155 | 0.00793 |
| `ints` | 23 | 0.181 | +0.160 | 0.01215 |
| `pass_att` | 23 | 1.933 | +0.740 | 0.01154 |
| `pass_comp` | 23 | 1.228 | +0.190 | 0.01154 |
| `pass_tds` | 23 | 0.306 | -0.120 | 0.00998 |
| `pass_yds` | 23 | 13.528 | +0.530 | 0.01561 |
| `rec_yds` | 134 | 5.21 | +1.535 | 0.01635 |
| `receptions` | 134 | 0.487 | -0.095 | 0.01948 |
| `rush_att` | 35 | 1.709 | +0.160 | 0.02042 |
| `rush_yds` | 65 | 6.24 | +1.920 | 0.02026 |

## 3. Two-Sided Player Props Evaluated (`567` matched, `252` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.8 | UNDER 1.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.49 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | receptions | 0.5 | 0.61 | UNDER 0.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_att | 8.5 | 5.05 | UNDER 8.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rec_yds | 9.5 | 5.03 | UNDER 9.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.68 | UNDER 1.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_yds | 49.5 | 32.23 | UNDER 49.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_yds | 28.5 | 17.96 | UNDER 28.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Breece Hall (5) | rush_att | 13.5 | 9.07 | UNDER 13.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 11.21 | UNDER 20.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 36.85 | UNDER 55.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 10.13 | UNDER 14.5 | 84/100 | 0.5u |
| `NO@CHI` | D'Andre Swift (9) | rush_yds | 64.5 | 45.06 | UNDER 64.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 2.15 | UNDER 3.5 | 84/100 | 0.5u |
| `ARI@KC` | Trey McBride (10) | rec_yds | 49.5 | 87.44 | OVER 49.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | rec_yds | 14.5 | 9.23 | UNDER 14.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 5.39 | UNDER 6.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 1.24 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 14.35 | UNDER 19.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | rush_yds | 71.5 | 52.77 | UNDER 71.5 | 84/100 | 0.5u |
| `NYJ@LAC` | Justin Herbert (9) | ints | 0.5 | 1.11 | OVER 0.5 | 84/100 | 0.5u |
| `ARI@KC` | Tyler Allgeier (10) | rush_yds | 28.5 | 52.62 | OVER 28.5 | 84/100 | 0.5u |
| `ARI@KC` | Bam Knight (6) | receptions | 1.5 | 1.33 | UNDER 1.5 | 84/100 | 0.5u |
| `MIN@SF` | Christian McCaffrey (9) | receptions | 3.5 | 2.65 | UNDER 3.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 9.14 | UNDER 15.5 | 84/100 | 0.5u |
