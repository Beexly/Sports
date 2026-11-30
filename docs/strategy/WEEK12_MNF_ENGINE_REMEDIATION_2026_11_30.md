# Week 12 MNF Engine Remediation — CAR @ TB (2026-12-01 01:15Z)

**Scope:** red-team verification of the two pre-kickoff "dangerous calibration bugs" reported by the
local CLI agent, plus the structural gates needed before any card can publish. Every number below was
recomputed from artifacts committed on `feat/w12-sunday-full-pregame-live-2026-11-29` (HEAD `b3c25503`),
not quoted from a prior report.

## 0. Verdict summary

| Claim from the pre-kickoff doctrine | Verified status | Evidence |
|---|---|---|
| `posted_total` (the market line) is mutated by +11.9 at L5709 | **Half true, wrong variable.** L5709 holds GSE's fair total, not a market line. The mutation is real and it *does* corrupt Stage-2 `over_prob`/`under_prob`, but Stage 5 re-reads the market line at L8185, so it never corrupted the Stage-5 edge | `grep posted_total` → 5726 mutates, 5858-5877 consume, 8185 reassigns from `env_cfg` |
| `CAR@TB Under 43.5` is live on the active card | **False at HEAD.** The card carries 2 plays, neither is a CAR@TB total. The dossier blocks Under 43.5 with `BANNED_UNCATALYZED_TOTAL_UNDER` | `data/published/active_sniper_card.json`, dossier `game_line_evaluations` |
| `k = 0.30` exists only because of a polarity bug on 1,470 pairs | **False mechanism.** Polarity is coherent (`p_raw = Φ((mean−line)/sd)` vs `y = 1[actual > line]`, global AUC 0.547, 0 exact pushes). The real cause is that the prop probabilities are close to uninformative | §2 below |
| 16/39 games with AUC < 0.50 proves a bug | **False inference** — but the 16/39 count is correct. Under a clean null only ~1.2 games land below 0.50, so the pattern is real, it just doesn't mean what the doctrine says it means | §2.2 |
| Kickers are unmapped / `family="unmapped", n=0` | **Partly false.** Conserved kicker vectors and market→`fg_made`/`xp_made`/`kicking_points` mapping exist at HEAD (`f994b4bc`). What is genuinely missing is a settled OOS family head for kicker markets | §4 |
| `_check_board_fitness` is a stub | **True** — and it mattered tonight (§3) | §3 |

## 1. Totals: the real shape of the +11.9 defect

The Week-12 artifact is `n_games: 11`, `mean_bias_before: -11.9`, `recommended_correction: 11.9`,
`caution: "Validated on 11 Week 12 games only. Needs additional weeks before production use."`

It carries **no `out_of_sample` flag and no roof conditioning**, and its own per-game rows show why a single
constant cannot transfer:

| Regime | Week 12 finals | Bias direction |
|---|---|---|
| Indoor / dome | PHI@DAL 77, CHI@DET 74, NYG@IND 64 | −27.6 on CHI@DET alone; these three games produce most of the −91.7 cumulative error |
| Outdoor | LV@CLE 29, NO@CIN 28, DEN@PIT 32, NYJ@MIA 35, SEA@SF 37, KC@BUF 23 | near or above the model |

CAR@TB plays **outdoors** at Raymond James. Applying +11.9 there would have manufactured a fake Over edge of
roughly eleven points on a 43.5 total.

**Fix shipped:** the fair total is never mutated. A calibration receipt is produced instead and a correction is
applied *only* if the artifact certifies itself as roof-conditioned **and** out-of-sample across ≥ 4 distinct
weeks with OOS MAE ≤ 10.5 and |mean bias| ≤ 2.0. The committed artifact fails four of those checks:

```
applied=false  certified=false
reason=TOTALS_CALIBRATION_NOT_CERTIFIED: not_out_of_sample, not_roof_conditioned,
       insufficient_distinct_weeks, oos_mae_above_threshold
raw_fair_total=44.5  calibrated_fair_total=44.5
```

