# Prop pricing and line-movement engines

Two stdlib-only Python engines, plus the maths, the failure modes and the
calibration path for each.

| file | what it is |
|---|---|
| `props_model.py` | player-prop pricing: Poisson / negative binomial / floored normal, fair odds, Shin de-vig, Kelly |
| `tests_props.py` | 47 known-answer tests for the pricing maths |
| `move_detect.py` | steam detector over a SQLite quote tape: rolling mid, z, velocity, imbalance, severity, cooldown |
| `tests_move_detect.py` | 21 tests for the detector |
| `sweep.py`, `sweep2.py` | the threshold sweeps that chose the detector defaults |

Python 3.10+. No third-party imports. `python3 -m pytest -q` and
`python3 tests_*.py` both run the suites.

---

## 1. Pricing (`props_model.py`)

### Pipeline

```
CSV season rate -> empirical-Bayes shrink -> context multipliers
                -> distribution -> P(over) ladder -> fair odds -> de-vig -> edge -> Kelly
```

**Shrinkage.** A 2-game sample cannot out-price a 60-game one:

```
rate = (total + kappa * league_prior) / (games + kappa)          kappa = 6
```

The prior is the games-weighted league mean for the same market, so the pull is
toward *that* market's average, not toward zero.

**Context.** `lambda = base * opp_def_mult * pace_mult * venue * rest(rest_days)`
with venue `{home 1.030, away 0.972, neutral 1.0}` and rest `{0: 0.930, 1: 0.958,
2: 0.988, 3: 1.000, 4: 1.012, 5: 1.020}`. Multipliers are multiplicative, which
is the standard approximation and is wrong when they interact (a bad defence
against a fast team is not 1.12 × 1.05 independent — see §3).

### Distributions

**Poisson** for counts (shots, tackles, strikeouts):

```
P(X = k) = e^-lam * lam^k / k!
```

Mean = variance = lam.

**Negative binomial NB2** for the same counts when the sample is overdispersed:

```
P(X = k) = Gamma(k + r) / (Gamma(k+1) Gamma(r)) * p^r * (1-p)^k
r = 1/alpha,  p = 1/(1 + alpha*lam)
```

Mean = lam, variance = lam + alpha*lam^2. `alpha -> 0` returns the Poisson, so
the Poisson is nested and a likelihood-ratio test picks the family rather than
a preference doing it.

**Normal** for yardage, with a hard variance floor:

```
sd = max(sd_ratio * sqrt(mu), sd_floor)      sd_ratio 0.55, sd_floor 8.0
P(over) = 1 - Phi((line - mu)/sd)
```

The floor stops a thin sample producing a 3-yard sd and a fake 90% edge.

### Crisp lines

Whole-number lines can push. Over/under are returned **conditional on no push**:

```
over  = (1 - CDF(floor(line))) / (1 - P(X = line))
under = (CDF(floor(line)) - P(X = line)) / (1 - P(X = line))
```

At lam = 2, over 2.0 is `0.323324 / (1 - 0.270671) = 0.443361`, not 0.323.

### Odds, edge, stake

Decimal = `1 + 100/|A|` (A<0) or `1 + A/100` (A>0); fair decimal = `1/p`.
Edge is model probability minus the **de-vigged** book probability. Shin (1992)
is the default because it estimates the informed share `z` instead of smearing
vig evenly:

```
pi_i(z) = (sqrt(z^2 + 4(1-z) * pi_i^2 / sum(pi)) - z) / (2(1-z)),  solve sum(pi_i) = 1
```

`z -> 0` collapses to multiplicative, `z -> 1` leaves the quotes raw. Power,
additive and multiplicative are available for comparison.

Kelly on the bet side, fractional and capped:
`f* = (p*b - q)/b`, `stake = min(0.25 * f*, 0.05)`, `b = decimal - 1`.

A leg is only bet when edge > 0.5 pt *and* EV > 1% per unit, so a high-vig book
cannot walk a marginal edge into a bet.

### Fitting

`fit(history)` returns `(lam, alpha)` by MLE. Method of moments seeds a
Nelder-Mead simplex in log-space; the LRT against `alpha = 0` (boundary
chi-square, `p = 0.5 * P(chi2_1 > LR)`) decides `overdispersed`. Below p < 0.05
alpha is reported as 0 and the Poisson rate is returned — the point estimate
alone does not switch families.

---

## 2. Movement and steam (`move_detect.py`)

Table: `quotes(ts REAL, market TEXT, side TEXT, price REAL, size REAL)`, side in
`bid|ask`, rows are updates not snapshots.

