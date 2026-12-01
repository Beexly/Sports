# Week 12 — Settled Prop Grading and LV@CLE Audit

**Scope:** grading of settled Week 12 (and cross-week) props from committed artifacts only. No tracked file was modified. Every number below is produced by `grade_pairs.py` / `common.py` + `s1..s9.py` from the blobs listed here; see §5 to reproduce.

**Repo HEAD:** `297e1dd4c2c02dfbb0c8388e306ac18bb56b1f52` (2026-11-30 22:07:10 +0000, `fix(stage5): fail closed when the fitness report itself raises`)

## 0. Headline

1. **LV@CLE props cannot be graded from this repo.** There is no LV@CLE box score, settlement file, or any other committed artifact holding LV@CLE player actuals. The 78-prop Stage-5 dossier board carries model means and lines only, so "did the side win" has no answer here. See §3.
2. **The LV@CLE final score is unverifiable and is not stated in this report.** The committed week-12 ESPN scoreboard is a pre-game snapshot (`completed: false`, 0-0) and the boxscore cache has no LV@CLE file. See §4.
3. **All-prop realized accuracy: 801-667 (54.6%)** over 1468 leaned props (1,470 rows, 2 exact 0.5 ties excluded).
4. **The lean is worse than a blanket UNDER** (55.1%). OVER leans go 320-327 (49.5%); UNDER leans go 481-340 (58.6%). The headline number is the under base rate, not model skill.
5. **Best games:** `ne_det` 84.4%, `dal_ind` 73.8%, `ari_sea` 73.3%. **Worst:** `tb_chi` 37.5%, `sea_lv` 38.9%, `det_mia` 39.5%.

## 1. Sources and method

| Artifact | Git blob | Use |
|---|---|---|
| `data/engine/prop_calibration_pairs_2026.json` | `f06b8459ebd4` | 1,470 settled (p_raw, y) pairs — sole ground truth for props |
| `data/engine/connected_workflow_dossier_lv_cle_week12.json` | `9872d5c1a415` | LV@CLE Stage-5 board: 78 core prop evaluations |
| `data/audits/auto_pregame/LV_CLE_20261130T020106.json` | `6ef6c2870021` | only committed corpus-gate implementation for LV@CLE |
| `data/engine/espn_2026_week12_scoreboard.json` | `1f7b6d0f215d` | week-12 scores/status (pre-game snapshot) |
| `docs/strategy/WEEK12_FULL_POSTMORTEM_2026-11-30.md` | `21e7e9bfcda2` | prose claims audited in §3.5 |

All blobs were read with `git show HEAD:<path>` — the checkout is sparse, so the files are in the tree but not on disk. Extracted copies live in `/opt/data/work/scratch/week12/` and are byte-identical to the blobs.

**Working-tree note.** Nothing in this run writes inside the repo: scratch copies and this report live under `/opt/data/work/`. The checkout was clean when the run started (22:06Z); unrelated concurrent edits appeared during it (`scripts/ops/autonomous_pregame_board.py`, several `data/engine/week12_*_dk_full_board_*.json`, and others). None of that is ours and none of it affects these results, because every figure is pinned to the `HEAD:` blob hashes above (HEAD `297e1dd`) rather than to the working tree.

**Definitions.** `p_raw` is P(over). Lean = OVER if `p_raw > 0.5`, UNDER if `p_raw < 0.5`, NO_LEAN at exactly 0.5. A prop is a **win** if the lean side beat the line: `(OVER and y == 1) or (UNDER and y == 0)`. Two invariants were checked before grading: `y == (actual > line)` on all 1,470 rows (0 exceptions) and `p_raw == Phi((mean - line)/sd)` to max abs error 5.0e-07. The temperature map `p_cal = 0.5 + 0.3*(p_raw - 0.5)` is monotone with positive slope, so the lean side is the same under raw and calibrated probabilities — no prop changes side.

**Coverage caveat.** The file reports `games_used: 39` and holds 39 game tags across weeks 9-12 (14 w9, 13 w10, 1 w11, 11 w12). Those 39 tags map one-to-one onto the 39 files in `data/engine/prop_calibration_boxscores/`. That is exactly why five Week-12 games are missing from the pairs file: `lv_cle`, `sea_sf`, `was_ari`, `gb_lar`, `car_tb` have no boxscore. Task 1 is computed over all 39 tags, with the Week-12 subset broken out in §2.6.

## 2. Task 1 — realized hit rate by stat family and by game

**Overall: 801-667, 54.6% (n=1468).** File metadata: `base_rate 0.449`, `raw_brier 0.2708`, `temperature 0.3` → `temperature_brier 0.2477`, `raw_logloss 0.8306` → `temperature_logloss 0.6885`.

### 2.1 By stat family

| Family | Stats included | n | W-L | Accuracy | UNDER base rate |
|---|---|---|---|---|---|
| passing | `pass_completions`, `pass_tds`, `pass_yds` | 224 | 124-100 | **55.4%** | 59.4% |
| rushing | `carries`, `rush_yds` | 340 | 195-145 | **57.4%** | 52.6% |
| receiving | `rec_yds`, `receptions` | 904 | 482-422 | **53.3%** | 55.0% |
| **all** | — | 1468 | 801-667 | **54.6%** | 55.1% |

Rushing is the only family that beats its own under base rate: 57.4% against 52.6%, a +4.8pp edge. Receiving is the weakest (53.3% against 55.0%, -1.7pp) and carries 62% of the volume (904 of 1,468 graded props), so it dominates the aggregate. Passing is the worst relative to baseline: its under base rate is the highest of the three at 59.4%, i.e. blindly taking every passing-market under already wins 59.4% there, yet the model's lean converts only 55.4% — 4.0pp *below* the free all-unders rate.

### 2.2 By individual stat

