# Prop calibration — the prices are wrong, and the shape of the fix

7,143 settled prop rows, split half and half. The question is not whether props are beatable (they are), it is
whether the price can be *believed*: does 0.60 win 60 % of the time?

| price band | n | price says | actually happened |
|---|---|---|---|
| 0.0–0.1 | 589 | 0.049 | 0.044 |
| 0.1–0.2 | 633 | 0.146 | 0.156 |
| 0.2–0.3 | 499 | 0.241 | 0.259 |
| **0.5–0.6** | 271 | 0.512 | **0.432** |
| 0.6–0.7 | 94 | 0.649 | 0.596 |
| 0.7–0.8 | 122 | 0.748 | 0.746 |
| 0.8–0.9 | 46 | 0.839 | 0.870 |
| 0.9–1.0 | 17 | 0.930 | 0.941 |

**ECE 0.0619.** The fat middle is the problem: the 0.5–0.6 band is overpriced by eight points, and every band above
0.5 is optimistic. The longshot tails are, if anything, slightly under-priced.

## Isotonic overfits; Platt works

| correction | ECE | Brier |
|---|---|---|
| raw | 0.0619 | 0.1776 |
| isotonic | **0.1013** | 0.1886 |
| **Platt (a 0.884, b −0.352)** | **0.0471** | **0.1721** |

Isotonic is worse than doing nothing — it collapses the low tail to 0.000 and then pays for it. Platt, a two-parameter
logistic on the logit, improves both ECE and Brier.

The coefficient is the finding: **a = 0.884 < 1 means prop prices are over-confident and must be shrunk toward 0.5**
before they are used, and b = −0.352 shifts the whole curve down a little. Any prop pipeline consuming these prices
and skipping that step is overstating favourites every night.

## How it applies

```
p_corrected = sigmoid(0.884 * logit(p_price) − 0.352)
```

Fit the pair on a trailing slice and re-fit as it drifts; do not hard-code these two numbers beyond the sample.

## Caveats

- Rows are Kalshi-settled props, not book props, so the map describes that market's pricing. Re-fit on any other
  source before applying it there.
- Half-split, not by date. A date split is the honest next run and would answer whether the miscalibration is stable
  or a property of this window.

## The caveat is closed — date split, and the correction holds

Re-run split by date instead of at random (train before 2024-11-26, test after): **ECE raw 0.0557 → corrected
0.0299**, Brier 0.1725 → 0.1711, with a fitted **a = 0.792**, even further below 1 than the random split gave. The
miscalibration is a property of the market, not of one window.

## How aggressive it is, in numbers

`prop_price.py` applies the map and prints the shift:

| raw price | corrected | shift |
|---|---|---|
| 0.35 | 0.279 | −7.1 pts |
| 0.62 | 0.482 | **−13.8 pts** |
| 0.85 | 0.714 | −13.6 pts |

A 0.62 that corrects to 0.48 is a *pass*, not a bet — that is how much of a prop favourite is the market's own
optimism. It is a big move, and it is supported by both splits, but it should be re-fit per venue: a book that prices
props well would need a slope closer to 1, and applying 0.792 to a sharp book would over-correct into value that is
not there.

**Usage rule: fit the pair on trailing data from the source being priced, apply only to that source.**