| signal | definition |
|---|---|
| mid | `(best_bid + best_ask)/2`, each side carried forward, dropped when stale |
| z | `(mid - mean) / sigma` over the window *behind* the velocity window |
| velocity | OLS `dmid/dt` over 20 s, in bps/s across the mid |
| imbalance | `(bid_size - ask_size) / (bid_size + ask_size)` |

Two details make it work:

1. **The baseline excludes the move.** z compares the current mid against the
   120 s window *minus* the last 20 s, so an in-progress move is measured
   against the level it left instead of being averaged into itself.
2. **sigma is floored at 0.8 × median spread.** A price move smaller than the
   queue's own spread is tick jitter. Without the floor, z crossed 2.5 on
   ordinary noise and precision sat at 0.23; with it, precision is 0.89.

Severity is a clipped weighted sum — z (40), velocity (25), imbalance (20),
size vs. median (15), plus 10 for a burst of ≥3 markets. Clipping means no
single term carries an event.

A fire needs `|z| >= 4`, `|vel| >= 12 bps/s`, sign agreement between z and
velocity (a big move that has stalled is a pull, not steam), imbalance leaning
the same way, and severity ≥ 70. Cooldown is 90 s per `(market, direction)`,
overridable when severity climbs 25 or displacement grows 1.6× after a 15 s gap.

`follow_through()` scores events on the signed move 60 s later — the difference
between a detector and a description.

---

## 3. Assumptions and where they break

**Independence of legs.** Every distribution is one-dimensional, so a slip of
five props is priced as five independent bets. It is not: same-game legs share
pace, weather, referee and garbage time, and the parlay price is optimistic.
Correlated overs (two receivers in a shootout) have joint mass well above the
product. Fix: simulate the game state, or apply a correlation matrix and price
the slip jointly. The engine prices single legs only and will overstate a slip.

**Injury news.** Nothing in the pipeline knows a player is questionable. The
rate is the season rate until a human edits it. The dangerous direction is
silent: a starter playing 60% of his minutes gets priced at 100%. News also
moves correlated legs (the backup's rate rises by more than the starter's falls).

**Lineup and role changes.** Trades, benchings, positional switches and
minutes limits all break the season rate. The shrink target is the league mean
for the market, so a player whose role changed is pulled toward a prior that no
longer describes him. Minutes should be modelled explicitly — rate per minute
times projected minutes — rather than per game.

**Multiplier independence.** Opponent, pace, venue and rest multiply. Pace and
defence interact (fast games against bad defences produce more possessions than
either alone) and rest is not log-linear; the table is a fudge fitted by eye.

**Yardage symmetry.** Normal assumes symmetry and no zero bound. Passing and
rushing yards are right-skewed, truncated at 0, and game-script dependent (a
blowout kills the passing volume in the fourth quarter). The floor reduces but
does not remove this. Negative binomial on yards-per-carry × carries is usually
better than a normal on yards. The floor is denominated in yards, so the normal
path is yardage-only — pointing it at a counting market (mean 9 rebounds) floors
sd at 8 and prices the ladder far too wide.

**Distributional choice on counts.** Poisson assumes mean = variance. Shots,
tackles and strikeouts are all overdispersed in practice; `alpha` must be fitted
per market, and a market whose alpha was fitted on a different population is
worse than the Poisson.

**Detector assumptions.** The tape must be a real quote stream with size; a
mid derived from last-trade prints breaks the imbalance term. Thresholds are
fitted on 1 Hz synthetic data — a 250 ms venue needs retuning, because the
velocity window and the noise scale both change. Crossed books and wide spreads
are dropped rather than repaired, so a market that goes one-sided goes dark
instead of firing.

---

## 4. Calibration

Fit is not calibration. The only acceptable evidence is out-of-sample.

**Protocol.** Hold out a full season slice (not randomly — hold out *weeks*, so
the same player-week is not in both sides). Price the holdout with the model and
the holdout book, bet only what passes the filters, then score:

- **Brier** `mean((p - y)^2)` — target ≤ 0.24 for props near a coin flip, and
  always compare against the de-vigged book's Brier on the same legs. A model
  that loses to the book's Brier is not adding information.
- **Log-loss** `-mean(y log p + (1-y) log(1-p))` — punishes confident misses,
  catches a model that is right on average and wrong at the tails.
- **ECE** over 10 buckets — the number that catches miscalibration the first
  two hide. Under 0.02 is the working target.

`props_model.calibrate()` computes all three and `reliability_table()` prints the
buckets. Run it on ≥ 1,000 holdout legs, not on 50.

