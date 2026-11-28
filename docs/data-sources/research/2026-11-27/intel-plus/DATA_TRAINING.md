# The training corpus - sources, labels, and the rules that keep it honest

The model is only worth the labels. Every row here is a real capture with a real result attached, and every row
carries a note on where the label came from so a bad join can be traced and thrown out.

## What exists

| corpus | file / table | rows | label | source of label |
|---|---|---|---|---|
| full-game results joined to book splits | `engines/train_devig.jsonl` (`6,504`), `engines/train_devig_initial_3508.jsonl` (`3,508`), `engines/train.jsonl` (`6,517`) | `3,508` initial (`8a2dc66cd`) -> `6,504` expanded (`origin/intel/2026-11-27-plus`) | side won (`0`/`1`, exact landings `"push"` in `dataset.py`) | ESPN final score |
| period / prop markets (`1H`, `1Q-4Q`, `1I`, `F5`) | `engines/period_train.jsonl` (`6,491` rows on disk, `0` null `close_ts`), `engines/period_train_summary.json` | `6,491` (`191` series) | `yes`/`no` resolved (`1,814` `yes` / `4,677` `no`, `27.95%` `yes`) | Kalshi settlement result |
| sharp period prices (fair) | `engines/pin_periods.csv` (`7,618` rows), `engines/pin_movement_summary.json` (`3,534` main-line rows across `6` timestamps, `574` series `>= 6` snapshots) | `7,618` / `3,534` clean loop obs | none - this is fair value, the feature the rest is scored against | Pinnacle de-vig |
| public splits, all markets | `odds.db:splits` | `151,105+` (`112,799` initial snapshot) | none | Action Network (`nfl`, `ncaaf`, `nba`, `ncaab`, `nhl`, `soccer`) |
| public splits by period code | `odds.db:periods` | `2,440+` (`1,464` initial) | none | Action Network period capture |

Label balance on the initial `3,508`-row full-game corpus is `1,689 / 1,785` (median hold `4.92%`, holdout `0.0019` Brier delta vs fair, `ECE 0.0166` raw / `0.0185` fair); on the expanded `6,504`-row de-vigged corpus (`origin/intel/2026-11-27-plus`), median hold is `4.78%`, holdout (`n=2,386` after `20261110`) Brier improves from `0.2429` market fair to `0.2401` model (`0.0028` delta), and `ECE` is `0.0230` (live `train.jsonl` `6,517`-row `ECE` is `0.0290`). On the `6,491`-row
`period_train` corpus (`engines/period_train_summary.json`), balance by family is:
- `1H` (`151` series): `5,127` rows (`1,346` `yes` / `3,781` `no`)
- `QUARTER` (`1Q`-`4Q`, `30` series): `1,134` rows (`365` `yes` / `769` `no`)
- `1I_F5` (`1I` + `F5`, `3` series): `105` rows (`37` `yes` / `68` `no`)
- `OTHER` (`2H`/props, `7` series): `125` rows (`66` `yes` / `59` `no`)

Multi-strike Kalshi ladders resolve `no` on out-of-the-money rungs (`27.95%` overall `yes` rate), so models trained on
`period_train` must condition on `first_mid` / `strike` rather than assuming a `50/50` unconditional base rate.

## Rules

1. **Label from the result, never from a later price.** A row may not be built from anything after the period
   closes, or the model learns the future.
2. **Join on the result key, not the team nickname alone.** Nickname joins collide across leagues (`Rangers` is
   NHL and MLB); the sport is part of the key.
3. **Push is its own class on spreads and totals.** Mapping a push to a loss teaches the model to overprice exact
   landings (`engines/dataset.py` emits `"push"` and `model_baseline.py` excludes `"push"` from binary Brier).
4. **De-vig before using any price as a probability.** Raw implied probabilities sum over 1 by the hold.
5. **Report row counts and balance on every build.** A corpus that shrinks silently is a corpus that broke.

## Periods, props, novelty - where the labels come from

`engines/kalshi_periods.py` walks settled sports series by comma-separated ticker patterns (`1H`, `1Q,2Q,3Q,4Q`, `1I,F5`,
or `ALL`) and records the candlestick path before settlement. Kalshi caps a candlestick request to the market's own
open->close window and returns `yes_bid`/`yes_ask` as `close_dollars` - both learned the hard way, both in the code so
the next run does not rediscover them.

## What is deliberately still missing

- Live MLB `1I` / `F5` depth: MLB is out of season in late November (`105` settled historical Kalshi `1I`/`F5` rows captured; live Pinnacle `1I`/`F5` awaits spring).
- Unauthenticated live DraftKings ownership export: `engines/dk_ownership.py` parses post-lock contest standings CSVs into real `%Drafted` labels, while `www.draftkings.com/contest/exportfullstandingscsv/{id}` requires an authenticated DK session cookie (`HTTP 401` anonymously).
