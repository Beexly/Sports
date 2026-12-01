# CAR @ TB — Week 12 dossier: 26-layer stack and equation-consumption audit

**Source:** `data/engine/connected_workflow_dossier_car_tb_week12.json` (4,298,126 bytes, in `HEAD` of `/opt/data/work/w12`, commit `b1d08eeda`; extracted read-only to `/tmp/car_tb.json`).
**Identity:** `schema = gse_connected_game_workflow_master_bundle_v1`, `matchup = "CAR @ TB"`, `week = 12`, `generated_at_utc = 2026-11-29T19:25:01.879779+00:00`.

Every number below is read from the named JSON path. Nothing is estimated. Where a value cannot be found, the report says "absent" and states the search that establishes absence.

---

## 0. Verdict in one table

| Claim | Value | Path | Status |
|---|---|---|---|
| Layers populated | **26** | `armed_26_layer_workflow_receipt.layers_populated` | **contradicted by 25 executed** |
| Layers executed in Stage 2 | **25** | `stage2_jev_spine_and_10k_simulation.l01_to_l25_pure_coach_first_layers.layers_executed_count` | attested only by a scalar |
| L26 excluded pre-Stage-5 | **true** | `...l01_to_l25_pure_coach_first_layers.l26_market_microstructure_excluded` | consistent with doctrine |
| `applied_market_weight` pre-Stage-5 | **0.0** | `...l01_to_l25_pure_coach_first_layers.applied_market_weight` | compliant |
| Equations executed | **21,419** | `armed_26_layer_workflow_receipt.equations_executed` | matches registry total |
| Equations active | **20,019** | `stage1b_5367_equations_pre_sim_review.equation_corpus_inventory.equations_active_above_min_sample` | 93.46% |
| Equations held | **1,400** | `...equation_corpus_inventory.equations_held_below_min_sample` | 6.54% |
| Persisted snap posteriors | **absent** | no `snap_posterior*` key anywhere | **not persisted** |
| Posterior questions present | **3 of 5, aggregate only** | see section 3 | 2 absent outright |
| Coupler `w = S/(S+120)` | **absent** | no `coupler`, no `S+120` token | **not in receipt** |

Headline: the 26-layer stack is a **weight table plus two integer counters**, not 26 executed layers; 8% of the layer weight mass is normalised to a layer that is then zeroed; and the equation ledger is internally consistent at the 21,419 aggregate but has **no per-family breakdown anywhere**, with 236 equations silently disappearing between router stage B and stage C.

---

## 1. The 26-layer coach-first stack

### 1.1 What Stage 2 actually contains

`stage2_jev_spine_and_10k_simulation.l01_to_l25_pure_coach_first_layers` has exactly **four** keys:

```
pure_coach_first_verified            : true
applied_market_weight                : 0.0
layers_executed_count                : 25
l26_market_microstructure_excluded   : true
```

There is **no per-layer object** under this key — no list of layers, no per-layer output, no per-layer delta. Verified by grep over the whole document: `per_layer`, `layer_equations`, `layer_receipts`, `layer_outputs` all return **0 occurrences**; `layers_executed` occurs once (`layers_executed_count`) and `layers_populated` once (the armed receipt). Each `L##_` layer name occurs exactly **twice**, and both occurrences are the same learned-weights table duplicated into stage1a and stage1b (`stage1a_coaching_mind_and_schemes.wiring_order_v2_presim_intelligence.learned_weights_receipt.layers_26_learned_weights` and its copy at `stage1b_5367_equations_pre_sim_review.wiring_order_v2_learned_weights_and_treecomp.learned_weights_receipt.layers_26_learned_weights`). No `L02_`, `L11_`, `L19_` or `L25_` output exists outside those two tables.

"25 layers executed" is therefore asserted by one integer and corroborated by four integers total:
`stage2...l01_to_l25_pure_coach_first_layers.layers_executed_count = 25`,
`stage2...stage1_and_v63_coupling_receipt.l01_l25_layers_count = 25`,
`stage2...v61_tensor_coach_first.stage1_and_v63_coupling_receipt.l01_l25_layers_count = 25`,
`stage2...sovereign_v63_frontier_receipt.upstream_bridge_deltas.l01_to_l25_layers_count = 25`.
These are the same number restated four times, not four independent checks.

### 1.2 26 vs 25

- `armed_26_layer_workflow_receipt.layers_populated = 26`
- `...l01_to_l25_pure_coach_first_layers.layers_executed_count = 25`
- `...l26_market_microstructure_excluded = true`

The receipt calls all 26 "populated" while Stage 2 executes 25 and explicitly excludes L26. The 26th is populated in the *weight table only*: `layers_26_learned_weights` has 26 entries; the 26th is `L26_market_price_check_last`.

