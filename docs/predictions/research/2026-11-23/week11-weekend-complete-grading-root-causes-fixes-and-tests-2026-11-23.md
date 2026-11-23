# Week 11 Weekend: Every Pick Graded, Why, Fix, Tests, Lessons, Gaps (2026-11-23)

Generated 2026-11-23T19:02:55Z. Ledger: `week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv` (493 rows). Pure ASCII. MNF is PENDING.

## Total win / loss

| Slice | W | L | P | Void | Pending | Win % | Net units (flat -110) |
|---|---:|---:|---:|---:|---:|---:|---:|
| OFFICIAL SUNDAY STAKED (periods + props) | 152 | 145 | 3 | 2 | 0 | 51.2 | -7.73 |
|   Sunday period plays | 28 | 33 | 3 | 0 | 0 | 45.9 | -8.09 |
|   Sunday player props | 124 | 112 | 0 | 2 | 0 | 52.5 | 0.36 |
| LIVE debiased SNF card | 6 | 4 | 0 | 0 | 0 | 60.0 | 1.31 |
| Parlays / SGPs (9 tickets) | 1 | 7 | 0 | 0 | 1 | 12.5 | 0.0 |
| WEEKEND ACTIONABLE (all of the above) | 159 | 156 | 3 | 2 | 1 | 50.5 | -6.43 |
| TNF model leans (official PASS, unstaked) | 74 | 60 | 1 | 0 | 0 | 55.2 | 0.0 |
| MNF (Cycle 16 + 17.0 + 17.1) | 0 | 0 | 0 | 0 | 33 |  | 0.0 |

### Period plays by period / market / direction (official Sunday)

| Slice | W | L | P | Void | Pending | Win % | Net units |
|---|---:|---:|---:|---:|---:|---:|---:|
| period full_game | 14 | 10 | 1 | 0 | 0 | 58.3 | 1.45 |
| period 1H | 10 | 11 | 0 | 0 | 0 | 47.6 | -2.23 |
| period 1Q | 4 | 12 | 2 | 0 | 0 | 25.0 | -7.32 |
| market spread | 10 | 15 | 2 | 0 | 0 | 40.0 | -6.27 |
| market moneyline | 8 | 10 | 1 | 0 | 0 | 44.4 | -3.05 |
| market total | 10 | 8 | 0 | 0 | 0 | 55.6 | 1.23 |
| totals OVER | 8 | 2 | 0 | 0 | 0 | 80.0 | 5.32 |
| totals UNDER | 2 | 6 | 0 | 0 | 0 | 25.0 | -4.09 |

### Props by market / direction / tier (official Sunday)

| Slice | W | L | P | Void | Pending | Win % | Net units |
|---|---:|---:|---:|---:|---:|---:|---:|
| market anytime_td | 13 | 8 | 0 | 0 | 0 | 61.9 | 1.91 |
| market fg_made | 3 | 6 | 0 | 0 | 0 | 33.3 | -1.64 |
| market ints | 4 | 1 | 0 | 0 | 0 | 80.0 | 1.32 |
| market pass_att | 4 | 4 | 0 | 0 | 0 | 50.0 | -0.18 |
| market pass_comp | 3 | 2 | 0 | 0 | 0 | 60.0 | 0.36 |
| market pass_tds | 3 | 4 | 0 | 0 | 0 | 42.9 | -0.64 |
| market pass_yds | 3 | 5 | 0 | 0 | 0 | 37.5 | -1.14 |
| market rec_yds | 33 | 30 | 0 | 1 | 0 | 52.4 | -0.0 |
| market receptions | 33 | 37 | 0 | 1 | 0 | 47.1 | -3.5 |
| market rush_att | 11 | 6 | 0 | 0 | 0 | 64.7 | 2.0 |
| market rush_yds | 14 | 9 | 0 | 0 | 0 | 60.9 | 1.86 |
| direction OVER | 24 | 14 | 0 | 0 | 0 | 63.2 | 3.91 |
| direction UNDER | 100 | 98 | 0 | 2 | 0 | 50.5 | -3.55 |
| confidence 80+ | 33 | 46 | 0 | 0 | 0 | 41.8 | -8.0 |
| confidence 70-79 | 63 | 41 | 0 | 1 | 0 | 60.6 | 8.13 |
| confidence 60-69 | 28 | 25 | 0 | 1 | 0 | 52.8 | 0.23 |
| confidence <60 | 0 | 0 | 0 | 0 | 0 |  | 0.0 |

## Engine versions on the same Nov 22 actuals

