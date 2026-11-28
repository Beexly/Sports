# Money rails, tax and the revenue it produces

One paragraph: the money layer is where a book's real behaviour shows. Payout caps (Caesars $3 m paid in full,
FanDuel trims $1 m after the fact, DraftKings voids at $1.65 m), withdrawal holds (14 days post-card at Caesars,
72 h plus fees at BetUS, three days no fee at FanDuel), and tax posture (24 % federal above $5,000 at 300:1, state
rates from 0 % in NJ and NV to 10.9 % in NY) are all public and all quotable. The revenue those rails move is now
public too, per brand, by month.

## The revenue

New Jersey DGE-107 returns, Jan-Oct 2026: **90 brand-months**, DraftKings **$225.6 m** gross, Fanatics $66.6 m,
theScore $14.5 m, Bally Bet $8.7 m, Sporttrade $6.2 m (`revenue.csv`, `REVENUE.md`). A one-point hold change on
DraftKings' NJ book is ~$2.3 m a year - that is the size of the rules argument.

## The rails

| book | deposit | withdrawal | hold | cap |
|---|---|---|---|---|
| FanDuel | ACH, PayPal, card, retail | 1-3 business days, no fee | none | $1 m per bet, trimmed |
| DraftKings | ACH, PayPal, card, retail | 1-3 business days, no fee | none | $1.65 m, voided |
| Caesars | ACH, card, retail | up to 14 days post-card, $10k/day | 14 days | $3 m, paid in full |
| BetUS | crypto, card, wire | 72 h + method fees | rollover 10-25x | $200 k parlay |
| Kalshi | bank, one pinned account | 1-2 days, 10-day deposit lock | 10 days | uncapped |

PSP identification method: checkout iframe origin, payment-host CNAME, TLS cert org, PaymentRequest
supported-methods. `pay.kalshi.com` -> Stripe is the clean template; the books hide theirs behind a cashier iframe.

## Tax

`tax.csv` carries ten states with rate, federal treatment, threshold and source. Reporting threshold is a $2,000
prize at 300:1 (W-2G); withholding is 24 % above $5,000. A state with no tax on winnings is a marketing asset and
no book leads with it.

## Cash-out

Reversible at four of five books with identical "settled in error" wording; breakeven demands a 1/(1-p) premium
the books do not publish (`cashout_analysis.md`).