### 1.3 L26 and the weight-mass gap

`stage1a...learned_weights_receipt.layers_26_learned_weights.L26_market_price_check_last`:

```
normalized_share               : 0.08
weight_cap                     : 0.08
entered_last                   : true
entered_before_simulation      : false
```

Shares across the table sum to **0.999998** (26 entries). Shares across **L01-L25 sum to 0.919998**. The normalisation includes L26's 0.08, then the 0.08 is zeroed pre-Stage-5 (`applied_market_weight = 0.0`), and no renormalisation is recorded. **8.0% of the declared layer weight is idle in Stage 2**; 0.919998 is the entire coach-first mass actually available, and no field redistributes it.

`entered_before_simulation` is `true` for 25 entries and `false` for exactly one (`L26_market_price_check_last`). That single boolean is the only machine-checkable evidence that the coach-first ordering was honoured.

### 1.4 L26 does get applied, at Stage 5

`stage5_360_conjunction_gate.wiring_order_v2_stage5_market_and_calibration_gate.l26_market_last_policy`:

```
market_applied_stage            : STAGE_5_L26_STRICTLY_LAST
applied_market_weight           : 0.05
market_last_weight_cap          : 0.08
cap_enforced                    : true
pre_market_sim_home_win_prob    : 0.4649
pit_recalibrated_home_win_prob  : 0.4634
devig_market_home_win_prob      : 0.6047
post_l26_home_win_prob          : 0.4705
```

The market is applied last at 0.05, within the 0.08 cap — doctrine-compliant on ordering and cap. Note the size of the disagreement being shrunk toward: the devigged market says 0.6047 home win, the model says 0.4649, and after the 0.05 blend the dossier still publishes 0.4705. A 5% weight cannot move a 14-point disagreement, and it does not.

### 1.5 The calibration gate behind the weights failed

The weight table's own receipt, `stage1a...learned_weights_receipt`:

```
bogey_gate_pass                 : false
michels_null_pipeline_verdict   : QUARANTINE_NULL_SHRINKAGE_ACTIVE
cv_algorithm_error              : 0.222802
lambda_min                      : 80.0
lambda_1se                      : 160.0
rejection_counts_raw_holm_bh    : {total_tested: 30, raw: 1, holm: 1, bh: 1}
```

Of 30 learned signals tested, **1 survives Holm/BH**. `michels_null_pipeline_promoted = false` (`stage1a...presim_causal_priors_for_stage2.michels_null_pipeline_promoted`). The 26-layer weights are nevertheless used to drive Stage 2. This is the most important caveat under section 1: the counter says 25 layers ran, but the calibration receipt that produced those weights reports a failed gate and an active null-shrinkage quarantine.

---

## 2. Equation accounting

### 2.1 Two competing totals

There is **no field literally named `equations_total`**. Two totals coexist:

| Field | Value | Path |
|---|---|---|
| Registry evaluated | **21,419** | `stage1b_5367_equations_pre_sim_review.equation_corpus_inventory.equation_execution_registry_21419_evaluated` |
| "Reviewed" total | **20,644** | `...equation_corpus_inventory.total_equations_and_scientific_premises_reviewed` |

Difference **775**, unexplained anywhere. `execution_receipt.equations_reviewed_stage1b = 20644` and `execution_receipt.thousand_equation_matrix_count = 10414` restate the second total.

### 2.2 Active / held — the only split in the document

```
equations_active_above_min_sample   : 20,019     (93.4637% of 21,419)
equations_held_below_min_sample     : 1,400      (6.5363%  of 21,419)
                                      ------
                                       21,419    <- exact, no residual
```

Paths: `stage1b_5367_equations_pre_sim_review.equation_corpus_inventory.{equations_active_above_min_sample, equations_held_below_min_sample, equation_execution_registry_21419_evaluated}`.

**The split is arithmetically clean and is the strongest piece of real accounting in the dossier.** 20,019 + 1,400 = 21,419 exactly.

### 2.3 Per-layer accounting: does not exist

The data does **not** allow per-layer equation attribution. There is no `equations` field under any `L##` entry — layer objects carry only `layer_number`, `normalized_share`, `learned_log_odds_beta`, `se`, `entered_before_simulation` (and for L26, `weight_cap` / `entered_last`). Any claim that N equations ran "in layer L11" is unsupported by this dossier.

### 2.4 Per-family accounting: aggregate only

`stage1b...family_consumption_census`:

```
total_families          : 279
accounted_families      : 279
active_bound_families   : 279
dormant_logged_families : 0
```

**No family has active < total at the census level — because the census contains no per-family rows at all.** It is four integers reporting 279/279/279/0: a perfect score with zero granularity. There is no per-family table anywhere to check it against.

Three *indirect* places do show active < total, and none are reconciled to the 20,019/1,400 split:

