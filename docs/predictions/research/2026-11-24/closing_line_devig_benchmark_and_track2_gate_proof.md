# Real Closing-Line 5-Method De-Vig Benchmark & Track-2 Stage-5 Gate Proof (`Phase 99`)

- **OOS Games Evaluated (`2016-2026 W11`):** `2913` (`2912` exact closing moneylines, mean two-way vig `3.22%`)
- **Track Isolation (`BK-98`):** Track-1 pure model maintains `0.0%` bookmaker inputs; Track-2 anchors on de-vigged closing consensus + FWL-orthogonalized Layer-2 structural residuals (`AGENTS.md` Doctrine #4).

## 1. Five-Method Institutional De-Vig Scoreboard (`BK-301`)

| De-Vig Method | OOS Brier (`2,913`) | Log-Loss | Cox Slope | Cox Intercept | Murphy REL | Murphy RES |
|---|---:|---:|---:|---:|---:|---:|
| `multiplicative` | `0.210530` | `0.608518` | `1.0814` | `-0.0527` | `0.000506` | `0.036290` |
| `additive` | `0.210458` | `0.608257` | `1.0361` | `-0.0523` | `0.000546` | `0.036491` |
| `power` | `0.210453` | `0.608220` | `1.0118` | `-0.0521` | `0.000461` | `0.036387` |
| `shin` | `0.210458` | `0.608262` | `1.0370` | `-0.0523` | `0.000548` | `0.036487` |
| `goto_conversion` | `0.210454` | `0.608221` | `1.0093` | `-0.0521` | `0.000488` | `0.036319` |

## 2. Honest Closing-Line vs Track-1 & Track-2 Comparison (`BK-302`)

- **`Closing_Goto_Devig` Brier:** `0.210454`
- **`Track2_Closing_Plus_Orth_Layer2` Brier:** `0.210486`
- **`Track1_ZeroBook_V44` Brier (`0.0%` lines):** `0.216847`
- **90% Hansen-Lunde-Nason `MCS` Superior Set:** `['Track2_Closing_Plus_Orth_Layer2', 'Closing_Goto_Devig', 'Closing_Shin_Devig', 'Closing_Power_Devig']`
- **Cycle 15 Ranker Law (`BK-303`):** Calibrated probability Spearman `rho = +0.1983` vs raw divergence `rho = -0.0364`.
- **Stage-5 Hard Conjunction Gate (`BK-303`):** `295` `>12%` divergences quarantined (`PASS_MODEL_DIVERGENCE_AUDIT`), `53` heavy-juice (`<-175`) plays blocked, `max_plays_per_game = 0`, `max_plays_per_week = 0`, disciplined `PASS` rate `100.00%`.
- **Closing Total Benchmark (`BK-304`):** `RMSE = 13.21` pts, `MAE = 10.43` pts across `2900` games.
