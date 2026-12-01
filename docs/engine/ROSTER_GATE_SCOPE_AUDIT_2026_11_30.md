# Roster-freshness preflight gate vs. connected-workflow dossier guard

Repo: `/opt/data/work/w12` (HEAD `297e1dd4c`). No tracked file modified; nothing committed.

## 1. Which file the age check reads, and how `as_of` is obtained

`scripts/ops/preflight_live_roster_injury_gate.py::load_config` (lines 35-46):

```python
DEFAULT_CONFIG = ROOT/"data"/"nflverse"/"week9_live_roster_transactions_and_starters_2026.json"
as_of = datetime.strptime(cfg["as_of"], "%Y-%m-%d").date()
age = (today - as_of).days            # today = date.today()
if age > int(cfg.get("max_age_days", 3)):
    raise PreflightRosterGateError(...)
```

`as_of` comes only from the JSON body (`max_age_days` also from the body; Week 9 declares `max_age_days: 5`, the others 3). `require_week(week)` (line 255) rewrites `DEFAULT_CONFIG` to `week{week}_live_roster_transactions_and_starters_2026.json` when it exists, then calls `load_config`.

**Verified call chain** (traceback captured by wrapping `load_config`; the guard itself prints only the message):

```
guard main() line 693  ->  load_stage0_game_roster_allowlist("JAX","BAL",9)
  -> require_week(9) -> load_config(week9_..._2026.json) -> age=23 > 5 -> raise
```

That is the *only* call site that triggers it. Line 693 executes because `allowlist` is still `None`: the canonical default receipt `data/engine/tnf_jax_bal_connected_workflow_master_2026_11_05.json` is absent from the working tree (`data/engine` is sparse-excluded here - 1102 tracked files; `git sparse-checkout list` = data/nflverse, docs, evaluation, intelligence, packages, scripts, src, tests), no JSON is staged, and there is no `data/engine/connected_workflow_dossier_*_week12.json`.

## 2. What the no-argument run iterates over

- JSONs (`jsons_to_check`): default Week-9 TNF receipt (missing) + staged + `data/engine/connected_workflow_dossier_*_week12.json` (none) -> **0 JSONs**.
- Markdowns: 2 hardcoded Week-9 docs (exist) + 11 `WEEK12-SUNDAY-*-AT-*-DOSSIER-2026-11-29.md` (exist, incl. CAR@TB) + staged.

So the guard is **not** iterating all dossiers: it verifies two frozen Week-9 call sheets and the current Week-12 Sunday dossiers. Each Week-12 dossier builds its own allowlist with `week=12` (line 701), which *does* enforce freshness - verified live: `load_stage0_game_roster_allowlist("CAR","TB",12)` succeeds on `as_of 2026-11-29` (1 day, max 3) and `WEEK12-SUNDAY-CAR-AT-TB-DOSSIER-2026-11-29.md` passes all content checks. The failure is entirely the Week-9 fallback for historical docs.

## 3. Snapshots on disk (`git ls-tree -r --name-only HEAD data/nflverse | grep -i roster`)

| file | week | as_of | max_age_days |
|---|---|---|---|
| week9_live_roster_transactions_and_starters_2026.json | 9 | 2026-11-07 | 5 |
| week10_..._2026.json | 10 | 2026-11-16 | 3 |
| week11_..._2026.json | 11 | 2026-11-21 | 3 |
| week12_..._2026.json | 12 | 2026-11-29 | 3 |

Plus `roster_2026.parquet`, `roster_weekly_2026_w1_w10.parquet`, `rosters_2026.csv`, and 33 `evidence/*_roster_wk10_auto.json`. Week 9 is **not** the only snapshot, and the active week's snapshot is fresh. Nothing about the ACTIVE (Week 12 CAR@TB) data is stale.

## 4. Diagnosis

Two independent defects, one trigger:

1. **Mis-scoped freshness (the blocker).** The Week-9 fallback asks a *frozen historical* roster to satisfy a *live* freshness test. Its `as_of` is 2026-11-07 with max 5 days, so from 2026-11-13 onward this branch can never pass. The two Week-9 markdown files are settled artifacts; their Stage-0 provenance board is not even required for their content checks (verified: both pass with `allowlist=None`).
2. **Design drift / environment confusion.** The guard still treats a Week-9 TNF receipt as the "always verify" default (`default_json`, `default_mds`) while the active game is Week 12, and hides the absence behind a fallback. In this checkout the absence is caused by sparse-checkout; in a full checkout the branch is skipped and the bug stays latent.