1. **Context mask bits.** `stage1b...cognitive_router_4stage_execution.stage_a_context_mask_bits_total = 288`, `stage_a_context_mask_bits_active = 278` -> **10 inactive bits (3.47%)**, unexplained.
2. **Router stage B -> stage C attrition.** `stage_b_category_counts` sums to **10,414**; `stage_c_spectral_cluster_orthogonalization.*.equations_in_cluster` sums to **10,178**; **236 equations (2.27%) are dropped** between B and C with no disposition field. Per cluster:

   | Cluster | Stage B | Stage C | Lost |
   |---|---|---|---|
   | A | 2,160 | 2,115 | 45 |
   | B | 558 | 552 | 6 |
   | C | 358 | 341 | 17 |
   | D | 651 | 635 | 16 |
   | E | 475 | 459 | 16 |
   | F | 5,348 | 5,230 | 118 |
   | G | 864 | 846 | 18 |
   | **Sum** | **10,414** | **10,178** | **236** |

   Only `stage_c_selected_premises_count = 35` survives to the aggregator. 10,178 cluster equations reduce to 35 selected premises, and the resulting log-odds delta is **0.041622**.
3. **Matrix coverage.** `thousand_equation_matrix_load_bearing = 10,414` is **48.62%** of 21,419. The other **11,005 (51.38%)** are not in the thousand-equation matrix and have no per-family trace.

### 2.5 The "executed" shapes that produced zero

`canonical_unified_spine_receipt.unified_spine_271_and_multigrain.equation_21419_audit`:

```
total_registry_equations_represented : 21,419
canonical_shapes_count               : 271
shapes_executed_count                : 271
promoted_shapes_active               : 0
watch_shapes_logged                  : 10
watch_situational_logit_signal       : 0.0
gated_delta_logit                    : 0.0
orthogonal_residual_delta_logit      : 0.0
```

`domain_executed_counts` = 212 + 32 + 8 + 16 + 3 = **271** (exact). All ten `watch_overlay_outputs` are `0.0`, and `domain_mean_outputs.DOMAIN_A_PREGAME_TEAM_MATCHUP_NFL = 0.0`. So **271 shapes "executed" and 0 were promoted**, contributing a gated delta of exactly zero. Execution here is a counter, not an effect.

### 2.6 A transformation that is arithmetically inert

`stage1b...cognitive_router_4stage_execution`:

```
stage_d_james_stein_shrinkage        : 0.78757
stage_d_raw_log_odds_delta           : 0.041622
stage_d_unclamped_log_odds_delta     : 0.041622
stage_d_clamped_log_odds_delta       : 0.041622
stage_d_capped_log_odds_delta        : 0.041622
stage_d_cap_limit                    : 0.35
```

Four nominally different stages (raw -> unbounded -> clamped -> capped) return the **identical** number, and 0.041622 x 0.78757 = 0.03278, not 0.041622. The James-Stein factor is reported but did not scale the delta; the 0.35 cap never binds. The shrinkage machinery in the router is decorative at these magnitudes.

---

## 3. JEV spine

### 3.1 What is persisted

`stage2_jev_spine_and_10k_simulation.jev_full_game_spine`:

```
spine_file                 : data/engine/jev_full_game_spine_car_tb_week12.json
freshness_verification     : {valid: true, reason: FRESH_AND_QB1_VERIFIED, age_hours: 20.9, expected_week: 12}
total_snaps_ingested       : 158
total_drives               : 15
state_cells_populated      : 32
by_team_summary.CAR.count  : 75
by_team_summary.TB.count   : 83
```

75 + 83 = 158 — internally consistent. `stage2...sovereign_v63_frontier_receipt.upstream_bridge_deltas.jev_snaps_ingested = 158` agrees.

### 3.2 `snap_posteriors`: absent

A document-wide grep for `snap_posterior` returns **zero matches**. There is no `snap_posteriors` key, no per-snap posterior array, and no snapshot posterior file reference. What exists is 158 snaps reduced to **aggregate team scalars**: `pass_prob`, `script_conditioned_pass_prob`, `raw_pass_prob`, `pressure_disruption_noul`, `rb1_target_prob`, `wr1_target_prob`, `pos_gain_prob` per team at `stage2...jev_full_game_spine.by_team_summary.{CAR,TB}`. 158 rows in, 7 numbers per team out, nothing per snap.

### 3.3 The five posterior questions