**By market.** Recalibrate per market and per distribution family. Do not reuse
a counting-market alpha on a yardage market.

**Refit cadence.** Refit alpha monthly and the multipliers weekly; the shrink
kappa is the most dangerous parameter to tune because it silently re-prices every
thin sample at once.

For the detector, the analogue is the injection harness: `selftest` scores
precision and recall against labelled moves, and `follow_through` measures the
post-fire drift. A detector whose events do not drift is describing the past.

---

## 5. Verified output

`python3 tests_props.py` (47 tests, whole suite also passes under
`python3 -m pytest -q`, 68 tests total):

```
$ python3 tests_props.py
ok   test_additive_devig_symmetric
ok   test_adjusted_rate_applies_all_multipliers
ok   test_adjusted_rate_caps
ok   test_american_to_decimal_known
...
ok   test_poisson_over_half_line
ok   test_poisson_push_at_whole_line
ok   test_shin_devig_asymmetric_normalises_and_stays_between
ok   test_shrinkage_pulls_small_sample_toward_prior

47 passed, 0 failed, 47 total
```

Known answers are the arithmetic, asserted to 3 dp: Poisson lam=2 over 1.5 =
0.594 (1 - 3e^-2), over 2.5 = 0.323 (1 - 5e^-2), push at 2.0 = 0.271, conditional
over 2.0 = 0.443; NB(2, 0.5) pmf(0) = 0.25, var = 4; normal 250/40 over 249.5 =
0.5050; floored sd forces 0.1057 over 260; Kelly at 0.55/-110 = 0.055; shin on a
symmetric book returns 0.5/0.5.

```
$ python3 -m pytest -q
.................................................................... [100%]
68 passed in 1.02s
```

`python3 props_model.py demo`:

```
A Reese shrunk rebound rate: 8.882/g (raw 10.871, prior 7.667)
  line  P(over)  P(push)         book         fair  edge o/u        EV o/u  kelly  bet
   8.5   0.6711   0.0000    -190/+165    -177/+177 +0.032/-0.032 +0.024/-0.128  0.012  over
   9.5   0.5734   0.0000    +105/-125    +115/-115 +0.107/-0.107 +0.176/-0.232  0.042  over
  10.5   0.4759   0.0000    -130/+110    -120/+120 -0.069/+0.069 -0.158/+0.101  0.023  under
  11.5   0.3838   0.0000    +150/-175    +162/-162 +0.002/-0.002 -0.041/-0.032  0.000  pass

-- fit on 60-game history drawn from a known NB(8.5, alpha=0.30) --
true lam=8.500 alpha=0.3000 | recovered lam=8.817 se=0.675 alpha=0.2380 p(alpha>0)=3.89e-15 overdispersed=True
variance: obs=29.88 model=27.32 poisson=8.82
```

`python3 move_detect.py demo`:

```
synthetic tape: 14748 quotes, 15 injected moves, 8 markets, 28 min
1700001286  MKT000   up   65.653  +17.14  +55.38  +0.88  91.1  z=+17.1,vel=+55.38bps/s,bid-heavy
1700001276  MKT004 down   44.612  -10.77  -45.22  -0.54  91.1  z=-10.8,vel=-45.22bps/s,ask-heavy

scored: {'injected': 15, 'fired': 14, 'tp': 14, 'fp': 0, 'fn': 1, 'precision': 1.0, 'recall': 0.933, 'f1': 0.966}
follow-through @60s: n=14 mean=+280.0bps hit_rate=0.857
```

Across five seeds (`selftest`): injected 84, fired 75, tp 67, fp 8, fn 17,
precision 0.893, recall 0.798. Misses are the smallest injections (6% of price
over 4 s), which sit at the noise floor by design.

---

## 6. What is safe to publish

**Publishable now:** the negative-binomial counting model with a *fitted* alpha
and the Shin de-vig. Alpha is estimated from data, the Poisson is nested, and
the LRT proves the choice; the maths is checkable (47 known-answer tests) and
the shrink makes the rates defensible on thin samples. Publish its fair prices
with the alpha and the sample size attached.

**Needs a holdout first:** the normal yardage model. `sd_ratio 0.55` and the
8-yard floor are hand-set, not fitted, and the distribution is misspecified
(right-skew, bounded at 0, game-script dependent). It prices, and it prices
plausibly, but nothing in it has been validated against outcomes — run
`calibrate()` on ≥ 1,000 holdout legs and check Brier against the book before
quoting it. Same for the detector's thresholds: precision 0.89 is measured on
synthetic tapes, not on live ones.