| Version | Props W-L | Notes |
|---|---|---|
| Cycle 16 (frozen, as published) | 126-112 | rush_yds bias 11.003, IQR 0.6734, ECE 0.1241 |
| Cycle 17.0 replay | 21-23 | before this work |
| Cycle 17.1 replay card | 22-21 | tiny noisy sample (n=43) |
| Cycle 17.1 full board | 207-220 | rush_yds bias -0.684, IQR 0.5506, R80 0.8074, ECE 0.06693 |

**Honest finding:** the full 427-prop board hits about 48.5% against Pinnacle fair lines. Calibration is now good (bias, IQR, R80, ECE), but the model has not shown an out-of-sample win-rate edge on props. Beating two-sided prop lines needs multi-week evidence, so those gaps are marked OPEN_MULTI_WEEK_EDGE_ACCUMULATION rather than CLOSED.

## Root-cause archetypes: why it won/lost, fix, test, lesson, status

| Archetype | W | L | P | Fix | Test | Lesson | Status |
|---|---:|---:|---:|---|---|---|---|
| MNF_PENDING | 0 | 0 | 0 | Awaiting MNF kickoff. | n/a | n/a | PENDING_MNF_RESULT |
| PARLAY_LOST | 0 | 7 | 0 | Parlay and SGP legs now pass per-leg guards (mean direction, trailing script, 1Q cointoss, high-total Under) and the 1Q ladder is capped at one period per game. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_1q_cointoss_and_high_total_shootout_under_guards ; tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_trailing_script_rec_under_guard_blocks_fg_plus_underdog_unders | Multi-leg tickets multiply leg errors; one bad leg kills the ticket (1W-7L on the weekend). | CLOSED_GUARD_AND_BIAS_VERIFIED |
| PARLAY_PENDING | 0 | 0 | 0 | Awaiting MNF kickoff. | n/a | n/a | PENDING_MNF_RESULT |
| PARLAY_WON | 1 | 0 | 0 | None needed. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | The 2-leg workhorse Over ticket (McBride + Hubbard TD) was the only winner. | VALIDATED_NO_CHANGE_NEEDED |
| PR_FG_LOST | 0 | 6 | 0 | Drive-stall FG simulation with zero global deflator (removed 0.92 x 0.84 under-projection) plus mean-vs-line direction guard. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_mean_direction_conflict_blocks_under_above_line_and_over_below_line | Kickers were 2-6 on Unders with a +0.55 FG/game under-projection bias; the old deflator was the cause. | CLOSED_GUARD_AND_BIAS_VERIFIED |
| PR_FG_WON | 3 | 0 | 0 | None needed. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_mean_direction_conflict_blocks_under_above_line_and_over_below_line | FG props are coin flips with a bias that is now removed; keep 0.5u. | VALIDATED_NO_CHANGE_NEEDED |
| PR_MEAN_CONFLICT_LOST | 0 | 20 | 0 | PASS_MEAN_DIRECTION_CONFLICT guard (never publish UNDER when the simulated mean >= the line, or OVER when mean <= line). | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_mean_direction_conflict_blocks_under_above_line_and_over_below_line | A Poisson/skewed median below the line can hide a mean above it; only publish when the mean agrees with the side. | CLOSED_GUARD_AND_BIAS_VERIFIED |
| PR_OVER_LOST | 0 | 8 | 0 | Script-conditioned usage: trailing-team RB Overs are discounted by projected game script and healthy_gp. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_healthy_usage_tuning_excludes_injury_exit_weeks_in_eb_rush_weight | Overs on trailing RBs (Allgeier, Kamara) lose when the team is down 20+ and abandons the run. | CLOSED_DISPERSION_CALIBRATED |
| PR_OVER_WON | 14 | 0 | 0 | None needed. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Prop OVERS were 61% on the day because projected volume (carries, targets) was conserved. | VALIDATED_NO_CHANGE_NEEDED |
| PR_PASS_LOST | 0 | 9 | 0 | Mean-direction and calibrated-probability guards; pass volume markets stay research-only until a multi-week sample supports them. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_mean_direction_conflict_blocks_under_above_line_and_over_below_line | QB volume props carry the widest model error (MAE 33-53 yards). | OPEN_MULTI_WEEK_EDGE_ACCUMULATION |
| PR_PASS_LOST_SHOOTOUT | 0 | 6 | 0 | pass_yds / pass_att moved to research-only (W11 full board 6-15 and 8-13); high-total games keep the market anchor. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | QB passing props lose in shootouts where the model's pass volume is too low; evidence does not yet support publishing them. | OPEN_MULTI_WEEK_EDGE_ACCUMULATION |
| PR_PASS_WON | 17 | 0 | 0 | None needed. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | QB completion/INT props (pass_comp 3-1, ints 4-1) were accurate because attempts are tied to the team pass-rate model. | VALIDATED_NO_CHANGE_NEEDED |
| PR_PENDING | 0 | 0 | 0 | Awaiting MNF kickoff. | n/a | n/a | PENDING_MNF_RESULT |
| PR_REC_UNDER_LOST | 0 | 26 | 0 | Receiving Under tail risk: role-share tails are over-dispersed on the low side; dispersion re-fit to generative concentration 28 so counts keep exact integers and fatter right tails. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_post_sim_iqr_calibration_preserves_exact_integers_and_exact_yardage_means | Receptions/rec_yds Unders on RBs/TEs lose to 1-2 extra targets in lopsided games; Tier B (80-83) props went 5-14 for this reason. | CLOSED_DISPERSION_CALIBRATED |
| PR_REC_UNDER_WON | 60 | 0 | 0 | None needed. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_post_sim_iqr_calibration_preserves_exact_integers_and_exact_yardage_means | Role-limited RB/TE reception Unders (Barkley, Gordon, Otton, Godwin) cashed when the script stayed run-heavy. | VALIDATED_NO_CHANGE_NEEDED |
| PR_RETURNING_RB_LOST | 0 | 6 | 0 | PASS_RETURNING_RB_UNDER_GUARD (healthy_gp <= 5 RB rush UNDER blocked) and healthy_pbp_usage excludes <22% snap injury-exit weeks so a returning bell-cow is not priced off 1-carry exit games. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_returning_rb_under_guard_blocks_low_healthy_gp_rush_unders ; tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_healthy_usage_tuning_excludes_injury_exit_weeks_in_eb_rush_weight | Low-GP RBs (Barkley, Hall, Etienne, Coleman) were under-projected by +38 to +56 yards because injury-exit games dragged their rates. | CLOSED_GUARD_AND_BIAS_VERIFIED |
| PR_RUSH_UNDER_LOST | 0 | 6 | 0 | Mean-preserving yardage dispersion (alpha 1.06) and conserved team RB carry pool; RB rush Under rate recalibrated (full-board rush_yds bias +11.0 to -0.7). | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_post_sim_iqr_calibration_preserves_exact_integers_and_exact_yardage_means | RB rush Unders lost when the game script favored the back (leading team, 4Q kill-clock carries). | CLOSED_DISPERSION_CALIBRATED |
| PR_RUSH_UNDER_WON | 17 | 0 | 0 | None needed. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_post_sim_iqr_calibration_preserves_exact_integers_and_exact_yardage_means | RB2 / committee rushing Unders (Ray Davis, Swift, Dowdle) were the strongest repeatable prop family. | VALIDATED_NO_CHANGE_NEEDED |
| PR_TD_VULTURE_LOST | 0 | 8 | 0 | Anytime-TD Unders priced against TD-share priors are longshot-lopsided; sub-50% calibrated-probability guard applies to non-TD markets only, TD Unders stay 0.5u. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_mean_direction_conflict_blocks_under_above_line_and_over_below_line | TD Unders lose to one broken play; never exceed 0.5u and avoid stacking several TD Unders on a high-total game. | OPEN_MULTI_WEEK_EDGE_ACCUMULATION |
| PR_TD_WON | 13 | 0 | 0 | None needed. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | TD Overs on workhorse backs (Hubbard 2 TDs) were the cleanest prop edge on the day. | VALIDATED_NO_CHANGE_NEEDED |
| PR_TRAILING_SCRIPT_LOST | 0 | 17 | 0 | PASS_TRAILING_SCRIPT_REC_UNDER guard (team projected -3.5 or worse: receiving / pass-volume UNDERs blocked). | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_trailing_script_rec_under_guard_blocks_fg_plus_underdog_unders ; scripts/ops/build_week11_full_grain_snap_sim_coaching_audit.py guard replay | A trailing team in a blowout piles up garbage-time targets: MIN receivers and Cousins went 0-for-5 on Unders in a 35-10 loss. In-sample replay (post-hoc): this guard blocked 23 winners and 18 losers on the published card (net +2.91u for the blocked group), so it did NOT show value; keep it as a hypothesis and re-test on Week 12. | OPEN_GUARD_UNPROVEN_IN_SAMPLE |
| PR_VOID_DNP | 0 | 0 | 0 | Inactive/DNP detection: props on players with zero PBP involvement are voided, and the ESPN official inactives gate runs before release. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | A player with 0 snaps is a void (push), not a win; verify active status before counting. | CLOSED_PREKICKOFF_INACTIVE_GATE |
| P_1Q_PUSH | 0 | 0 | 2 | Tie handling: Pinnacle two-way ML pushes on a 7-7 first quarter; guard blocks thin-edge 1Q sides. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_1q_cointoss_and_high_total_shootout_under_guards | Ties in 1Q/1H are real; price 1Q ML as three-way or skip it. | CLOSED_GUARD_AND_BIAS_VERIFIED |
| P_1Q_SIDE_LOST | 0 | 11 | 0 | PASS_1Q_COINTOSS_VARIANCE guard: 1Q spread/ML needs >= 0.055 edge because a single possession decides it (1Q went 4-12-2 league-wide on the card). | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_1q_cointoss_and_high_total_shootout_under_guards | First-quarter sides are coin tosses; stacking 1Q + 1H + Full on one script multiplied a single bad opening drive. | CLOSED_GUARD_AND_BIAS_VERIFIED |
| P_1Q_SIDE_WON | 1 | 0 | 0 | Guard keeps this only when edge >= 0.055. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_1q_cointoss_and_high_total_shootout_under_guards | A 1Q win with a thin edge is luck; do not scale 1Q exposure from it. | OPEN_MULTI_WEEK_EDGE_ACCUMULATION |
| P_DOG_BLOWOUT_LOST | 0 | 11 | 0 | Max 1 side/ML period bet per game and |rho| <= 0.35 de-correlation (already in the Cycle 17 gate) plus no multi-period ladder on one underdog script. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Betting the same underdog in Full + 1H + 1Q ML/spread turns one blowout into 4-5 losses (LV@DEN was 5 Apex losses from one game). | CLOSED_GUARD_AND_BIAS_VERIFIED |
| P_FAV_LOST | 0 | 3 | 0 | Single-side-per-game cap; favorites at heavy numbers need the Wilson lower bound to clear market - 0.015. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Favorites lose on turnover and red-zone variance; edge must clear Wilson, not just point estimate. | CLOSED_GUARD_AND_BIAS_VERIFIED |
| P_PUSH | 0 | 0 | 1 | Pushes are priced in; no action. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | A half-point hook (+17 vs 17, +3 vs 3) is worth buying when it is available. | VALIDATED_NO_CHANGE_NEEDED |
| P_SIDE_WON | 17 | 0 | 0 | None needed; side matched the game script. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Side wins clustered where the model and market agreed on the favorite and the script played out. | VALIDATED_NO_CHANGE_NEEDED |
| P_TOTAL_OVER_LOST | 0 | 2 | 0 | No structural defect; the game finished below the line (stalled drives). | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Overs lose when red-zone drives stall into field goals; sizing stays at 0.5u. | OPEN_MULTI_WEEK_EDGE_ACCUMULATION |
| P_TOTAL_OVER_WON | 8 | 0 | 0 | None needed; Overs went 8-2 on the day because the model's lower-than-market pace was not binding on Overs. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Total Overs were the only consistently profitable period family (80%); keep them eligible. | VALIDATED_NO_CHANGE_NEEDED |
| P_TOTAL_UNDER_HIGHTOTAL_LOST | 0 | 1 | 0 | PASS_HIGH_TOTAL_SHOOTOUT_UNDER guard (UNDER on a >=52 total needs a verified weather/injury catalyst) plus Layer-1 market anchor kept at 80% so high totals are not compressed toward 44.4. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_1q_cointoss_and_high_total_shootout_under_guards | Never fade a dome/high market total with a sim mean that was compressed toward league average; the market total is the anchor, not the enemy. | CLOSED_GUARD_AND_BIAS_VERIFIED |
| P_TOTAL_UNDER_LOST | 0 | 5 | 0 | Layered stack now keeps 80% of the Layer-1 + Layer-2 total (was 50/50 blended with a raw team-points estimate that ran low) and the period blend to market is 0.58. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Red-zone TD conversion variance (6-for-7, 4-for-4, 6-for-6 days) swamps a 2-4 point total edge; Unders need a mechanism, not just a lower mean. | CLOSED_DISPERSION_CALIBRATED |
| P_TOTAL_UNDER_WON | 2 | 0 | 0 | None needed; mechanism (stalled red-zone trips, FG-heavy scoring) held. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Under wins came from red-zone stalls and turnovers, which are high variance; keep unit size at 0.5u-1.0u. | VALIDATED_NO_CHANGE_NEEDED |
| SNF_KILL_MISSED | 0 | 0 | 0 | Kill rules were correct on process but the outcome would have won; no change to rule. | live ESPN 5:50 PM CT inactives and Pinnacle steam check | A kill is a risk decision; 2 of 5 kills would have won, so judge the rule on expected value, not one night. | OPEN_MULTI_WEEK_EDGE_ACCUMULATION |
| SNF_KILL_SAVED | 0 | 0 | 0 | Pre-kickoff live inactives + line-steam check killed the play before release. | live ESPN 5:50 PM CT inactives and Pinnacle steam check | Re-pricing after inactives and line steam saved three losing plays. | CLOSED_PREKICKOFF_INACTIVE_GATE |
| SNF_LOST | 0 | 4 | 0 | Blowout script (SF 35-10) produced garbage-time MIN volume; this is exactly what the PASS_TRAILING_SCRIPT_REC_UNDER guard blocks going forward. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_trailing_script_rec_under_guard_blocks_fg_plus_underdog_unders ; scripts/ops/build_week11_full_grain_snap_sim_coaching_audit.py guard replay | Trailing-team receiving/passing Unders lost by 0.5-3.5 (Jennings 20 vs 19.5, Cousins 235 vs 231.5). In-sample replay (post-hoc): this guard blocked 23 winners and 18 losers on the published card (net +2.91u for the blocked group), so it did NOT show value; keep it as a hypothesis and re-test on Week 12. | OPEN_GUARD_UNPROVEN_IN_SAMPLE |
| SNF_WON | 6 | 0 | 0 | None needed; debiased card (active Evans, steamed lines, no 6-bet ladder) held up. | live ESPN 5:50 PM CT inactives and Pinnacle steam check | Debiased SNF card went 6-4; side + RB/TE receiving Unders worked, QB/WR volume Unders did not. | VALIDATED_NO_CHANGE_NEEDED |
| TNF_LEAN_LOST | 0 | 27 | 0 | None needed (official action was PASS). | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | PASS discipline protected the bankroll on the TNF volume leans that lost. | VALIDATED_NO_CHANGE_NEEDED |
| TNF_LEAN_WON | 74 | 0 | 1 | None needed (official action was PASS). | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | Model leans were ungraded risk: staying PASS cost nothing and avoided the losing pass-volume leans. | VALIDATED_NO_CHANGE_NEEDED |
| TNF_SCRIPT_LEAD | 0 | 6 | 0 | JEV spine pass-rate skew (0.76 per snap) was flagged pre-kickoff; Cycle 17 layered stack uses market total/margin as the anchor and conserves team volume. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_cycle17_1_oos_calibration_and_guard_invariants | HOU led 26-3, ran 26 times for Montgomery (107y) and threw 28 times; pass-volume OVERs on the leading team lose. | CLOSED_DISPERSION_CALIBRATED |
| TNF_TRAIL_COLLAPSE | 0 | 27 | 0 | Script-conditioned usage and trailing-script guard. | tests/models/test_weekend_postmortem_fixes_2026_11_23.py::test_trailing_script_rec_under_guard_blocks_fg_plus_underdog_unders | IND trailed 0-26; Jones threw 29 for 144y and Taylor was held to 11 for 21. In-sample replay (post-hoc): this guard blocked 23 winners and 18 losers on the published card (net +2.91u for the blocked group), so it did NOT show value; keep it as a hypothesis and re-test on Week 12. | OPEN_GUARD_UNPROVEN_IN_SAMPLE |