| Question | Present? | Where | Form |
|---|---|---|---|
| `off_play_call` | **yes** | `stage1a_coaching_mind_and_schemes.stream_15l_footballxos_playbook.{away,home}_offense_vs_*_defense.off_play_call_probs` | 3-4 category distribution, not per-snap |
| `def_shell_call` | **yes** | same parent, `.def_shell_call_probs` | category distribution, not per-snap |
| `target_carrier` | **no** | — | **0 occurrences of `target_carrier`** |
| `snap_outcome` | **no** | — | **0 occurrences of `snap_outcome`** |
| `pressure_disruption` | **yes** | `stage2...v61_tensor_coach_first.{away,home}.jev_team_state_tilts.pressure_disruption_noul` (0.4592 / 0.3498) | one scalar per team |

So **3 of 5 present, 2 absent outright**, and the 3 present are aggregate distributions or scalars rather than the snap-level posteriors the name implies. Both `off_play_call_probs` and `def_shell_call_probs` also exist only as stage-1 playbook priors which are then *copied* into Stage 2 (`stage2...combined_load_bearing_priors.pre_projection_universal_and_deep_priors.stream_15l_footballxos_playbook_intelligence...`). The Stage 2 values are identical to the Stage 1 values (e.g. `inside_outside_zone_run = 0.460152` in both), so Stage 2 adds no new inference.

### 3.4 Coupler weight `w = S/(S+120)`: absent

Grep results over the full document:
- `coupler` -> **0 matches**
- `S+120` -> **0 matches**
- any key containing `120` -> `batches_120` (3x) and `tennis_prematch_weight_120pts` (8x); neither is a snap-count coupler.

The only market blend weights recorded are `applied_market_weight = 0.0` (Stage 2), `applied_market_weight = 0.05` (Stage 5), and the corpus prior `market_weight_in_reasoning = 0.06` at `stage2...mega_sweep_2026_11_06_pipeline....weekly_cycle_steps.7_books_last_price_check.market_weight_in_reasoning`. **No sample-size-dependent coupling of the form S/(S+120) appears anywhere in the receipt.** With S = 158, that formula would give 0.5684 — a value nowhere in the document.

---

## 4. Unsupported True flags (self-attesting / Potemkin)

Method: every boolean in the document was enumerated (**8,077 total: 3,912 true, 4,165 false**, aggregated by leaf name). Candidates below are stage-level capability flags (not per-player data flags) whose value is `true` while the dossier contains no data capable of supporting the claim, or contains data that contradicts it. Each entry states the exact contradicting/absent path.

### 4.1 Contradicted by sibling data in the same dossier

**F1. `stage5_360_conjunction_gate.top_15_antigrift_enforced` = `true`**
Both ranked lists are **empty**:
- `stage5_360_conjunction_gate.top_15_ranked_prop_plays` = `[]` (length 0)
- `stage5_360_conjunction_gate.top_15_ranked_prop_plays_at_reference_juice` = `[]` (length 0)

There are 43 comparisons at `stage5...coach_first_books_last_and_anchor_parlays.ranked_prop_comparisons` and 43 props with two-sided prices (`board_summary.props_with_two_sided_prices = 43`), yet the "top 15" artefact that the flag says is enforced does not contain a single row. The flag attests to a pipeline stage whose output is empty.

**F2. `stage5_360_conjunction_gate.publishAllowed` = `true`**
Contradicted by six gates inside the same section:
- the one approved play's calibration gate: `stage5...game_line_evaluations[0].stage4_calibration.skill_gate_passed = false`, with `skill = -0.1146`, `brier = 0.2767` vs `brier_baseline = 0.2483` (worse than climatology)
- all six game lines fail it: `skill_gate_passed = false` for each, skills -0.1146, -0.1146, -0.0232, -0.0232, -0.0301, -0.0301
- `stage5...sgp_conjunction_gate.publishAllowed = false`, `decision = "PASS"`, `reason = "PARLAY_CONTAINS_PASS_LEG"`
- `stage5...wiring_order_v2_stage5_market_and_calibration_gate.executable_stage5_gates.sgp_bca_psd_gate_passed = false`
- `...executable_stage5_gates.ml_divergence_within_12pct = false`
- `...executable_stage5_gates.home_ml_interval_clears_price = false`
- `stage5...sovereign_v63_stage5_gmo_and_trust.small_sample_trust_passed = false`, with `settled_total = 0`, `wilson_lower_bound = 0.0`, `dual_trust_score = 0.0`

The published play is the *worst-calibrated* line on the board (skill -0.1146, Brier 0.2767) and it publishes while its own `skill_gate_passed` is false. Calibration is also a no-op: `raw_prob == calibrated_prob` for all six lines (0.5757/0.5757, 0.3575/0.3575, 0.2868/0.2868, 0.7132/0.7132, 0.5346/0.5346, 0.4568/0.4568) under `active_calibrator = "pure_coach_first_zero_market_blend"`.

