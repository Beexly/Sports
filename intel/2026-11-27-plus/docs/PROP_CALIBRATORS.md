# Two calibrators, and the bug from mixing them

The prop calibration was fitted on Kalshi binary YES/NO milestone contracts. The scan then applied it to **nine-book
two-way over/under prices**. Those are not the same instrument, and carrying the intercept across is a real bug.

## The proof, in counts

On 16,948 two-way book levels:

| calibrator | gate 5 % | gate 10 % |
|---|---|---|
| Kalshi pair (a 0.792, b −0.461) | 1,832 sides, **1,748 of them unders** | 385, all unders |
| temperature only (a 0.792, b 0) | 114 sides, **113 of them overs** | 0 |
| raw | 6 sides | 0 |

**Zero overlap between the two regimes.** The Kalshi intercept shifted every over down 9–14 points and mirrored that
onto every under, so the "385 unders" were largely manufactured — the market's own fair level on book props sits at
0.468, not 0.50.

Temperature-only cannot do that: `sigmoid(a·logit(1−p)) = 1 − sigmoid(a·logit(p))`, so over and under stay exactly
1.0 with no mirroring hack and no phantom side.

## The rule

- **Kalshi YES/NO** (binary milestones, retail-YES-heavy): keep a 0.792, b −0.461.
- **Two-way book over/under**: b = 0, temperature only — and **default to raw until real box-score settlements
  exist**, because a temperature of 0.792 that has never been fitted on this instrument is a hypothesis, not a
  calibration.
- A non-zero `b_book` requires ≥ 1,000 date-split out-of-sample props graded against actual box scores.

`prop_price.py --preset {kalshi,book,raw}` and `props_scan.py --calibrator {raw,book,kalshi}` make the choice explicit
rather than ambient. Default is `raw`.

## What the two modes look like

0.62 corrects to **0.596** under `book` and to **0.482** under `kalshi` — a 2.4-point versus a 13.8-point cut. The
current edge list under `book` tops out with an *over* (Taylor Raddysh points 0.5, +270, BetRivers), the inverse of the
all-under list the mixed calibrator produced.

## Still true from the earlier work

The Kalshi fit itself stands: ECE 0.0557 → 0.0299 on a date split, isotonic worse than raw, slope under 1. What was
wrong was the transplant, not the fit.

## Next

Grade today's book props against box scores, then fit `b_book` properly and stop defaulting to raw. Until that runs,
every edge in the scan is provisional and the doc says so.