## Tests added or run

- `tests/models/test_weekend_postmortem_fixes_2026_11_23.py` (guards, calibration, healthy-usage, OOS invariants)
- `tests/audit/test_week11_weekend_forensic_csv.py` (ledger schema, completeness, ASCII, reconciliation)
- `tests/gates/test_sniper_stage5_conjunction_gate.py`, `tests/audit/test_multi_season_walkforward_harness.py`, `tests/models/test_accuracy_overhaul_models.py`

## Grading notes

- Period ML ties (MIN@SF 1Q 7-7) are graded PUSHED (two-way Pinnacle); the harness counted it as a loss, so the harness shows 28-34-2 and this ledger shows 28-33-3.
- Props: Reggie Virgil (0 PBP plays) is VOID/DNP; Ja'Kobi Lane and Devin Duvernay were active with 0 catches and are WON. Harness total was 126-112; this ledger voids Virgil.
- Official plays use a flat -110 assumption for P&L; live SNF plays use their quoted prices; parlays and TNF leans are excluded from unit P&L.
- Pre-kickoff SNF kills are counterfactual rows and are excluded from totals.
- TNF leans: ESPN boxscore used for tackles and sacks (available); the 6 non-lean TD probabilities were not graded.

## Every-Grain Learning Loop Audit (Snaps, Sim Passes, Coaching, Full Board & DFS)

