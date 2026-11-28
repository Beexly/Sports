# The training corpus - sources, labels, and the rules that keep it honest

The model is only worth the labels. Every row here is a real capture with a real result attached, and every row
carries a note on where the label came from so a bad join can be traced and thrown out.

## What exists

| corpus | file / table | rows | label | source of label |
|---|---|---|---|---|
| full-game results joined to book splits | `engines/train_devig.jsonl` (`train.jsonl`) | `3,508` (`3,510`) | side won (`0`/`1`, exact landings `"push"` in `dataset.py`) | ESPN final score |
| period / prop markets (`1H`, `1Q-4Q`, `1I`, `F5`) | `engines/period_train.jsonl` (`1,139` Q/inning sample), `odds.db:period_train` (`engines/period_train_summary.json`) | `6,491` (`191` series) | `yes`/`no` resolved (`1,814` `yes` / `4,677` `no`, `27.95%` `yes`) | Kalshi settlement result |
| sharp period prices (fair) | `odds.db:pin_periods`, `pin_hist`, `engines/pin_movement_summary.json` | `7,618+` / `73k+` obs | none - this is fair value, the feature the rest is scored against | Pinnacle de-vig |
| public splits, all markets | `odds.db:splits` | `151,105+` | none | Action Network (`nfl`, `ncaaf`, `nba`, `ncaab`, `nhl`, `soccer`) |
| public splits by period code | `odds.db:periods` | `1,464+` | none | Action Network period capture |

Label balance on the full-game corpus is `1,689 / 1,785` across moneyline + spread + total rows. On the `6,491`-row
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
