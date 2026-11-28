# GSE Overnight Calibration Lab Log (R&D Only)

- **Updated UTC:** `2026-11-28T13:36:25Z`
- **Mode:** `live_cycle`
- **CALIBRATION_ADJUSTMENTS_ENABLED:** `false` (live picks untouched)
- **Polymarket Compliance Hold:** excluded (`True`)

## Track 1: Sportsbook Two-Way Props + Pinnacle Snapshots + Decoupled Kalshi Holdout
- Capture Status: `skipped_no_pinnacle_key+on_disk_verified_datasets` (`captured_rows=2876`, `pin_props_ingested=2876`)
- Sportsbook Two-Way Settled Rows: `6885` (train=`4819`, test=`2066`)
- Calibrator Mode: `FULL_LOGIT_TEMP_INTERCEPT` (`a_sb=0.924944`, `effective_b=-0.07974`)
- Promotion Status (`train_n >= 1000` + OOS Brier/LogLoss gate): `SHADOW_HOLD_OOS_NON_IMPROVEMENT` (`oos_strictly_improved=False`)
- Kalshi Decoupled Holdout (`KALSHI_BINARY`, train-fitted): `total=1200`, `priced_settled=573` (`a=1.0`, `b=-0.522336`, `brier_before=0.00221`, `brier_after=0.001004`)
- Settled CLV Kelly Deflator (`settled_clv=0 < 50`): `clv_deflator=0.00`, `capped_usd=0.00` (zero fake CLV floor)

## Track 2: 32-Team NFL GLM + 5-Sport Per-League Walk-Forward Calibration & Fusion
- ScoreDist v2 NFL GLM teams rated: `32` from `448` causal completed NFL games (NHL ML=`0.565`, NFL cover=`0.417`, NBA ML=`0.6314`, MLB ML=`0.532`)
- Multi-Sport Per-League Calibration & Causal Moneyline-Only Elo Fusion (`Rule 114`, `total=6504`, `uses_vigged_implied=False`): NBA: n=1706 (a=0.93769, b=-0.01631, fus_w=0.1321, promo=False), NCAAB: n=690 (a=0.97138, b=0.0, fus_w=0.0, promo=False), NCAAF: n=2034 (a=0.29993, b=-0.00098, fus_w=0.45, promo=True), NFL: n=432 (a=0.71045, b=0.0, fus_w=0.0, promo=False), NHL: n=1642 (a=0.55765, b=0.00191, fus_w=0.45, promo=True)
- Settled Period Trajectories (`period_train.jsonl`, sorted by `close_ts`=`True`): `n=6491` (`brier_before=0.163764`, `brier_after=0.16269`)
- CLV Table (`clv.csv`): `total_rows=192` (`settled=0`, `open=192`, `clv_deflator=0.00`)
- Injury Shock `w_eff`: `0.0`
- Pre-Game Open->Close Zero-Demeaned Placebo CLV (`Pinnacle OOS n=2034`, `NFL n=296`): `passed=True` (`abs_mean=1.6e-05`, `std=0.000813`, `nfl_passed=True`, `zero_demeaning=True`)