**F3. `execution_receipt.gates_1_to_5_pass` = `true`**
Backed only by strings inside `execution_receipt.five_gate_verifier_report.{gate_1_aws_cedar_kiro ... gate_5_walkforward_mcs_gatekeeper}`, each literally `"PASS"` or `"PASS (19/19 invariants verified incl. BK-355..BK-380)"`, with no invariant list, no per-gate metric and no numeric threshold anywhere in the dossier. Meanwhile the stage that gate 5 is supposed to guard returns `publishAllowed = false` for SGP (`stage5...sgp_conjunction_gate.publishAllowed = false`) and `sgp_bca_psd_gate_passed = false`. A five-gate pass that coexists with a failed gate inside its own downstream stage is self-attesting, not verified.

**F4. `execution_receipt.all_core_proofs_present` = `true`**
There is **no inventory of core proofs** anywhere: no key named `core_proofs`, `proofs`, `proof_manifest`, or `theorem_list`. The only `proof`-named fields are unrelated (`...doctrine_symphony_proof_of_work.proof_of_work_verified`, `...monorepo_census_summary.formal_proof_files_indexed = 69`). A boolean asserting "all present" with nothing enumerated cannot be checked and is by construction unfalsifiable.

**F5. `canonical_unified_spine_receipt.connected_engine_arbiter_selfcheck`** (engines_agreeing = 2, `cross_engine_conflict = false`, `max_disagreement_pp = 0.0`, `arbiter_verdict = "MULTI_ENGINE_COHERENT"`)
The same document, same schema id (`gse.three_engine_arbiter.v1`), reports the opposite at `canonical_unified_spine_receipt.unified_spine_271_and_multigrain.three_engine_arbiter`:
```
engines_reporting     : 2          engines_agreeing : 1
probs_by_engine       : {sniper 0.52, connected 0.4568}
max_disagreement_pp   : 0.0632     cross_engine_conflict : true
arbiter_verdict       : CROSS_ENGINE_DISAGREEMENT_PASS
```
0.0 pp disagreement vs 6.32 pp on the same two engines. A "three-engine" arbiter in which only 2 engines report, twice, with two different answers, is not a coherence check.

**F6. `canonical_unified_spine_receipt.unified_spine_271_and_multigrain.connected_dossier_crosscheck.found` = `true`**
The crosscheck fingerprints a *different* bundle:
```
...connected_dossier_crosscheck.master_bundle_sha256 : 7d5f7caf66775de3f6fb44f90f834c98fab4f7aff3a6cc9f946a0c8ab1697df4
master_bundle_sha256 (top level)                     : 746f41e2ed958cb1acbe91ee35b7cfce5bc3313bd43b3831bfa52c7403893b45
sha256 of the committed file as stored               : a78f7f8dd5d28c7816fe470090a4160a96eec2dc2b23168fb17f72999cf2e8ef
```
Three denominators, no two equal. "found: true" pointing at a digest that is not the dossier's own digest.

**F7. `stage0_roster_and_board_allowlist.t75_prelock_audit.passed` = `true`**
`...t75_prelock_audit.official_inactives_confirmed = false`, `...hours_to_kickoff = 24.0`. The audit passes at T-24h with inactives unconfirmed — defensible as a prelock gate, but the flag name reads as a completed pre-lock check and the inactives half is explicitly not done.

**F8. `canonical_unified_spine_receipt.unified_spine_271_and_multigrain.rescued_modules.newregime_rusty_backup.available` = `true`**
`gate_cleared = false`, `gate_status = "UNTESTED — QUEUED FOR EVALUATION"`, `is_layoff_return = false`. "available" is true and "untested" in the same object.

### 4.2 True with no supporting data at all

**F9. `armed_26_layer_workflow_receipt.layers_populated = 26`** — see 1.2. 25 executed, 0 per-layer outputs. The 26th exists only as a weight row.

**F10. `canonical_unified_spine_receipt...equation_21419_audit.shapes_executed_count = 271`** — see 2.5. `promoted_shapes_active = 0`, every `watch_overlay_outputs` value 0.0, `gated_delta_logit = 0.0`, `orthogonal_residual_delta_logit = 0.0`.

**F11. `stage2...runtime_intelligence_receipt.all_pillars_fired = true` / `all_jacobians_nonzero = true`** — these two *are* supported: `pillar_jacobian_l2_norms` lists 7 pillars, all non-zero (books_pdfs 0.31700386, ig_360 0.30610523, x_twitter 0.16843122, situational_279 0.31709613, contextual_coaching 0.2638976, gsi_k14 0.12, v4_kernels 0.26076989). Listed as a **counter-example**: this is what a supported flag looks like. The weakness is elsewhere — `verified_module_call_counts` shows every one of the 9 "verified" modules called **exactly 1** time.