| Stat | Family | n | W-L | Accuracy |
|---|---|---|---|---|
| `carries` | rushing | 133 | 84-49 | 63.2% |
| `pass_tds` | passing | 75 | 46-29 | 61.3% |
| `rec_yds` | receiving | 451 | 246-205 | 54.5% |
| `rush_yds` | rushing | 207 | 111-96 | 53.6% |
| `pass_yds` | passing | 74 | 39-35 | 52.7% |
| `receptions` | receiving | 453 | 236-217 | 52.1% |
| `pass_completions` | passing | 75 | 39-36 | 52.0% |

The spread inside a family is wider than between families: `carries` (63.2%) and `rush_yds` (53.6%) differ by nearly ten points despite sharing a family; `pass_tds` (61.3%) sits 8.5 points above `pass_completions` (52.0%). Family-level calibration heads therefore hide the dispersion that matters.

### 2.3 Lean side and calibration

| Slice | n | W-L | Accuracy |
|---|---|---|---|
| Lean OVER (`p_raw` > 0.5) | 647 | 320-327 | 49.5% |
| Lean UNDER (`p_raw` < 0.5) | 821 | 481-340 | 58.6% |
| Always-UNDER baseline | 1470 | — | 55.1% |
| Always-OVER baseline | 1470 | — | 44.9% |

Lean direction is 821 UNDER / 647 OVER / 2 none. UNDER leans win 58.6%, above the 55.1% from blindly taking every under; OVER leans win 49.5%, which with n=647 is a hair *below* a coin flip (SE ≈ 2.0pp). A model that is useful on unders and worthless on overs is the exact signature of a projection that is biased low: it agrees with the market's under side for the wrong reason, and its over calls are noise.

The probability scale itself is over-dispersed in both tails. `p_raw` deciles vs realized over-rate (ECE = 0.1218):

| p_raw bin | n | mean p_raw | realized y-rate | gap |
|---|---|---|---|---|
| 0.0-0.1 | 68 | 0.045 | 0.456 | +0.411 |
| 0.1-0.2 | 104 | 0.148 | 0.413 | +0.266 |
| 0.2-0.3 | 140 | 0.253 | 0.393 | +0.139 |
| 0.3-0.4 | 222 | 0.356 | 0.396 | +0.041 |
| 0.4-0.5 | 287 | 0.452 | 0.429 | -0.023 |
| 0.5-0.6 | 307 | 0.548 | 0.466 | -0.082 |
| 0.6-0.7 | 219 | 0.643 | 0.498 | -0.145 |
| 0.7-0.8 | 70 | 0.736 | 0.514 | -0.221 |
| 0.8-0.9 | 26 | 0.850 | 0.462 | -0.388 |
| 0.9-1.0 | 27 | 0.947 | 0.741 | -0.206 |

The tails are the story. Props scored at ~4.5% to go over actually went over 45.6% of the time (gap +41.1pp); props scored at ~94.7% went over 74.1% of the time (gap -20.6pp). The model's confident tails are close to uninformative, and the catastrophic misses the postmortem describes are high-conviction UNDERS of exactly this kind — a 78% win probability attached to a projection whose true error distribution is far wider than the stated `sd`.

### 2.4 Every game tag (39)

| Rank | Game | Week | n | W-L | Accuracy |
|---|---|---|---|---|---|
| 1 | `ne_det` | 10 | 32 | 27-5 | 84.4% |
| 2 | `dal_ind` | 9 | 42 | 31-11 | 73.8% |
| 3 | `ari_sea` | 9 | 30 | 22-8 | 73.3% |
| 4 | `lar_ari` | 10 | 43 | 29-14 | 67.4% |
| 5 | `nyj_kc` | 9 | 40 | 26-14 | 65.0% |
| 6 | `no_cin` | 12 | 31 | 20-11 | 64.5% |
| 7 | `den_pit` | 12 | 41 | 26-15 | 63.4% |
| 8 | `buf_min` | 9 | 38 | 24-14 | 63.2% |
| 9 | `jax_ten` | 10 | 45 | 28-17 | 62.2% |
| 10 | `sf_dal` | 10 | 37 | 23-14 | 62.2% |
| 11 | `atl_min` | 12 | 34 | 21-13 | 61.8% |
| 12 | `min_gb` | 10 | 31 | 19-12 | 61.3% |
| 13 | `cle_no` | 9 | 38 | 23-15 | 60.5% |
| 14 | `kc_atl` | 10 | 35 | 21-14 | 60.0% |
| 15 | `ind_hou` | 11 | 42 | 25-17 | 59.5% |
| 16 | `gb_ne` | 9 | 36 | 21-15 | 58.3% |
| 17 | `phi_dal` | 12 | 36 | 21-15 | 58.3% |
| 18 | `jax_bal` | 9 | 33 | 19-14 | 57.6% |
| 19 | `nyg_ind` | 12 | 37 | 21-16 | 56.8% |
| 20 | `ten_jax` | 12 | 43 | 23-20 | 53.5% |
| 21 | `mia_ind` | 10 | 36 | 19-17 | 52.8% |
| 22 | `cin_atl` | 9 | 38 | 20-18 | 52.6% |
| 23 | `bal_hou` | 12 | 33 | 17-16 | 51.5% |
| 24 | `chi_det` | 12 | 44 | 22-22 | 50.0% |
| 25 | `lv_sf` | 9 | 38 | 19-19 | 50.0% |
| 26 | `kc_buf` | 12 | 36 | 18-18 | 50.0% |
| 27 | `nyg_phi` | 9 | 32 | 16-16 | 50.0% |
| 28 | `lac_bal` | 10 | 47 | 23-24 | 48.9% |
| 29 | `pit_cin` | 10 | 42 | 20-22 | 47.6% |
| 30 | `buf_nyj` | 10 | 37 | 17-20 | 45.9% |
| 31 | `den_car` | 9 | 42 | 19-23 | 45.2% |
| 32 | `hou_lac` | 9 | 36 | 16-20 | 44.4% |
| 33 | `nyj_mia` | 12 | 38 | 16-22 | 42.1% |
| 34 | `hou_cle` | 10 | 34 | 14-20 | 41.2% |
| 35 | `car_no` | 10 | 42 | 17-25 | 40.5% |
| 36 | `ne_lac` | 12 | 35 | 14-21 | 40.0% |
| 37 | `det_mia` | 9 | 38 | 15-23 | 39.5% |
| 38 | `sea_lv` | 10 | 36 | 14-22 | 38.9% |
| 39 | `tb_chi` | 9 | 40 | 15-25 | 37.5% |

