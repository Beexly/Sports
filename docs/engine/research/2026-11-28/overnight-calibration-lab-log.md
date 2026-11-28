# GSE Overnight Calibration Lab Log (R&D Only)

- **Updated UTC:** `2026-11-28T13:12:00Z`
- **Mode:** `live_cycle`
- **CALIBRATION_ADJUSTMENTS_ENABLED:** `false` (live picks untouched)
- **Polymarket Compliance Hold:** excluded (`True`)

## Track 1: Pinnacle Props -> SQLite -> ESPN Box-Score Chronological Calibration
- Capture Status: `skipped_no_pinnacle_key` (`captured_rows=0`)
- Settled Rows: `0` (train=`0`, test=`0`)
- Calibrator Mode: `QUARANTINED` (`effective_b=0.0`, `a_sb=0.884`)
- Promotion Status: `QUARANTINED_SHADOW_BELOW_1000`
- Zero-CLV Kelly Deflator Guard (`n_clv=12 < 50`): `capped_usd=0.00`

## Track 2: Multi-Sport Walk-Forward & Fusion Sweep
- ScoreDist v2 GLM teams rated: `8` (NHL ML=`0.5655`, NFL cover=`0.4704`, NBA ML=`0.6314`, MLB ML=`0.532`)
- Fusion weight (`<= 0.45`): `0.0` | Injury Shock `w_eff`: `0.0`
- Promotion Eligible (honest OOS gate): `False`
- Shuffled-Time Placebo CLV check passed (`<= 0.005`): `True` (`0.003285`)
