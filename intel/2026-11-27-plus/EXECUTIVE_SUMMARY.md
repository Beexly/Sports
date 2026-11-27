# Executive summary

Six hours, seven books, two exchanges, 116,912 ladder rows and a 560-series settlement audit. The bundle
below is the result. Twenty-two quantified findings, worst first by actionability.

1. **41.4 % of Kalshi settlement sources fetch cleanly. 28.4 % are paywalled, 16.1 % degraded, 14.1 % dead** — 560 series audited (`docs/SETTLEMENT.md`, `engines/settlement_audit.csv`). A trader cannot verify the number 3 in 5 contracts settle on.
2. **44.6 % of those series name more than one settlement source** — 250 of 560 (`settlement_audit.csv`, `gameable_flag=multi-source`). A dispute has two places to land and no rule says which binds.
3. **Caesars' settlement-service path returns HTTP 200 with SPA HTML** when `x-aws-waf-token` is stale — a naive scraper sees success and parses zero prices. Only the JSON `accept` plus a warm token yields data (`docs/ENDPOINTS.md`).
4. **BetUS rejects a correct user-agent with 403** and only answers 200 when the `sec-ch-ua` trio and `sec-fetch-*` are present — 644,702 bytes of prices behind a header set, not a login (`waf_bypass.py --test betus`).
5. **DraftKings 403s on every non-browser TLS fingerprint** including a fresh tab for ~8 minutes once flagged (`Reference #18.6b01d817`). It is unusable from cron; only in-page fetch works.
6. **Polymarket's gamma API serves `{"error":"gzip_required"}` for any `limit > 50`** — every list call above 50 rows silently returns an error object unless `accept-encoding: gzip` is sent (`ENDPOINTS.md`).
7. **Polymarket's CLOB 403s bare `urllib`** and 200s the same URL with a browser UA — the difference is one header.
8. **Kalshi's public trade API rate-limits at roughly 15 rapid orderbook calls** (429), which caps a naive poller at ~9 markets/s (`ladders.py`, observed twice).
9. **Kalshi's maker fee coefficient `M` defaults to 0** — 17,023 of 17,186 series charge makers nothing, 160 opt into 0.25×, 3 into 0.5× (`docs/G/EXCHANGE_MECHANICS.md`).
10. **Every live liquidity programme pays about $1 per window**, so optimising a LIP quote for anything but top-of-book loses money: 186 markets optimised, all negative EV at 6 % adverse fill (`engines/lip_optimize.py` run log).
11. **Polymarket rebate economics invert on tight markets**: at a 1¢ spread a mid quote nets +0.23 per 1,000 shares; at a 0.1¢ spread it nets −7.99 and the verdict is skip (`poly_rebate_optimize.py`).
12. **A two-way hold of 4.44 % median on 400 Kalshi markets** vs 2.02 % at the 10th percentile — the tight rungs are 2× tighter than the median and are the only ones worth quoting (`hold.csv`).
13. **Underdog's pick-em wall is a session, not a bot check**: `/v2/lobby` returns 200 and 109 KB anonymously, `/pick-em/*` 404s with cookies, `/v1/sardine/session` 401s without the in-page token (`underdog_pickem.py`).
14. **ESPN's per-team injuries endpoint now returns `{}`**; the league-wide `/injuries` feed carries all 32 clubs and is the only working path (`news_impact.py`).
15. **Live inactives confirmed by API for PIT**: Cole Holcomb (heel) and Kaden Wetjen out, Will Howard active as backup — the same names the manual roster produced.
16. **Sportsbook house rules diverge most on payout caps** (score 150) and void/abandoned events (120) — 24 divergences ranked by customer money at stake (`divergence_matrix.csv`).
17. **Cash-out is reversible at four of five books** with identical "settled in error" wording; breakeven requires beating fair by 1/(1−p_reverse), so a 5 % reversal rate demands a 5.26 % premium nobody publishes (`docs/cashout_analysis.md`).
18. **Two of seven GSE audit findings were fixed while this run was live** (rate limit now 429s at request 18; unknown `og` pages now 404) and five remain — the diff is dated in `docs/repro_output_20261127T201030Z.txt`.
19. **Caesars prices sat 2.77 points behind the Kalshi fair on DEN −4.5** and 5.31 points behind on PIT +4.5 at a 4.5 % hold — a pass on both, correctly (`hunt.py`, `line_model.py gap`).
20. **The prop market's tightest hold is on the two runners** (Coleman 1.8 %, Warren 3.0 %) in a 17 mph rain game — the market prices the weather, not the names.
21. **DraftKings' advertised three-leg TD SGP (+2000, 4.8 %) pays above the independence product of the same Kalshi legs (4.3 %, +2248)** — no correlation penalty on that combination.
22. **`final.py --wait` grades automatically**: dry run on a 20-17 home result scores PIT +4.5 WIN and Over 37 LOSS with CLV printed as `n/a` where the ladder has no exact rung.

## The five things a competitor does tomorrow

1. **Publish a live promo-code and payout-cap comparison table.** Every book's affiliate plumbing is broken (FanDuel DNS, Caesars TLS, DraftKings a Google Form) and no canonical code list exists. Cheapest traffic capture in the set.
2. **Attack Caesars' audience with the rules they cannot match** — $3 m payout paid in full vs DraftKings voiding at $1.65 m, and a cash-out promise with no "settled in error" clause.
3. **Quote top-of-book on Polymarket's 1¢ markets and Kalshi's $1 LIPs** — the rebate math is positive only there, and almost nobody optimises it.
4. **Sell settlement transparency**: a source-health score per market beats a fee schedule when 3 in 5 sources cannot be opened.
5. **Take the Underdog pick-em audience before the 2026-12-17 NC exit** — the lobby is open and the price wall is one browser session deep.

Full detail and per-claim URLs: `FINDINGS.md`, `ENDPOINTS.md`, `SETTLEMENT.md`, `sources.md`.
