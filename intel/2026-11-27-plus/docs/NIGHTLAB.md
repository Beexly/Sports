# Nightlab — capture, settle, refit

Started 2026-11-28 03:11 UTC, freeze 11:11 UTC, cycles so far **1**.

Every cycle: Pinnacle player props (sharp fair, real limits) -> timestamped snapshot -> ESPN box-score settlement -> refit of `p_cal = sigmoid(a + b*logit(p_fair))`.

Nothing here is a pick. It is the sample the calibrator needs, growing.

## Last cycle

- capture rc=0   Jordan Eberle Total Points 4.5 over @-361 fair 0.75044 limit 3000
- snapshot 2456 rows this snap, 2308 total, 4 fixture dates
- settle rc=0   no stat map (not graded): Total Interceptions x75, Total Rush Attempts x50, Total Pass Attempts x25
- fit nhl: POOLED NHL  a=-0.068 b=0.805  brier 0.2458->0.2465  ece 0.0376->0.0321  (n_test=213)
- fit nba: POOLED NBA  a=+0.101 b=2.876  brier 0.2279->0.2146  ece 0.0863->0.1160  (n_test=40)
- fit nfl: nothing joined yet - run prop_settle.py first

## Cumulative

- snapshots: 2308 price rows, 0 settled

See `calibration_log.csv` for the per-cycle series.
