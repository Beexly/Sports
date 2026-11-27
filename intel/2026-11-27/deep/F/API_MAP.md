# API map — bot-wall assessment (F)

Date: 2026-11-27 · Host: hosted container, datacenter IP (SJC egress) · No accounts, no bets.

Legend: **WORKS** = replayed successfully today with exact URL/method/headers recorded.
**WORKS (page-context only)** = 200 proven, but the transport must be a browser tab.
**BLOCKED** = honest failure after multiple techniques; exact status/body below.

| Book | Surface | Status |
|---|---|---|
| FanDuel | `api.sportsbook.fanduel.com/sbapi/content-managed-page` + `smp.<state>...getMarketPrices` | **WORKS** — curl + warm cookies |
| DraftKings | `sportsbook-nash.draftkings.com/.../sportscontent/...` | **WORKS (page-context only)** — curl 403 |
| BetUS | `sb-client-api.betus.com.pa/api/v1/menu/*` (JSON) + server-rendered `/sportsbook/<league>/` (HTML odds) | **WORKS** — no JSON odds API exists |
| Underdog | `api.underdogfantasy.com/v1/lobby` (public metadata) | **PARTIAL** — lobby works, prices behind login |

---

## FanDuel — WORKS

Two calls. Both Akamai-gated: **every request needs the cookie jar of a warm
`sportsbook.fanduel.com` tab plus an `X-Sportsbook-Region` header matching the
`smp.<state>` host.**

1. Discovery (`content-managed-page`) — market ids, event ids, runner names.
2. Prices (`getMarketPrices`) — decimal/american odds; `priceHistory=1` adds
   `previousWinRunnerOdds` (prior price = line movement).

```
GET https://api.sportsbook.fanduel.com/sbapi/content-managed-page
      ?page=CUSTOM&customPageId=nfl&pbHorizontal=false&_ak=FhMFpcPWXMeyZxOx&timezone=America%2FNew_York
accept: application/json
x-sportsbook-region: ny
cookie: <document.cookie from the warm tab>
```

`_ak` is a static app key baked into the bundle; `customPageId` is the league slug
(`nfl`, `nba`, …) — an event page uses its own custom id. Response: 200, ~1.2 MB JSON,
`{layout:{coupons}, attachments:{eventTypes, competitions, events, markets, runners}}`.
`attachments.markets[*]` = `{marketId, eventId, marketName, marketType, runners[{selectionId, runnerName}]}`.

```
POST https://smp.ny.sportsbook.fanduel.com/api/sports/fixedodds/readonly/v1/getMarketPrices?priceHistory=1
content-type: application/json
x-sportsbook-region: ny
cookie: <same jar>

{"marketIds":["736.168775424","736.168775427"]}
```

200 → `[{"marketId","inplay":false,"livePriceAvailable":true,"runnerDetails":[{"selectionId":50211,
"winRunnerOdds":{"trueOdds":{"decimalOdds":{"decimalOdds":1.8695}},"americanDisplayOdds":{"americanOdds":-115.0},
"previousWinRunnerOdds":[{"trueOdds":{...}}]}}]}]`. Prices only — no names, join on `selectionId`.

Header/cookie necessity, measured:

| variant | cm-page | getMarketPrices |
|---|---|---|
| full browser headers + cookie | 200 | 200 |
| cookie, no `x-sportsbook-region` | 400 | — |
| headers + region, no cookie | 400 | — |
| bare curl | 403 | 403 |

Snippet: `snippets/fanduel_prices.py` (proven, 1338 rows incl. player props).
Sample: `samples/fanduel_prices_sample.json`.

Placement pitfall: the market dict is futures-first, so a small `--limit` returns only season
markets — pass `--games-only` to keep fixture markets (event names contain " @ "). Event-scoped
boards still have to be lifted from the event page: `page=EVENT&eventId=<id>` 400s and
`customPageId=<eventId>` 404s.

## DraftKings — WORKS (page-context only)

The old `sportsbook.draftkings.com/api/sportscontent` path is gone; content now comes from
the `sportscontent/controldata` tree on `sportsbook-nash.draftkings.com`, selected by
`X-PE-Loc` (`US-NJ`, `US-PA`, …) and filtered with OData-style `$filter` strings in
`eventsQuery`/`marketsQuery`.

```
GET https://sportsbook-nash.draftkings.com/sites/US-NJ-SB/api/sportscontent/controldata/
      league/leagueSubcategory/v1/markets
      ?isBatchable=false&templateVars=88808
      &eventsQuery=$filter=leagueId eq '88808' AND clientMetadata/Subcategories/any(s: s/Id eq '4518')
      &marketsQuery=$filter=clientMetadata/subCategoryId eq '4518' AND tags/all(t: t ne 'SportcastBetBuilder')
      &include=Events&entity=events
accept: application/json
```