**F12. `stage5...prop_family_calibration_audit.loaded = true`** — "loaded" is true, but 10 of 18 families are quarantined: `...quarantined_families` lists `1q_pass_yds, 1q_rec_yds, 1q_rush_yds, anytime_td, longest_comp, longest_rec, pass_attempts, passing_yards, receiving_yards, receptions` (10 entries) while `families_loaded = 18`. Four of those map onto board markets that are nevertheless priced and ranked among the 43 comparisons (`Total Passing Yards`, `Total Receiving Yards`, `Total Receptions`, `Total Passing Attempts`). No prop is ultimately approved (`board_summary.approved_prop_bets = 0`), so the quarantine holds at the decision layer while being ignored at the ranking layer — 43 ranked props from families the same object labels uncalibrated.

### 4.3 Not a true-flag, but the load-bearing defect

**`stage1a...learned_weights_receipt.bogey_gate_pass = false`** — the calibration gate that produced the 26-layer weights **failed** (`QUARANTINE_NULL_SHRINKAGE_ACTIVE`, 1 of 30 signals surviving multiple testing), yet section 1 shows those weights driving 25 layers. Any audit that only reads the boolean capability flags will miss this because it is a `false` in a nested receipt rather than a `true` at stage level.

---

## 5. Additional self-contradictions worth recording

**C1. The retracted ledger is re-issued as official.** `stage5...dual_panel_ledger_summary.panel_b_21_pick_5stage_ledger.note` states: *"Legacy Week 8/9 unverified ledger banners (47-19-1, 62-23-1, 16-5) retracted per Garrett 2026-11-06 superseding doctrine."* Three keys away, `stage5...dual_panel_ledger_summary.panel_b_official_new_engine_ledger.record = "47-19-1"` with `net_units = "+26.50u"`, and the same string is promoted to the top level: `official_ledger_record = "47-19-1"`, `official_ledger_units = "+26.50u"`. The headline record is one of the three records the dossier itself says were retracted. The only large sample in the document, `panel_a_15947_historical_replay`, shows `roi = -0.0548`, `brier_skill_score = 0.0064`, `win_rate = 0.527` — negative ROI and a Brier skill of 0.6% against a coin flip.

**C2. Stream counts disagree inside one object.** `stage1b...master_situational_reasoning_aggregator.streams_executed_count = 22`, `streams_total_count = 22`, `streams_skipped_count = 0` — but its own child `...per_game_ts_overlay.streamsExecutedCount = 18`, `streamsTotalCount = 30`. Stage 1a contains 18 `stream_*` sections, not 22. "22 of 22, 0 skipped" is contradicted by "18 of 30" in the same dict.

**C3. Sections are duplicated verbatim to inflate apparent receipt count.**
- `stage3_4_conserved_post_sim_projections` is **byte-identical** (sorted-key comparison) to `stage3_and_4_projections_and_situational`.
- `stage5_360_conjunction_gate` is **byte-identical** to `stage5_360_conjunction_gate_and_call_sheet`.
- `stage2...compiled_stage1_priors.combined_load_bearing_priors` is **identical** to `stage2...combined_load_bearing_priors`, and `...compiled_stage1_priors.pre_projection_universal_and_deep_priors` is identical to `...combined_load_bearing_priors.pre_projection_universal_and_deep_priors`.

These duplicate trees are a large share of the 4.3 MB. Top-level receipt count overstates independent evidence by at least two stages.

**C4. Empty container where a profile is claimed.** `canonical...xsituational_and_settlement_audit.referee_crew_profile = {}` (empty object) while layer L07 (`L07_officials_and_referee_crew`) carries `normalized_share = 0.02035` and `learned_log_odds_beta = 0.023367`. A layer is weighted for officials; the officials profile is empty.

**C5. A count that does reconcile.** `stage5...v62_board_psi_drift_audit` reports `total_candidates = 60`, `passed_count = 50`, `confirmed_trap_count = 10`; 50 + 10 = 60 and `candidate_audits` has 60 entries. One of the few chains that closes end-to-end.

---

## 6. Idle / decorative inventory

| Component | Claimed | Actually contributes | Evidence path |
|---|---|---|---|
| 25 coach-first layers | executed | one weight share each; no output | `stage2...l01_to_l25_pure_coach_first_layers` |
| 8% layer mass (L26) | populated | zeroed, not renormalised | `...layers_26_learned_weights.L26_market_price_check_last.normalized_share` |
| 271 canonical shapes | executed | 0 promoted, delta 0.0 | `canonical...equation_21419_audit` |
| 10 watch shapes | logged | all outputs 0.0 | `...equation_21419_audit.watch_overlay_outputs` |
| James-Stein shrinkage | 0.78757 | delta unchanged (0.041622 four times) | `stage1b...stage_d_*_log_odds_delta` |
| 0.35 cap | enforced | never binds | `...stage_d_cap_limit` |
| Top-15 antigrift | enforced | 0 rows | `stage5...top_15_ranked_prop_plays` |
| PIT calibration | active | `raw_prob == calibrated_prob` x6 | `stage5...game_line_evaluations[*].stage4_calibration` |
| 1,400 held equations | tracked | no family attribution | `...equations_held_below_min_sample` |
| Referee layer L07 | weight 0.02035 | `referee_crew_profile = {}` | `canonical...referee_crew_profile` |
| 10 quarantined prop families | quarantined | 43 props still ranked | `stage5...prop_family_calibration_audit` |