### 2.5 Best and worst

**Best 3**

- `ne_det` (week 10): **84.4%** — 27-5 over 32 props.
- `dal_ind` (week 9): **73.8%** — 31-11 over 42 props.
- `ari_sea` (week 9): **73.3%** — 22-8 over 30 props.

**Worst 3**

- `tb_chi` (week 9): **37.5%** — 15-25 over 40 props.
- `sea_lv` (week 10): **38.9%** — 14-22 over 36 props.
- `det_mia` (week 9): **39.5%** — 15-23 over 38 props.

Read the sample sizes before believing the tails. `ne_det` at 84.4% is n=32 (SE ≈ 6.4pp) and nobody should trust it until it replicates; `tb_chi` at 37.5% is n=40. Only one Week-12 game appears in either list (`ne_lac`, 40.0%, rank 36 of 39), so these extremes are mostly a weeks 9-10 phenomenon and are not evidence about Week 12 specifically. Week 12 is, if anything, the more alarming read: it contains no 70%+ game at all.

### 2.6 Week-12 subset (11 games, n=408)

**219-189, 53.7%** — below the all-games figure and below the always-UNDER baseline. The five missing Week-12 games are the ones with no boxscore, so this subset is the Sunday afternoon window only.

| Game | n | W-L | Accuracy |
|---|---|---|---|
| `no_cin` | 31 | 20-11 | 64.5% |
| `den_pit` | 41 | 26-15 | 63.4% |
| `atl_min` | 34 | 21-13 | 61.8% |
| `phi_dal` | 36 | 21-15 | 58.3% |
| `nyg_ind` | 37 | 21-16 | 56.8% |
| `ten_jax` | 43 | 23-20 | 53.5% |
| `bal_hou` | 33 | 17-16 | 51.5% |
| `chi_det` | 44 | 22-22 | 50.0% |
| `kc_buf` | 36 | 18-18 | 50.0% |
| `nyj_mia` | 38 | 16-22 | 42.1% |
| `ne_lac` | 35 | 14-21 | 40.0% |

| Week-12 family | n | W-L | Accuracy |
|---|---|---|---|
| passing | 66 | 38-28 | 57.6% |
| rushing | 92 | 51-41 | 55.4% |
| receiving | 250 | 130-120 | 52.0% |

Within Week 12 the family ordering inverts: passing leads and receiving trails at 52.0%, which is the opposite of the all-weeks ordering. With n=66 for passing that inversion is not meaningful — it is a warning that per-family Week-12 numbers are too small to act on. The only stable Week-12 statement is that nothing beat 65% and the aggregate sat at 53.7%.

## 3. Task 2 — LV@CLE prop grading

### 3.1 Data availability: the game is not settled in any committed artifact

`lv_cle` is **not a game tag in `prop_calibration_pairs_2026.json`** — the tag does not exist, so there are zero LV@CLE `(p_raw, y)` rows to grade, and no tackle-family stats appear in the file at all (its seven stats are `rec_yds`, `receptions`, `rush_yds`, `carries`, `pass_tds`, `pass_completions`, `pass_yds`). The grade cannot be recovered from any other file either:

| Candidate source | Contains LV@CLE actuals? |
|---|---|
| `data/engine/prop_calibration_boxscores/*.json` (39 files) | **No** — no LV/CLE pairing exists |
| `data/engine/connected_workflow_dossier_lv_cle_week12.json` | No — pregame artifact, generated 2026-11-29T19:24:33Z |
| `data/audits/auto_pregame/LV_CLE_20261130T020106.json` | No — projections and gate output only |
| `data/audits/full_workflow/LV_CLE_w12_*.json` (7 files) | No |
| `data/engine/espn_2026_week12_scoreboard.json` | No — pre-game snapshot, `completed: false` |
| `data/engine/week12_lv_cle_*board*.json`, `jev_full_game_spine_lv_cle_week12.json` | No — market board / pregame spine |

The postmortem cites `data/audits/auto_pregame/LV_CLE_20261130T020106.json` *plus an ESPN box score* as its source for actuals. The audit file is committed and holds no actuals — the string `"actual"` does not occur in its 42,343 characters. The box score it points at is **not committed**. The only place LV@CLE player stats appear in this tree is the prose of `docs/strategy/WEEK12_FULL_POSTMORTEM_2026-11-30.md`, which is a claim, not verification.

**Verdict: win/loss for LV@CLE props is UNGRADEABLE from committed data.** §3.2 gives the model-vs-line side of every prop the task names — fully reproducible — and marks the outcome as unavailable rather than asserting it. §3.3 records what the corpus gate did, which *is* reproducible, and §3.5 shows where the postmortem's prop tables diverge from the committed gate output.

### 3.2 The four tackle-market props named in the task (dossier Stage-5 board)

All four are UNDER leans whose model mean sits below the line, and all four carry `PASS_V66_PROPS_CALIBRATION_GATE` — the dossier published none of them. The gate reason on each is `OVER_12PCT_MODEL_DIVERGENCE_QUARANTINE`: the engine's own divergence check flagged these because the model sat more than 12 percentage points from the market on the UNDER side. That flag is the pipeline's one self-sceptical check — 23 of the 78 props carry it — and here it withheld all four of these rather than promoting them, which is the right direction given how the model's high-conviction tail behaves (§2.3). Whether the individual sides won is still unknown (§3.1).

