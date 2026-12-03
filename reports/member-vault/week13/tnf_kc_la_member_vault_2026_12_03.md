# Member Vault Package -- Week 13 TNF (KC @ LA) Upgraded 360 Edition

- **Generated UTC:** `2026-12-03T22:43:02Z`
- **Receipts Gate:** `RELEASED` (`receipts_held: false`, `public_leak_check: PASS`)
- **Cycle Order:** `Week-12 Parquets -> Live ESPN/IR + NGS + TS MCP Router -> Snap-by-Snap Sim -> 10k Conserved Vectors -> DK Nash 360 + ActionNetwork Splits -> Correlated Portfolio Kelly`

## 1. Two-Sided Main Markets (Shin De-Vig & Class B Gate)

| Market | Odds | Model P | Fair P | Edge | Decision | Reason |
|---|---|---|---|---|---|---|
| Spread KC -1.5 | 101 / -121 | 0.5436 | 0.4750 | +0.0686 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Spread LA +1.5 | -121 / 101 | 0.4564 | 0.5250 | -0.0686 | `PASS` | BELOW_EDGE_GATE (-0.0686 < 0.035) |
| Total OVER 43.5 | -107 / -112 | 0.2680 | 0.4943 | -0.2263 | `PASS` | BELOW_EDGE_GATE (-0.2263 < 0.035) |
| Total UNDER 43.5 | -112 / -107 | 0.7320 | 0.5057 | +0.2263 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Moneyline KC | -113 / -105 | 0.6030 | 0.5092 | +0.0938 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Moneyline LA | -105 / -113 | 0.3970 | 0.4908 | -0.0938 | `PASS` | BELOW_EDGE_GATE (-0.0938 < 0.035) |

## 2. Game & Player Simulation Summary (Conserved PBP Vectors)

- **KC Score:** mean `19.546`, median `19.9` (q10..q90 `6.95..30.8`)
- **LA Score:** mean `16.282`, median `16.9` (q10..q90 `6.95..27.8`)
- **Combined Total:** mean `35.827`, median `34.75`
- **360-Market Prop Audit:** `363` live two-sided DK Nash markets fetched; `200` priced on conserved vectors; `154` cleared strict Class B gate.

## 3. Top 360 Two-Sided Plays & Correlated Portfolio Kelly Units

| Category | Market | Pick | Odds | Conf | Floor/Med/Ceil | Edge | EV | Corr Units |
|---|---|---|---|---|---|---|---|---|
| Game Props | Both Teams to Score 10+ Points | No | +544 | 33/100 | 0.0/1.0/1.0 | +0.2000 | +110.06pct | - |
| Game Props | Both Teams to Score 15+ Points | No | +145 | 58/100 | 0.0/0.0/1.0 | +0.2000 | +41.83pct | - |
| Receiving Props | Colby Parkinson Receptions O/U | Under 2.5 | +122 | 62/100 | 0.5/1.5/3.2 | +0.2000 | +37.93pct | 3.00u |
| Receiving Props | CJ Daniels Receptions O/U | Under 0.5 | +175 | 50/100 | 0.0/0.4/1.6 | +0.1625 | +36.87pct | 0.23u |
| Receiving Props | Tyler Higbee Receptions O/U | Over 3.5 | +110 | 65/100 | 2.7/4.8/7.8 | +0.2000 | +35.75pct | 3.00u |
| Game Props | Total Touchdowns | Under 4.5 | +105 | 66/100 | 2.0/3.0/5.0 | +0.2000 | +34.62pct | - |
| Rushing Props | Blake Corum Rushing Attempts O/U | Under 15.5 | +102 | 66/100 | 7.5/11.6/17.0 | +0.2000 | +34.31pct | 3.00u |
| Halves | Total 1st Half | Under 20.5 | -108 | 69/100 | 10.1/16.9/25.0 | +0.1979 | +33.75pct | - |
| Receiving Props | Tyler Higbee Receiving Yards O/U | Over 30.5 | -109 | 69/100 | 22.9/44.4/75.7 | +0.2000 | +32.94pct | - |
| Receiving Props | Cyrus Allen Receiving Yards O/U | Under 12.5 | -110 | 70/100 | 0.6/4.6/15.6 | +0.2000 | +32.79pct | - |
| Receiving Props | Kyren Williams Receiving Yards O/U | Over 22.5 | -109 | 69/100 | 17.4/36.3/65.1 | +0.2000 | +32.73pct | - |
| Rushing Props | Patrick Mahomes Rushing Yards O/U | Under 10.5 | -112 | 70/100 | 0.0/4.0/14.0 | +0.2000 | +32.71pct | 0.77u |
| Receiving Props | Noah Gray Receptions O/U | Under 1.5 | -107 | 69/100 | 0.2/0.9/2.2 | +0.1987 | +32.61pct | - |
| Receiving Props | Colby Parkinson Receiving Yards O/U | Under 22.5 | -110 | 69/100 | 3.9/12.9/31.2 | +0.2000 | +32.58pct | - |
| Rushing Props | Blake Corum Rushing Yards O/U | Under 70.5 | -112 | 70/100 | 26.5/45.0/71.0 | +0.2000 | +32.50pct | - |

- **Portfolio Kelly Summary:** Total Exposure `10.0u` (vs `41.293u` naive), Expected Profit `+6.725u`, Expected ROI `67.25pct`, Profitable Night Prob `0.905`, 5pct VaR `-1.88u`.

## 4. Correlated SGP Copula Benchmarks

| SGP Script | 10k Joint P | D-Vine Joint P | Corr Lift | Fair Odds | Min Bettable Odds |
|---|---|---|---|---|---|
| Chiefs Control + Kelce Chain-Mover Script | 0.1892 | 0.1755 | 1.83x | +442 | +495 |
| Rams Underdog Script + Corum Ground Control + Under | 0.0568 | 0.0645 | 1.64x | +1580 | +1770 |
| Trench Warfare Under Script (Myles Garrett Pressure + Low 1H) | 0.3580 | 0.3710 | 1.41x | +176 | +197 |
