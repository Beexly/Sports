# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 45.11 / 41.0 | PASS (50/100, 0.0u) | PASS (51/100) | PASS (53/100) |
| `BAL@CAR` | 47.48 / 43.5 | CAR ML (86/100, 1.0u) | CAR ML (79/100) | CAR ML (69/100) |
| `CIN@WAS` | 51.46 / 55.0 | PASS (53/100, 0.0u) | PASS (53/100) | PASS (50/100) |
| `JAX@NYG` | 47.22 / 45.0 | NYG ML (69/100, 1.0u) | NYG ML (62/100) | PASS (59/100) |
| `LV@DEN` | 48.56 / 41.0 | LV ML (79/100, 1.0u) | LV ML (77/100) | LV ML (70/100) |
| `MIA@BUF` | 47.08 / 44.5 | PASS (57/100, 0.0u) | PASS (58/100) | PASS (57/100) |
| `MIN@SF` | 47.33 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 48.08 / 48.5 | PASS (59/100, 0.0u) | NO ML (62/100) | NO ML (60/100) |
| `NYJ@LAC` | 40.88 / 41.5 | LAC ML (63/100, 0.5u) | LAC ML (61/100) | PASS (58/100) |
| `PIT@PHI` | 40.45 / 37.5 | PASS (55/100, 0.0u) | PASS (52/100) | PASS (51/100) |
| `TB@DET` | 45.14 / 47.5 | DET ML (67/100, 1.0u) | DET ML (64/100) | DET ML (62/100) |
| `TEN@DAL` | 50.03 / 55.5 | DAL ML (78/100, 1.0u) | DAL ML (74/100) | DAL ML (69/100) |

## 2. Cycle 9 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `3.095` | Spread MAE `3.445` | 1H Total/Spread MAE `1.116` / `2.118` | 1Q Total/Spread MAE `1.85` / `0.918`
- **Game/Period Briers vs Fair:** Full ML `0.01203` | 1H ML `0.00848` | 1Q ML `0.00598` | Spread `0.02421` | Total `0.01776`
- **Overall Prop Brier vs Fair:** `0.02598` | **Prop MAE vs Line:** `3.532` | **Mean |Prob Gap|:** `0.1284`
- **Gate Selectivity Buckets (n / mean edge):** `50-59`: 0 (+0.0000) | `60-69`: 76 (+0.0862) | `70-79`: 120 (+0.1298) | `80+`: 163 (+0.2368)

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.345 | -0.075 | 0.01628 |
| `ints` | 23 | 0.176 | +0.160 | 0.01224 |
| `pass_att` | 23 | 2.847 | +0.510 | 0.02728 |
| `pass_comp` | 23 | 1.892 | +0.590 | 0.02386 |
| `pass_tds` | 23 | 0.347 | +0.110 | 0.00695 |
| `pass_yds` | 23 | 13.081 | +0.640 | 0.01601 |
| `rec_yds` | 134 | 6.306 | +0.710 | 0.02584 |
| `receptions` | 134 | 0.614 | -0.145 | 0.03089 |
| `rush_att` | 35 | 2.385 | -0.690 | 0.04116 |
| `rush_yds` | 65 | 7.15 | +2.190 | 0.03232 |

## 3. Two-Sided Player Props Evaluated (`543` matched, `279` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 4.75 | UNDER 20.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.11 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 7.94 | UNDER 19.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.67 | UNDER 1.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.76 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | rec_yds | 84.5 | 53.69 | UNDER 84.5 | 84/100 | 0.5u |
| `NO@CHI` | Alvin Kamara (8) | rush_yds | 6.5 | 20.04 | OVER 6.5 | 84/100 | 0.5u |
| `ARI@KC` | Trey McBride (10) | rec_yds | 49.5 | 85.44 | OVER 49.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | rush_yds | 71.5 | 45.65 | UNDER 71.5 | 84/100 | 0.5u |
| `BAL@CAR` | Justice Hill (10) | receptions | 2.5 | 1.44 | UNDER 2.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_att | 14.5 | 9.72 | UNDER 14.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 5.12 | UNDER 6.5 | 84/100 | 0.5u |
| `BAL@CAR` | Ja'Kobi Lane (5) | rec_yds | 35.5 | 19.94 | UNDER 35.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | receptions | 0.5 | 0.51 | UNDER 0.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.68 | UNDER 1.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 7.13 | UNDER 15.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | rush_att | 12.5 | 8.48 | UNDER 12.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | receptions | 3.5 | 2.11 | UNDER 3.5 | 84/100 | 0.5u |
| `ARI@KC` | Tyler Allgeier (10) | rush_yds | 28.5 | 52.03 | OVER 28.5 | 84/100 | 0.5u |
| `PIT@PHI` | Rico Dowdle (6) | receptions | 1.5 | 1.35 | UNDER 1.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | receptions | 2.5 | 1.4 | UNDER 2.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_att | 35.5 | 29.14 | UNDER 35.5 | 84/100 | 0.5u |
| `CIN@WAS` | Chig Okonkwo (7) | rec_yds | 43.5 | 29.82 | UNDER 43.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 2.28 | UNDER 3.5 | 84/100 | 0.5u |
| `TEN@DAL` | Cam Ward (9) | pass_comp | 22.5 | 18.76 | UNDER 22.5 | 84/100 | 0.5u |
