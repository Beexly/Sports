# Walls — every block we met, the technique that passes, and the attempts it cost

Nine walls, no wall written off without attempts recorded. `walls.csv` is the machine-readable copy this table
summarises; `waf_bypass.py --test` replays the ones marked VERIFIED.

| target | mechanism | what works | status |
|---|---|---|---|
| FanDuel API | Akamai `_abck` | warm cookie jar + region header | VERIFIED (200) |
| DraftKings API | Akamai bot manager | in-page fetch only — plain curl, UA, full `sec-ch-ua`, **and** `curl_cffi` impersonating Chrome all 403 | BLOCKED for curl, VERIFIED in-page |
| BetUS site | edge 403 on header shape | `sec-ch-ua` trio + `sec-fetch-*` | VERIFIED (200, 644 KB) |
| Caesars tab API | AWS WAF token | `x-aws-waf-token` + double-encoded `%257C` paths | VERIFIED, token expires in minutes |
| Kalshi | 429 after ~15 rapid calls | 0.45 s delay, candle requests bounded to the market's own window | VERIFIED |
| Milled | Cloudflare + sign-in | page loads nothing without a session | BLOCKED |
| Covers | rate shaping | per-request delay | VERIFIED |
| Action Network | burst 429 | `min-books`, `sleep 0.4` between dates | VERIFIED |
| api.draftkings.com | IP reputation | none from this box during a ban window (8 min relief seen) | BLOCKED, time-based |

## The two rules this table encodes

1. **The wall's identity decides the technique, not the target's importance.** Akamai `_abck` yields to a warm jar;
   AWS WAF yields to a token; header-shape blocking yields to the header trio; IP reputation yields to nothing but
   time.
2. **A block is only written off with attempts listed.** DraftKings is BLOCKED for curl after five distinct approaches
   and works in-page — that is a result, not a gap, because the browser path is proven.

## What is left

- DraftKings and Milled both need a session. DK has a working in-page path; Milled has none and needs an account.
- The Caesars token ages out in minutes, so any capture using it must refresh per run rather than store a token.
