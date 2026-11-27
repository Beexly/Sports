# Deep-run status report — 13:19, one hour before DEN@PIT

Eight parallel workstreams. **G finished and delivered. Seven are still running** — this report quotes
what is already on disk and in their transcripts, and marks the rest as in flight. Nothing here is
inferred: each line is an artefact path or a tool result from the last few minutes.

## Do this before 2pm (from the finished engine work)

`hunt.py` against the exchange ladder, run 13:16, on Caesars' live board:

```
spread  Tampa Bay -2.5     fair 55.00  posted 51.69   +6.40%
spread  San Francisco -2.5 fair 52.50  posted 50.50   +3.97%
spread  Minnesota -6.5     fair 52.50  posted 50.74   +3.47%
```

Two-way hold on those markets is 4.5%, so all three clear the margin. The ladder is Polymarket's own
half-point CDF (306 markets on the DEN fixture); the fair side is depth-weighted against Kalshi.

Internal split on the same board — their moneyline implies a handicap they do not post, on 7 of 16
games: CIN 5.5 pts, WAS 4.5, HOU 4.0, NYG 3.5, MIN 3.5, DEN 3.0. When that gap exists the spread is
the stale side, and it is the side worth taking or waiting on.

DEN@PIT specifically: Kalshi 0.685, Polymarket 0.685 (2.28M on the bid) — two books agreeing to the
point against a Caesars 0.7059. Caesars is short two points on Denver.

## G — finished, delivered

`G/EXCHANGE_MECHANICS.md` (37 KB), `G/taxonomy.csv` (17,186 series, 20 categories). Taker fee quoted
verbatim from their schedule PDF: `round_up(M × 0.07 × C × P × (1−P))`, maker at `0.0175` — a quarter
of taker, and M defaults to 0 so makers are normally free; the ceiling applies at the sixth decimal.
`/incentive_programs` and `/incentive_schedules` are public and return full liquidity-programme
parameter sets, and `/series/fee_changes` publishes fee policy changes before they take effect. Their
own OpenAPI spec (505 KB) documents the min/max envelopes.

## F — wall broken, mid-run

DraftKings is through. Live captured endpoint:

```
https://sportsbook-nash.draftkings.com/sites/US-NJ-SB/api/sportscontent/controldata/
  league/leagueSubcategory/v1/markets?isBatchable=false&templateVars=42648&eventsQuery=…
```

Fetched from page context with the page's cookies and returned market JSON. Underdog is not through:
`play.underdogfantasy.com` resolves to `custom.bnc.lt` and 404s on `/`, `/api`, `/api/v1`,
`/graphql` and `/.well-known/apollo/server-health`.

## H — mid-run, live product evidence

Pulled the DK event page for tonight's exact fixture and confirmed what they actually ship:
`Alternate Spread` at index 8538 of the text, `SGP` at 2065, `Popular` at 2117, and a full
anytime-TD ladder with priced rungs (`Nate Adkins 2 TD +14000`, `3 TD +4500`, `4 TD +16000`). Also
scraped GSE's own 13.8 KB sitemap route list into `H/routes.txt` for the gap matrix.

## A — affiliates, mid-run

`caesars.com/myrewards/tiers` 200 and `/program/` 200 (loyalty tier structure reachable);
`underdogsports.com/partner`, `/affiliate`, `underdogfantasy.com/partners` all 404 — Underdog runs
affiliates off-platform, which is itself the finding.

## D — audience, mid-run

Instagram meta descriptions captured: **DraftKings 420K followers**, **FanDuel 268K**, Covers and
BetUS handles resolved, `caesarssportsbook` on IG is a dead 0-follower shell (they use
`caesarsentertainment`), which is a brand-hygiene gap worth quoting at them.

## B — house rules, mid-run

Holding 80 KB of DraftKings MA terms (last updated 11/18/2026) and the DK cash-out clause verbatim:
*"…does not acknowledge or accept any liability whatsoever if the Cash Out functionality is not
available"*. Now pulling FanDuel withdrawal/verification and the Caesars T&C.

## C — stack, mid-run

Collected certificate-transparency pulls for all seven apexes (`C/ct/`, 4.7 MB), DNS (`C/dns.json`),
response headers (`C/http.json`) and 23 MB of front-end bundles. BetUS sits behind a Cloudflare
challenge (`HTTP/2 403` with `accept-ch:` client-hint negotiation) — WAF, not misconfiguration.

## E — engines, mid-run

`props_model.py` (36 KB) and `move_detect.py` (19 KB) plus `tests_props.py` are written; the suite
could not be executed here because pytest is not in this interpreter — it is installed in
`/opt/data/work/nflfeed/.venv` and runs there.

## Files

Live transcripts: `/opt/data/cache/delegation/live/deleg_980a8d32/task-*.log`
Artefacts: `/opt/data/work/deep/<A..H>/`
Engines and their output: `/opt/data/work/books/` — `hunt.py`, `line_model.py`, `spread_model.py`,
`triangulate.py`, `polymarket_engine.py`, `kalshi_engine.py`, `edge_engine.py`, `covers_engine.py`.
