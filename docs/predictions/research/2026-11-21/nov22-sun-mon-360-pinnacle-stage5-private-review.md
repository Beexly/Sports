# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 44.98 / 41.0 | PASS (50/100, 0.0u) | PASS (50/100) | PASS (53/100) |
| `BAL@CAR` | 47.39 / 43.5 | CAR ML (86/100, 1.0u) | CAR ML (77/100) | CAR ML (71/100) |
| `CIN@WAS` | 51.43 / 55.0 | PASS (51/100, 0.0u) | PASS (51/100) | PASS (51/100) |
| `JAX@NYG` | 47.18 / 45.0 | NYG ML (66/100, 0.5u) | PASS (58/100) | PASS (55/100) |
| `LV@DEN` | 48.38 / 41.0 | LV ML (77/100, 1.0u) | LV ML (74/100) | LV ML (69/100) |
| `MIA@BUF` | 47.09 / 44.5 | PASS (57/100, 0.0u) | PASS (58/100) | PASS (57/100) |
| `MIN@SF` | 47.26 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 48.08 / 48.5 | NO ML (62/100, 0.5u) | NO ML (65/100) | NO ML (62/100) |
| `NYJ@LAC` | 40.95 / 41.5 | LAC ML (63/100, 0.5u) | LAC ML (64/100) | PASS (59/100) |
| `PIT@PHI` | 40.4 / 37.5 | PASS (54/100, 0.0u) | PASS (51/100) | PASS (52/100) |
| `TB@DET` | 45.33 / 47.5 | DET ML (66/100, 0.5u) | DET ML (62/100) | DET ML (60/100) |
| `TEN@DAL` | 50.03 / 55.5 | DAL ML (77/100, 1.0u) | DAL ML (73/100) | DAL ML (70/100) |

## 2. Cycle 6 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `3.03` | Spread MAE `3.438` | 1H Total/Spread MAE `1.105` / `2.118` | 1Q Total/Spread MAE `1.844` / `0.944`
- **Game/Period Briers vs Fair:** Full ML `0.01148` | 1H ML `0.00803` | 1Q ML `0.00604` | Spread `0.0233` | Total `0.01846`
- **Overall Prop Brier vs Fair:** `0.02863` | **Prop MAE vs Line:** `3.578` | **Mean |Prob Gap|:** `0.1341`

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.327 | -0.060 | 0.01555 |
| `ints` | 23 | 0.179 | +0.160 | 0.01249 |
| `pass_att` | 23 | 2.854 | -0.110 | 0.02825 |
| `pass_comp` | 23 | 1.818 | +0.270 | 0.02378 |
| `pass_tds` | 23 | 0.349 | +0.110 | 0.00701 |
| `pass_yds` | 23 | 13.277 | -2.540 | 0.01681 |
| `rec_yds` | 134 | 6.352 | +0.355 | 0.02704 |
| `receptions` | 134 | 0.62 | -0.180 | 0.03211 |
| `rush_att` | 35 | 2.367 | -0.680 | 0.04858 |
| `rush_yds` | 65 | 7.401 | +1.720 | 0.04543 |

## 3. Two-Sided Player Props Evaluated (`543` matched, `287` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `ARI@KC` | Tyler Allgeier (10) | rush_yds | 28.5 | 64.59 | OVER 28.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 4.57 | UNDER 20.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.09 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 7.71 | UNDER 19.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.65 | UNDER 1.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | rec_yds | 84.5 | 52.5 | UNDER 84.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.74 | UNDER 2.5 | 84/100 | 0.5u |
| `ARI@KC` | Tyler Allgeier (10) | rush_att | 9.5 | 16.28 | OVER 9.5 | 84/100 | 0.5u |
| `NO@CHI` | Alvin Kamara (8) | rush_yds | 6.5 | 17.15 | OVER 6.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 5.03 | UNDER 6.5 | 84/100 | 0.5u |
| `ARI@KC` | Trey McBride (10) | rec_yds | 49.5 | 83.99 | OVER 49.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 9.79 | UNDER 14.5 | 84/100 | 0.5u |
| `BAL@CAR` | Ja'Kobi Lane (5) | rec_yds | 35.5 | 19.12 | UNDER 35.5 | 84/100 | 0.5u |
| `BAL@CAR` | Justice Hill (10) | receptions | 2.5 | 1.43 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | rush_att | 12.5 | 8.1 | UNDER 12.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | rush_yds | 71.5 | 51.74 | UNDER 71.5 | 84/100 | 0.5u |
| `NO@CHI` | D'Andre Swift (9) | rush_yds | 64.5 | 46.22 | UNDER 64.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 38.74 | UNDER 55.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | receptions | 0.5 | 0.51 | UNDER 0.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.66 | UNDER 1.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | receptions | 3.5 | 2.05 | UNDER 3.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | rush_att | 8.5 | 5.82 | UNDER 8.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_comp | 22.5 | 18.42 | UNDER 22.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 6.92 | UNDER 15.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_att | 35.5 | 28.63 | UNDER 35.5 | 84/100 | 0.5u |