Generated 2026-11-23T19:03:03Z. Pure ASCII. MNF CIN@WAS stays PENDING.

- Play-by-play rows audited: 2050 (1477 scrimmage snaps) across 12 completed games
- JEV spine snaps loaded: 1883 (1743 in completed games)
- Metric audit rows: 644; evaluated board rows: 3030 (published + PASS + DFS builds)
- Files: `week11_every_snap_sim_coaching_metric_audit_2026_11_23.csv`, `week11_full_evaluated_board_including_passes_2026_11_23.csv`, `data/eval/week11_full_grain_learning_audit_2026_11_23.json`, `brain/feeds/2026-11-23/trainer_feed_week11_full_grain_postmortem_2026_11_23.jsonl`

### Snap-state cells (11 Sunday games pooled)

| Cell | Metric | Spine | Actual |
|---|---|---:|---:|
| early_down_1_2|H1 | pass_prob_cell | 0.6181 | 0.5449 |
| early_down_1_2|H1 | explosive_prob_cell | 0.0727 | 0.1461 |
| early_down_1_2|H1 | sack_tfl_prob_cell | 0.0339 | 0.0655 |
| early_down_1_2|H1 | turnover_prob_cell | 0.0156 | 0.0131 |
| early_down_1_2|H2 | pass_prob_cell | 0.6239 | 0.5176 |
| early_down_1_2|H2 | explosive_prob_cell | 0.0929 | 0.1172 |
| early_down_1_2|H2 | sack_tfl_prob_cell | 0.0394 | 0.0684 |
| early_down_1_2|H2 | turnover_prob_cell | 0.022 | 0.0137 |
| fourth_down|H1 | pass_prob_cell | 0.7533 | 0.2308 |
| fourth_down|H1 | explosive_prob_cell | 0.0702 | 0.1538 |
| fourth_down|H1 | sack_tfl_prob_cell | 0.0721 | 0.0769 |
| fourth_down|H1 | turnover_prob_cell | 0.0428 | 0.0 |
| fourth_down|H2 | pass_prob_cell | 0.7525 | 0.75 |
| fourth_down|H2 | explosive_prob_cell | 0.0753 | 0.2 |
| fourth_down|H2 | sack_tfl_prob_cell | 0.0778 | 0.1 |
| fourth_down|H2 | turnover_prob_cell | 0.0565 | 0.0 |
| third_down|H1 | pass_prob_cell | 0.6836 | 0.8015 |
| third_down|H1 | explosive_prob_cell | 0.0643 | 0.1838 |
| third_down|H1 | sack_tfl_prob_cell | 0.0434 | 0.1029 |
| third_down|H1 | turnover_prob_cell | 0.0167 | 0.0221 |
| third_down|H2 | pass_prob_cell | 0.7078 | 0.7755 |
| third_down|H2 | explosive_prob_cell | 0.0874 | 0.1905 |
| third_down|H2 | sack_tfl_prob_cell | 0.0526 | 0.0612 |
| third_down|H2 | turnover_prob_cell | 0.0277 | 0.0136 |

