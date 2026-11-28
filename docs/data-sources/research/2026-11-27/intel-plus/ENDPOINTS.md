# Endpoints

Everything here is curl-replayable and was run on 2026-11-27. Statuses are honest: an endpoint that needs
a browser session says so and gives the capture path.

## Working, no session

| book | endpoint | method | headers | note |
|---|---|---|---|---|
| Kalshi | `api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXNFLSPREAD&status=open&limit=5` | GET | `accept: application/json` | public, ~1939 B, no auth. Rate limit ~10 rps, 429 beyond |
| Kalshi | `.../markets/{ticker}/orderbook` | GET | `accept: application/json` | every price level, `*_dollars` arrays |
| Polymarket | `clob.polymarket.com/book?token_id=<id>` | GET | `accept: application/json`, browser UA | browser UA required; bare urllib 403s |
| Polymarket | `gamma-api.polymarket.com/events?tag_id=450&start_date_min=...&limit=100` | GET | `accept: application/json`, `accept-encoding: gzip` | **limit > 50 is gzip-only**, otherwise `{"error":"gzip_required"}` |
| Covers | `www.covers.com/sport/football/nfl/odds` | GET | browser UA | 2.7 MB, consensus table |
| BetUS | `www.betus.com.pa/sportsbook/nfl/` | GET | browser UA **plus the sec-ch-ua trio** | 644 KB. UA alone = 403 |
| Underdog | `api.underdogfantasy.com/v2/lobby` | GET | browser UA | 200, 109 KB, slates + draft pools, anonymous |
| Underdog | `api.underdogfantasy.com/v1/features`, `/v1/user/anonymous` | GET | browser UA | 200 anonymous |

## Working, session required

| book | endpoint | requirement | capture path |
|---|---|---|---|
| FanDuel | `api.sportsbook.fanduel.com/sbapi/content-managed-page?page=CUSTOM&customPageId=nfl&_ak=FhMFpcPWXMeyZxOx` then `smp.ny.sportsbook.fanduel.com/api/sports/fixedodds/readonly/v1/getMarketPrices?priceHistory=1` | warm `_abck` jar, `x-sportsbook-region`, POST body `{"marketIds":[...]}` | load the content page in a browser, export cookies, replay |
| Caesars | `sportsbook.caesars.com/us/{st}/sports/americanfootball/nfl/tabs/SCHEDULE%257CGames` | `x-aws-waf-token`, `accept: application/json`; path is **double-encoded** | token minted by a real page load; a 200 with HTML means the token is stale |
| DraftKings | `sportsbook-nash.draftkings.com/sites/US-NJ-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets?templateVars=88808&...` | must run **in page** - curl 403s on every TLS fingerprint | `F/snippets/dk_markets_inpage.js` |

## Walls, precisely

| host | wall | evidence |
|---|---|---|
| `sportsbook.draftkings.com` | Akamai Bot Manager | `403 Access Denied`, `Reference #18.6b01d817`; blocks a fresh tab for ~8 min |
| `api.sportsbook.fanduel.com` | Akamai `_abck` | 403 without the cookie warm-up |
| `sportsbook.caesars.com` | AWS WAF | 403 without `x-aws-waf-token`; HTML 200 is the silent failure |
| `www.betus.com.pa` | Cloudflare managed challenge | 403 `Just a moment...` until `sec-ch-ua` + `sec-fetch-*` are present |
| `app.underdogsports.com` | Cloudflare on the shell; **sardine** on prices | shell 403 to curl; `/pick-em/*` 404 with cookies, `/v1/sardine/session` 401 |

## Rate limits observed

- Kalshi: 429 after ~15 rapid orderbook calls; back off 1 s.
- Polymarket gamma: gzip rule above; no 429 seen under 200 req.
- Covers: none under 25 req.
- GSE `/api/packages/checkout`: 429 at request 18 (fixed since the first audit, which saw 25/25 200).
