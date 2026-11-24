# Traffic heartbeat: keep the failsafe out of the Neon quiet window

Date: 2026-11-24
Owner: hermes (takeover-build-loop cron)
Status: shipped, tests green

## Context

The 2026-11-24 morning cycle fixed the nightly `/api/health` 503 by making the
Refresh SLA discount the declared Neon quiet window (02:30-06:30
America/Chicago). That change left one consumer named but not fixed:
`apps/web/lib/ops/traffic-heartbeat.ts`, the traffic-driven ingestion failsafe.

It decided off the RAW ingestion age. Two consequences, both real:

1. Inside the quiet window it could wake Neon and run a full board-fill. No
   odds-refresh cron is scheduled in the window by design, so staleness there
   is expected; running ingestion there directly defeats the window.
2. Right after the window it fires early. The last odds insert of each night
   ages across the window (at least ~240m by construction), so raw age crosses
   the 240m SLA at about 06:31 CT, roughly 29 minutes before the scheduled
   07:00 CT refresh. On raw age the failsafe would duplicate that refresh
   every single day.

Neither was observed to write rows during the known gap, so this is a
correctness fix, not an incident fix. It removes a latent, daily-wrong trigger.

## Change

`apps/web/lib/ops/traffic-heartbeat.ts`

- New early guard, placed AFTER the kill switch and the stub check and BEFORE
  the first database access: if `isRefreshQuietWindow(now)` the function
  returns outcome `quiet-window` with no query at all. Cold start defers too.
- The stale test now uses `classifyRefreshFreshnessQuietWindowAware` on the
  real `completedAt` timestamp. The decision number is `effectiveAgeMinutes`;
  the raw age is kept for display.
- `TrafficHeartbeatResult` now reports `ingestionAgeMinutes` (raw),
  `effectiveAgeMinutes`, and `quietWindowMinutes`, and the reason string
  prints raw, overlap and effective whenever the overlap is non-zero. Nothing
  is hidden and no number is invented.
- No new dependency, no schema change, no cron schedule change, no public
  surface change. The lease, the cooldown, the never-throw contract and the
  FAILED-vs-SUCCESS honesty rule are untouched.

`apps/web/__tests__/traffic-heartbeat.test.ts` -- 5 new tests:

- inside the window: outcome `quiet-window`, zero ingestion reads, zero lease
  reads, zero lease writes, no board-fill;
- cold start inside the window defers instead of healing there;
- 06:31 CT with the production timestamp shape: raw 283m, 240m overlap,
  effective 43m, verdict `fresh`, no board-fill;
- noon CT on the same timestamp: raw 612m, 240m overlap, effective 372m,
  verdict `ran` (a genuinely dead spine is still healed);
- an interval that does not touch the window: overlap 0, effective equals raw,
  verdict `ran` at 250m.

## Proven

- `apps/web/__tests__/traffic-heartbeat.test.ts`: 18/18 pass (13 existing,
  5 new).
- Related suites: refresh-sla 16/16, health-alert-decision 25/25,
  health-disclosure 17/17, health-route 18/18.
- eslint on both files: exit 0 with `--max-warnings=0`.
- trust-gate: OK, 4895 files scanned.
- guardrails: 37/39, the two failures are the pre-existing
  `node-container-parity` (vendored Dockerfiles pin Node 18/23) and
  `node-runtime-pin-test` (no such file on disk), both unrelated.
- `tsc -p apps/web`: 92 errors, identical to the pre-change count, all in
  generated `.next/types` route stubs; none in the touched files.

## Not done, deliberately

- No ingestion cron was added inside the window. The Neon cost doctrine stands.
- The heartbeat still runs the same board-fill it always did outside the
  window; its internal behaviour is unchanged.
- If the scheduler is dead for a whole night, healing now starts at 06:30 CT
  instead of ~06:31 CT, i.e. essentially the same recovery time, with no
  duplicate refresh at 07:00 CT.