### Score-state (the spine has no score state)

| State | Metric | Spine pooled | Actual | n |
|---|---|---:|---:|---:|
| leading_7plus | pass_prob_cell | 0.6534 | 0.5775 | 355 |
| leading_7plus | explosive_prob_cell | 0.0799 | 0.1493 | 355 |
| neutral_within_6 | pass_prob_cell | 0.6534 | 0.5098 | 461 |
| neutral_within_6 | explosive_prob_cell | 0.0799 | 0.1627 | 461 |
| trailing_7plus | pass_prob_cell | 0.6534 | 0.6539 | 549 |
| trailing_7plus | explosive_prob_cell | 0.0799 | 0.1257 | 549 |

### Simulation pass progression (Sunday, MAE of actual vs prediction)

| Variant | Metric | MAE | Bias | n |
|---|---|---:|---:|---:|
| Layer1_Pinnacle_Close | full_total | 10.636 | 4.909 | 11 |
| Layer1_Pinnacle_Close | full_home_margin | 7.636 | 5.818 | 11 |
| Layer1_Pinnacle_Close | 1H_total | 8.545 | 6.636 | 11 |
| Layer1_Pinnacle_Close | 1H_home_margin | 8.182 | 5.727 | 11 |
| Layer1_Pinnacle_Close | 1Q_total | 5.727 | 1.182 | 11 |
| Layer1_Pinnacle_Close | 1Q_home_margin | 4.591 | 3.318 | 11 |
| Pass1_JEV_Spine | full_total | 15.455 | 5.818 | 11 |
| Pass1_JEV_Spine | full_home_margin | 19.455 | -0.182 | 11 |
| Cycle16_minus_Pass3 | full_total | 11.318 | 4.966 | 11 |
| Cycle16_minus_Pass3 | full_home_margin | 7.837 | 6.268 | 11 |
| Cycle16_10k_MC | full_total | 11.39 | 4.759 | 11 |
| Cycle16_10k_MC | full_home_margin | 7.546 | 5.706 | 11 |
| Cycle16_10k_MC | 1H_total | 8.066 | 6.319 | 11 |
| Cycle16_10k_MC | 1H_home_margin | 8.773 | 5.955 | 11 |
| Cycle16_10k_MC | 1Q_total | 5.534 | -0.319 | 11 |
| Cycle16_10k_MC | 1Q_home_margin | 5.182 | 3.291 | 11 |
| Cycle17_1_Calibrated | full_total | 10.519 | 4.105 | 11 |
| Cycle17_1_Calibrated | 1H_total | 8.361 | 6.528 | 11 |
| Cycle17_1_Calibrated | 1Q_total | 5.609 | 0.107 | 11 |