| Athlete | Market | Line | Model mean | SD | Lean | P(over) | P(lean side) | Edge vs devig | Decision | Actual | Side won? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Carson Schwesinger | Total Tackles | 5.5 | 4.0 | 2.11 | UNDER | 0.2205 | 0.7795 | +0.2795 | PASS_V66_PROPS_CALIBRATION_GATE | **not in repo** | **unknown** |
| Carson Schwesinger | Total Tackles Plus Assists | 10.5 | 8.66 | 3.25 | UNDER | 0.2306 | 0.7694 | +0.2694 | PASS_V66_PROPS_CALIBRATION_GATE | **not in repo** | **unknown** |
| Quincy Williams | Total Tackles | 3.5 | 3.26 | 1.88 | UNDER | 0.2729 | 0.7271 | +0.2271 | PASS_V66_PROPS_CALIBRATION_GATE | **not in repo** | **unknown** |
| Quincy Williams | Total Tackles Plus Assists | 7.5 | 5.67 | 2.56 | UNDER | 0.2200 | 0.7800 | +0.2800 | PASS_V66_PROPS_CALIBRATION_GATE | **not in repo** | **unknown** |

Note the line set. The dossier has Quincy Williams **Tackles 3.5** and **T+A 7.5**, and Schwesinger **Tackles 5.5** and **T+A 10.5**. There is no Quincy Williams T+A 3.5 and no Schwesinger T+A 5.5 on any committed board — the postmortem's "QW T+A U3.5" appears to be his *Tackles* line relabelled (§3.5).

Two further cautions on reading the table. First, `post_sim_mean` is the 10k-sim mean, and the distribution matters more than the mean: Schwesinger's Tackles line is 5.5 against a mean of 4.00 with `sd` 2.11, so the total the postmortem reports for him would sit roughly 4.7 sigma under this model — implausible enough that the `sd` itself, not just the mean, should be treated as mis-scaled. (That total is the postmortem's unverified number; the point holds for any figure far above the mean.) Second, the `P(lean side)` numbers (72.7%-78.0%) sit in the exact high-conviction band that §2.3 shows to be systematically overconfident, so they carry no information at these tails.

### 3.3 What the corpus gate actually did

The corpus gate is **not in the dossier**. A search of the 4.1 MB dossier finds no `corpus_derived_prop_gates` / `corpus_gate` structure; its 165 `corpus` strings are all retrieval- and evidence-corpus references (hits, indices, deltas). The gate exists only in `data/audits/auto_pregame/LV_CLE_20261130T020106.json`, whose summary reads `corpus_gate_summary: {"evaluated": 19, "passed": 3, "citations": "Sports/foundry/foundry.db primitives; see scripts/calibration/corpus_derived_prop_gates.py"}`. That matches the postmortem's own Phase-3 finding that the gate is wired in `autonomous_pregame_board.py` and not in Stage 5 — so "Stage-5 corpus-gated survivor" is a compound that no artifact implements.

Board arithmetic: 71 core props projected, 19 publishable, **19 went through the corpus gate, 3 were published, 16 were rejected**. Gate families in play: `carries` ×2, `pass_completions` ×2, `passing_tds` ×1, `rushing_yards` ×1, `solo_tackles` ×3, `tackles_plus_assists` ×5, `unmapped` ×5.

The published (surviving) props and the numbers that let them through:

| Published prop | Line | Model mean | Lean | P(lean) | Gate family | n_obs | CI low |
|---|---|---|---|---|---|---|---|
| Quincy Williams — Total Assists | 3.5 | 2.7 | UNDER | 0.5851 | `tackles_plus_assists` | 4099 | +0.0219 |
| Carson Schwesinger — Total Tackles | 5.5 | 4.47 | UNDER | 0.5722 | `solo_tackles` | 4099 | +0.0091 |
| Quincy Williams — Total Tackles Plus Assists | 7.5 | 6.32 | UNDER | 0.568 | `tackles_plus_assists` | 4099 | +0.0049 |

The 16 props the gate withheld:

| Rejected prop | Line | Lean | P(lean) | n_obs | Failed checks |
|---|---|---|---|---|---|
| Deshaun Watson — Total Carries | 6.5 | UNDER | 0.6034 | 348 | hoeffding_sample_floor, multinomial_ci_excludes_zero |
| Dylan Sampson — Total Carries | 5.5 | UNDER | 0.5718 | 348 | hoeffding_sample_floor, multinomial_ci_excludes_zero |
| Dylan Sampson — Total Rushing Plus Receiving Yards | 42.5 | UNDER | 0.5644 | 0 | hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Andre Szmyt — Total Extra Points Made | 1.5 | OVER | 0.5603 | 0 | hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Fernando Mendoza — Total Passing Touchdowns | 0.5 | OVER | 0.5541 | 190 | selection_bias_deflated_edge, hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Jeremy Chinn — Total Tackles Plus Assists | 6.5 | OVER | 0.5496 | 4099 | multinomial_ci_excludes_zero |
| Deshaun Watson — Total Pass Completions | 17.5 | OVER | 0.5476 | 190 | selection_bias_deflated_edge, hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Fernando Mendoza — Total Pass Completions | 15.5 | OVER | 0.5441 | 190 | selection_bias_deflated_edge, hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Andre Szmyt — Total Kicking Points | 8.5 | UNDER | 0.5428 | 0 | hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Carson Schwesinger — Total Assists | 4.5 | OVER | 0.5427 | 4099 | multinomial_ci_excludes_zero |
| Deshaun Watson — Total Rushing Yards | 25.5 | UNDER | 0.5407 | 348 | selection_bias_deflated_edge, hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Andre Szmyt — Total Field Goals Made | 1.5 | OVER | 0.5391 | 0 | hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Fernando Mendoza — Total Passing Interceptions | 0.5 | OVER | 0.5386 | 0 | hoeffding_sample_floor, multinomial_ci_excludes_zero, mean_risk_score_positive |
| Quay Walker — Total Assists | 4.5 | OVER | 0.5365 | 4099 | multinomial_ci_excludes_zero |
| Jeremy Chinn — Total Tackles | 4.5 | OVER | 0.5363 | 4099 | multinomial_ci_excludes_zero |
| Nakobe Dean — Total Tackles | 4.5 | OVER | 0.5361 | 4099 | multinomial_ci_excludes_zero |