---

## 7. Verification index (path -> value)

**Stack**
- `armed_26_layer_workflow_receipt.layers_populated` -> 26
- `armed_26_layer_workflow_receipt.equations_executed` -> 21419
- `stage2_jev_spine_and_10k_simulation.l01_to_l25_pure_coach_first_layers.pure_coach_first_verified` -> true
- `...l01_to_l25_pure_coach_first_layers.applied_market_weight` -> 0.0
- `...l01_to_l25_pure_coach_first_layers.layers_executed_count` -> 25
- `...l01_to_l25_pure_coach_first_layers.l26_market_microstructure_excluded` -> true
- `stage2...stage1_and_v63_coupling_receipt.l01_l25_layers_count` -> 25
- `stage2...v61_tensor_coach_first.stage1_and_v63_coupling_receipt.l01_l25_layers_count` -> 25
- `stage2...sovereign_v63_frontier_receipt.upstream_bridge_deltas.l01_to_l25_layers_count` -> 25
- `stage1a_coaching_mind_and_schemes.wiring_order_v2_presim_intelligence.learned_weights_receipt.layers_26_learned_weights` -> 26 entries; share sum 0.999998; L01-L25 sum 0.919998
- `...layers_26_learned_weights.L26_market_price_check_last` -> {share 0.08, cap 0.08, entered_last true, entered_before_simulation false}
- `...learned_weights_receipt.bogey_gate_pass` -> false
- `...learned_weights_receipt.michels_null_pipeline_verdict` -> QUARANTINE_NULL_SHRINKAGE_ACTIVE
- `...learned_weights_receipt.rejection_counts_raw_holm_bh` -> {total_tested 30, raw 1, holm 1, bh 1}
- `...learned_weights_receipt.cv_algorithm_error` -> 0.222802
- `stage5...wiring_order_v2_stage5_market_and_calibration_gate.l26_market_last_policy.applied_market_weight` -> 0.05
- `...l26_market_last_policy.market_last_weight_cap` -> 0.08
- `...l26_market_last_policy.post_l26_home_win_prob` -> 0.4705
- `...l26_market_last_policy.devig_market_home_win_prob` -> 0.6047
- `...l26_market_last_policy.pre_market_sim_home_win_prob` -> 0.4649

**Equations**
- `stage1b_5367_equations_pre_sim_review.equation_corpus_inventory.equation_execution_registry_21419_evaluated` -> 21419
- `...equation_corpus_inventory.equations_active_above_min_sample` -> 20019
- `...equation_corpus_inventory.equations_held_below_min_sample` -> 1400
- `...equation_corpus_inventory.total_equations_and_scientific_premises_reviewed` -> 20644
- `...equation_corpus_inventory.thousand_equation_matrix_load_bearing` -> 10414
- `...equation_corpus_inventory.citable_verified_count` -> 2883
- `...equation_corpus_inventory.computed_count` -> 5359
- `...equation_corpus_inventory.gse_213_equation_engine_count` -> 213
- `...equation_corpus_inventory.gse_213_athlete_crossings_evaluated` -> 7455 (= 35 x 213)
- `stage1b...family_consumption_census` -> {total 279, accounted 279, active_bound 279, dormant 0}
- `stage1b...cognitive_router_4stage_execution.stage_a_context_mask_bits_total` -> 288
- `...stage_a_context_mask_bits_active` -> 278
- `...stage_b_category_counts` -> sum 10414
- `...stage_c_spectral_cluster_orthogonalization.*.equations_in_cluster` -> sum 10178 (236 lost)
- `...stage_c_selected_premises_count` -> 35
- `...stage_d_james_stein_shrinkage` -> 0.78757
- `...stage_d_{raw,unclamped,clamped,capped}_log_odds_delta` -> 0.041622 each
- `...stage_d_cap_limit` -> 0.35
- `canonical_unified_spine_receipt.unified_spine_271_and_multigrain.equation_21419_audit.total_registry_equations_represented` -> 21419
- `...equation_21419_audit.canonical_shapes_count` -> 271
- `...equation_21419_audit.shapes_executed_count` -> 271
- `...equation_21419_audit.promoted_shapes_active` -> 0
- `...equation_21419_audit.domain_executed_counts` -> 212+32+8+16+3 = 271
- `stage1b...master_situational_reasoning_aggregator.streams_executed_count` -> 22; `streams_total_count` -> 22; `streams_skipped_count` -> 0
- `...master_situational_reasoning_aggregator.per_game_ts_overlay.streamsExecutedCount` -> 18; `.streamsTotalCount` -> 30
- `stage1b...x_situational_80_rules` -> {total_rules 80, evaluated_count 80}

