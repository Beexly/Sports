# Prop edge scan — calibrated fair against the best available price

Joins the two new pieces: the nine-book prop feed for prices and the measured calibration for truth. Per player and
line it takes the cross-book de-vigged fair, corrects it for prop over-confidence, mirrors the correction onto the
other side so the pair still sums to one, then ranks every side whose **best available price** beats the corrected
fair.

## First run

385 sides clear a 10-point gate; 1,832 clear 5. Top of the board:

| edge | player | stat | line | side | book | price | fair |
|---|---|---|---|---|---|---|---|
| 16.4 % | Naji Marshall | 3-PT | 0.5 | under | BetRivers | +160 | 0.548 |
| 14.7 % | Keaton Wagler | 3-PT | 0.5 | under | BetMGM | +175 | 0.510 |
| 13.8 % | Devin Vassell | assists | 2.5 | under | BetMGM | +110 | 0.614 |
| 13.7 % | Dylan Harper | 3-PT | 0.5 | under | BetRivers | +155 | 0.529 |

## The bias the scan exposes

Every name at the top is an **under**. That is not a coincidence, it is the calibration talking: the market overprices
the middle and the favourite band, so correcting it lifts the under side of almost everything. The scan is therefore
measuring a systematic market bias, not a per-book softness, and it says so by returning a third of the board rather
than a dozen names.

Consequences to respect:

- **A 5-point gate is not selective here.** Use 10 points for a shortlist and treat anything under as background.
- **The corrected fair is not book-specific.** The same correction is applied to every book, so the ranking within the
  list still reflects price, but the *level* of edge is dominated by the correction.
- **Do not stack these against a raw-model edge** without re-deriving: both would carry the same under-lean and would
  double-count it.

## The test this needs next, and that the feed will support

Does the under lean actually cash? The feed carries no result field — but it **does** serve past dates (2026-11-25
returned 4 events, 63 players, 484 KB), so historical prices are retrievable and can be graded against box scores
afterwards. That is the loop: capture a past date, pull the player box score from ESPN, settle each side, score the
scan's hit rate per gate.

Until that runs, the list is a well-founded hypothesis, not a record.