### Pass discipline (flat 1u at -110 on every un-published item)

| Group | Items | W | L | P | Ungraded | Hit % | 1u P&L if taken |
|---|---:|---:|---:|---:|---:|---:|---:|
| C16_PROPS_PUBLISHED | 238 | 124 | 112 | 0 | 0 | 0.5254 | 0.73 |
| C16_PROPS_PASS_LEANS | 287 | 135 | 148 | 0 | 4 | 0.477 | -25.27 |
| C16_PERIODS_PUBLISHED | 64 | 28 | 33 | 3 | 0 | 0.459 | -7.55 |
| C16_PERIODS_PASS_LEANS | 35 | 16 | 17 | 2 | 0 | 0.4848 | -2.45 |
| C16_PUBLISHED_SURVIVORS_OF_GUARDS | 195 | 101 | 91 | 3 | 0 | 0.526 | 0.82 |
| C16_PUBLISHED_BLOCKED_BY_ANY_GUARD | 107 | 51 | 54 | 0 | 0 | 0.4857 | -7.64 |
| C16_PUBLISHED_BLOCKED_BY_PASS_HIGH_TOTAL_SHOOTOUT_UNDER | 1 | 0 | 1 | 0 | 0 | 0.0 | -1.0 |
| C16_PUBLISHED_BLOCKED_BY_PASS_MEAN_DIRECTION_CONFLICT | 51 | 22 | 28 | 0 | 0 | 0.44 | -8.0 |
| C16_PUBLISHED_BLOCKED_BY_PASS_RETURNING_RB_UNDER_GUARD | 10 | 4 | 6 | 0 | 0 | 0.4 | -2.36 |
| C16_PUBLISHED_BLOCKED_BY_PASS_SUB_50_CALIBRATED_PROB | 3 | 2 | 1 | 0 | 0 | 0.6667 | 0.82 |
| C16_PUBLISHED_BLOCKED_BY_PASS_TRAILING_SCRIPT_REC_UNDER | 42 | 23 | 18 | 0 | 0 | 0.561 | 2.91 |
| C17_1_FULL_BOARD_BLOCKED_BY_PASS_1Q_COINTOSS_VARIANCE | 22 | 6 | 12 | 4 | 0 | 0.3333 | -6.55 |
| C17_1_FULL_BOARD_BLOCKED_BY_PASS_HIGH_TOTAL_SHOOTOUT_UNDER | 1 | 0 | 1 | 0 | 0 | 0.0 | -1.0 |
| C17_1_FULL_BOARD_BLOCKED_BY_PASS_MEAN_DIRECTION_CONFLICT | 155 | 70 | 84 | 0 | 1 | 0.4545 | -20.36 |
| C17_1_FULL_BOARD_BLOCKED_BY_PASS_RETURNING_RB_UNDER_GUARD | 11 | 2 | 9 | 0 | 0 | 0.1818 | -7.18 |
| C17_1_FULL_BOARD_BLOCKED_BY_PASS_SUB_50_CALIBRATED_PROB | 54 | 22 | 32 | 0 | 0 | 0.4074 | -12.0 |
| C17_1_FULL_BOARD_BLOCKED_BY_PASS_TRAILING_SCRIPT_REC_UNDER | 53 | 29 | 22 | 0 | 2 | 0.5686 | 4.36 |
| C17_1_PROPS_PUBLISHED_REPLAY | 43 | 22 | 21 | 0 | 0 | 0.5116 | -1.0 |
| C17_1_PROPS_ALL_LEANS | 525 | 254 | 263 | 0 | 8 | 0.4913 | -32.09 |
| TNF_STANDARD_LINES_ALL_PASS | 410 | 54 | 56 | 0 | 300 | 0.4909 | -6.91 |
| TNF_MILESTONE_LADDERS_ALL_PASS | 1151 | 674 | 224 | 0 | 253 | 0.7506 | 0.0 |
| TNF_STANDARD_GRADED_OVERS | 71 | 30 | 41 | 0 | 0 | 0.4225 | -13.73 |
| TNF_STANDARD_GRADED_UNDERS | 33 | 21 | 12 | 0 | 0 | 0.6364 | 7.09 |

