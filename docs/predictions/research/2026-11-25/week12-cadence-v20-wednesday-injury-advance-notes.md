# Cadence v2.0 - Wednesday 17:00 CT Injury Advance (Week 12, 2026-11-25)

Run: `scripts/ops/run_cadence_v20_wednesday_injury_advance.py --week 12`
Artifact: `cadence_v20_wednesday_injury_advance_w12.json`

## Inputs

| Input | Source | Captured |
|---|---|---|
| ESPN designations | `data/engine/espn_nfl_injuries_2026-11-25.json` | 2026-11-25T23:09:04Z (17:09 CT) |
| ESPN slate | `data/engine/week12_slate_espn_2026-11-25.json` | 16 games, matches Stage 0 exactly |
| nflverse corroboration | `data/nflverse/injuries_2026.csv` | refreshed to official release, 104 W12 rows |
| Prior snapshot | `injuries_2026.csv.bak-pre-w12-wed-20261125` | 0 W12 rows (none existed) |
| Stage 0 truth | `data/nflverse/stage0_truth_s2026_w12.json` | as_of 2026-11-25, age 0 days, 85 exclusions |

## Seal identity (unchanged)

- tau = 0.42
- coach mind canonical digest = 354b4c132e200657fa2bfb9f3235680a249d8a7d28cf3fb64cdd65c165022599
- sealed center merkle = 23245bcbba04f1470c5b0f60b83358c6af44c2b20c70e244d8b7a1a0eb686e8b
- cost matrix C not refit (`refit: false`), EPA dropoff table sha unchanged

All seven invariants hold: sealed center merkle, coach mind digest, tau
byte-identity, EPA table hash, seal checks 6 of 6, no cost-matrix refit, no
practice status promoted to a game designation.

## Advance

16 of 16 games advanced, 0 carried unchanged, 33.6384 points-equivalent moved.
Largest net shift 1.62 points.

| Matchup | Slot | Net margin | Total |
|---|---|---|---|
| Green Bay @ LA Rams | TNF | +1.62 | +2.34 |
| Washington @ Arizona | SUN_EARLY | -1.52 | +2.60 |
| Philadelphia @ Dallas | TNF | -1.44 | +1.44 |
| Tennessee @ Jacksonville | SUN_EARLY | -1.08 | +1.80 |
| NY Giants @ Indianapolis | SUN_EARLY | -0.90 | +1.98 |
| Las Vegas @ Cleveland | SNF | -0.90 | +1.98 |

163 designating statuses league-wide (138 Questionable, 22 Out, 3 Doubtful).
12 blocked by Stage 0 exclusion, 60 rows with no sealed role slot.

## Findings and fixes

1. `window_slot()` only mapped Thursday to TNF. The Thanksgiving-eve Wednesday
   19:00 CT kickoff (GB@LAR, tonight) fell through to SUN_LATE. Fixed to map
   Wednesday and Thursday to TNF.
2. Stage 0 exclusion block hardcoded `week == 11`, so Week 12 reported
   `publishable: false` on that sub-block. Now compares against the run's week.
3. `report_status_populated` was hardcoded `False` and the corroboration note
   hardcoded "week-11". Both now measured/derived from the run's week.
4. `docs/predictions/research/2026-11-24/cadence_tick_...w12.json` is named for
   Week 12 but contains eight Week-11 matchups (BAL@BUF, TEN@CIN, ...) and has
   no week field. Zero Week-12 overlap, so the advance fell back to the Stage 0
   slate (16/16 overlap). That baseline file should not be trusted as a W12 lock.

## Open gap

No pre-Wednesday Week-12 designation snapshot exists (nflverse publishes
practice participation first; the local CSV previously stopped mid-Week-11).
Every game therefore reports `advanced` rather than `carried unchanged`. The
DNP-to-Out stress scenario is built for 10 teams but stays
`SCENARIO_ONLY / do_not_publish`.