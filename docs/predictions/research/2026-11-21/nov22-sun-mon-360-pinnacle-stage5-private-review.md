# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review

> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.

## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia
| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |
|---|---:|---|---|---|
| `ARI@KC` | 45.78 / 41.0 | KC ML (71/100, 1.0u) | KC ML (83/100) | KC ML (88/100) |
| `BAL@CAR` | 47.34 / 43.5 | CAR ML (88/100, 1.0u) | CAR ML (86/100) | CAR ML (77/100) |
| `CIN@WAS` | 51.47 / 55.0 | CIN ML (88/100, 1.0u) | CIN ML (88/100) | CIN ML (88/100) |
| `JAX@NYG` | 47.48 / 46.5 | JAX ML (88/100, 1.0u) | JAX ML (88/100) | JAX ML (88/100) |
| `LV@DEN` | 48.54 / 41.0 | PASS (60/100, 0.0u) | PASS (58/100) | PASS (56/100) |
| `MIA@BUF` | 47.45 / 44.5 | BUF ML (70/100, 1.0u) | BUF ML (81/100) | BUF ML (86/100) |
| `MIN@SF` | 47.35 / 46.0 | SF ML (88/100, 1.0u) | SF ML (88/100) | SF ML (88/100) |
| `NO@CHI` | 48.02 / 48.5 | CHI ML (74/100, 1.0u) | CHI ML (71/100) | CHI ML (70/100) |
| `NYJ@LAC` | 41.02 / 41.5 | NYJ ML (66/100, 0.5u) | NYJ ML (61/100) | PASS (58/100) |
| `PIT@PHI` | 40.6 / 37.5 | PIT ML (88/100, 1.0u) | PIT ML (88/100) | PIT ML (88/100) |
| `TB@DET` | 45.3 / 47.5 | DET ML (81/100, 1.0u) | DET ML (76/100) | DET ML (71/100) |
| `TEN@DAL` | 50.23 / 55.5 | DAL ML (88/100, 1.0u) | DAL ML (88/100) | DAL ML (85/100) |

## 2. Cycle 4 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)
- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `3.042` | Spread MAE `5.492` | 1H Total MAE `1.127` | 1Q Total MAE `1.882` | ML Brier vs Fair `0.03022`
- **Overall Prop Brier vs Fair:** `0.02711` | **Prop MAE vs Line:** `3.853` | **Mean |Prob Gap|:** `0.1295`

| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |
|---|---:|---:|---:|---:|
| `anytime_td` | 60 | 0.336 | +0.010 | 0.0149 |
| `ints` | 23 | 0.182 | +0.160 | 0.01214 |
| `pass_tds` | 23 | 0.49 | +0.180 | 0.01322 |
| `pass_yds` | 23 | 13.04 | -2.060 | 0.01665 |
| `rec_yds` | 134 | 6.353 | +0.275 | 0.0271 |
| `receptions` | 134 | 0.619 | -0.185 | 0.03211 |
| `rush_yds` | 65 | 7.848 | +3.040 | 0.04197 |

## 3. Two-Sided Player Props Evaluated (`462` matched, `243` qualified `gp >= 3`, non-Q)
| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |
|---|---|---|---:|---:|---|---|---|
| `ARI@KC` | Tyler Allgeier (10) | rush_yds | 28.5 | 61.9 | OVER 28.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ollie Gordon II (8) | receptions | 2.5 | 1.08 | UNDER 2.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | rec_yds | 19.5 | 7.91 | UNDER 19.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | receptions | 1.5 | 0.66 | UNDER 1.5 | 84/100 | 0.5u |
| `NO@CHI` | Alvin Kamara (8) | rush_yds | 6.5 | 21.83 | OVER 6.5 | 84/100 | 0.5u |
| `MIA@BUF` | Ray Davis (7) | rush_yds | 20.5 | 7.56 | UNDER 20.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | rec_yds | 84.5 | 52.6 | UNDER 84.5 | 84/100 | 0.5u |
| `MIN@SF` | Jauan Jennings (6) | receptions | 2.5 | 0.76 | UNDER 2.5 | 84/100 | 0.5u |
| `ARI@KC` | Trey McBride (10) | rec_yds | 49.5 | 83.67 | OVER 49.5 | 84/100 | 0.5u |
| `MIN@SF` | Justin Jefferson (8) | receptions | 6.5 | 5.04 | UNDER 6.5 | 84/100 | 0.5u |
| `BAL@CAR` | Justice Hill (10) | receptions | 2.5 | 1.42 | UNDER 2.5 | 84/100 | 0.5u |
| `BAL@CAR` | Ja'Kobi Lane (5) | rec_yds | 35.5 | 19.41 | UNDER 35.5 | 84/100 | 0.5u |
| `MIN@SF` | Jordan Mason (5) | receptions | 0.5 | 0.51 | UNDER 0.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | receptions | 1.5 | 0.64 | UNDER 1.5 | 84/100 | 0.5u |
| `LV@DEN` | J.K. Dobbins (9) | rush_yds | 24.5 | 42.01 | OVER 24.5 | 84/100 | 0.5u |
| `ARI@KC` | Simi Fehoko (3) | rec_yds | 15.5 | 6.81 | UNDER 15.5 | 84/100 | 0.5u |
| `LV@DEN` | Jonah Coleman (4) | receptions | 3.5 | 2.06 | UNDER 3.5 | 84/100 | 0.5u |
| `JAX@NYG` | Devin Singletary (6) | rush_yds | 10.5 | 22.09 | OVER 10.5 | 84/100 | 0.5u |
| `CIN@WAS` | Chig Okonkwo (7) | rec_yds | 43.5 | 29.2 | UNDER 43.5 | 84/100 | 0.5u |
| `MIN@SF` | Aaron Jones (9) | rush_yds | 29.5 | 47.44 | OVER 29.5 | 84/100 | 0.5u |
| `ARI@KC` | Emmett Johnson (9) | receptions | 3.5 | 2.26 | UNDER 3.5 | 84/100 | 0.5u |
| `PIT@PHI` | Saquon Barkley (7) | rush_yds | 55.5 | 39.76 | UNDER 55.5 | 84/100 | 0.5u |
| `TEN@DAL` | Tony Pollard (9) | rush_yds | 70.5 | 92.64 | OVER 70.5 | 84/100 | 0.5u |
| `TEN@DAL` | Brevyn Spann-Ford (9) | receptions | 2.5 | 1.38 | UNDER 2.5 | 84/100 | 0.5u |
| `NO@CHI` | Travis Etienne Jr. (4) | receptions | 2.5 | 1.38 | UNDER 2.5 | 84/100 | 0.5u |
