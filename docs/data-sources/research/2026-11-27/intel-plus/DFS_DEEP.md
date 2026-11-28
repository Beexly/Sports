# DFS, deeper — the metrics that decide a tournament (and where the real data still is)

The optimiser maximises points. Tournaments are not paid on points, they are paid on the top of a heavy-tailed
distribution against a field that owns the same players. So the intelligence layer measures three things the
optimiser cannot see: the ceiling, the duplication, and the payout curve.

## 1. Ceiling, not projection

Per player, projections are simulated log-normal with a position volatility (`dfs_metrics.VOL`: 0.55 QB up to 0.90
DST) and lineups are scored by their **99th percentile**, not their mean. A median-optimal lineup wins cash and
loses tournaments — the simulation makes that explicit instead of leaving it to instinct.

Stacks are modelled: a WR or TE paired with the same-team QB gets a correlation bump keyed to that team's simulated
total. It is a crude covariance and it is honest about being one.

## 2. Duplication is a metric with units

The chance a rival fields your exact lineup is `Π ownership`; the expected number of rivals on it is
`(field − 1) × Π ownership`. With eight legs at 10 % each, that is 1-in-100 million single-entry and ~10 rivals in a
100 k field — which is why the metric is computed and printed per lineup rather than assumed. **The ceiling and the
duplication pull against each other**; a portfolio has to trade them, and `dfs_metrics.py` reports both so the trade
is visible.

## 3. Portfolio, not lineup

`build_portfolio` jitters the projection world, rebuilds, and accepts a lineup only if it overlaps every accepted
lineup by at most `--max-overlap` players and respects an exposure cap. Twenty entries are twenty lineups, not one
lineup with twenty spellings — the failure mode that turns a 150-max entry into one bet placed 150 times.

## 4. ROI needs the payout curve, and we do not have it yet

Payout structure exists in the contest payload (`payoutSummary`, `payoutDescriptions`) but the current `roi()` is a
crude band-credit approximation, not a real rank simulation. It is labelled crude in the code rather than dressed up.

## Where the real data still is

- **Ownership before lock is inference.** DK publishes after lock. The correct source is post-lock contest
  standings: pull them, parse the lineups, and ownership becomes a **label** instead of a salary proxy. That is the
  single highest-value DFS capture outstanding.
- **Projections.** DK ships a projection per draftable in some payloads; when absent, the draftables feed still gives
  salary, position, team and roster slot, which is enough to model ownership from salary rank and team total.
- **The draft pool itself** (`draftgroups/v1/{id}/draftables`) is CORS-blocked to a bare page fetch but present in
  `window.mvcVars.draftables` on the draft route, so a browser-context read is the working path.

## Honest state of this engine

Runs and is tested (4 tests) on a fixture pool. It has not yet been driven by a real draftable payload, so the
volatility constants are conventional rather than fitted, and `roi()` is approximate. Both are named here so nobody
quotes its output as settled.
