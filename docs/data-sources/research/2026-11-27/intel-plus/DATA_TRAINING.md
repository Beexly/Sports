# The training corpus - sources, labels, and the rules that keep it honest

The model is only worth the labels. Every row here is a real capture with a real result attached, and every row
carries a note on where the label came from so a bad join can be traced and thrown out.

## What exists

| corpus | file / table | rows | label | source of label |
|---|---|---|---|---|
| full-game results joined to book splits | `engines/train.jsonl` | 3,474 | side won (0/1, push=0) | ESPN final score |
| period / prop markets | `engines/period_train.jsonl`, `odds.db:period_train` | growing | yes/no resolved | Kalshi settlement result |
| sharp period prices (fair) | `odds.db:pin_periods`, `pin_hist` | 7,618 / 53k obs | none - this is fair value, the feature the rest is scored against | Pinnacle de-vig |
| public splits, all markets | `odds.db:splits` | 111,954 | none | Action Network |
| public splits by period code | `odds.db:periods` | 1,464+ | none | Action Network period capture |

Label balance on the first corpus is 1,689 / 1,785 across 1,158 moneyline + 1,158 spread + 1,158 total rows - no
class skew to correct for yet, and it is reported with every rebuild so drift is visible.

## Rules

1. **Label from the result, never from a later price.** A row may not be built from anything after the period
   closes, or the model learns the future.
2. **Join on the result key, not the team nickname alone.** Nickname joins collide across leagues (`Rangers` is
   NHL and MLB); the sport is part of the key.
3. **Push is its own class on spreads and totals.** Mapping a push to a loss teaches the model to overprice exact
   landings.
4. **De-vig before using any price as a probability.** Raw implied probabilities sum over 1 by the hold.
5. **Report row counts and balance on every build.** A corpus that shrinks silently is a corpus that broke.

## Periods, props, novelty - where the labels come from

`engines/kalshi_periods.py` walks settled sports series by ticker pattern (`1H`, `TD`, `PTS`, `F5`, `TOTAL`) and
records the candlestick path before settlement. Kalshi caps a candlestick request to the market's own open->close
window and returns `yes_bid`/`yes_ask` as `close_dollars` - both learned the hard way, both in the code so the next
run does not rediscover them.

## What is deliberately still missing

- Quarter-level labels on NBA/NFL at scale: Pinnacle exposes period 1 (first half) reliably, quarters only
  sporadically, so quarter corpora stay thin until another period source is wired.
- MLB first-inning / F5: out of season at capture time, 5 matchups only.
- Ownership labels for DFS: DK publishes after lock, so it is a post-hoc join rather than a live capture.
