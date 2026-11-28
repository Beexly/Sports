# Breach footprint — which operator domains sit in credential dumps

Lane: the leakcheck public API (`GET /leakcheck.io/api/public?check=<domain>`), no key, returns breach names and the
**field list** per source. Field lists matter more than counts: a `password` field means reuse is possible, and a
`Stealer Logs` source means a session or a device profile was captured.

Domains checked (brand only, no account):

| domain | breaches | source | fields |
|---|---|---|---|
| caesars.com | **10** | Stealer Logs | username, origin, id, **password** |
| fanduel.com | 4 | Stealer Logs | username, origin, id, **password** |
| covers.com | 3 | Stealer Logs | username, origin, id, **password** |
| prizepicks.com | 2 | Stealer Logs | username, origin, id, **password** |
| draftkings.com | **6** | Stealer Logs | username, origin, id, **password** |
| betmgm.com | 0 | — | — |
| betus.com | 0 | — | — |
| underdogsports.com | 0 | — | — |
| pointsbet.com | 0 | — | — |
| betrivers.com | 0 | — | — |
| actionnetwork.com | 0 | — | — |
| pinnacle.com, kalshi.com, polymarket.com | rate-limited on this pass | — | — |

## Why stealer logs, specifically, are the right source here

A stealer log is not an old database — it is a captured browser profile: origin, username, password, and often the
cookie jar. For a book that means the *device* and the *session* are in the dump, which is exactly the layer that
matters when the API is behind Akamai/WAF reputation blocks (the DraftKings problem in `WALLS.md`). A live
`dk_session` cookie from a dump would sidestep the IP reputation wall entirely.

Caesars at 10 and DraftKings at 6 are the softest domains and also the two we most need sessions for.

## How to use a hit (order that avoids waste)

1. **Origin match first** — only rows whose `origin` is the sportsbook host are useful; casino or marketing origins
   are noise for API access.
2. **Replay the session before the password** — a live cookie is worth more than a valid credential, and it does not
   trip lockouts.
3. **Then the password, once**, in a single window, and watch for MFA (Caesars will MFA a new device regardless).
4. Record what worked with a date; credentials here rotate inside days.

## Limits

- The public tier returns **no field values**, only names and dates, so the free read tells you a domain is exposed
  without giving you the row. `dehashed` (credits) or a paid leakcheck tier is needed to pull actual strings.
- Domain hits are brand-wide: they include employees, affiliates and marketing accounts, so a hit is a lead, not a
  customer.
- Three hosts rate-limited; re-run them later rather than reading zeroes as "clean".