**JEV**
- `stage2...jev_full_game_spine.total_snaps_ingested` -> 158
- `stage2...jev_full_game_spine.total_drives` -> 15
- `stage2...jev_full_game_spine.state_cells_populated` -> 32
- `stage2...jev_full_game_spine.freshness_verification.valid` -> true (age_hours 20.9)
- `stage2...jev_full_game_spine.by_team_summary.CAR.count` -> 75; `.TB.count` -> 83
- `stage1a...stream_15l_footballxos_playbook.*.off_play_call_probs` -> present
- `stage1a...stream_15l_footballxos_playbook.*.def_shell_call_probs` -> present
- `stage2...v61_tensor_coach_first.{away,home}.jev_team_state_tilts.pressure_disruption_noul` -> 0.4592 / 0.3498
- `target_carrier` -> **0 occurrences**
- `snap_outcome` -> **0 occurrences**
- `snap_posterior*` -> **0 occurrences**
- `coupler` -> **0 occurrences**; `S+120` -> **0 occurrences**

**Flags**
- `stage5_360_conjunction_gate.top_15_antigrift_enforced` -> true; `top_15_ranked_prop_plays` -> []; `top_15_ranked_prop_plays_at_reference_juice` -> []
- `stage5_360_conjunction_gate.publishAllowed` -> true; `board_summary.final_board_verdict` -> "1 APPROVED PLAYS (publishAllowed: true)"
- `stage5...game_line_evaluations[0].stage4_calibration` -> {skill -0.1146, brier 0.2767, brier_baseline 0.2483, skill_gate_passed false}
- `stage5...game_line_evaluations[*].stage4_calibration.skill_gate_passed` -> false x6
- `stage5...sgp_conjunction_gate.publishAllowed` -> false
- `stage5...executable_stage5_gates.{sgp_bca_psd_gate_passed,ml_divergence_within_12pct,home_ml_interval_clears_price}` -> false / false / false
- `stage5...sovereign_v63_stage5_gmo_and_trust.small_sample_trust_passed` -> false; `settled_total` -> 0
- `execution_receipt.gates_1_to_5_pass` -> true; `...five_gate_verifier_report.*` -> strings only
- `execution_receipt.all_core_proofs_present` -> true; proof inventory -> absent
- `canonical...connected_engine_arbiter_selfcheck.max_disagreement_pp` -> 0.0; `...three_engine_arbiter.max_disagreement_pp` -> 0.0632
- `canonical...connected_engine_arbiter_selfcheck.arbiter_verdict` -> MULTI_ENGINE_COHERENT; `...three_engine_arbiter.arbiter_verdict` -> CROSS_ENGINE_DISAGREEMENT_PASS
- `canonical...connected_dossier_crosscheck.master_bundle_sha256` -> 7d5f7caf...; `master_bundle_sha256` -> 746f41e2...; file sha256 -> a78f7f8d...
- `stage0_roster_and_board_allowlist.t75_prelock_audit.passed` -> true; `...official_inactives_confirmed` -> false
- `canonical...rescued_modules.newregime_rusty_backup.available` -> true; `...gate_cleared` -> false; `...gate_status` -> "UNTESTED — QUEUED FOR EVALUATION"
- `stage5...prop_family_calibration_audit` -> {loaded true, families_loaded 18, quarantined_families 10}
- `stage5...dual_panel_ledger_summary.panel_b_21_pick_5stage_ledger.note` -> retraction of "47-19-1..."
- `stage5...dual_panel_ledger_summary.panel_b_official_new_engine_ledger.record` -> "47-19-1"
- `official_ledger_record` -> "47-19-1"; `official_ledger_units` -> "+26.50u"
- `stage5...dual_panel_ledger_summary.panel_a_15947_historical_replay.roi` -> -0.0548; `brier_skill_score` -> 0.0064
- `canonical...xsituational_and_settlement_audit.referee_crew_profile` -> {}
- `stage5_360_conjunction_gate.core_prop_evaluations` -> 89 entries, 0 with publishAllowed true
- `stage5...board_summary` -> {game lines 6, props 170, core props 89, two-sided 43, approved plays 1, approved prop bets 0, pass decisions 175}

**Boolean population:** 8,077 booleans total; 3,912 `true`, 4,165 `false` (counted over every leaf of the document).
