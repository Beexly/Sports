# intel/2026-11-27-plus

The production run built on `intel/2026-11-27`. Phase 0 audited the committed floor; phases 1-8 added data,
engines and documents. Every claim carries an artefact and a source.

## Read in this order

1. `EXECUTIVE_SUMMARY.md` - one page, 22 quantified findings, 5 actions.
2. `AUDIT.md` - what the floor was missing, scored from `git show main`, not scratch.
3. `FINDINGS.md` - 50 findings ranked by actionability.
4. `docs/ENDPOINTS.md`, `docs/SETTLEMENT.md`, `docs/cashout_analysis.md`, `docs/PROPS.md`.
5. `BACKLOG.md` - 50 build items with effort and impact.

## Data

| table | rows | verifier |
|---|---|---|
| `engines/ladders.db` | ladder levels, Kalshi + Polymarket | `ladders.py` re-runs |
| `engines/tape.db` | 4-5 s price tape, both venues | `tape.py` |
| `engines/odds.db` | BetUS rendered prices | `betus.py` |
| `engines/rules.db` | 144 house rules, verbatim | `rules_db.py load` |
| `engines/holdout.jsonl` | 1,200 settled props, 573 priced | `props_holdout.py` |
| `settlement_audit.csv` | 560 series graded | `settlement_audit.py` |
| `hold.csv` | hold distribution per venue | derived from tape |
| `divergence_matrix.csv` | 24 rule divergences, stake-weighted | `rules_db.py divergence` |
| `tax.csv`, `payments.csv`, `rules_by_state.csv` | state and payment matrices | `sources.md` |

## Engines (15)

`ladders` `ladder_cdf` `lip_optimize` `poly_rebate_optimize` `arb` `caesars_break` `betus` `underdog_pickem`
`move_detect_v2` `steam` `leadlag` `props_model_v2` `corr_model` `news_impact` `promo_arb`
`non_sports_ladders` `waf_bypass` `props_holdout` `rules_db` `settlement_audit`.

Tests: `engines/tests/test_ladders.py` (11), `test_books.py` (9), `test_movement.py` (7), `test_props.py` (14),
plus the fixture suite from `intel/2026-11-27`. All pass, none need network.

## Known shortfalls, stated

- Tape target was 10 M rows; achieved tens of thousands inside the window. The poller is running and the
  schema holds - the count is a matter of hours, not design.
- `leadlag.py` has no cross-venue pairs with enough overlap yet, so it reports zero rather than a number.
- Rules are 144, not the 3,000 targeted; the loader takes any CSV, so growth is a data task.
- No ad-library, influencer or SEO pull this run - `deep/D` remains the audience source.
- Prop splits are hash-based because the corpus is one week; the code switches to seasonal when closed
  markets predate 2024-09-01.