`templateVars` = leagueId (NFL 88808, NBA 42648); the `s/Id` value = subcategoryId
(Game Lines: NFL 4518, NBA 4511). Omitting `marketsQuery` → `400 {"errorStatus":{"code":"MRKTBFF-400"}}`.
200 → `{sports, leagues, events, markets, selections, subscriptionPartials}`;
`selections[*]` = `{id:"0ML84695510_3", marketId:"1_84695510", label:"DEN Broncos",
displayOdds:{american:"−239",decimal:"1.41",fractional:"100/239",percentage:"70%"},
trueOdds:1.41841005, outcomeType:"Away", participants[...]}`.

Cross-origin (`sportsbook-nash` ≠ page origin) but CORS-allowed. Proven twice today
(end-to-end via the snippet: **156 selection rows** for NFL with names, prices and implied %).
Note the same-origin path `/sites/...` does **not** return JSON (it falls through to the SPA
HTML shell) — always use the `sportsbook-nash` host, and check `content-type` before parsing.

Snippet: `snippets/dk_markets_inpage.js` — run in the page console; returns rows.
Sample: `samples/draftkings_board_sample.json`.

### DraftKings BLOCKED detail (curl / curl_cffi, and the IP flag)

```
$ curl -H 'user-agent: <chrome158 ua>' -H 'cookie: <58-cookie jar>' \
       -H 'accept: application/json' -H 'X-PE-Loc: US-NJ' -H 'X-Client-Feature: cms' \
       -H 'X-PE-EP: SB' -H 'X-PE-CN: web' -H 'X-PE-CV: 1.18.0' \
       'https://sportsbook-nash.draftkings.com/sites/US-NJ-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets?...'
403 513
<HTML><HEAD><TITLE>Access Denied</TITLE></HEAD>... Reference #18.92...
```

Same 403 for `curl_cffi` with `impersonate` = chrome, chrome124, chrome131, chrome133a,
safari17_0, edge101, and for the plain HTML page. Mid-session the *browser itself* got the same
page (`Reference #18.6b01d817`), and both a new tab and a fresh browser profile stayed blocked
for ~8 minutes before recovering — so it is an IP/ASN-level Akamai rule with a rolling flag, not
a per-request header problem: cookies are not the blocker, the TLS/JS session is. Practical
consequence: DK is fine for interactive pulls, not for tight polling from a datacenter IP.

### DraftKings curl replay that still 403s (for reference)

Cookies are already exported to `/opt/data/cache/scratch/dk_cookies.txt` (58 cookies) — replaying
from curl gives the Access Denied body above on every impersonation, so a curl-only snippet would
be dead on this host today. If a residential egress is available, the same URL + cookie jar + `accept:
application/json` is the whole recipe.

## BetUS — WORKS, but there is no JSON odds API

`sb-client-api.betus.com.pa` is open from curl. What it exposes:

```
GET https://sb-client-api.betus.com.pa/api/v1/menu/horizontal          → 200, sport list
GET https://sb-client-api.betus.com.pa/api/v1/content/wave-personalized-banners?display=1&bannerCount=10
```

`menu/horizontal` → `[{"id":1,"label":"NFL","icon":"football","url":"/sportsbook/nfl/","order":2,"isFavorite":false}, …]`
(the slugs drive the site, not an API). Other controllers all 404 with RFC7807 bodies that
carry only `instance`/`traceId` — no constraint hints: `sports, events, markets, odds, lines,
competitions, coupons, widgets, board, search, swagger, openapi, graphql` (≈90 probed), plus
`/api/v1/menu/{footer,sidebar,vertical,sports}`.

Odds are server-rendered ASP.NET WebForms: `GET https://www.betus.com.pa/sportsbook/<league>/`
needs full browser headers (bare curl → **403**, 5419 B Cloudflare page) and returns ~630 KB
containing `lnkBetVisitorMoneyLine`, `lnkBet{Visitor,Home}Spread`, `lnkBet{Over,Under}`,
`lnkTeamName{Visitor,Home}`, `link-markets` slug and `/stats/.../matchup/<eventId>/`.

Snippet: `snippets/betus_gamelines.py` — proves the parse (10 NBA fixtures, 12 NFL fixtures, incl.
moneyline, spread, total and the price on each). Line ids it keys on: `lnkBetVisitorMoneyLine`,
`lnkBet{Visitor,Home}Spread`, `lnkBet{Over,Under}` (total number sits in the following `<span>`),
`lnkTeamName{Visitor,Home}`, `link-markets` (row boundary + event slug), `/matchup/<eventId>/`.

## Underdog — PARTIAL (lobby metadata works, prices are behind a login wall)

