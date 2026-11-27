# Week 12 Friday Pre-Kickoff Overlay and Sealed Ticket Mint (2026-11-27)

Cadence v3.0, Friday 16:30 CT. Injury and weather overlay on the sealed Week 12
Sunday Early window, then one sealed ticket per sealed side call. No re-estimation
of tau, the cost matrix, team ratings, or the EPA dropoff table.

## Inputs and provenance

- Sealed writeup set: `data/packages/w12_sun_early_sealed_writeups_2026-11-27.json`
  (assembled from the sealed W12 sovereign master pack
  `data/engine/week12_2026_v59_thanksgiving_16games_5surface_master_pack.json`,
  generated 2026-11-25T15:44:58Z, kernel BK-466).
- Sealed slate: `apps/web/lib/slate/week12-sovereign-sealed-slate.json`,
  seal_digest `0cffe0d4...dfffef`.
- Injury overlay primary: ESPN public summary endpoint per game event (live
  game status designations). nflverse `injuries_2026.csv` refreshed and reported
  as a parity check.
- Weather: Open-Meteo hourly at kickoff for outdoor venues; flags only, no
  numeric points coefficient.

## Seal verification

`v25.verify_seal()` passed all six checks: sealed-center merkle
`23245bcbba04f147`, candidate parent seal hash match, tau 0.42 on the coach-mind
baseline, EPA dropoff table hash `9b8c701c...f00938`, QB_QUESTIONABLE dropoff
0.0947, tau rating 4.6607. `unchanged: true`.

## Slot result (SUN_EARLY, 2026-11-29 18:00Z, six games)

| Matchup | Sealed side | Conviction | Sealed decision | Overlay delta (pts) | Weather |
| :--- | :--- | :---: | :--- | :---: | :--- |
| NO@CIN | NO +10 | 54/100 | PASS | +0.012 | GUSTS, PRECIP |
| NYG@IND | IND +6.5 | 58/100 | PLAY | +0.000 | indoor |
| NYJ@MIA | MIA +3.5 | 57/100 | PASS | -0.009 | none |
| ATL@MIN | ATL +7 | 51/100 | PASS | +0.005 | indoor |
| TEN@JAX | TEN +14.5 | 54/100 | PASS | -0.000 | none |
| BAL@HOU | BAL +7 | 54/100 | PASS | -0.000 | indoor |

- 41 ESPN game-status designations applied across the 12 teams; 9 LT, 5 CB1 and
  3 EDGE1 designations fall outside the sealed EPA key space and carry zero
  engine weight (documented, not papered over).
- nflverse carried 0 game-status rows for these 12 teams at mint time (303 Week
  12 rows on file). All Sunday-team rows are blank at this hour, so ESPN
  supplied every designation used.
- Max absolute overlay effect 0.0121 points. The overlay is inert for this card;
  tickets are minted on the sealed calls unchanged.

## Tickets

12 tickets minted: 6 side, 6 total. 1 playable row, 11 withheld.

- `TICK-2026-W12-401873088-SIDE`: NYG@IND, IND +6.5, 58/100, PLAY.
- All five other sides: PASS below the Stage-5 conjunction floor, withheld.
- All six total tickets: withheld. The sealed W12 master pack carries no sealed
  total call (only market and projected totals), so no total side was invented.
  Totals are recorded as `NO_SEALED_TOTAL_CALL_IN_W12_V59_PACK` in the writeup
  provenance.
- No prop tickets: the pack carries projection-only prop markets with no priced
  two-sided lines for this slot.
- Ticket-set merkle `850f8b6e63513241351006cabb3b718cc660e216be1c8f046100336d37b4a5ef`.
- Writeup set sha256 `c6af5e36edaa3cf3ea76da9209bba987c0155289bc1fdba30207c55a658eb652`
  (LF bytes of the committed file, matching the report's `inputs.writeups_sha256`).
- Report sha256 `aac562868cc04f36b0e68cad6b7d17871dae1208790c345f47bd96da973c6dac`.

## Publication

None. These are internal sealed artifacts. The Class B conjunction gate (Stage 5)
was not run for this window, so nothing here is a public pick.

## Tool note fixed this run

`run_cadence_v30_sunday_overlay.py` hardcoded a Week 8 finding string ("163
Week-8 rows") into every report. It now measures the nflverse row and designation
counts for the actual week and slot, so a Week 12 artifact can no longer carry
Week 8 prose.