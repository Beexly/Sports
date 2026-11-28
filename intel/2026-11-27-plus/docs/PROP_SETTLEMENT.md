# Props graded against reality — the first fitted calibrator

The prop stack had a hole: every price was captured, none was ever joined to what the player actually did. So the
calibrator was borrowed (a slope from Kalshi binary markets, an intercept from an instrument with a different base
rate) and the "calibrated" edge was a hypothesis wearing a number's clothes. That hole is now closed, and the first fit
on real settlements says the market is **close to honest** — which is itself the useful finding.

## What was built

`prop_settle.py` walks ESPN box scores for every date we priced, computes the stat, and writes `prop_settled`:

| league | graded rows | joined levels | dates |
|---|---|---|---|
| NHL | 1,807 | 707 | 1 (2026-11-27) |
| NBA | 218 | 133 | 1 (2026-11-25) |

`prop_fit.py` then fits `p_cal = sigmoid(a + b·logit(p_fair))` on a 70/30 date-ordered split and prints the Brier and
ECE **before and after** — no best-of table, the honest comparison.

## The fits

| league | a | b | Brier | ECE | n test |
|---|---|---|---|---|---|
| NHL pooled | −0.068 | **0.805** | 0.2458 → 0.2465 | 0.0376 → **0.0321** | 213 |
| NBA pooled | +0.101 | 2.876 | 0.2279 → 0.2146 | 0.0863 → 0.1160 | 40 |

Per NHL stat, same split: Shots on Goal b = 1.183 (n 243), Points b = 0.803 (n 226), Assists b = 0.876 (n 195).

## How to read this — and how not to

- **NHL b ≈ 0.80** says the market's own fair price is mildly over-confident, which is the direction the whole
  calibration argument predicted. But Brier moved the wrong way (0.2458 → 0.2465) while ECE improved: on 213 test
  rows that is a coin toss, not evidence. Do not quote b = 0.805 as a production parameter yet.
- **NBA b = 2.876 is noise**, not a discovery. n = 40 test rows, and a slope above 1 means the fair price is
  under-confident — the opposite of the mechanism we are testing. It is in the table to show what an under-powered fit
  looks like, not to be used.
- **Neither number justifies a cap, a gate, or a marketing claim.** The current default stays `raw` for this reason.

## The sample is the constraint, and it is now a hard block

Prop snapshots cover 2026-11-25 → 2026-11-28 only. Fresh capture of the multi-book feed requires a Firebase ID token:
the site's client attaches one to every call, anonymous sign-up is disabled (`403 Permission denied on the service`),
and the endpoints under `/api/betprops/*` and `/my-bets` are account-scoped. **BLOCKED without a credential the
operator supplies.** No attempt to bypass that — a paywall is a boundary, not a puzzle.

Two ways forward, both additive:

1. **Pinnacle props we already capture** (`pin_props.csv`, 2,876 sides with a fair price) — join to ESPN schedules for
   dates, settle the same way. Sharp book, no paywall, and the fair price is the one that matters.
2. **Operator credential** for the multi-book feed, if the daily nine-book view is worth it.

Until one lands, every prop edge stays labelled provisional, and `PROP_CALIBRATORS.md` remains the operative rule:
`raw` by default, `book` (temperature only) available, `kalshi` never applied to a two-way market.