Full-game totals are now structurally quarantined (`TOTALS_CALIBRATION_GATE`) at item level, keyed on the
market name rather than on a gate-reason string, so no future code path can re-publish an unvalidated total.

## 2. Props: what the 1,470-pair calibration actually proves

Recomputed from `data/engine/prop_calibration_pairs_2026.json` (n = 1,470, base rate 0.449).

### 2.1 The headline number nobody had computed

| Predictor | Brier |
|---|---|
| Raw model probability `p_raw` | **0.2708** (worse than a coin) |
| After the global `k = 0.30` shrink | **0.2477** |
| **Constant: always predict the base rate 0.449** | **0.2474** |
| Best possible constant | 0.2474 |
| Oracle per-game base rate (unreachable bound) | 0.2318 |

The entire calibration stack is **0.0003 Brier worse than ignoring the model and always quoting the base
rate**. The shrink is not "crushing real edges" — it is converging on the only defensible answer available
from this input set. A 2-parameter Platt head fitted on the same pairs collapses to `a = 0.000` (in logit
space: output is a constant), which is the same statement in another coordinate system.

### 2.2 Why 16/39 games scored AUC < 0.50

16/39 is exactly right — but the null simulation (keep `p_raw`, redraw `y ~ Bernoulli(p_raw)`, 400 reps)
produces a mean of **1.2** games below 0.50 with a 95th percentile of 3. So the observed count is not noise,
and it is also not a sign-flip: global AUC is 0.547 and within-game AUC is 0.5415, both > 0.50.

What it means: the family-level skill is concentrated in one market (`pass_tds`, AUC 0.713, Platt slope 0.92);
everything else is at or near zero slope (`carries` 0.047, `rec_yds` 0.125, `rush_yds` −0.016,
`pass_completions` 0.078). Pooling them into one global temperature is what makes the *global* fit look like a
sign bug.

| Family | n | base | mean p_raw | AUC | Brier | Platt slope a |
|---|---|---|---|---|---|---|
| carries | 133 | 0.436 | 0.477 | 0.636 | 0.258 | 0.047 |
| pass_completions | 75 | 0.347 | 0.415 | 0.480 | 0.300 | 0.078 |
| pass_tds | 75 | 0.373 | 0.487 | 0.714 | 0.217 | **0.922** |
| pass_yds | 74 | 0.500 | 0.418 | 0.516 | 0.304 | 0.047 |
| rec_yds | 453 | 0.468 | 0.462 | 0.538 | 0.268 | 0.125 |
| receptions | 453 | 0.433 | 0.427 | 0.518 | 0.267 | 0.078 |
| rush_yds | 207 | 0.498 | 0.512 | 0.542 | 0.291 | −0.016 |

Saturation was not the cause either: only 3.3% of `p_raw` lies outside [0.05, 0.95]. Rescaling `sd` by the
family dispersion ratios in the map (1.03–1.88) moves raw Brier 0.2708 → 0.2607 and leaves the optimal `k`
essentially unchanged (0.24 → 0.29). The signal is thin, not the dispersion.

### 2.3 Fix shipped

* The stacked global linear shrink (`k`) is **recorded and not applied**.
* The family temperature shrink is **recorded and not applied**; the family `max_prob_cap` and the
  `eligible_for_play` quarantine still bind, because those are gates rather than probability tweaks.
* Every prop now carries a `calibration_layers` receipt (`v66_head`, `global_temperature_ignored`,
  `family_temperature_ignored`) so the invariant is auditable.
* One head remains: `calibrate_v66_prop_projection`.

**What this does not fix, stated plainly:** with AUC 0.547 and Brier at base-rate parity, the prop surface
cannot produce a defensible edge no matter how it is calibrated. The next step is better inputs (usage,
snap share, role, opponent matchup), not another calibration head. That is a multi-week build, not a
tonight fix, and no amount of shrink tuning will substitute for it.