**Did the gate save money or drop winners?** Undeterminable from this repo. Answering it needs the 16 rejected props' actuals, and those exist in no committed file (§3.1). Every claim on this point — including the postmortem's "1-4 published / 7-5 rejected / net +1.1u" — depends on uncommitted box-score data and cannot be reproduced or checked here. What *can* be said is that the gate's published set is not the set the postmortem graded (§3.5), so even its arithmetic would apply to the wrong props.

### 3.4 The one reproducible observation about the gate

Mechanically the gate is a family-conditioned confidence-interval filter, not the crude `n < 358` sample floor the postmortem narrates. The tackle and tackles-plus-assists markets all arrived with `n_observations = 4099` and cleared the Hoeffding floor with room to spare; they were kept or dropped on `multinomial_ci_excludes_zero`. Sample-floor failures sit entirely in the small and unmapped families: `carries` 348, `rushing_yards` 348, `pass_completions` 190, `passing_tds` 190, and the five `unmapped` markets (three Szmyt kicker props, Mendoza INT, Sampson rush+receiving) which all arrived with `n = 0` and so were rejected with no data at all.

Two consequences follow, and they are the reason the gate cannot be credited or blamed for the prop results:

1. **The gate is a family router in disguise.** Whether a prop survives depends mostly on which stat family its market name maps to, not on the quality of the specific projection. A kicker prop is auto-rejected because `unmapped → n=0`; a tackle prop is auto-admitted to the real test because its family has 4,099 observations. Those are properties of the taxonomy, not of the edge.
2. **The `n ≥ 358` story in the postmortem is a misattribution.** The three published props that the postmortem says failed on `n < 358` were not published on that basis at all: two of them (`Watson Carries U6.5`, `Sampson Carries U5.5`) were rejected *by* the gate, and the third (`QW T+A U3.5`) does not exist on any committed board.

### 3.5 The postmortem's LV@CLE prop tables do not match the committed gate output

`docs/strategy/WEEK12_FULL_POSTMORTEM_2026-11-30.md` §3.1 is the only place in the repo where LV@CLE actuals appear. Its prop tables were audited line by line against the file it cites:

| Postmortem claim | Committed evidence | Verdict |
|---|---|---|
| "5 published props" | exactly 3 props carry `final_publish: true` | **not reproduced** |
| Published: Deshaun Watson Carries U6.5 | `corpus_gate.passed: false`, n=348, `hoeffding_sample_floor` | **rejected by the gate** |
| Published: Dylan Sampson Carries U5.5 | `corpus_gate.passed: false`, n=348, `hoeffding_sample_floor` | **rejected by the gate** |
| Published: Quincy Williams T+A **U3.5** | no such market; QW T+A line is 7.5, 3.5 is his *Assists* line | **no such prop** |
| "12 corpus-gate rejected" | 16 rejected | **not reproduced** |
| Rejection mechanism "corpus n < 358" | tackle/T+A families had n=4099; rejections came from CI width and `unmapped` | **mechanism wrong** |
| Rejected list includes Szmyt XP O1.5, Mendoza INT O0.5 | neither appears in the postmortem's rejected table | **omitted** |

The committed published set is three props: **Quincy Williams Assists U3.5**, **Carson Schwesinger Tackles U5.5**, **Quincy Williams T+A U7.5** — all with `n_obs = 4099`. Whether those three won is not knowable from this repo, so the "1-4" published record cannot be confirmed either.

This matters beyond bookkeeping: the postmortem's central prop narrative ("the corpus gate failed to filter losers and dropped 6 winners") is built on a published set that the committed gate did not produce. The narrative may still be true — the actuals might exist upstream — but it is not *auditable* from this commit, and the two props it treats as published losses were never published.

### 3.6 Full dossier board (all 78 props)

Dossier `board_summary`: 0 approved bets, 161 pass decisions, 42 two-sided props, verdict "0 BETS / FULL-BOARD PASS (publishAllowed: false)". Every prop is listed so the board is auditable; the `actual` and `won` columns are omitted because no committed actuals exist.

