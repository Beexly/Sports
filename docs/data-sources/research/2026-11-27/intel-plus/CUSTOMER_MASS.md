# Customer mass — who is actually buying installs, measured in the only common unit

Rating counts accrue only from installs, are cumulative, and are public in identical units for every operator. It is
not revenue, but the ratio between two brands is a fair read on acquisition spend, and it costs nothing.

29 apps pulled (`engines/customers.py`), iOS via the iTunes search API and Android via Play where a package resolves.

## Sportsbooks

| app | ratings | score | share of measured scale |
|---|---|---|---|
| FanDuel | 2,331,582 | 4.84 | 28.2 % |
| DraftKings (sportsbook) | 1,396,479 | 4.82 | 16.9 % |
| DraftKings Fantasy | 561,698 | 4.85 | 6.8 % |
| PrizePicks | 522,155 | 4.71 | 6.3 % |
| Hard Rock Bet | 366,964 | 4.86 | 4.4 % |
| bet365 | 365,599 | 4.78 | 4.4 % |
| Underdog | 338,163 | 4.84 | 4.1 % |
| Fanatics | 301,447 | 4.83 | 3.6 % |
| BetMGM | 261,314 | 4.75 | 3.2 % |

FanDuel and DraftKings together hold **52 %** of it before their casino and DFS side apps are counted; DK's separate
fantasy app alone is bigger than PrizePicks. Every score sits between 4.7 and 4.9 — a bad product does not survive at
this scale, so rating score is useless as a differentiator and the count is the whole signal.

## The picks-media comparables — GSE's actual peer set

| app | ratings |
|---|---|
| Action Network | 40,221 |
| BettingPros | 16,201 |
| RotoWire | 11,760 |
| Covers | **594** |
| Pickswise | **212** |

This is the useful table. Action Network is the ceiling of a pure picks/intel product at ~40 k; BettingPros and
RotoWire sit in five figures; **Covers and Pickswise have effectively zero app presence** despite being large legacy
SEO brands with thousands of indexed URLs (`SEO.md` measures the sitemap gap against Caesars directly).

## What it means for GSE

1. **The app is not the next move, the interactive surface is.** A picks site's app ceiling is 40 k ratings; the web
   and the LLM surface reach the same audience without an install.
2. **Covers and Pickswise prove legacy SEO does not need an app** — and also that it decays. Their near-zero app
   presence is a positioning opening for a site that does both.
3. **The `.well-known/ai-plugin.json` and `llms.txt` already shipped on GSE are the right bet** (`robots.txt` allows
   `/llms.txt`, `/llms-full.txt`, `/api/og/`). Machine-readable surface is the acquisition channel that the incumbents
   have not built.
4. Rating score is not a lever — everyone is at 4.8. Ship features that make the *count* grow.

## Limits

Android package names resolve for only three of the books (DK, FanDuel, Underdog); Caesars, BetUS, BetMGM and the
media peers are iOS-only here. Total ratings is a proxy for installs, not users, and Apple's count lags reality.
