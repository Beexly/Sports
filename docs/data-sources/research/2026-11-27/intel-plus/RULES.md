# House rules - the top divergences

One paragraph: 154 rules across six books, each with a verbatim quote and the page it came from. The
stake-weighted divergence matrix ranks where books disagree on money that matters, and the answer is payout
caps first, then void and abandoned-event clauses - the two rules that decide whether a winning bet is paid.
Rules capture is the least automatable part of this bundle: the terms pages are JS-rendered, so the corpus
grew by direct fetch and manual read, not by crawl.

## Top divergences by stake and disagreement

| score | category | rule | books differing |
|---|---|---|---|
| 150 | payout | max payout per bet | 6 |
| 120 | void | void / abandoned event | 6 |
| 120 | palpable | palpable / obvious error | 6 |
| 105 | correction | result correction window | 6 |
| 105 | withdrawal | withdrawal hold / speed | 6 |

Full matrix with every quote: `divergence_matrix.csv` and `rules.db` (`SELECT * FROM rule`).

## The three that are ad copy

1. **Payout caps**: Caesars pays the published amount regardless of the cap; DraftKings voids anything above
   $1.65 m. Copy: *win big, keep it*.
2. **Cash-out reversal**: four of five books can reverse a settled cash-out "settled in error"; Caesars also
   bars the cash-out outright while a palpable error stands. Copy: *accepted is final*.
3. **Withdrawal hold**: 14 days after a card deposit at Caesars, 72 h plus method fees at BetUS, three
   business days and no fee at FanDuel. Copy: *cash out in three days, no fee*.

## Coverage, stated

144 rows came from the structured capture (24 categories x 6 books, 18 explicit NOT PUBLISHED); 10 more came
from the fetch pass. Against a 3,000-row target that is 5 %. The gap is real and the loader takes any CSV.
