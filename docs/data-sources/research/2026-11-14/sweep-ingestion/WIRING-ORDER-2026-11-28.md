# WIRING ORDER — books, intelligence, and signals into the engine (2026-11-28)

**From:** Motif, on Garrett's direct order ("Keep wiring books and intelligence and reasoning — more intelligence and more signals wired").
**Evidence base:** SIGNAL-COVERAGE-MAP-2026-11-28.md + SIGNAL-TAXONOMY-BOOKS.md + SIGNAL-TAXONOMY-SWEEPS.md + ENGINE-SIGNAL-REALITY.md (all in this folder on branch motif/sweep-ingestion-2026-11-14) and FINDING-TO-MATH-MAP-2026-11-28.md (same folder). Read the coverage map first; every item below cites its gap number.
**Definition of wired (non-negotiable):** a signal is wired when its value is READ IN THE SHIPPED ARTIFACT — the slate board, the packet, the sim output — by someone other than the builder. A loader existing, a constant being renamed, or a test passing is not wired. Every item carries its own artifact-level acceptance check. Report each item as: artifact path + the exact field/line where the signal's effect is visible.

## Item 1 — Fix the shipped board (coverage gap #1, P0)

The slate board's posterior currently equals the de-vigged ESPN moneyline on every candidate because `emit_slate_board.py` never passes `ingested_signals` into the bayes path, and bayes.py declares the prior "ALWAYS comes from a real market price."
- Wire the emitter to pass the real ingested signals for every candidate.
- Rebuild the prior per doctrine: the reasoning engine's own estimate is the prior; the market enters LAST, as one small input at the packet weight (0.05, cap 0.08), as a price check — never as the prior.
- Acceptance: pick any board candidate and show, in the shipped board artifact, a posterior that differs from the de-vigged moneyline BECAUSE of named signals, with the per-signal contributions listed. If a candidate's posterior still equals the de-vigged line, that candidate ships with an explicit "no signal edge — market only" label, not silence.

## Item 2 — Provenance for every situational constant (gap #2)

Every situational number in v61 and the 26 layers (circadian EPA bands, glycogen multipliers 0.895 class, bye +0.012, primetime Yerkes-Dodson term, acoustic HFA rungs, L05's 0.012, L10's 0.94, and the rest — enumerate them all from code) gets one of two dispositions, recorded in a PROVENANCE.md in the engine tree:
- **Sourced:** book/paper + page + the extracted row from the masters (EQUATIONS-MASTER / SITUATIONAL-MASTER) it derives from. The taxonomy's quantified shelf is the starting stock: rest-differential definition (arXiv 2408.10867), Hooper index for sleep/recovery, Congelio's referee penalty aggregation (p.111), MDPI injury effect sizes (hamstring ES -0.7), Cowan's luck parameter, BDA normal-margin model (§1.6), RAPM estimating equation, Bradley-Terry closed form.
- **Unsourced:** flagged, and either re-derived from data (walk-forward on nflverse/PBP) with the derivation committed, or removed. No constant survives on "it was already there."

## Item 3 — Kill the builder defaults (gap #3)

The 26-layer dynamic builder must SET, per game, from real data: rest differential, timezone delta, precipitation + full weather (the context-JSON path v61 already uses), referee crew ID, cluster injuries, and BOTH teams' actual schemes (FTN joins v61 already has). The Shanahan-wide-zone-vs-Cover-4 default and the dome-flag weather constants are deleted, not fallen back to. If a field's data is missing for a game, the packet says so in its own text ("referee: unassigned at build time") — honest-empty, never a silent default.
- Acceptance: two packets for two different games demonstrably differ in scheme matchup, rest, TZ, and weather inputs, read from the packet artifacts themselves.

## Item 4 — Plug in the built-but-dead loaders (gap #4)

Each of these exists in code with no production caller. Wire each into the reasoning path it was built for, or delete it with a note in PROVENANCE.md saying why:
- NGS separation / RYOE / time-to-throw (replace L22's EPA arithmetic with the real tracking inputs).
- Action Network dispersion/shade.
- Firecrawl practice reports (DNP) into the availability path.
- ESPN injury digest into Stage-0 truth.
- Presser / coach-speak digest into the coaching layer.
- Nemotron vision tracking: it currently ingests at LR 1.0 (weight zero, by its own comment). Either calibrate a real weight on historical data and document it, or stop listing it as a signal.

## Item 5 — Compute the absent signals (gap #5)

In build order (cheapest first):
1. **Special-teams trio** (the sweeps' cheapest fix; still zero code hits): one nflverse pass computing ST EPA/play, drive-start value, and fair-catch EP delta (EP state-value difference — method in FINDING-TO-MATH-MAP §"honest gaps": no book formula exists, it is computed as an EP difference, Severini §3.5 pp.101-102 supplies the EP state values). Wire into sims + packets + board.
2. **Travel distance:** schedule + stadium coordinates; miles and timezone crossings as features next to the existing circadian bands (distance itself is currently absent even in v61).
3. **Rivalry flag + lookahead/sandwich flags:** schedule-context features (prior meeting margin/recency for rivalry intensity; next-opponent strength + current-opponent weakness for lookahead; spot between two strong opponents for sandwich). The book stock here is thin (11 rows) — these are data-derived features; say so in PROVENANCE.md rather than dressing them in citations that do not exist.
4. **Momentum/streaks:** rolling form features from PBP/results (the books carry 1,490 rows and 152 quantified — mine them for the form definition used).
5. **Aging curves:** player age + position aging curves fit on historical data; books quantify this family (103 rows) — cite the curve source used.
6. **Crowd:** attendance/acoustic proxy where data exists (v61's acoustic HFA rung is the seed); honest-empty where it does not.
- Sleep and nutrition stay labeled honestly: no player-level data source exists; the circadian/rest physiology models are the computable layer, and packets must not imply player-level sleep/nutrition data they do not have.

## Item 6 — NBA phase (gap #7), scoped not faked

There is no production NBA engine. This order does NOT pretend otherwise. Deliverable for this item is a scoped build plan (NBA-BUILD-PLAN.md in the engine tree): minimal NBA path (schedule, rest/travel features first — the books' rest-differential and travel evidence is NBA-native; RAPM is NBA-native for player impact), what data sources, what reuses the NFL reasoning spine, what is new. Garrett decides when it builds; the plan is the deliverable now.

## Working rules

- Doctrine holds throughout: matchup first, books (sportsbooks) last as price check; reasoning is the product; the market never becomes the headline Why.
- Roster identity per Garrett's standing ruling (Geno Smith NYJ, Mike Evans SF, etc.) — check the current ruling before any player-level work.
- Land work on the remote in scoped commits; every item reports back with its artifact-level acceptance evidence, not a claim.
- If an item's data source turns out not to exist, say so in PROVENANCE.md and move to the next item — do not substitute a constant and call it wired.