| # | Athlete | Market | Line | Mean | SD | Lean | P(over) | Decision |
|---|---|---|---|---|---|---|---|---|
| 1 | Deshaun Watson | Total Pass Completions | 18.5 | 20.16 | 4.23 | OVER | 0.5153 | pass v66 props calibration gate |
| 2 | Fernando Mendoza | Total Pass Completions | 16.5 | 16.06 | 4.18 | UNDER | 0.2859 | pass model divergence audit |
| 3 | Deshaun Watson | Total Passing Touchdowns | 1.5 | 1.2 | 1.15 | UNDER | 0.2509 | pass model divergence audit |
| 4 | Fernando Mendoza | Total Passing Touchdowns | 0.5 | 0.57 | 1.15 | UNDER | 0.2871 | pass model divergence audit |
| 5 | Deshaun Watson | Total Passing Yards | 206.5 | 223.39 | 58.74 | UNDER | 0.4854 | pass banned stage5 market |
| 6 | Fernando Mendoza | Total Passing Yards | 189.5 | 167.36 | 54.64 | UNDER | 0.2446 | pass banned stage5 market |
| 7 | Harold Fannin Jr. | Total Receiving Yards | 50.5 | 42.83 | 18.56 | UNDER | 0.2348 | pass model divergence audit |
| 8 | KC Concepcion | Total Receiving Yards | 47.5 | 46.88 | 20.28 | UNDER | 0.2832 | pass model divergence audit |
| 9 | Ashton Jeanty | Total Receiving Yards | 33.5 | 22.43 | 12.5 | UNDER | 0.2200 | pass model divergence audit |
| 10 | Tre Tucker | Total Receiving Yards | 30.5 | 29.6 | 17.86 | UNDER | 0.2721 | pass model divergence audit |
| 11 | Jerry Jeudy | Total Receiving Yards | 27.5 | 27.05 | 16.94 | UNDER | 0.2752 | pass model divergence audit |
| 12 | Jack Bech | Total Receiving Yards | 27.5 | 21.27 | 12.5 | NONE | 0.0000 | pass sniper gate |
| 13 | Michael Mayer | Total Receiving Yards | 26.5 | 19.88 | 12.5 | UNDER | 0.2253 | pass calibration family quarantine |
| 14 | Dylan Sampson | Total Receiving Yards | 23.5 | 20.33 | 12.5 | UNDER | 0.2412 | pass model divergence audit |
| 15 | Jalen Nailor | Total Receiving Yards | 14.5 | 11.77 | 9.14 | NONE | 0.0000 | pass sniper gate |
| 16 | Quinshon Judkins | Total Receiving Yards | 7.5 | 12.01 | 8.31 | NONE | 0.0000 | pass sniper gate |
| 17 | Harold Fannin Jr. | Total Receptions | 4.5 | 3.65 | 1.53 | UNDER | 0.2271 | pass model divergence audit |
| 18 | Jack Bech | Total Receptions | 3.5 | 2.12 | 1.25 | NONE | 0.0000 | pass sniper gate |
| 19 | KC Concepcion | Total Receptions | 4.5 | 3.89 | 1.59 | UNDER | 0.2389 | pass model divergence audit |
| 20 | Ashton Jeanty | Total Receptions | 3.5 | 2.42 | 1.25 | UNDER | 0.2200 | pass model divergence audit |
| 21 | Jerry Jeudy | Total Receptions | 2.5 | 1.81 | 1.25 | UNDER | 0.2200 | pass model divergence audit |
| 22 | Tre Tucker | Total Receptions | 2.5 | 1.99 | 1.25 | UNDER | 0.2294 | pass model divergence audit |
| 23 | Michael Mayer | Total Receptions | 2.5 | 2.18 | 1.25 | UNDER | 0.2434 | pass calibration family quarantine |
| 24 | Dylan Sampson | Total Receptions | 2.5 | 2.41 | 1.29 | UNDER | 0.2731 | pass model divergence audit |
| 25 | Jalen Nailor | Total Receptions | 1.5 | 1.31 | 1.25 | UNDER | 0.2511 | pass model divergence audit |
| 26 | Quinshon Judkins | Total Receptions | 1.5 | 1.73 | 1.25 | UNDER | 0.3227 | pass calibration family quarantine |
| 27 | Ashton Jeanty | Total Rushing Plus Receiving Yards | 80.5 | 89.58 | 28.35 | UNDER | 0.4252 | pass v66 props calibration gate |
| 28 | Quinshon Judkins | Total Rushing Plus Receiving Yards | 73.5 | 107.27 | 29.66 | OVER | 0.5840 | pass trap firewall |
| 29 | KC Concepcion | Total Rushing Plus Receiving Yards | 49.5 | 52.24 | 21.15 | UNDER | 0.3117 | pass trap firewall |
| 30 | Dylan Sampson | Total Rushing Plus Receiving Yards | 47.5 | 46.04 | 16.41 | UNDER | 0.2747 | pass v66 props calibration gate |
| 31 | Quinshon Judkins | Total Carries | 15.5 | 19.86 | 4.92 | OVER | 0.5622 | pass v66 props calibration gate |
| 32 | Ashton Jeanty | Total Carries | 11.5 | 17.26 | 4.87 | OVER | 0.5881 | pass v66 props calibration gate |
| 33 | Mike Washington Jr. | Total Carries | 9.5 | 6.87 | 3.12 | NONE | 0.0000 | pass sniper gate |
| 34 | Deshaun Watson | Total Carries | 6.5 | 5.32 | 2.26 | UNDER | 0.2327 | pass model divergence audit |
| 35 | Dylan Sampson | Total Carries | 5.5 | 5.23 | 2.73 | UNDER | 0.2714 | pass model divergence audit |
| 36 | Quinshon Judkins | Total Rushing Yards | 60.5 | 95.26 | 28.48 | OVER | 0.5912 | pass trap firewall |
| 37 | Ashton Jeanty | Total Rushing Yards | 42.5 | 67.14 | 24.84 | OVER | 0.5737 | pass v66 props calibration gate |
| 38 | Mike Washington Jr. | Total Rushing Yards | 31.5 | 25.6 | 12.5 | NONE | 0.0000 | pass sniper gate |
| 39 | Deshaun Watson | Total Rushing Yards | 25.5 | 26.96 | 14.36 | UNDER | 0.3027 | pass model divergence audit |
| 40 | Dylan Sampson | Total Rushing Yards | 18.5 | 25.71 | 11.64 | NONE | 0.0000 | pass sniper gate |
| 41 | Fernando Mendoza | Total Rushing Yards | 16.5 | 13.62 | 9.62 | UNDER | 0.2442 | pass model divergence audit |
| 42 | KC Concepcion | Total Rushing Yards | 3.5 | 5.36 | 6.5 | NONE | 0.0000 | pass sniper gate |
| 43 | Nakobe Dean | Total Assists | 5.5 | 5.75 | 2.47 | UNDER | 0.3147 | pass v66 props calibration gate |
| 44 | Quay Walker | Total Assists | 4.5 | 5.02 | 2.3 | UNDER | 0.3676 | pass |
| 45 | Carson Schwesinger | Total Assists | 4.5 | 4.65 | 2.28 | UNDER | 0.3022 | pass v66 props calibration gate |
| 46 | Quincy Williams | Total Assists | 3.5 | 2.41 | 1.62 | UNDER | 0.2212 | pass v66 props calibration gate |
| 47 | Jeremy Chinn | Total Assists | 2.5 | 2.62 | 1.65 | UNDER | 0.3011 | pass v66 props calibration gate |
| 48 | Denzel Ward | Total Assists | 1.5 | 1.28 | 1.25 | UNDER | 0.2565 | pass v66 props calibration gate |
| 49 | Grant Delpit | Total Assists | 1.5 | 1.07 | 1.25 | UNDER | 0.2360 | pass v66 props calibration gate |
| 50 | Treydan Stukes | Total Assists | 1.5 | 2.07 | 1.46 | UNDER | 0.4954 | pass v66 props calibration gate |
| 51 | Andre Szmyt | Total Extra Points Made | 2.5 | 2.0 | 1.23 | UNDER | 0.2420 | pass v66 props calibration gate |
| 52 | Matt Gay | Total Extra Points Made | 1.5 | 0.82 | 1.15 | UNDER | 0.2200 | pass v66 props calibration gate |
| 53 | Matt Gay | Total Field Goals Made | 1.5 | 1.57 | 1.15 | UNDER | 0.3002 | pass banned stage5 market |
| 54 | Andre Szmyt | Total Field Goals Made | 1.5 | 2.16 | 1.28 | OVER | 0.5230 | pass banned stage5 market |
| 55 | Andre Szmyt | Total Kicking Points | 8.5 | 8.49 | 3.69 | UNDER | 0.2955 | pass v66 props calibration gate |
| 56 | Matt Gay | Total Kicking Points | 6.5 | 5.53 | 3.4 | UNDER | 0.2534 | pass v66 props calibration gate |
| 57 | Deshaun Watson | Total Passing Attempts | 29.5 | 32.72 | 5.51 | OVER | 0.5361 | pass banned stage5 market |
| 58 | Fernando Mendoza | Total Passing Attempts | 30.5 | 30.5 | 5.85 | UNDER | 0.3016 | pass banned stage5 market |
| 59 | Deshaun Watson | Total Passing Interceptions | 0.5 | 0.39 | 1.15 | UNDER | 0.2425 | pass model divergence audit |
| 60 | Fernando Mendoza | Total Passing Interceptions | 0.5 | 0.68 | 1.15 | UNDER | 0.3002 | pass model divergence audit |
| 61 | Carson Schwesinger | Total Tackles | 5.5 | 4.0 | 2.11 | UNDER | 0.2205 | pass v66 props calibration gate |
| 62 | Nakobe Dean | Total Tackles | 4.5 | 4.99 | 2.33 | UNDER | 0.3664 | pass |
| 63 | Quincy Williams | Total Tackles | 3.5 | 3.26 | 1.88 | UNDER | 0.2729 | pass v66 props calibration gate |
| 64 | Jeremy Chinn | Total Tackles | 3.5 | 4.84 | 2.28 | OVER | 0.5330 | pass v66 props calibration gate |
| 65 | Quay Walker | Total Tackles | 3.5 | 3.67 | 1.95 | UNDER | 0.3119 | pass v66 props calibration gate |
| 66 | Grant Delpit | Total Tackles | 2.5 | 2.3 | 1.57 | UNDER | 0.2716 | pass v66 props calibration gate |
| 67 | Treydan Stukes | Total Tackles | 2.5 | 2.54 | 1.63 | UNDER | 0.2936 | pass v66 props calibration gate |
| 68 | Denzel Ward | Total Tackles | 1.5 | 1.74 | 1.35 | UNDER | 0.3179 | pass trap firewall |
| 69 | Nakobe Dean | Total Tackles Plus Assists | 10.5 | 10.74 | 3.5 | UNDER | 0.3126 | pass v66 props calibration gate |
| 70 | Carson Schwesinger | Total Tackles Plus Assists | 10.5 | 8.66 | 3.25 | UNDER | 0.2306 | pass v66 props calibration gate |
| 71 | Quay Walker | Total Tackles Plus Assists | 8.5 | 8.68 | 3.08 | UNDER | 0.3122 | pass v66 props calibration gate |
| 72 | Quincy Williams | Total Tackles Plus Assists | 7.5 | 5.67 | 2.56 | UNDER | 0.2200 | pass v66 props calibration gate |
| 73 | Jeremy Chinn | Total Tackles Plus Assists | 6.5 | 7.46 | 2.89 | UNDER | 0.4952 | pass v66 props calibration gate |
| 74 | Grant Delpit | Total Tackles Plus Assists | 4.5 | 3.37 | 1.93 | UNDER | 0.2265 | pass v66 props calibration gate |
| 75 | Treydan Stukes | Total Tackles Plus Assists | 4.5 | 4.61 | 2.22 | UNDER | 0.3010 | pass v66 props calibration gate |
| 76 | Denzel Ward | Total Tackles Plus Assists | 3.5 | 3.02 | 1.81 | UNDER | 0.2542 | pass v66 props calibration gate |
| 77 | Brock Bowers | Total Receptions | 4.5 | 3.31 | 1.43 | UNDER | 0.2200 | pass model divergence audit |
| 78 | Brock Bowers | Total Receiving Yards | 51.5 | 39.27 | 18.41 | UNDER | 0.2200 | pass model divergence audit |