## 3. The defect that actually threatened tonight: board fitness

`_check_board_fitness` had its age check fixed in `c226fd21` but still ended with:

```python
# TODO: Implement two_sided_coverage check when board data is available.
# ... For now: pass (the Stage 5 checks are the authoritative two-sided gate).
return True
```

And the caller passed only `stage0_allowlist["generated_at_utc"]` — the *dossier* timestamp, never the board's —
and the result was written to the top-level `publishAllowed` only. `autonomous_pregame_board.py` reads item-level
`publishAllowed`, so a failing gate could not actually stop publication.

Replaying the committed artifacts through the corrected gate:

```
board:      data/engine/week12_car_tb_dk_live_board.json   fetched_at_utc 2026-11-30T20:28:09Z
props_count 0   two_sided_priced_count 0   game_lines {TB -3.5, over_under 43.5}
dossier:    generated 2026-11-29T19:25:01Z  (≈27h old at evaluation time)

board_fitness: pass=false
  failures: ["two_sided_coverage:0.000<0.950"]
  board_age_hours 1.34 (passes), priced 0 / evaluated 95
```

| Ticket | Before (committed dossier) | After corrected gate |
|---|---|---|
| Spread CAR +3.0 | **PUBLISHED** (edge +0.0812) | PASS — `HALT_BOARD_FITNESS_FAILED` |
| Spread TB -3.0 | PASS | PASS — `HALT_BOARD_FITNESS_FAILED` |
| Total Over 43.5 | PASS | PASS — `HALT_BOARD_FITNESS_FAILED` |
| Total Under 43.5 | PASS (`BANNED_UNCATALYZED_TOTAL_UNDER`) | PASS — `HALT_BOARD_FITNESS_FAILED` |
| CAR ML / TB ML | PASS | PASS — `HALT_BOARD_FITNESS_FAILED` |
| Props published | 0 of 89 | 0 of 89 |

**The operational conclusion for tonight: the card cannot publish, and the reason is mechanical rather than
analytical.** The live DK board contains zero props and zero two-sided prices, so coverage is 0/95. Publishing
`CAR +3.0` off a 27-hour-old dossier against a board with no priced props is precisely the failure mode the gate
exists to stop. Until `refresh_live_dk_odds_and_props.py` produces a board with priced props, there is no
defensible MNF card — not a quarantined one, none.

Receipt: `data/audits/mnf_car_tb_gate_replay_2026_11_30.json`.

## 4. Kickers, IDP, periods — verified state

* Kicker projections are **not** missing. `stage3_4` builds conserved `fg_made` / `xp_made` / `kicking_points`
  empirical vectors from simulated stalled drives (`gse_connected_game_workflow.py` ≈L7341–7352) and the market
  map resolves `Total Field Goals Made` → `fg_made` (≈L8465).
* What is missing is a **settled OOS family head** for kicker markets: `prop_family_calibration_heads_2026.json`
  has no kicker family, so the corpus gate returns `n = 0` for them.
* Chase McLaughlin is the TB kicker. Any artifact naming Eddy Pineiro is stale roster data and was not used.

### 4.1 Correction: the kicker gap is wiring, not missing history

An earlier version of this section said `n = 0` "needs settled boxscore history". That was wrong, and the
audit that disproved it is worth recording rather than quietly deleting:

* `data/engine/prop_calibration_boxscores/*.json` holds **39 settled games with 78 kicker stat rows**
  (`kicking` group, labels `FG/PCT/LONG/XP/PTS`), joined to **264 pregame kicker prop rows** across 45
  dossiers — enough for **n = 77 per family against real book lines**.
* Under the repo's own walk-forward protocol (line derived from trailing history, not from a book), the same
  data yields **n = 204 per family** over eval weeks 4-10 — the same cohort size as the passing families
  (190) and rushing (348).
