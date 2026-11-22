# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 45.24 / 41.0 | PASS (51/100, 0.0u) | PASS (50/100) | PASS (53/100) |
| `BAL@CAR` | 47.4 / 43.5 | CAR ML (86/100, 1.0u) | CAR ML (79/100) | CAR ML (72/100) |
| `CIN@WAS` | 51.47 / 55.0 | PASS (51/100, 0.0u) | PASS (50/100) | PASS (51/100) |
| `JAX@NYG` | 47.43 / 45.0 | NYG ML (67/100, 1.0u) | PASS (60/100) | PASS (58/100) |
| `LV@DEN` | 48.57 / 41.0 | LV ML (77/100, 1.0u) | LV ML (75/100) | LV ML (69/100) |
| `MIA@BUF` | 47.08 / 44.5 | PASS (57/100, 0.0u) | PASS (58/100) | PASS (57/100) |
| `MIN@SF` | 47.35 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 48.02 / 48.5 | PASS (58/100, 0.0u) | NO ML (62/100) | PASS (58/100) |
| `NYJ@LAC` | 41.02 / 41.5 | LAC ML (64/100, 0.5u) | LAC ML (63/100) | LAC ML (60/100) |
| `PIT@PHI` | 40.42 / 37.5 | PASS (54/100, 0.0u) | PASS (52/100) | PASS (50/100) |
| `TB@DET` | 45.31 / 47.5 | DET ML (66/100, 0.5u) | DET ML (63/100) | PASS (58/100) |
| `TEN@DAL` | 50.16 / 55.5 | DAL ML (79/100, 1.0u) | DAL ML (73/100) | DAL ML (67/100) |

## 2. Cycle 4 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `3.084` | Spread MAE `3.343` | 1H Total MAE `1.126` | 1Q Total MAE `1.865` | ML Brier vs Fair `0.0117`
- **Overall Prop Brier vs Fair:** `0.02706` | **Prop MAE vs Line:** `3.795` | **Mean |Prob Gap|:** `0.1292`

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.309 | -0.060 | 0.01405 |
| `ints` | 23 | 0.181 | +0.160 | 0.01215 |
| `pass_tds` | 23 | 0.352 | +0.130 | 0.00697 |
| `pass_yds` | 23 | 13.146 | -1.930 | 0.01662 |
| `rec_yds` | 134 | 6.346 | +0.275 | 0.0269 |
| `receptions` | 134 | 0.619 | -0.185 | 0.03207 |
| `rush_yds` | 65 | 7.488 | +1.740 | 0.04514 |

## 3. Two-Sided Player Props Evaluated (`462` matched, `239` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.09 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 7.94 | UNDER 19.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.66 | UNDER 1.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 6.74 | UNDER 20.5 | 84/100 | 0.5u |
| `ARI@KC` | Tyler Allgeier (10) | rush_yds | 28.5 | 55.07 | OVER 28.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | rec_yds | 84.5 | 52.7 | UNDER 84.5 | 84/100 | 0.5u |
| `NO@CHI` | Alvin Kamara (8) | rush_yds | 6.5 | 19.32 | OVER 6.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.76 | UNDER 2.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 35.35 | UNDER 55.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 5.05 | UNDER 6.5 | 84/100 | 0.5u |
| `ARI@KC` | Trey McBride (10) | rec_yds | 49.5 | 83.95 | OVER 49.5 | 84/100 | 0.5u |
| `BAL@CAR` | Justice Hill (10) | receptions | 2.5 | 1.41 | UNDER 2.5 | 84/100 | 0.5u |
| `BAL@CAR` | Ja'Kobi Lane (5) | rec_yds | 35.5 | 19.49 | UNDER 35.5 | 84/100 | 0.5u |
| `TEN@DAL` | Javonte Williams (10) | rush_yds | 77.5 | 56.48 | UNDER 77.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | receptions | 0.5 | 0.5 | UNDER 0.5 | 84/100 | 0.5u |
| `NO@CHI` | D'Andre Swift (9) | rush_yds | 64.5 | 45.43 | UNDER 64.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.65 | UNDER 1.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | rush_yds | 71.5 | 52.53 | UNDER 71.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 6.84 | UNDER 15.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | receptions | 3.5 | 2.05 | UNDER 3.5 | 84/100 | 0.5u |
| `CIN@WAS` | Chig Okonkwo (7) | rec_yds | 43.5 | 29.2 | UNDER 43.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 2.25 | UNDER 3.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | receptions | 2.5 | 1.38 | UNDER 2.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | receptions | 2.5 | 1.37 | UNDER 2.5 | 84/100 | 0.5u |
| `PIT@PHI` | Rico Dowdle (6) | rush_yds | 40.5 | 27.41 | UNDER 40.5 | 84/100 | 0.5u |
