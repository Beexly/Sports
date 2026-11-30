# Corpus-derived prop gates (2026-11-30)

## The problem

Stage 5's antigrift audit is eight checks with hand-picked constants: edge between 0.035 and 0.120, probability between 0.515 and 0.720, Venn-Abers width under 0.28, lower bound within 0.025 of breakeven. Those numbers came from nowhere. Meanwhile the machine holds:

| Asset | Count |
|---|---|
| Foundry primitives (extracted, cited) | **2,735** |
| Documents in `corpus_queue` | **17,257** |
| Executable equation catalog | **12,304** |
| Books behind the corpus | 600+ |
| PDFs in Drive and Downloads | 8,000+ |

An eight-check gate over that library is indefensible. The gates below are derived from named primitives instead, and every threshold carries the primitive id that justifies it.

## The five gates

**1. Selection-bias deflation** — `7f0f084cdb020856:p2`
"Argmax selection inflates observed location-conditional conversion rates." Ranking 67 props and taking the top ones means the survivor's edge is inflated by the winner's curse. The gate deflates first: `p_adj = Φ(Φ⁻¹(p) − sqrt(2 ln N)·SE)`. Measured on tonight's board this costs 2.0 to 2.5 probability points before anything else is considered.

**2. Hoeffding sample floor** — `49ef6f06a351a3f7:p1`, `:p4`
`n ≥ ln(2|F|/δ) / (2ε²)`. With |F| = 32 candidate models and δ = 0.05, a 5% tolerance needs **1,431** settled props per family; a 10% tolerance needs **358**. The gate reports both so the gap is never hidden.

**3. Multinomial CI must exclude zero** — `62af700cfd3180fa:p5`
The corpus gives the exact same-survey interval for the difference of two proportions, including the covariance term: `var = (p₁ + p₂ − (p₁ − p₂)²) / n`. This is stricter than the independent-samples interval, and it is why a 10-point edge on 400 samples still includes zero.

**4. Reliability shrinkage** — `3178b5fdce0fc1a5:p5`, `d38c2cd65c3f310d`
"Observations regress to the mean through time." Projections are shrunk toward the positional prior with weight `n/(n+k)`, k = 5. The gate records how far the shrunk mean moved from the raw one.

**5. Mean-risk objective** — `0f7a15a9e46c43f2`
`argmax E[V] − λ·ρ(L)` with λ = 0.35 applied to the standard error. Ranked by risk-adjusted score, not raw probability.

## Result on tonight's 20 Stage-5 publishable props

After selection deflation, the sample floor, and the CI test, **3 of 20 survive**:

| Play | p | p_adj | edge | n | CI low | score |
|---|---|---|---|---|---|---|
| Quincy Williams tackles+assists UNDER 3.5 | 0.585 | 0.578 | +0.054 | 4,099 | +0.022 | +0.051 |
| Schwesinger tackles UNDER 5.5 | 0.572 | 0.565 | +0.041 | 4,099 | +0.009 | +0.038 |
| Quincy Williams tackles+assists UNDER 7.5 | 0.568 | 0.560 | +0.037 | 4,099 | +0.005 | +0.034 |

Everything else drops, including the three plays I had ranked highest all night:

- **Mendoza rush yds UNDER 18.5** — n = 348 misses the 358 floor by ten samples, CI low −0.049.
- **Watson carries UNDER 6.5** — same, CI low −0.056.
- **Sampson carries UNDER 5.5** — same, CI low −0.086.

That is the honest finding. The carry and rush-volume families have 348 settled observations. The corpus's own bound says 358 are needed for 10% precision. We are ten samples short of being able to claim the edge at all, and the confidence interval confirms it by including zero.

Only the tackle markets clear, because they have 4,099 settled observations, which is eleven times the floor.

## Why this is an improvement, not a regression

Earlier tonight I shipped 20 publishable props and called it a breakthrough. Under the corpus's own statistics, 17 of those were unsupported. The gate did not get stricter out of caution; it got stricter because the library says what precision requires, and we can now cite the page.

## What to do about the thin families

1. **Ingest settled props continuously.** Carries needs 10 more settled observations to clear 10% and roughly 1,080 more to clear 5%. The box-score cache already holds 39 games; extending it to the full season fixes this.
2. **Shrink before ranking, not after.** Reliability shrinkage belongs in Stage 3/4 projections, not in a gate.
3. **Per-family isotonic maps.** Receptions has 846 samples and ranking skill but no Brier skill; an isotonic map would convert the ranking into a calibrated probability.
4. **Report the floor on every card.** A prop that fails the sample floor should say "n = 348, need 358", not just "PASS".

## Files

- `scripts/calibration/corpus_derived_prop_gates.py` — the gates, citations, config
- `tests/calibration/test_corpus_derived_prop_gates.py` — 8 tests, all passing
- `data/calibration/corpus_primitive_citations_2026.json` — citation cache with verification
- `scripts/ops/autonomous_pregame_board.py` — wires the verdict onto every prop as `corpus_gate` and `final_publish`
