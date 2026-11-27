# Crawl surface

One paragraph: Ahrefs is connected but returns `{"error": "Insufficient plan"}` on every Site Explorer call, so
this measures what is free — robots rules, sitemap size, homepage link shape — and the shape is damning for
content depth: Caesars publishes a 3,667-URL sitemap and Covers 1,065 internal links from its homepage, against
**GSE's 210** and 52.

| site | robots | sitemap URLs | home links (int/ext) |
|---|---|---|---|
| Caesars | 200, 3 disallow | **3,667** | 5 / 0 |
| Covers | 200, 45 disallow | 4 | **1,065 / 16** |
| GSE | 200, 20 disallow | 210 | 52 / 10 |
| Underdog | 200 | 307 | 27 / 18 |
| BetUS | 200, 44 disallow | 403 blocked | 403 blocked |
| DraftKings | 403 | 403 | 403 |
| Kalshi | 429 | 429 | 429 |

## What it says

Caesars indexes breadth (thousands of event pages); Covers indexes internally (a hub that links itself hard);
GSE does neither at scale. The cheapest crawl-side move for GSE is internal linking from the board into team
and player pages — 52 links is a hub that does not distribute.

## The wall, recorded

`api.ahrefs.com` needs a paid tier for Site Explorer; DraftKings and BetUS 403 the crawler outright; Kalshi 429s
while the tape pollers run. Re-run `seo_scan.py` when the pollers are idle and Kalshi will answer.
