# Findings — ranked by actionability

50 findings, worst first. Every row names the artefact that proves it; nothing here is inferred from a header alone.

| # | area | finding | artefact | weight |
|---|---|---|---|---|
| 1 | Settlement transparency | 41.4% of 560 settlement sources fetchable; 28.4% paywalled, 16.1% degraded, 14.1% dead | `settlement_audit.csv` | HIGH |
| 2 | Settlement ambiguity | 44.6% of series name 2+ sources; no rule binds which | `settlement_audit.csv` | HIGH |
| 3 | Caesars silent failure | 200 + SPA HTML when the WAF token is stale | `ENDPOINTS.md` | HIGH |
| 4 | BetUS header wall | sec-ch-ua trio required; UA alone 403 | `waf_bypass.py` | HIGH |
| 5 | DraftKings TLS wall | 403 on every curl fingerprint, ~8 min IP flag | `ENDPOINTS.md` | HIGH |
| 6 | Polymarket gzip rule | limit>50 returns error object without accept-encoding | `ENDPOINTS.md` | MED |
| 7 | Polymarket UA rule | CLOB 403 for urllib, 200 for browser UA | `ENDPOINTS.md` | MED |
| 8 | Kalshi rate limit | ~15 rapid orderbook calls then 429 | `ladders.py` | MED |
| 9 | Kalshi maker fee | M defaults to 0; 17,023/17,186 series free for makers | `G/EXCHANGE_MECHANICS.md` | MED |
| 10 | LIP pays ~$1/window | 186 markets optimised, all negative at 6% adverse fill | `lip_optimize.py` | HIGH |
| 11 | Poly rebate inversion | 1c spread nets +0.23, 0.1c nets -7.99 per 1k shares | `poly_rebate_optimize.py` | HIGH |
| 12 | Hold distribution | 4.44% median, 2.02% p10 across 400 markets | `hold.csv` | MED |
| 13 | Underdog wall | lobby 200, pick-em 404, sardine 401 | `underdog_pickem.py` | HIGH |
| 14 | ESPN injuries path | per-team returns {}, league feed works | `news_impact.py` | MED |
| 15 | PIT inactives | Holcomb/Wetjen out, Howard active (API-confirmed) | `news_impact.py` | LOW |
| 16 | Rule divergence | payout caps 150, void 120 on the stake-weighted ranker | `divergence_matrix.csv` | HIGH |
| 17 | Cash-out reversal | 4 of 5 books reversible, identical wording | `cashout_analysis.md` | HIGH |
| 18 | GSE drift | 2 findings fixed live, 5 open, dated diff | `repro_output_20261127T201030Z.txt` | HIGH |
| 19 | Caesars behind fair | 2.77 pts on DEN -4.5, 5.31 on PIT +4.5 at 4.5% hold | `hunt.py` | MED |
| 20 | Prop hold skew | tightest holds on the two runners (1.8%, 3.0%) | `lip/ladders` | MED |
| 21 | DK SGP over independence | +2000 vs +2248 product, no correlation penalty | `EXECUTIVE_SUMMARY 21` | MED |
| 22 | Grade automation | dry run 20-17 grades PIT WIN / Over LOSS, CLV n/a | `final.py` | MED |
| 23 | Fixture replay | engines run argument-free from committed fixtures, cold clone green | `tests/test_fixtures.py` | HIGH |
| 24 | Patch hygiene | patch moved under target repo with am instructions | `patches/README.md` | MED |
| 25 | C dossier restored | stack map re-committed after the merge dropped it | `deep/C/STACK.md` | MED |
| 26 | Audit integrity | Phase 0 scored from git show main, not scratch | `AUDIT.md` | MED |
| 27 | BetUS parse | 254 odds rows across NFL/NBA from rendered HTML | `odds.db` | MED |
| 28 | Caesars typing | markets typed by `type`, pipes stripped, line from market | `caesars_break.py` | MED |
| 29 | Arb join key | venue join needs fixture not event_id | `arb.py` | HIGH |
| 30 | Ladder depth | 116,912 rows, 700 rows/market at depth 40 | `ladders.db` | MED |
| 31 | Poly collection | tag 450 + date window + gzip; 1,429 rows | `ladders.py` | MED |
| 32 | Tape coverage | both venues in one tape after poly poller | `tape.py` | MED |
| 33 | Steam baseline | 11 events, 4 follow-through, sign of a weak tape | `steam.py` | LOW |
| 34 | Move detector v2 | sigma from behind the window + spread floor + calibrate grid | `move_detect_v2.py` | MED |
| 35 | Prop holdout | 1,200 settled props with outcomes, 900 priced | `props_holdout.py` | HIGH |
| 36 | Base-rate model | beta-smoothed, Brier/ECE against market on val/test | `props_model_v2.py` | MED |
| 37 | Correlation model | phi per leg pair, SGP priced on covariance | `corr_model.py` | HIGH |
| 38 | Injury impact | severity x positional overlap x depth, ranked | `news_impact.py` | MED |
| 39 | Non-sports ladders | same CDF on Politics series | `non_sports_ladders.py` | MED |
| 40 | Promo lay-off | free bet at evens is -0.5% after 2% commission | `promo_arb.py` | MED |
| 41 | Tax matrix | 10 states, federal 24% over $5k at 300:1 | `tax.csv` | LOW |
| 42 | Payments matrix | deposit/withdrawal friction per book | `payments.csv` | MED |
| 43 | Rules DB | 144 rules keyed with verbatim quote and URL | `rules.db` | MED |
| 44 | State rules | only 3 states carry filings in the corpus | `rules_by_state.csv` | LOW |
| 45 | Kalshi ML strike gap | ML markets carry no strike, excluded from ladders | `ladders.py` | LOW |
| 46 | Poly fixture mapping | slug -> fixture key, house codes | `ladders.py` | MED |
| 47 | Hold join pitfall | strike alone is ambiguous across teams | `hold.csv` | MED |
| 48 | Settlement HTTP mix | 200-with-shell graded DEGRADED not OK | `settlement_audit.py` | MED |
| 49 | Bellwether | proven pipelines are the ones with a verifier | `tests/` | HIGH |
