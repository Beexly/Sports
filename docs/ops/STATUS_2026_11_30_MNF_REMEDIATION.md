# STATUS — CAR@TB MNF remediation (cloud session, 2026-11-30 21:35Z–01:15Z)

Branch: `feat/mnf-w12-gate-remediation-2026-11-30` off `origin/feat/w12-sunday-full-pregame-live-2026-11-29` (`b3c25503`).
Kickoff: 2026-12-01T01:15:00Z.

## Done (committed, tested)

- [x] Verified both CLI branches exist and nothing is stranded: `feat/corpus-gated-props` (`981a97ac`) is a
      full ancestor of the W12 branch head, and `935087da5` is an ancestor too.
- [x] Totals: removed the in-sample `+11.9` mutation of `posted_total` at Stage 2; added
      `_resolve_totals_calibration()` which refuses the committed artifact and returns a receipt instead.
- [x] Totals: structural `TOTALS_CALIBRATION_QUARANTINE` on every `Total` ticket, item level.
- [x] Props: removed the stacked global `k = 0.30` shrink and the family temperature shrink; both are now
      recorded in `calibration_layers` and never applied. Caps and eligibility quarantines still bind.
- [x] Board fitness: real two-sided coverage, the board's own timestamp is authoritative, fail-closed on
      missing or unparseable timestamps, item-level disarming plus `HALT_BOARD_FITNESS_FAILED`.
- [x] Tests: `tests/test_totals_quarantine_and_board_fitness_2026_11_30.py` — 10 passed, 2 skipped.
- [x] Postmortem: `docs/strategy/WEEK12_MNF_ENGINE_REMEDIATION_2026_11_30.md`, including the Brier-parity
      finding (the prop stack is 0.0003 Brier worse than always quoting the base rate).

## In flight / next, priority order

1. Regenerate prop heads against a real skill signal (usage, snap share, role). Calibration cannot create
   information; at AUC 0.547 there is nothing to calibrate.
2. Add a settled-OOS kicker family head (needs boxscore history; n = 0 today is honest, not a wiring bug).
3. Period markets: replace Gaussian 0.48x/0.70x scaling with empirical quarter vectors where they exist.
4. data/engine/week12_car_tb_dk_full_board_2026_11_06.json is three weeks stale - regenerate or remove it so
   no code path can pick it up.

## Blocked (credentials / network, not skipped work)

- Live DK + Pinnacle + Kalshi board for CAR@TB: no DATABASE_URL or odds-feed keys in this container.
- autonomous_pregame_board.py --game CAR TB --week 12 --force: needs that live board.
- Neon gate_decisions v5.3.0 ghost-writer audit: no database credentials.
- Showdown DFS audit: no DK draftables feed.

## Tonight's card, as gated

Nothing publishes. data/engine/week12_car_tb_dk_live_board.json holds 0 props and 0 two-sided prices
(coverage 0/95), so _board_fitness_report returns pass=false and every item, including the previously
published CAR +3.0, is disarmed with HALT_BOARD_FITNESS_FAILED.
Receipt: data/audits/mnf_car_tb_gate_replay_2026_11_30.json.

## Addendum — Phase 1.4 / Phase 2 progress (this session, after the first push)

- [x] Week 9 forensic drift root-caused from the dossiers themselves: Malik Davis was
      present at 51.4 rush yds in eefe63e72 and removed by the 5394dc2a6 spine
      regeneration (27 -> 26 athletes); Ollie Gordon II was 86.4 (not 86.1) and moved to
      47.4 alongside Gibbs 114.4 -> 83.9. See docs/engine/WEEK9_DOSSIER_DRIFT_2026_11_30.md.
      The test no longer skips on absence: it asserts the documented state.
- [x] Publishing-path board age was unobservable: build_board stamped _now() as the
      board timestamp, so BOARD_STALE could never fire. Now resolved from the stage-0
      board fetch (fallback stage-0 allowlist, then bundle), failing closed when absent.
- [x] Kicker markets resolve to named families (kicker_fg_made / kicker_xp_made /
      kicking_points) and the corpus verdict carries head_status = no_oos_head, instead
      of disappearing into "unmapped" with n=0.
- [ ] FAM_233 / market-microstructure doctrine leak: FAM_233 and the +0.2301 constant do
      not exist anywhere in HEAD (git grep across the tree). The L26 exclusion is already
      enforced and receipted (l26_market_microstructure_excluded). Nothing to strip.
- [ ] Phase 5 (fresh CAR@TB board) still blocked on live feeds and Neon credentials.

## Addendum 2 — kicker wiring and roster-gate scope (audit results)

- Kicker gap corrected: NOT a data wall. 39 settled boxscores (78 kicker rows), 264 pregame kicker
  prop rows, n=77/family against real lines and n=204/family under the repo's own protocol, parse
  cross-verified 301/301 and 54/54. The block was the calibrator: 18 tables, zero kicker references,
  no market aliases. Three pbp-derived tables and three aliases are now wired.
  Expectation: fg_made fails on accuracy (0.5291), kicking_points on Brier (0.2505), xp_made barely
  clears (0.5465) — measured ineligibility instead of undiagnosed n=0.
- Roster preflight gate was mis-scoped: the Week-9 Stage-0 rebuild ran unconditionally, so a frozen
  2026-11-07 snapshot with max_age_days 5 could never pass again and failed the whole dossier guard
  before any Week-12 check ran. Now gated on resolve_active_week() <= 9; the Week-12 dossiers keep
  their own hard freshness gate (verified still failing closed on a 10-day-old snapshot).

## Verification evidence (guards actually run, not skipped)

| Gate | Result |
|---|---|
| `node scripts/ops/consistency-gate.mjs` | PASS — 0 errors, 4 warnings (warn-only) |
| `python scripts/guardrails/connected-workflow-dossier-guard.py` | **PASS** — "cryptographic Stage 0..5 receipt & zero-contamination verified" (required the roster-gate scope fix first; it previously died on the frozen Week-9 snapshot before reaching any Week-12 check) |
| `pytest` on the three new suite files | 27 passed, 3 skipped |
| Totals artifact replay / card replay | `data/audits/mnf_car_tb_gate_replay_2026_11_30.json` |

**Known side effect, worth knowing before you run it:** the dossier guard calls
`load_stage0_game_roster_and_board_allowlist`, which re-materialises `data/engine/*_dk_full_board_*.json`
and the `.ua/` graph artifacts — 44 files dirtied on a clean tree. Those regenerated boards are *poorer*
than the committed ones (CAR@TB: `props_count` 170 -> 78, loses `game_lines`, `event_id`, `kickoff_utc`,
`priced_props_count`), so restoring them to HEAD after a guard run is the current convention rather than
committing the churn. That regression in the materialiser is itself an open item.

**Dependency hazard:** a loop that `pip install`s whatever module name is missing installed a PyPI package
literally called `evaluation` (0.0.2, unrelated author) which shadowed the repo's own `evaluation/`
namespace, and the repo import then failed one level deeper. Install by allowlist, and check with
`python -c "import x; print(x.__path__)"` when a local package "disappears".
