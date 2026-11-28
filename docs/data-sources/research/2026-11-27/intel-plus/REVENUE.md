# Revenue - the numbers the state publishes for them

One paragraph: no book publishes hold or handle; New Jersey publishes both, per licence and per brand, monthly.
Ten DGE-107 returns (Jan-Oct 2026) yield **90 brand-months** of online sportsbook gross revenue - DraftKings
**$225.6 m** year to date, Fanatics **$66.6 m**, with the rest of the licensed skins an order of magnitude below.
This is audited revenue, not the marketing-site kind.

| skin | YTD gross revenue (NJ, 2026) |
|---|---|
| DraftKings | $225,571,000 |
| Fanatics | $66,649,000 |
| theScore | $14,537,000 |
| Bally Bet | $8,722,000 |
| Sporttrade | $6,224,000 |

## Why this matters

It converts every other finding into money. A 1-point hold difference on DraftKings' NJ book is ~$2.3 m a year;
the payout-cap and cash-out asymmetries in `divergence_matrix.csv` are worth arguing about in public because the
revenue is public. It also gives a competitor the only honest market-share denominator available without
estimates.

## Method

`revenue.py` fetches `SWRTaxReturns/{year}/{Month}.pdf`, extracts the "ONLINE SPORTSBOOK SKIN DETAIL" blocks, and
reads the monthly gross revenue row. Brand names arrive space-separated with no delimiters, so a merge dictionary
rejoins compounds ("BALLY BET", "CAESARS SPORTSBOOK", "HARD ROCK BET") before the values are zipped positionally.
A block is skipped when name and value counts still disagree.

## Caveats

Two labels are imperfect: one skin renders as "Sportsbook", and skins absent from a month's return are absent
rather than zero. Amounts are gross of promotional deductions - the net line and the tax line are on the same PDF
and are not yet parsed. Only NJ is covered; PA, MI, CO, IL and AZ publish equivalents and are the next four
fetches.
