# Nightly health 503 - quiet-window aware freshness SLA

Date: 2026-11-24
Bucket: docs/engine/research/2026-11-24/
Owner: Hermes takeover-build-loop cron

## Defect (verified live, 2026-11-24)

Every night `/api/health` returned HTTP 503 for roughly 75 minutes while the
ingestion pipeline was behaving exactly as designed.

Chain, each link observed:

1. `apps/web/vercel.json` schedules every odds-refresh cron every 15 minutes
   outside UTC hours 08-12 (the Neon sleep window). No refresh run fires in
   that block.
2. Production DB: newest odds-inserting `IngestionRun` was 2026-11-24 07:48:18Z
   (01:48 CT); next scheduled fire 13:00Z (07:00 CT). A scheduled gap of about
   5h12m, every night.
3. `refresh-sla.ts` `REFRESH_STALE_AFTER_MINUTES = 240`. Last success plus 4h
   is 11:48Z, so `live-capability-probes.ts` marked ingestion `error` and
   `/api/health` returned 503 from 11:48Z until the 13:00Z run completed.
4. `health-alert-decision.ts` used a 90m ingestion-age threshold against the
   same raw age, so the 13:00Z `health-alert` tick could page on a pipeline
   that had just resumed.

Root cause: the schedule change that introduced the sleep window
(`fd7c3872`) was never reconciled with the freshness SLA. The quiet hours were
also about 30 minutes wider on each side than the declared sleep window, which
only enlarged the gap.

## Fix

One definition of the window, two consumers.

- `apps/web/lib/data-reliability/refresh-sla.ts` now owns the window bounds:
  `REFRESH_QUIET_START_MINUTES_CT = 150` / `REFRESH_QUIET_END_MINUTES_CT = 390`
  (02:30-06:30 America/Chicago), `getQuietZoneMinuteOfDay`,
  `isRefreshQuietWindow`, `quietWindowOverlapMinutes`, and
  `classifyRefreshFreshnessQuietWindowAware`.
- `apps/web/lib/cron/neon-sleep-window.ts` imports those bounds instead of
  hard-coding 150/390, so a schedule change in one place cannot leave the other
  asserting a different window.
- `live-capability-probes.ts` keeps `ageMinutes` as the RAW age for display and
  adds `effectiveAgeMinutes` (raw minus quiet-window overlap). The 503 verdict
  is computed from the effective age.
- `health-alert-decision.ts` applies its 90m paging threshold to
  `effectiveAgeMinutes` when present, and its reason string shows both numbers
  whenever they differ, so nothing is hidden.

Documented DST caveat: window bounds per local day are resolved with the UTC
offset at that day's local noon, so on the two transition days a bound that
crosses the 02:00 local rule is off by at most 60 minutes. The overlap is
clamped to the interval, so this can never invent freshness beyond that hour.

## Numbers

Using the production timestamps above:

| Instant (UTC) | Raw age | Quiet overlap | Effective age | Verdict |
|---|---|---|---|---|
| 12:45 | 297m | 240m | 57m | ok |
| 13:00 | 312m | 240m | 72m | ok (the old race) |
| 15:30 (13:00 run never landed) | 462m | 240m | 222m | warn, pages at 90m |
| 18:10 after a 14:00 success | 250m | 0m | 250m | stale |

## Verification

- `apps/web/__tests__/refresh-sla.test.ts` 16 tests pass, including the four
  rows above, overlap clamping, window edges and both DST transition days.
- `apps/web/__tests__/health-alert-decision.test.ts` 25 tests pass, including
  the nightly-gap no-page case and the genuine-stale page case.
- `apps/web/__tests__/health-ingestion-odds-freshness.test.ts` 5 tests pass
  unchanged (the 540m outage case still pages: 390m effective).
- `apps/web/__tests__/health-route.test.ts` 18 tests pass; the executed
  freshness block now pins the clock to 20:00Z (14:00 CT) so the stale
  expectation cannot flip with the hour the suite runs.
- `apps/web/__tests__/traffic-heartbeat.test.ts` 13 tests pass unchanged.
- `tsc -p apps/web/tsconfig.json`: the 92 errors present are all in files this
  change does not touch (pre-existing on the branch).
- `trust-gate.mjs`: OK, 4895 files.

## Not changed (named)

- `traffic-heartbeat.ts` still triggers off the raw age. It is a failsafe that
  demonstrably never wrote a row during the gap (0 rows in the 30 minutes
  around the probes), but as written it can attempt ingestion inside the quiet
  window. Its own guard belongs in its own change with its own tests.
- The nightly gap itself is intentional (Neon cost directive). The fix does not
  schedule work inside the window.