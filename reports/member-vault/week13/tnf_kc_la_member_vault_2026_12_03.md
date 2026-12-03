# Member Vault Package -- Week 13 TNF (KC @ LA)

- **Generated UTC:** `2026-12-03T09:41:05Z`
- **Receipts Gate:** `HELD` (`receipts_held: true`, `social_post_count: 0`, `public_leak_check: PASS`)
- **Cycle Order:** `Usage -> Health -> Matchups -> Situations -> Venues/Weather -> Snap-by-Snap Simulation -> Calibration -> Books Last`

## 1. Two-Sided Main Markets (Shin De-Vig & Class B Gate)

| Market | Odds | Model P | Fair P | Edge | Decision | Reason |
|---|---|---|---|---|---|---|
| Spread KC -1.5 | -108 / -111 | 0.8022 | 0.4966 | +0.3056 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Spread LA +1.5 | -111 / -108 | 0.1978 | 0.5034 | -0.3056 | `PASS` | BELOW_EDGE_GATE (-0.3056 < 0.035) |
| Total OVER 42.5 | -118 / -102 | 0.6346 | 0.5182 | +0.1164 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Total UNDER 42.5 | -102 / -118 | 0.3654 | 0.4818 | -0.1164 | `PASS` | BELOW_EDGE_GATE (-0.1164 < 0.035) |
| Moneyline KC | -120 / 102 | 0.8367 | 0.5252 | +0.3115 | `PLAY` | CLEARED_STAGE5_CONJUNCTION_GATE |
| Moneyline LA | 102 / -120 | 0.1633 | 0.4748 | -0.3115 | `PASS` | BELOW_EDGE_GATE (-0.3115 < 0.035) |

## 2. Game & Player Simulation Summary (Entropic PBP Vectors)

- **KC Score:** mean `29.817`, median `30.8` (q10..q90 `16.9..41.7`)
- **LA Score:** mean `17.317`, median `16.9` (q10..q90 `6.95..27.8`)
- **Combined Total:** mean `47.135`, median `47.7`
- **360-Market Prop Audit:** scanned `1935` items across `77` markets; `0` two-sided priced, `1935` flagged `ONE_SIDED_OR_UNPRICED_PASS_ONLY`.
