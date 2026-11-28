# Sources

Every number in this pack traces to a live response captured on 2026-11-27 between 19:00Z and 02:00Z.

| artefact | source |
|---|---|
| `settlement_audit.csv` | `api.elections.kalshi.com/trade-api/v2/series?status=open` + `/series/{ticker}` `settlement_sources`, each URL probed once |
| `ladders.db` | `.../events/{ticker}?with_nested_markets=true` + `.../markets/{ticker}/orderbook`; Polymarket `clob.polymarket.com/book` |
| `odds.db` | `www.betus.com.pa/sportsbook/{sport}/` rendered HTML |
| `tape.db` | same endpoints at 4-5 s cadence |
| `hold.csv` | derived from `tape.db` bid/ask per market |
| `rules.db` | `deep/B/TERMS.csv`, itself from each book's T&C pages (URLs in the CSV) |
| `tax.csv` | IRS W-2G threshold; state revenue department pages listed per row |
| `payments.csv` | each book's banking help page, captured in `deep/B` |
| `repro_output_*.txt` | `www.galaxysportsedge.com` probe set, 20:10Z |
| Exchange fee formulas | `kalshi.com/docs/kalshi-fee-schedule.pdf`, `docs.polymarket.com` |
| Injuries | `site.api.espn.com/apis/site/v2/sports/football/nfl/injuries` |

Where a figure comes from a directory rather than a primary page it is labelled in place. Where a source was
unreachable, the status code is recorded rather than the value guessed.
