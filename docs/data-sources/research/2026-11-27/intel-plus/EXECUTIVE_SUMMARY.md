# Executive summary

Ten hours, seven books, three venues, one exchange API nobody documents, and a 560-series settlement audit.
Twenty-two findings, each with an artefact. Numbers are counts and probes, not adjectives.

## What a competitor does tomorrow to take share from the seven

1. **Publish the live promo-code and payout-cap comparison the books cannot keep.** Every affiliate portal is
   broken - `partners.fanduel.com` fails TLS, `affiliates.fanduel.com` is NXDOMAIN, Caesars Affiliates throws
   `unrecognized_name`, DraftKings runs T&Cs through a Google Form. Codes are per-affiliate (`COVERS350`,
   `CBSSPORTS2`, `FOXDYW`, `MAX60`, `UDPROMO`), so no canonical table exists. `docs/RULES.md`, `deep/A`.
2. **Attack Caesars with the rules it cannot match.** $3 m paid in full versus DraftKings voiding at $1.65 m,
   and cash-out without a "settled in error" clause. `divergence_matrix.csv` ranks payout caps first at 150.
3. **Quote top-of-book only where the rebate math is positive.** Polymarket nets **+0.23 per 1,000 shares** at a
   1 ? spread and **-7.99** at 0.1 ?. Kalshi's LIP pays **$1 a window**, so anything but top-of-book loses.
4. **Sell settlement transparency.** **41.4 % of 560 Kalshi sources fetch, 28.4 % are paywalled, 14.1 % dead**;
   **44.6 % name more than one source**. A source-health badge beats a fee schedule when 3 in 5 cannot be opened.
5. **Take Underdog's pick-em audience before the 2026-12-17 NC exit.** `/v2/lobby` answers 200 and 109 KB
   anonymously; the price wall is one in-page sardine token (401 without), not a login.

## The findings behind them

6. **Pinnacle's guest API is undocumented and open** - public key, 57 MB of matchups per call. Today's hold: 5.0 %
   on moneyline, 4.7 % on spread, de-vigged fair computed per market (`engines/pinnacle.py`).
7. **Action Network v2 exposes public money and ticket share per book** - 12 books, `bet_info.money.percent`.
   111,954 rows in `odds.db`. Three sides of 1,050 clear the 15-point gap (`docs/PUBLIC_BETTING.md`).
8. **Caesars returns 200 with SPA HTML when its WAF token is stale** - the silent failure that parses zero prices
   (`docs/ENDPOINTS.md`).
9. **BetUS needs the `sec-ch-ua` trio**; a correct user-agent alone is 403 (644 KB of prices behind a header set).
10. **DraftKings 403s every non-browser TLS fingerprint** and flags the IP for ~8 minutes (`Reference #18.6b01d817`).
11. **Polymarket gamma serves `{"error":"gzip_required"}` above 50 rows**, and the CLOB 403s bare urllib.
12. **Kalshi rate-limits at ~15 rapid orderbook calls**; three concurrent consumers starve it, which is why the
    lead-lag probe ran with the tape poller stopped.
13. **Detector calibration on real tape**: 36-cell grid, best cell `|z|>=2.0` precision 0.889 / recall 1.000 /
    F1 0.941 on 9 events; second half fires 9 against 65 in the first half - declared overfit (`CALIBRATION_DECISION.md`).
14. **83 steam events, 44 follow through at 120 s (53 %)** - barely better than a coin, so steam is a watch
    signal, not an entry (`docs/STEAM.md`, `steam.db`).
15. **The prop model loses to the market**: Brier 0.159 vs 0.0024 on the test split. At 0-10 ? the market went
    0 for 226; at 90-100 ? it went 103 for 103 (`docs/PROPS_HOLDOUT.md`).
16. **Correlation fits even where the level model does not**: passing yards against rushing yards phi **+0.369**,
    assists against points **+0.266** (`corr_model.py`, 8 pairs).
17. **Cash-out is reversible at four of five books**, identical "settled in error" wording; breakeven needs a
    1/(1-p) premium nobody publishes (`docs/cashout_analysis.md`).
18. **$2,306 locked profit exists in current offers** on $10,169 of capital - 22.7 % - and only free bets convert;
    a cash bet laid off at the same price is -1.01 per $100 (`docs/PROMO_ARB.md`).
19. **GSE publishes 210 sitemap URLs against Caesars' 3,667**, and 52 homepage links against Covers' 1,065
    (`seo.csv`) - a crawl-depth gap, not an analysis gap.
20. **r/sportsbook carries 634,573 members against 17 on r/Caesars**; brand subreddits are dead ends
    (`communities.csv`).
21. **Two of seven GSE audit findings were fixed live, five stand** - dated in `docs/repro_output_20261127T201030Z.txt`.
22. **Caesars sat 2.77 points behind fair on DEN -4.5 and 5.31 on PIT +4.5** at a 4.5 % hold; both passed.

## State of the corpus

`tape.db` 1.06 M rows across three venues, `ladders.db` 285 k, `odds.db` 112 k, `rules.db` 154, `surfaces.csv`
462, `settlement_audit.csv` 560, `hold.csv` from 19 k quotes, `steam.db` 83. Mirrored to Neon (`intel` schema).
51 tests pass. Missing and stated in `STATUS.md`: ads.db, latency.csv, gse_quality.csv, lead-lag pairs (probe
running), rules at 5 % of target.

Full detail and per-claim URLs: `FINDINGS.md`, `ENDPOINTS.md`, `SETTLEMENT.md`, `sources.md`.
