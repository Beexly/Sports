# Week 9 Dossier Drift — mathematical provenance

Questions this file answers, with commit-by-commit values extracted from the dossiers
themselves (`git show <commit>:data/engine/...`) rather than from commit messages:

1. Why did `Malik Davis` disappear from `connected_workflow_dossier_dal_ind_week9.json`?
2. Why did `Ollie Gordon II` move from ~86 to ~47 rush yards?

## Measured values

| Commit | dal_ind athletes | Malik Davis rush_yds | det_mia Ollie Gordon II | Jahmyr Gibbs | Jonathan Taylor |
|---|---|---|---|---|---|
| `697192ef2` week9 engine wiring | 27 | absent | 68.3 | 114.4 | 72.0 |
| `5904ed1a3` week9 purge/sync | 27 | absent | 68.3 | 114.4 | 72.0 |
| `eefe63e72` 7-vector red-team remediation | 27 | **51.4** | **86.4** | 114.4 | 72.0 |
| `5394dc2a6` unify 503-book conserved spine | **26** | **absent** | **47.4** | **83.9** | 71.6 |
| `813cb7e66` session log index | 26 | absent | 47.4 | 83.9 | 71.6 |
| `b3c25503b` (W12 branch head) | 26 | absent | 47.4 | 83.9 | 71.6 |

Every dossier carries `generated_at_utc = 2026-11-07T16:08:57Z` (dal_ind) and
`2026-11-07T16:08:36Z` (det_mia) — the files were regenerated in place, so the on-disk
timestamp does **not** identify which run produced them. Only the commit history does.

## Conclusions

* **Malik Davis was never "missing from Week 9"** — he existed at 51.4 rush yards in
  `eefe63e72` and was removed by the `5394dc2a6` regeneration, which also dropped the
  athlete count from 27 to 26. That is a real, undocumented projection loss, not a test
  artefact.
* **`Ollie Gordon II` was 86.4, not 86.1.** The original assertion (`86.1 ± 1.0`) passed
  against `eefe63e72` by 0.3 yards; it went stale when `5394dc2a6` re-spined him to 47.4.
  There is no evidence of confusion with Jahmyr Gibbs (83.9) — that theory in the
  `ddca1126f` commit message is unsupported.
* `ddca1126f` also describes Ollie Gordon II as a "DET backup RB". The dossier tag is
  `det_mia` (DET @ MIA) and Gordon is the **Miami** back; Gibbs is Detroit's. The commit
  message is wrong even though the updated expectation was numerically right.
* `5394dc2a6` moved `Jahmyr Gibbs` 114.4 → 83.9 (−30.5) and `Ollie Gordon II` 86.4 → 47.4
  (−39.0) with no receipt explaining the cause. A spine unification should not silently
  remove roughly 30-40 rush yards from two backs in the same game.

## What the tests now enforce

`tests/test_red_team_7vector_forensic_audit.py` no longer skips when a pinned player is
absent. It asserts the documented post-`5394dc2a6` state (26 athletes, Malik Davis absent,
Ollie Gordon II at 47.4 ± 0.5) so the next regeneration fails loudly instead of sliding
through a `± 2.0` window or an `if player in post_sim` guard.

## Open item

`5394dc2a6`'s −30 to −39 rush-yard shifts were never root-caused. Reproducing them needs
the spine inputs from that run, which are not committed; the honest next step is to
re-run the conserved spine on the Week 9 inputs and diff the per-athlete vectors, not to
tighten the assertion further.
