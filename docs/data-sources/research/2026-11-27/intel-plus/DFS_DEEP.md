# DFS, deeper - the metrics that decide a tournament (and where the real data still is)

The optimiser maximises points. Tournaments are not paid on points, they are paid on the top of a heavy-tailed
distribution against a field that owns the same players. So the intelligence layer measures three things the
optimiser cannot see: the ceiling, the duplication, and the payout curve.

## 1. Ceiling, not projection

Per player, projections are simulated log-normal with a position volatility (`dfs_metrics.VOL`: 0.55 QB up to 0.90
DST) and lineups are scored by their **99th percentile**, not their mean. A median-optimal lineup wins cash and
loses tournaments - the simulation makes that explicit instead of leaving it to instinct.

Stacks are modelled: a WR or TE paired with the same-team QB gets a correlation bump keyed to that team's simulated
total. It is a crude covariance and it is honest about being one.

## 2. Duplication is a metric with units

The chance a rival fields your exact lineup is `prod(ownership)`; the expected number of rivals on it is
`(field - 1) * prod(ownership)`. With eight legs at 10 % each, that is 1-in-100 million single-entry and ~10 rivals in a
100 k field - which is why the metric is computed and printed per lineup rather than assumed. **The ceiling and the
duplication pull against each other**; a portfolio has to trade them, and `dfs_metrics.py` reports both so the trade
is visible.

## 3. Portfolio, not lineup

`build_portfolio` jitters the projection world, rebuilds, and accepts a lineup only if it overlaps every accepted
lineup by at most `--max-overlap` players and respects an exposure cap. Twenty entries are twenty lineups, not one
lineup with twenty spellings - the failure mode that turns a 150-max entry into one bet placed 150 times.

## 4. ROI needs the payout curve, and we do not have it yet

Payout structure exists in the contest payload (`payoutSummary`, `payoutDescriptions`) but the current `roi()` is a
crude band-credit approximation, not a real rank simulation. It is labelled crude in the code rather than dressed up.

## Where the real data still is

- **Ownership before lock is inference.** DK publishes after lock. `engines/dk_ownership.py` parses post-lock contest
  standings CSV exports (`%Drafted` column + `Lineup` slot fallback) and evaluates `dfs.estimate_ownership` MAE;
  `www.draftkings.com/contest/exportfullstandingscsv/{id}` returns `HTTP 401` without an authenticated DK session
  cookie, so post-lock CSV ingestion runs from `--csv <standings.csv>` or `--contest-id` + `--cookie-file`.
- **Projections & live Week 12 pool (`DraftGroupId 157066`).** `engines/dk_draftables.py` pulls the real unblocked
  9-game NFL Week 12 Sunday Main Slate pool from `www.draftkings.com/lineup/getavailableplayers?draftGroupId=157066`
  (`480` raw players -> `399` active draftables after excluding `81` `OUT`/`IR`/disabled entries -> saved to
  `engines/fixtures/draftables_20261128.json`, `63,362` B).

## Honest state of this engine

Runs deterministically across `PYTHONHASHSEED` values (`teams = sorted(...)`) and is tested offline (`test_dfs.py` 6,
`test_dfs_metrics.py` 4, `test_dk_and_snapshot.py` 7) and executed over the real Week 12 `DraftGroupId 157066` pool
(`max_per_team=3`, `$50,000` cap):
- `dfs.py` 8-slot (`QB,RB,RB,WR,WR,TE,FLEX,DST`): `$49,900/$50,000`, `proj 144.1`, `est-own 10.9%`, `lev 0.99`.
- `dfs.py` 9-slot DK Classic (`QB,RB,RB,WR,WR,WR,TE,FLEX,DST`): `$50,000/$50,000`, `proj 138.3`, `est-own 10.2%`.
- `dfs_metrics.py` (`10` lineups, `2,000` sims, `field 147,058` matching Contest `198107824`): median 99th-percentile
  ceiling `282.6`, best `312.1`. Volatility constants remain conventional (`VOL`) and `roi()` remains a band-credit
  approximation.
