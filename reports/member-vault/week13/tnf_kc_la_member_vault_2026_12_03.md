# Member Vault Package -- Week 13 TNF (KC @ LA) Upgraded 360 Edition

- **Generated UTC:** `2026-12-03T23:37:13Z`
- **Receipts Gate:** `RELEASED` (`receipts_held: false`, `public_leak_check: PASS`)
- **Cycle Order:** `Week-12 Parquets -> Live ESPN/IR + NGS + TS MCP Router -> Snap-by-Snap Sim -> 10k Conserved Vectors -> DK Nash 360 + ActionNetwork Splits -> Correlated Portfolio Kelly`

## 1. Two-Sided Main Markets (Shin De-Vig & Class B Gate)

| Market | Odds | Model P | Fair P | Edge | Decision | Reason |
|---|---|---|---|---|---|---|
| Spread KC -1.5 | 106 / -127 | 0.5429 | 0.4630 | +0.0799 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Spread LA +1.5 | -127 / 106 | 0.4571 | 0.5370 | -0.0799 | `PASS` | BELOW_EDGE_GATE (-0.0799 < 0.035) |
| Total OVER 43.5 | -102 / -117 | 0.4612 | 0.4829 | -0.0217 | `PASS` | BELOW_EDGE_GATE (-0.0217 < 0.035) |
| Total UNDER 43.5 | -117 / -102 | 0.5388 | 0.5171 | +0.0217 | `PASS` | BELOW_EDGE_GATE (+0.0217 < 0.035) |
| Moneyline KC | -108 / -110 | 0.5985 | 0.4977 | +0.1008 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Moneyline LA | -110 / -108 | 0.4015 | 0.5023 | -0.1008 | `PASS` | BELOW_EDGE_GATE (-0.1008 < 0.035) |

## 2. Game & Player Simulation Summary (Conserved PBP Vectors)

- **KC Score:** mean `22.516`, median `20.85` (q10..q90 `9.95..34.75`)
- **LA Score:** mean `19.353`, median `19.9` (q10..q90 `6.95..30.8`)
- **Combined Total:** mean `41.869`, median `41.7`
- **360-Market Prop Audit:** `363` live two-sided DK Nash markets fetched; `292` priced on conserved vectors; `171` cleared strict Class B gate.

## 3. Top 360 Two-Sided Plays & Correlated Portfolio Kelly Units

| Category | Market | Pick | Odds | Conf | Floor/Med/Ceil | Edge | EV | Corr Units |
|---|---|---|---|---|---|---|---|---|
| Halves | LA Rams to Score in Both Halves | No | +600 | 21/100 | 0.0/1.0/1.0 | +0.0899 | +47.90pct | - |
| Quarters | Any Quarter to End Scoreless | Yes | +295 | 36/100 | 0.0/0.0/1.0 | +0.1410 | +43.30pct | - |
| Receiving Props | Max Klare Receptions O/U | Under 0.5 | +167 | 53/100 | 0.0/0.2/1.1 | +0.1800 | +40.44pct | 1.50u |
| Receiving Props | CJ Daniels Receptions O/U | Under 0.5 | +176 | 48/100 | 0.0/0.4/1.6 | +0.1419 | +31.24pct | 1.50u |
| Receiving Props | Xavier Worthy Receiving Yards O/U | Over 17.5 | -111 | 68/100 | 15.4/31.8/57.8 | +0.1800 | +28.84pct | 1.50u |
| Rushing Props | Patrick Mahomes Rushing Yards O/U | Under 10.5 | -109 | 67/100 | 0.0/4.0/15.0 | +0.1782 | +28.77pct | 1.50u |
| Receiving Props | Tutu Atwell Receiving Yards O/U | Over 7.5 | -112 | 68/100 | 15.0/33.1/63.1 | +0.1800 | +28.71pct | - |
| H2H Player Props | CJ Daniels v Xavier Worthy - Receiving Yards Spread | Xavier Worthy -6.5 | -109 | 67/100 | -1.2/18.6/45.1 | +0.1800 | +28.69pct | - |
| Receiving Props | Kyren Williams Receiving Yards O/U | Over 20.5 | -113 | 68/100 | 17.7/37.3/68.0 | +0.1800 | +28.60pct | - |
| Player Props | Blake Corum Fantasy Points O/U | Under 15.5 | -105 | 66/100 | 6.1/9.9/16.9 | +0.1800 | +28.53pct | - |
| Receiving Props | Cyrus Allen Receiving Yards O/U | Under 12.5 | -114 | 68/100 | 0.7/5.0/17.3 | +0.1800 | +28.48pct | - |
| Receiving Props | CJ Daniels Longest Reception O/U | Under 8.5 | -110 | 67/100 | 0.0/0.0/13.5 | +0.1800 | +28.15pct | - |
| Receiving Props | Max Klare Receiving Yards O/U | Under 8.5 | -114 | 68/100 | 0.1/2.2/13.4 | +0.1777 | +28.05pct | - |
| Receiving Props | Max Klare Longest Reception O/U | Under 7.5 | -111 | 67/100 | 0.0/0.0/5.3 | +0.1800 | +28.02pct | - |
| H2H Player Props | Matthew Stafford & Patrick Mahomes - Rushing Yards Total | Under 12.5 | -108 | 66/100 | 0.0/5.0/17.0 | +0.1735 | +27.78pct | - |

- **Portfolio Kelly Summary:** Total Exposure `8.0u` (vs `19.5u` naive), Expected Profit `+4.974u`, Expected ROI `62.18pct`, Profitable Night Prob `0.928`, 5pct VaR `-1.10u`.

## 4. Correlated SGP Copula Benchmarks

| SGP Script | 10k Joint P | D-Vine Joint P | Corr Lift | Fair Odds | Min Bettable Odds |
|---|---|---|---|---|---|
| Chiefs Control + Kelce Chain-Mover Script | 0.2593 | 0.2500 | 1.52x | +291 | +326 |
| Rams Underdog Script + Corum Ground Control + Under | 0.1195 | 0.1320 | 1.43x | +707 | +792 |
| Trench Warfare Under Script (Myles Garrett Pressure + Low 1H) | 0.1915 | 0.2105 | 1.45x | +405 | +454 |
