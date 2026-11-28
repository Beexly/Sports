# Cash-out: what the rule set is actually worth

One paragraph: cash-out looks like an exit and behaves like an offer. Four of the five books that offer it
reserve the right to reverse a completed cash-out "settled in error", and Caesars additionally bars cashing
out a selection while a palpable error stands. So the EV of a cash-out is not price-vs-fair — it is
price-minus-reversal-risk, and the rule corpus gives enough to bound it.

## The clauses that price it

| book | reversal clause | quote |
|---|---|---|
| FanDuel | reverses a cash-out settled in error | "settled in error" |
| DraftKings | same reservation | "settled in error" |
| Caesars | reversal **and** an explicit bar during error | "that selection may not be cashed out" |
| Underdog | reservation in terms | "settled in error" |
| Kalshi | no cash-out price at all — the exit is a trade | n/a |

Verbatim rows and URLs: `deep/B/TERMS.csv`, rule `cashout`.

## The arithmetic

A cash-out is +EV only when

```
offer > fair_hold_value * (1 - p_reverse) + 0 * p_reverse
```

so the breakeven premium over fair value is `1/(1-p_reverse)`. At a 2 % reversal rate the offer must beat
fair by 2.04 %; at 5 % by 5.26 %; at 10 % by 11.1 %. The rate is not published by any book, which means the
customer is pricing a clause the book alone can observe.

## What that is worth advertising against

FanDuel, DraftKings and Underdog all use the same three words. A book that published a reversal count —
or simply promised none — would be making a claim no competitor currently can. It is the cheapest
differentiator in the corpus because it costs nothing to write and the competitors would have to change
their terms to match.
