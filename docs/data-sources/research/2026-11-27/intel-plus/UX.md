# UX notes

One paragraph: the sharpest UX gap is not visual, it is state. Caesars needs a loyalty account before it
will hold an email; Kalshi pins payouts to one bank and locks deposits ten days; BetUS caps free-play winnings
at 5x. Each is a place where the product makes the customer do bookkeeping.

- **Value before identity**: FanDuel asks for one field and promises offers in the same checkbox. Caesars asks
  for a registry record first. Same category, opposite order.
- **Failure states**: Caesars returns 200 with an empty shell when its WAF token is stale; the page looks fine
  and shows nothing. A client that trusts status codes ships blank screens.
- **Money-out friction**: 10-day deposit lock and one-bank pinning at Kalshi; 72 h plus method fees at BetUS;
  14-day card-deposit hold at Caesars. FanDuel publishes three business days and no fee.
- **Correction windows**: every book reserves a result-correction window; only Kalshi's exit is final.
  That is a UX property, not a legal footnote - the bet is provisional for the length of the window.
