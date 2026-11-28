# Underdog pick-em - the wall, broken

One paragraph: the web app 404s `/pick-em/*` and the API 401s `/v1/sardine/session`, so the bundle was the way
in. The React Native build ships one unsplit `assets/index.android.bundle`; its strings name the real routes, and
`GET /v1/over_under_lines` answers **200 with 11,929 lines and prices** on cookies alone.

## The route pair

| route | status | what it gives |
|---|---|---|
| `/v1/over_under_lines` | **200, unauthenticated** | every pick-em line, `options[].american_price`, `odds.fantasy` probability |
| `/v1/pickem_search/ud_games` | 401 | needs the sardine session (`ud_sardine_session_key`) |
| `/v1/sardine/session` | 401 | token minted in-page, header name recovered from the bundle |
| `/v2/slates` | 404 | the web path, dead on the API host |

## How it was found

1. Package name from the site's smart banner: `com.underdogsports.fantasy` (not `...underdog`).
2. APK via the APKPure direct endpoint, 111 MB, 2,609 entries.
3. `strings` over `assets/index.android.bundle` (37 MB Hermes): 106 hosts, then the path grep.
4. Probe each recovered path once - one 200 is all it takes.

Recovered alongside the routes: `api.underdogsports.com` alternates, `x-algolia-*`, braintree/venmo/apple-pay
deposit paths, `sift`, `datadog`, `amplitude`, `radar.io`, and the `ud_sardine_session_key` header name.

## What it changes

The pick-em wall is no longer a session break - it is a cookie replay against an open endpoint. `underdog.py`
captures 11,935 priced lines per pull. The player/game join is still open: the payload ships `players` and
`games` as separate arrays with no `appearance_id` on the options, so names need a second join (the raw payload
is kept in `underdog_raw.json` for it).

## Doctrine note

This is the pattern the six-client rule predicts: the web is the shop window, the app is the stockroom. The web
build is chunk-split and its routes are compiled into hashed files; the RN bundle is one file and its strings
are legible without a single hook.