Market shell: `underdogsports.com` 301 → `www.underdogsports.com` = Webflow page, no data.
`play.underdogsports.com` is a Branch deep-link stub ("A complete link is required").
The app is `app.underdogsports.com` and **it** is the only firewall-gated host:

```
$ curl -D- https://app.underdogsports.com/
HTTP/2 403
server: cloudflare
cf-ray: a61376dd2b7db701-SJC
<body> Attention Required! | Cloudflare — Sorry, you have been blocked
```

All paths returned the same 15728-byte block page for ~20 min, then lifted on its own and the
SPA loaded. The API host was never blocked — `api.underdogfantasy.com` answers curl directly.

What is open (WORKS):

```
GET https://api.underdogfantasy.com/v1/lobby        → 200, 109 KB
GET https://api.underdogfantasy.com/v1/features     → 200
GET https://api.underdogfantasy.com/v1/user/anonymous → 200
```

No cookie, no auth, no CF token. `/v1/lobby` → `{"lobby":{"id","slates":[{"id","sport_id":"NFL",
"title":"DEN @ PIT","start_at","cutoff_at","game_count",...}],"draft_pools":[...],"tournaments":[...],
"lobby_items":[{"item_type":"SitAndGo","item_id","rank"}]}}` — schedule/slate metadata, **no prices**
(`"over_under"`, `"line"`, `"odds"`, `"stat_value"` all absent from the 116 KB body).

Snippet: `snippets/underdog_lobby.py` (19 slates, 33 draft pools).

### Prices: BLOCKED by auth, not by a bot wall

Every `/pick-em/*` route 302s to `/login?next=...` (`/pick-em/higher-lower/nfl/<slateId>`,
`/pick-em/higher-lower/all/featured`, `/pick-em/all` → `/login?next=%2Flobby`). Unauthenticated
API paths for lines all 404 with `{"status":404,"error":"Not Found"}`:

```
/v1/slates                      /v1/slates/{id}
/v1/slates/{id}/over_unders     /v1/slates/{id}/over_unders?include_participants=true
/v1/slates/{id}/games|players|lines
/v1/over_unders?slate_id={id}   /v1/over_unders?sport_id=NFL      /v1/pick_em/over_unders
```

The SPA itself requests `/v1/slates/{id}` and `/v1/slates/{id}/over_unders` with only
`accept: application/json` and they render, so the routes exist in a session — replaying the app's
11 anonymous cookies (`ud-device-id`, `__ssid`, datagrail) against both URLs from curl still gave
`404 {"status":404,"error":"Not Found"}`, so cookies alone are not the gate. The bundle split
(`main.4fd922eb96a7dbec.js` is a 170-byte webpack stub; real chunks live in `runtime.a8ed6a93a4761216.js`)
kept the base path out of reach in the time available.

Most likely cause: slate/line reads require the logged-in session (`/v1/sardine/session?product=fantasy&rotate=true`
is the session bootstrap). An account is the short path to prices; nothing else is missing.

Legacy leftovers: `play.underdogfantasy.com` (35.167.216.18) returns "That link could not be found!".

---

## Reproduce

```
pip install --target /opt/data/cache/pylib curl_cffi     # only dependency
export PYTHONPATH=/opt/data/cache/pylib
FD_COOKIE="$(... document.cookie from warm tab ...)" python3 snippets/fanduel_prices.py --custom nfl --limit 900 --games-only
python3 snippets/betus_gamelines.py nba
python3 snippets/underdog_lobby.py --sport NFL
# DK: open https://sportsbook.draftkings.com/leagues/football/nfl, paste snippets/dk_markets_inpage.js
```

---

## Independent verification (parent agent, 13:44 UTC)

FanDuel recipe reproduced end to end:

```
warm tab on sportsbook.fanduel.com/navigation/nfl
cookies via CDP Network.getAllCookies (898 bytes jar)  ->  books/fd_ctx.json
GET  api.sportsbook.fanduel.com/sbapi/content-managed-page?page=CUSTOM&customPageId=nfl
     &_ak=FhMFpcPWXMeyZxOx&timezone=America/New_York      -> 200, 1,227,153 bytes
POST smp.ny.sportsbook.fanduel.com/api/sports/fixedodds/readonly/v1/getMarketPrices?priceHistory=1
     body {"marketIds":[…155 ids…]}                       -> 200, 400,756 bytes, 80 markets
```

`previousWinRunnerOdds` is populated and carries the prior price, e.g. one runner 5.60 -> 5.30: that is
FanDuel's own movement record, free, with no auth beyond a warm cookie jar. Sample kept at
`books/fd_prices_sample.json`.

Open issue: `content-managed-page` with `page=EVENT&eventId=34100802` returns 400 and
`customPageId=34100802` returns 404, so event-scoped ids still need lifting from the event page rather
than the league page. The league page returns a mixed board (mostly futures), so for a specific game
take ids from the rendered event page.
