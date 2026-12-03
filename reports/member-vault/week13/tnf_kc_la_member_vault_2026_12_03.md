# Member Vault Package -- Week 13 TNF (KC @ LA)

- **Generated UTC:** `2026-12-03T20:49:40Z`
- **Receipts Gate:** `RELEASED` (`receipts_held: false`, `public_leak_check: PASS`)
- **Cycle Order:** `Usage -> Health -> Matchups -> Situations -> Venues/Weather -> Snap-by-Snap Simulation -> Calibration -> Books Last`

## 1. Two-Sided Main Markets (Shin De-Vig & Class B Gate)

| Market | Odds | Model P | Fair P | Edge | Decision | Reason |
|---|---|---|---|---|---|---|
| Spread KC -1.5 | 101 / -121 | 0.5363 | 0.4750 | +0.0613 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Spread LA +1.5 | -121 / 101 | 0.4637 | 0.5250 | -0.0613 | `PASS` | BELOW_EDGE_GATE (-0.0613 < 0.035) |
| Total OVER 43.5 | -107 / -112 | 0.5437 | 0.4943 | +0.0494 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Total UNDER 43.5 | -112 / -107 | 0.4563 | 0.5057 | -0.0494 | `PASS` | BELOW_EDGE_GATE (-0.0494 < 0.035) |
| Moneyline KC | -113 / -105 | 0.5945 | 0.5092 | +0.0853 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Moneyline LA | -105 / -113 | 0.4055 | 0.4908 | -0.0853 | `PASS` | BELOW_EDGE_GATE (-0.0853 < 0.035) |

## 2. Game & Player Simulation Summary (Entropic PBP Vectors)

- **KC Score:** mean `23.716`, median `23.85` (q10..q90 `12.95..34.75`)
- **LA Score:** mean `20.638`, median `20.85` (q10..q90 `9.95..30.8`)
- **Combined Total:** mean `44.353`, median `44.7`
- **360-Market Prop Audit:** scanned `1977` items across `77` markets; `0` two-sided priced, `1977` flagged `ONE_SIDED_OR_UNPRICED_PASS_ONLY`.
