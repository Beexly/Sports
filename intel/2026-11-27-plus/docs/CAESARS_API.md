# Caesars — the internal wagering API, mined out of the bundle

The web app is an Expo (React Native for web) build: one 22.7 MB `index-*.js`, refreshed hashes per release. It is a
fat bundle, which is why mining it beats guessing. Grepping it for `ApiUrl` and `BaseUrl` produced the internal host
that the public site never prints:

```
ApiUrl: "https://api.americanwagering.com/"
```

`api.americanwagering.com` is Caesars' wagering estate (American Wagering is the Caesars subsidiary brand). It is
behind the same AWS WAF as the tab API: **403 to curl on every path tried**, including with the `sec-ch-ua` trio,
and **200 from page context** where the WAF cookies ride along.

## Endpoints recovered from the bundle

| path | state | carries |
|---|---|---|
| `/configs/sportsbook/{state}/splash` | **200 from page**, `{"splash":{"splashStatus":"DISABLED"}}` | maintenance / splash gate |
| `/configs/sportsbook/forced-update-details` | called on boot | client version gating |
| `/regions/us/locations/{state}/brands/{brand}/sb/ofrep/v1/evaluate/flags` | called on boot, CORS-blocked to a bare fetch | feature flags per state and brand |
| `/v5/home/tabs` and `/v4/live/tabs` | paths in the bundle | home and live tab content |
| `/regions/us/locations/{state}/locations/{jur}/brands/{brand}/sb/user-preferences/…` | path fragment | per-jurisdiction preferences |
| `/payments/v1/{brand}/{playerId}/ack-ny-deposit`, `/payments/v2/…/deposit-limits[/history]`, `/payments/v2/…/deposit-limit-options` | path fragments | deposit limits, NY ack flow |
| `/identity/mfa/{id}/authenticate` | path fragment | MFA |
| `/rfp/api/v3/czr/referrer/status` | 403 even in page tests | referrer check |

Pattern worth noting: every data path is **state + brand + jurisdiction scoped**
(`regions/us/locations/{nj}/brands/{czr}/…`), so a scraper needs the state and the brand string, not just a path.

## What this changes

- The tab JSON we already used needs a WAF token that goes stale in minutes. The bundle now yields the **canonical
  host and path family**, so a future capture can mint the token against the right origin instead of a guessed one.
- Config endpoints are the cheapest liveness and gate read on the whole estate: if `/configs/sportsbook/nj/splash`
  answers, the estate is up and the WAF is passing this client.

## Open items

- The `/us/nj/sports/{sport}` SPA route 404s from a cold load of this bundle, so sport-page paths need to come from
  in-app navigation, not from guessed URLs.
- `fetch` from page context fails on the `ofrep` and `tabs` paths (preflight), while `splash` succeeds — the app uses
  XHR with its own headers, so an in-page XHR hook (not `fetch`) is the way to capture those bodies.