It is *not* "the repo's data is stale": week12 (the publishing artifact's config) is 1 day old against a 3-day budget.

## 5. Minimal, behavior-preserving fix (proposed, NOT applied)

Scope the Week-9 rebuild to the case where Week 9 is actually the active publishing week. Content verification of the historical docs, and the hard freshness gate for active-week docs, both stay exactly as they are.

```diff
--- a/scripts/guardrails/connected-workflow-dossier-guard.py
+++ b/scripts/guardrails/connected-workflow-dossier-guard.py
@@ -35,6 +35,7 @@
 from scripts.ops.enforce_stage0_roster_and_board_allowlist import (  # noqa: E402
     assert_zero_roster_contamination,
     load_stage0_game_roster_allowlist,
 )
+from scripts.ops.preflight_live_roster_injury_gate import resolve_active_week  # noqa: E402
 from intelligence.data_sources.firecrawl_alexandria_live_sync import (  # noqa: E402
     assert_zero_duplicate_teams_or_players_on_slate,
 )
@@ -690,7 +691,15 @@
         if allowlist is None:
-            allowlist = load_stage0_game_roster_allowlist("JAX", "BAL", 9)
+            # JAX@BAL Week 9 is a settled, frozen packet: its snapshot (as_of
+            # 2026-11-07, max_age_days 5) can never satisfy a live freshness test
+            # again. Rebuild a live Stage-0 roster for it only while Week 9 is the
+            # active publishing week; otherwise the Week-9 markdown is still
+            # content-verified (contamination / ledger / confidence format) against
+            # the static Stage-0 denylist, and the active-week dossiers below keep
+            # their own hard freshness gate.
+            if resolve_active_week() <= 9:
+                allowlist = load_stage0_game_roster_allowlist("JAX", "BAL", 9)
```

Why this and not `today=date(2026,11,5)` pinning: pinning keeps a *live* roster rebuild for a settled artifact (and hardcodes a date), while the rebuild's only product - the per-week excluded list - is not needed by these two documents (proved above). `resolve_active_week()` returns 12 here; if a Week-9 week were active the old fail-closed path is unchanged.

Why not simply delete the branch: on a genuine Week-9 re-run it is the only thing that binds the docs to that week's roster. Keeping it week-gated preserves that.

### Fail-closed check for the ACTIVE game

`load_stage0_game_roster_allowlist(..., 12)` still runs `require_week(12)` -> `load_config(week12)`, so a stale active snapshot still blocks:

```
load_config(tmp copy with as_of=2026-11-20) ->
PreflightRosterGateError: roster config as_of 2026-11-20 is 10 days old (max 3)
```

## 6. Verification performed (in-memory only)

- Reproduced the exact failure: `FAIL ... as_of 2026-11-07 is 23 days old (max 5)`.
- Simulated the diff by intercepting `load_stage0_game_roster_allowlist` for week<=9: guard advanced past the age error, ran the Week-12 dossiers, and next failed in `wiring-integrity-guard` on `apps/web/lib/packages/two-door-offers.ts` (tracked, sparse-excluded). That is a checkout artifact, not the roster gate.
- Both Week-9 markdown files pass `verify_dossier_markdown(path, None)`.
- Side effect noted: `load_stage0_game_roster_allowlist` **writes** `data/engine/<away>_<home>...board*.json` (enforce_stage0_roster_and_board_allowlist.py lines 690-692). A Week-12 run materialised/rewrote `data/engine/week12_car_tb_dk_full_board_2026_11_06.json`; restored to HEAD (`340c7f39...` matches both `b1d08eeda:` and `HEAD:`), skip-worktree re-applied, `git status` clean.

## 7. If the answer were "refresh the data"

For the **active** week the generator is `scripts/ops/build_live_stage0_truth.py` (`--season 2026 --week 12`), which writes `data/nflverse/week12_live_roster_transactions_and_starters_2026.json` with `as_of = stage0_truth.generated_utc[:10]` and `max_age_days: 3` (plus `stage0_truth_s2026_w12.json` and two sibling configs). The Week-12 packet also has `scripts/ops/refresh_week12_sunday_context.py`, which re-stamps `as_of = today`, refreshes `excluded_players`/`questionable_players` from Sunday inactives, and rewrites `schedules_2026.csv` referee columns - it overwrites the same week12 config (plus `data/nflverse/schedules_2026.csv` and Week-12 live-context JSON).

Re-running either for **Week 9** would be wrong: it would rewrite a settled artifact's `as_of`, desynchronise the Week-9 dossier receipts and settlement ledger that were hashed against it, and still would not help, because the guard's Week-9 documents need no live roster at all.

## Recommendation

**FIX-SCOPE** - gate the Week-9 Stage-0 rebuild on `resolve_active_week() <= 9`; leave the Week-12 freshness gate untouched.

## Workspace note

This checkout is shared with another process: HEAD moved from `b1d08eeda` to `297e1dd4c` mid-audit and, after the restore described above, 11 `data/engine/week12_*_dk_full_board_2026_11_06.json` files plus `scripts/ops/autonomous_pregame_board.py` were rewritten by that other process. Those changes are not mine and were left untouched; the roster gate was never written to. My only writes are this file.