Decision mix across the 78: pass v66 props calibration gate ×31, pass model divergence audit ×24, pass sniper gate ×8, pass banned stage5 market ×6, pass trap firewall ×4, pass calibration family quarantine ×3, pass ×2. Zero props carry `publishAllowed: true`, which is consistent with `approved_prop_bets: 0` but inconsistent with the three props the neighbouring auto board published for the same game.

Two data-quality defects in this board limit anything that can be concluded from it, and both are reproducible:

1. **Degenerate probabilities.** 8 props have `model_prob_over = 0.0000` and `model_lean` outside {OVER, UNDER} (Jack Bech ×2, Jalen Nailor, Quinshon Judkins, Mike Washington Jr. ×2, Dylan Sampson, KC Concepcion). A zero probability is not a projection — it is a failed computation rendered as certainty — so the board's `P(lean side)` cannot be read as calibrated for those markets.
2. **The two LV@CLE boards disagree on the lines.** Comparing this dossier against `data/audits/auto_pregame/LV_CLE_20261130T020106.json`, 17 of the shared props have different lines — e.g. Watson Pass Completions 18.5 vs 17.5, Mendoza Rushing Yards 16.5 vs 21.5, Sampson Receptions 2.5 vs 3.5, Chinn Tackles 3.5 vs 4.5. So "the" LV@CLE prop set is not a single object: which line was settled depends on which snapshot you pick, and that alone would change the win/loss ledger.

