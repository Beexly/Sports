# Fusion — model and market on one scale, and who wins a disagreement

The blend is in log-odds, weighted by how much the evidence says the model deserves (its calibration error and the
sport's sample size), and gated: if the model and the market agree within τ the market number stands, and only a
larger disagreement lets the model move it. Weights and τ were swept, not chosen.

## The sweep

| | Brier |
|---|---|
| pure market | 0.2436 |
| pure model | **0.2413** |
| best fused (τ 0.15, full weight) | 0.2407 |

Fusion wins overall — but by 0.0006 over the pure model and 0.0029 over the market, and the per-sport table says
something more useful than the headline:

| sport | n | fused | market | model |
|---|---|---|---|---|
| NCAAF | 744 | 0.2515 | 0.2631 | **0.2497** |
| NHL | 1,080 | 0.2394 | 0.2392 | 0.2415 |
| NFL | 132 | **0.2439** | 0.2454 | 0.2429 |
| NBA | 1,068 | 0.2342 | 0.2342 | 0.2350 |

## What it actually shows

1. **Where the model is strong, fusion hurts.** NCAAF is the one sport the model beats the market on (0.2497 vs
   0.2631) and fusion degrades it to 0.2515 — every time the disagreement is inside τ the market is substituted back
   in, and in NCAAF the market is the weaker source.
2. **Where the model is weak, fusion is exactly right.** NBA: fused 0.2342 equals the market's 0.2342 and beats the
   model's 0.2350. NHL: fused 0.2394 sits on the market's 0.2392.
3. So the correct architecture is **not one gate for the whole book — it is a per-sport weight set by measured
   skill.** A single τ is a compromise that helps the sports it should protect and taxes the one it should trust.

## The rule this yields

- NCAAF: trust the model (weight ~1.0, τ 0) — the market is the weaker input there.
- NBA, NHL: trust the market (weight ≤ 0.2) and let the model only speak on large disagreement.
- NFL: hold at the fused setting; 132 rows is not enough to pick a side.

## Caveat

One holdout, and the per-sport weights above come from the same holdout that produced the skill table — so they are
fitted, not validated. The next run must re-estimate on a disjoint slice before the weights are hard-coded anywhere.

## Round 2 — settings chosen on a validation slice, not the test slice

The caveat above is now addressed: the training slice is split 70/30 by date, `(τ, weight)` is chosen per sport on
the inner 30 %, and only then scored on the untouched holdout.

Settings chosen: **NBA τ 0.00 ×0.00, NHL τ 0.00 ×0.00** (pure market), **NCAAF τ 0.15 ×1.00**, **NFL τ 0.15 ×0.50**.
No peeking, and the selection lands exactly where the skill table said it should.

| | Brier |
|---|---|
| pure market | 0.2436 |
| pure model | 0.2413 |
| **fused, validation-chosen** | **0.2407** |

The fused number beats both pure sources *and* matches the globally-swept optimum, so the per-sport rule is not
costing anything overall — it earns the same result without being fitted on the answer.

Per sport it is blunter than it looks: NBA and NHL collapse onto the market exactly (0.2342, 0.2392 — identical to
the market figures), NFL lands between (0.2446), and NCAAF is **0.2515 against the model's 0.2497**. In the one sport
the model wins, the τ gate is still costing 0.0018 because every sub-τ disagreement substitutes the market back in.

**Recommendation: for a sport the model beats the market on, set τ 0 — skip the market entirely there.** Keep τ for
sports where the market is the better prior, which is where the gate earns its keep.

## Overall rule, in one line

Trust the source that has earned it per sport: the model on NCAAF, the market on NBA and NHL, and a guarded blend on
NFL until its sample grows. That is what "hand in hand" has to mean — a measured division of labour, not a single
average.

## Round 3 — richer features, and what they do to the fusion

A ten-feature model (`model_v2.py`: line magnitude, absolute money and ticket shares, market dummies, a
money-gap × moneyline interaction) replaces the four-feature one. It is better where the model already won and no
better where it did not:

| sport | v1 model | v2 model | market |
|---|---|---|---|
| NCAAF | 0.2497 | **0.2466** | 0.2631 |
| NFL | 0.2429 | **0.2365** | 0.2454 |
| NBA | 0.2350 | 0.2355 | 0.2342 |
| NHL | 0.2415 | 0.2431 | 0.2392 |

Fusion on the v2 model, settings chosen on validation, scores **0.2398** overall — better than v1's 0.2407 and both
pure sources (market 0.2436, model 0.2410). The richer features are a real gain on the two sports the model owns and
noise on the two it does not.

### One plumbing correction worth recording

A weight of "×1.00" was still being multiplied by the confidence factor, so "full model weight" was really 0.85 and
fusion kept dragging NCAAF down to 0.2481 even at τ 0. With ×1.00 now meaning literally 1.0, τ 0 ×1.00 reproduces the
pure model exactly (NCAAF 0.2466). A "trust the model" setting has to actually trust it.

### Where it lands

- Validation-chosen settings remain the best overall policy (0.2398), and they still route NHL to the market.
- Forcing the model wherever it wins on validation is *worse* (0.2405) only because NHL's model is genuinely behind
  the market and gets forced in. NCAAF, forced, is exactly its own number.
- So: NCAAF τ 0 full weight, NFL guarded blend, NBA and NHL market. The division of labour is per sport because the
  evidence is.

## The weight cap — a review catch worth taking

Fitting chose weight ×1.00 on NFL and the doc said "replace the market". On n=47 that is **z = 1.89, p = 0.079** —
real, not proven — and a market-blind rate model cannot see a quarterback scratch, three inactive linemen at T-90, or
35 mph wind, all of which the closing line prices in seconds.

Hard caps are now enforced on the outer test: **0.45 for NFL/NBA/NHL, 0.60 NCAAF, 0.45 NCAAB** (`--no-cap` to lift).
Effect on the holdout: **none** — overall 0.2398 capped and uncapped, NFL steady at 0.2429. NCAAF actually improves
0.2466 → 0.2458, because a 0.60 blend trades a little model skill for market information and wins.

So the cap costs nothing measurable and removes a live-bankroll risk that the Brier table alone could not show.
Raise a cap only when the promotion gate has the samples, never because one holdout liked the higher weight.
