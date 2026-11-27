# Support pack for the GSE build — 19:29Z, T-31

## A. Build queue, already ranked (from deep/H/BACKLOG.md)

Tier 1, days-not-weeks, each borrowing something GSE already has:

| # | Item | Why it is cheap | Score |
|---|---|---|---|
| 1 | Public `/movement` page — role="row" open → current, delta, age, "which book moved" | every preview already prints an opening spread and the Pro link is already wired | 20 |
| 2 | `/injuries` inactive board, team-sorted, status-tagged, linking the official NFL report and the affected prop | feed already cleared in `/data`; official report is the source of truth | 25 |
| 3 | Book-consensus panel per preview (share of ingested books per side, de-vigged, labelled "book consensus") | `/bookgrade` plus the ingestion behind "Live Feeds 99" | 16 |
| 4 | `/boosts` promo tracker, expiry-aware, affiliate-linked | hand curation, existing `/partners` rails | 15 |

Tier 2: per-player prop pages with alternate rungs (**addressable URLs, currently everything funnels into one 10k-char table**), a real `/live`, `/api/v1` (only `/api/board` and `/api/weather/game` exist; `/api/odds|lines|props|events` all 404).

Do-not-build: native apps, free-to-play contest spine, ownership projections until a licensed feed is signed.

Verified gaps worth knowing before the build: `/live` 200s then client-redirects to `/board` with no clock or price; `/injuries`, `/injury-report`, `/depth-chart` all 404; zero `alternate` markup on `/props`; `/tools/line-movement` is a two-odds calculator, not a record; `manifest.webmanifest` 404.

## B. Audience numbers so far (deep/D, still running)

| surface | number |
|---|---|
| Covers forum | **123,451,020 posts** |
| Instagram @draftkings | 420K followers |
| Instagram @fanduel | 268K followers |
| Instagram @caesarssportsbook | 0 — dead handle (they use `caesarsentertainment`) |
| subreddits found | r/fanduel, r/sportsbook, r/draftkingsbets |

Read: the forum number is the only large *capturable* audience in the set — Covers users are already odds-literate and already arguing about the same lines GSE prices.

## C. Closing tape, frozen

```
19:28:37Z  kalshi DEN 0.68/0.69 imb -0.800   poly 0.68/0.69 2,135,182
19:29:24Z  kalshi DEN 0.68/0.69 imb -0.800   poly 0.68/0.69 2,143,822   <- frozen
```

No move. Both venues flat, depth *rising* slightly on Polymarket. The pass on DEN@PIT holds to the close.

## D. Probe

`beexly-audit/repro.sh` still loaded; runs the moment the deploy is confirmed.

## E. Grading behaviour, corrected

`settle.py` matches a close only on an exact market (or within half a point on totals) and prints
**n/a** rather than a fake number when the venue did not quote that rung. Chain is
`final.py --event-id 401873083 --event "…" --wait` → pulls the ESPN final → calls `settle.py`. Dry-run
against a 20-17 home result grades correctly (PIT +4.5 WIN, Over 37 LOSS, 1-1).