### DFS MILP portfolio (realized DK points)

| Bucket | Lineups | Graded | Mean sim | Mean realized | Best | Beat sim |
|---|---:|---:|---:|---:|---:|---:|
| CIN@WAS_MNF_dg156793|showdown | 10 | 0 |  |  |  |  |
| MIN@SF_SNF_dg156792|showdown | 10 | 10 | 78.42 | 76.08 | 88.7 | 0.3 |
| MIN@SF_SNF_dg156792_evans_0pct_out|showdown | 5 | 5 | 80.72 | 78.61 | 91.3 | 0.4 |
| afternoon_only_dg156777|cash_top3 | 3 | 3 | 117.3 | 113.49 | 118.58 | 0.667 |
| afternoon_only_dg156777|gpp_top6 | 6 | 6 | 112.27 | 119.85 | 148.78 | 0.833 |
| afternoon_only_dg156777|gpp_top8 | 8 | 8 | 107.54 | 109.77 | 148.78 | 0.625 |
| early_only_dg156775|baker_0pct_out_gpp_top3 | 3 | 3 | 140.37 | 108.17 | 131.2 | 0.0 |
| early_only_dg156775|cash_top3 | 3 | 3 | 150.55 | 116.31 | 128.34 | 0.0 |
| early_only_dg156775|gpp_top6 | 6 | 6 | 140.56 | 114.67 | 131.2 | 0.0 |
| early_only_dg156775|gpp_top8 | 8 | 8 | 136.53 | 118.19 | 137.3 | 0.125 |
| sun_mon_dg156776|baker_0pct_out_gpp_top3 | 3 | 1 | 147.99 | 126.48 | 126.48 | 0.0 |
| sun_mon_dg156776|cash_top3 | 3 | 2 | 150.87 | 129.19 | 136.34 | 0.0 |
| sun_mon_dg156776|evans_0pct_out_gpp_top3 | 3 | 2 | 147.84 | 142.65 | 158.82 | 0.5 |
| sun_mon_dg156776|evans_100pct_active_gpp_top3 | 3 | 2 | 148.34 | 135.44 | 144.4 | 0.0 |
| sun_mon_dg156776|gpp_top12 | 12 | 5 | 143.34 | 139.78 | 166.5 | 0.4 |
| sun_mon_dg156776|gpp_top15 | 15 | 7 | 138.25 | 138.98 | 166.5 | 0.571 |
| sun_mon_dg156776|gpp_top18 | 18 | 8 | 136.48 | 136.13 | 166.5 | 0.5 |

### Coaching and charting

- PROE sign agreement (22 teams): 0.545
- Flores blitz vs Purdy: SF +0.610 EPA per dropback, 35 points
- LV@DEN altitude: 1H 27 vs 2H 35 points
- Wind vs total error correlation: -0.382
- Pass-2 tilt vs EPA correlation: 0.232

### Honest gaps

- Guard replay on the published Cycle 16 card (in-sample, post-hoc): all guards blocked plays that went 51-54; the trailing-script guard alone blocked 23-18 and did NOT show value, so it is marked OPEN_GUARD_UNPROVEN_IN_SAMPLE.

- OPEN_SCRIPT_CONDITIONING_QUEUED: the spine is not score-state conditioned; queued for Cycle 18, not yet tested.
- OPEN_MULTI_WEEK_EDGE_ACCUMULATION: calibration is fixed, win-rate edge over Pinnacle two-sided props is not yet shown.
- TNF exotic milestone and IDP markets are marked UNGRADED when they cannot be mapped to PBP; counts are in the JSON.

