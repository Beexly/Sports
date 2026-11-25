# Public freshness gate now honours the Neon quiet window

**Date:** 2026-11-24
**Author:** Hermes takeover cycle
**Subject:** `apps/web/lib/data-reliability/public-freshness-gate.ts`

## The defect

This is the third consumer of the shared 240m Refresh SLA, after `/api/health`
(`HERMES-HEALTH-QUIET-01`) and the traffic heartbeat
(`HERMES-TRAFFIC-QUIET-01`). Both of those were fixed to stop counting the
declared `02:30-06:30 CT` Neon quiet window as staleness. This module was left
deciding on **raw** age.

`isMarketBoardOddsStale` and `isSignalBoardSlateStale` feed
`isPublicPicksSurfaceStale`, which is the single source of truth for "is the
public picks surface stale right now?" It is consumed by:

- `/api/picks` and `/api/picks/daily-slate` behind the `FORCE_NO_BET_IF_STALE`
  kill switch (default OFF);
- the board loaders `lib/board/state.ts` and `lib/board/passes.ts` (also
  behind the flag);
- `/api/ops/public-surface-truth`, which calls `isMarketBoardOddsStale` and
  `isSignalBoardSlateStale` **unconditionally** (not flag-gated).

Because no odds-refresh cron is scheduled inside the quiet window, the last
odds-inserting success (production: `07:48Z` = `01:48 CT`) ages across the
window every night. Raw age crosses 240m at about `05:48 CT` and the next
refresh lands at `07:00 CT`, so for roughly **72 minutes every night** a
pipeline behaving exactly as designed read as `stale`. With the kill switch
ON that darkens the public picks surface; with it OFF, the ops truth route
still reports a false stale.

## The fix

`public-freshness-gate.ts` now classifies with
`classifyRefreshFreshnessQuietWindowAware(...)` instead of the raw
`classifyRefreshFreshness(...)`. The `status` verdict therefore discounts the
declared quiet-window overlap; the raw age is unchanged and is still what
`/api/health` displays.

Nothing else changed:

- The module's deliberately STRICTER selection of "latest successful ingestion"
  (`status:"SUCCESS"` AND `oddsInserted > 0`) is untouched.
- The flag gating (`FORCE_NO_BET_IF_STALE`, default OFF) is untouched; live
  behavior when the flag is off is byte-for-byte identical.
- The fail-open-on-DB-error contract in every caller is untouched.
- No threshold, gate, pick, board or ledger surface changed.

## Verification

- `__tests__/public-freshness-gate-quiet-window.test.ts` — 8 new tests, all
  pass:
  - designed nightly gap (raw 282m, 240m overlap, effective 42m) → NOT stale;
  - genuine daytime outage from the same origin (effective 312m) → stale;
  - zero-overlap fresh run → NOT stale;
  - never-succeeded → stale even inside the window;
  - signal board: recent generation → not stale (single query); stale
    generation with an upcoming pending pick → open; stale with none → stale;
    nightly designed gap → not stale.
- Affected consumer suites: `board-stale-kill-switch` 10,
  `daily-slate-stale-kill-switch` 5, `picks-stale-kill-switch` 6,
  `board-passes-published-suppression` 15, `board-pass-reason-honesty` 9,
  `ops-public-surface-truth-latency` 3, `health-ingestion-odds-freshness` 5 —
  53/53 pass.
- `eslint --max-warnings=0` on both changed files: exit 0.
- `trust-gate.mjs`: OK (4,895 files). `em-dash-scan.mjs`: OK (9 copy files).
  `apps/mobile/scripts/lint-rules.js`: 0 violations.
  `connected-workflow-dossier-guard.py`: PASS.
- `tsc -p apps/web`: 92 errors, identical to baseline; none in the changed
  file (11 are generated `.next/types` stubs, the rest pre-existing).

## Remaining consumer (named, not done)

`apps/web/lib/statking/king-standard.ts` `computeLiveFeeds` still scores the
`/stats` "Live Feeds" dimension linearly on **raw** age
(`100 - ageMinutes / 240 * 100`). During the quiet window's tail it reports a
depressed, clamped-to-0 score for a healthy pipeline. Its pinned tests
(`king-standard.test.ts` uses `NOW = 2026-07-16T12:00Z` = `07:00 CT`) currently
encode the raw-age behavior, so changing it is a public-number decision that
belongs to the owner; it is left as-is and recorded here.