## 4. Task 3 — LV@CLE final score: NOT VERIFIABLE

**The final score is not stated in this report.** It cannot be verified from committed data, and per instruction it is not repeated here — not even as a quotation, since this repo holds no box score to check it against.

Evidence of absence, all reproducible:

1. **The boxscore cache has no LV@CLE file.** `data/engine/prop_calibration_boxscores/` holds 39 files spanning ids 401873037-401873093 (with gaps at 043, 052, 067-079, 086, 091, 092). ESPN event `401873086` (LV at CLE, `2026-11-30T01:20Z`) is one of the missing ids, and no file in that directory contains both an LV and a CLE competitor.
2. **The committed week-12 scoreboard is a pre-game snapshot.** In `data/engine/espn_2026_week12_scoreboard.json`, event `401873086` reads `completed=False` with scores ['0', '0']. `detail` is `Sun, November 29th at 8:20 PM EST` and `state` is `pre`. The same holds for every Sunday game in the file; only the five Thanksgiving-week games (401873079-083) carry `completed: true`.
3. **No settlement artifact exists for the game.** Week-12 post-game settlement files are committed for `chi_det`, `den_pit`, `kc_buf`, `phi_dal` and `gb_lar`; there is none for `lv_cle`. None of the seven `data/audits/full_workflow/LV_CLE_w12_*.json` runs holds a final score either — no `final_score` key in any of them, and their `away_score` / `home_score` objects are simulated distributions, not results.
4. **The settlement pipeline never ingested the game.** `prop_calibration_pairs_2026.json` has 39 game tags and `lv_cle` is not one of them; its `games_used: 39` matches the 39 boxscores exactly. If the game had been settled into the pipeline, its pairs would be here.

The doctrine and the postmortem assert a specific final margin. That assertion is unsupported by any committed artifact, so it is treated as unverified and omitted. Anyone who needs the figure should pull it from a committed box score in a later commit rather than from the postmortem prose.

## 5. Reproduction

```bash
cd /opt/data/work/w12
mkdir -p /opt/data/work/scratch/week12
# 1. extract the committed blobs (sparse checkout: in the tree, not on disk)
git show HEAD:data/engine/prop_calibration_pairs_2026.json > /opt/data/work/scratch/week12/pairs.json
git show HEAD:data/engine/connected_workflow_dossier_lv_cle_week12.json > /opt/data/work/scratch/week12/lv_cle_dossier.json
git show HEAD:data/audits/auto_pregame/LV_CLE_20261130T020106.json > /opt/data/work/scratch/week12/auto_lvcle.json
git show HEAD:data/engine/espn_2026_week12_scoreboard.json > /opt/data/work/scratch/week12/sb12.json
# 2. game-tag -> week map, derived from committed dossier filenames
git ls-tree -r --name-only HEAD data/engine | grep -E 'dossier_.*_week[0-9]+[.]json$' \
  | sed -E 's/.*dossier_(.*)_week([0-9]+)[.]json/\1 \2/' > /opt/data/work/scratch/week12/tag_week.txt
# 3. grade + render (scripts kept in /opt/data/work/scratch/week12/)
cd /opt/data/work/scratch/week12 && python3 grade_pairs.py
python3 -c "import s1,s2,s3,s4,s5,s6,s7,s8,s9"   # each appends one section to findings/week12_grading.md
```

Scripts, all under `/opt/data/work/scratch/week12/`: `grade_pairs.py` (task-1 grading + family/game rollups), `common.py` (loaders from the extracted blobs), and `s1.py` … `s9.py` (one report section each, in order). `s1.py` truncates the output file; `s9.py` writes the closing counts, so the sections must run in order.

Verification one-liners (each prints the value quoted in this report):

```bash
# y == (actual > line) on every row
python3 -c "import json;p=json.load(open('/opt/data/work/scratch/week12/pairs.json'))['pairs'];print(sum(1 for r in p if r['y']!=(1 if r['actual']>r['line'] else 0)))"   # 0
# lv_cle absent from the settled pairs
python3 -c "import json;p=json.load(open('/opt/data/work/scratch/week12/pairs.json'))['pairs'];print('lv_cle' in {r['game'] for r in p})"   # False
# scoreboard status for ESPN 401873086 (LV@CLE)
python3 -c "import json;d=json.load(open('/opt/data/work/scratch/week12/sb12.json'));e=[x for x in d['events'] if x['id']=='401873086'][0];c=e['competitions'][0];print(c['status']['type']['completed'],[k['score'] for k in c['competitors']])"
```

---

*Counts of record: 1468 leaned props graded (2 excluded as exact ties); 39 games; 78 dossier props enumerated; 19 props through the corpus gate (3 published, 16 rejected); 0 LV@CLE actuals available.*