* The parse was cross-verified three ways: pbp vs `stats_player_week` **301/301 exact**, boxscore vs
  `stats_player_week` **54/54 exact**, zero mismatches.
* Power: at n=77 every Platt slope CI straddles zero (noise). At n=204 `fg_made` (slope 0.92, t=3.28) and
  `xp_made` (0.63, t=2.33) are estimable; `kicking_points` is marginal (t=1.67).
* Where the block actually lives: `calibrate_360_prop_families_walkforward.py` emitted 18 tables and had
  **zero** occurrences of `kick`, `fg_made`, `pat_made`, `field_goal` or `extra_point`, and no alias for the
  three market strings.

**Now wired:** three pbp-derived tables (`fg_made`, `xp_made`, `kicking_points` = 3·FG + XP) and the three
aliases, so the existing family loop picks kickers up without new ingestion.

**Measured result after wiring** (the repo's own calibrator, full run, 2025 REG bridge on):

| family | n | Brier | baseline | accuracy | eligible |
|---|---|---|---|---|---|
| `fg_made` | 204 | 0.24385 | 0.25 | 0.5980 | True |
| `xp_made` | 204 | 0.24238 | 0.25 | 0.6176 | True |
| `kicking_points` | 204 | 0.24629 | 0.25 | 0.5490 | True |

All three clear the gate. The independent audit had predicted `fg_made` and `kicking_points` would fail
(its own fit scored 0.2427/0.2505 at n=204); the calibrator's blended estimator beats that on both. Note
the prediction being wrong here is the *better* direction — and `kicking_points` at 0.24629 has the least
headroom of the three, so it is the one to watch when these heads next refit.

**Additive property, verified:** with the 2025 REG bridge present, the regeneration reproduces all 18
incumbent families to the digit (sacks 0.14545, solo_tackles 0.23622, tackles_plus_assists 0.23864, n
2292/4099/4099 — all identical to the committed artifact) and changes zero eligibility flags. The only
diff is the three new families. Without the bridge the numbers drift (carries 0.23661 -> 0.24696), which is
why the bridge file must be checked out before refitting — a trap worth recording.

## 5. What is blocked without credentials or the Windows box

| Item | Blocker |
|---|---|
| Fresh DK/Pinnacle/Kalshi board for CAR@TB | No `DATABASE_URL`, no odds-feed keys, no browser session for DK in this container |
| `autonomous_pregame_board.py --game CAR TB --week 12 --force` | Requires the live board above plus the full simulation import graph |
| Neon `public.gate_decisions` v5.3.0 ghost-writer check | No database credentials |
| Week-12 DFS showdown audit (live salaries) | No DK draftables feed |
| Re-fitting prop heads on more weeks | Requires Neon warehouse tables (`player_game_stats`, `cli closing_lines`) |

These are credential and network boundaries, not skipped work. The code paths are fixed and unit-tested; they
execute the moment the live board exists.

## 6. Research pass (arxiv) — what it changes and what it does not

Three findings from the literature map onto the numbers above; only one is actionable now.

1. **Base-rate reference is the correct comparator, not a coin flip.** Li, Li & Cong
   (arXiv:2609.32885, *Can LLMs Predict the Future? A Brier Score Analysis of Prediction
   Markets*) evaluate Brier against an empirical base-rate predictor with a Murphy
   decomposition, and report the improvement over that reference as the headline result.
   Applying the same standard here is what produced the central finding: the prop stack
   scores 0.2477 against a 0.2474 base-rate reference, i.e. no improvement. Using 0.25 as
   the bar (the doctrine's "worse than a coin flip") understates the problem.

2. **Evaluation must be read across base rates and thresholds.** Flores, Schiff, Smith,
   Fukuyama & Wilson (arXiv:2504.04528, *A Consequentialist Critique of Binary
   Classification Evaluation*) argue for proper scoring rules evaluated across thresholds
   and base rates rather than single top-K or fixed-threshold points. This is exactly the
   `+12%` divergence cap and the fixed `0.5238` breakeven in Stage 5: both are
   threshold-specific claims being applied to every prop family. Not wired yet — changing
   the gate's decision rule is a product decision, and the families it would admit have
   AUC indistinguishable from 0.50.

3. **Calibration is a re-scaling, not a source of information.** Every head tested
   (global linear, centroid, per-family/global Platt) converges to slope ~0 on these
   pairs. Nothing in the calibration literature supplies discriminative power that the
   underlying forecast does not have; the fix is better inputs (usage, snap share, role,
   opponent), not a better map.

**Consequence:** no new simulation or calibration engine was wired in this pass. Adding
one would have restated the same uninformative input with more parameters — the same class
of error as the `k = 0.30` stack. The honest next step is input quality, and that is
recorded as the top priority in `docs/ops/STATUS_2026_11_30_MNF_REMEDIATION.md`.

## 7. Week 12 grading from committed artifacts

Graded over the 1,470-row settled set (the only ground truth in-repo). Leans are OVER if
`p_raw > 0.5`; a prop wins if its lean side beats the line.

| Slice | n | W-L | Accuracy | Its own all-UNDER rate |
|---|---|---|---|---|
| All props | 1468 | 801-667 | 54.6% | **55.1%** |
| OVER leans | 647 | 320-327 | **49.5%** | — |
| UNDER leans | 821 | 481-340 | 58.6% | — |
| rushing (`carries`, `rush_yds`) | 340 | 195-145 | **57.4%** | 52.6% |
| receiving (`rec_yds`, `receptions`) | 904 | 482-422 | 53.3% | 55.0% |
| passing (`pass_completions`, `pass_tds`, `pass_yds`) | 224 | 124-100 | 55.4% | 59.4% |

**The model's lean is worse than blindly taking every UNDER.** OVER leans are a coin flip
(49.5%), and the 54.6% headline is the under base rate rather than skill. Only rushing beats
its own baseline (+4.8pp); passing loses to it by 4.0pp and receiving by 1.7pp while carrying
62% of the volume. This is the same conclusion as the Brier parity in §2, measured a second
way: the prop surface has essentially no directional information, and what little it has is
concentrated in rushing.

Best games `ne_det` 84.4%, `dal_ind` 73.8%, `ari_sea` 73.3%; worst `tb_chi` 37.5%,
`sea_lv` 38.9%, `det_mia` 39.5%.

### 7.1 What cannot be graded here, stated plainly

* **LV@CLE has no committed box score.** `data/engine/prop_calibration_boxscores/` holds 39
  games and LV@CLE is not one of them, so the doctrine's "LV 16 - CLE 13" and its three
  survivor grades cannot be verified from this commit. The committed week-12 scoreboard is a
  pregame snapshot (`completed: false`, 0-0). Five Week-12 games are missing from the pairs
  file for the same reason: `lv_cle`, `sea_sf`, `was_ari`, `gb_lar`, `car_tb`.
* **The existing `WEEK12_FULL_POSTMORTEM_2026-11-30.md` §3.1 does not reproduce** against the
  artifact it cites: it says 5 published props (3 carry `final_publish: true`), lists
  `Deshaun Watson Carries U6.5` and `Dylan Sampson Carries U5.5` as published (both rejected by
  the gate on `hoeffding_sample_floor`), and names `Quincy Williams T+A U3.5` — that market does
  not exist, 3.5 is his **Assists** line. The real published set is Quincy Williams Assists U3.5,
  Carson Schwesinger Tackles U5.5, Quincy Williams T+A U7.5, all at n=4099.
* The postmortem's rejection mechanism ("corpus n < 358") is also wrong: the tackle families held
  n=4099 and the rejections came from CI width and `unmapped` families.

So the "corpus gate dropped winners and published losers" narrative may well be true, but it is
not currently auditable, and two of the props it treats as published losses were never published.
