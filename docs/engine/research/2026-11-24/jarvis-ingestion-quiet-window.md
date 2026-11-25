# Cockpit Jarvis ingestion health now honours the Neon quiet window

**Date:** 2026-11-24
**Author:** Hermes takeover cycle
**Subject:** `apps/web/lib/cockpit/jarvis.ts`

## The defect

This is the fourth raw-age consumer of the shared 240m Refresh SLA, after
`/api/health` (`HERMES-HEALTH-QUIET-01`), the traffic heartbeat
(`HERMES-TRAFFIC-QUIET-01`), and the public picks-surface stale gate
(`HERMES-PUBLIC-FRESHNESS-QUIET-01`). All three of those now discount the
declared `02:30-06:30 CT` Neon quiet window. Jarvis was left deciding on **raw**
age, in `classifyIngestion`:

    const ageMinutes = (now.getTime() - last.getTime()) / (60 * 1000);
    if (ageMinutes > REFRESH_STALE_AFTER_MINUTES) return "RED";
    if (ageMinutes > REFRESH_WARN_AFTER_MINUTES) return "AMBER";

`classifyIngestion` produces `JarvisAssessment.ingestionStatus`, which flows
into the operator surfaces:

- `/api/cockpit/jarvis` and the `/cockpit` panels (Jarvis health tiles, the
  assessment panel, the diff badge);
- `lib/command-center/attention.ts`, which raises an `ingestion-red` attention
  item (`"Ingestion unhealthy"`, `urgencyFloor: HIGH`) whenever the status is
  `RED` — an escalation an operator is meant to act on;
- the Jarvis snapshot cron `/api/cron/jarvis-snapshot`.

None of these is public: every consumer sits behind the `/cockpit` auth wall.
But the false alarm is still real. Because no odds-refresh cron is scheduled
inside the quiet window, the last odds-inserting success (production:
`07:48Z` = `01:48 CT`) ages across the window every night. Raw age crosses 240m
at about `05:48 CT` and the next refresh lands at `07:00 CT`, so for roughly
**72 minutes every night** a pipeline behaving exactly as designed read `RED`
and raised a spurious HIGH-urgency "Ingestion unhealthy" decision in the
cockpit command-center.

## The fix

`classifyIngestion` now classifies with
`classifyRefreshFreshnessQuietWindowAware(last, now)` and maps its `status`
verdict to the Jarvis vocabulary: `stale -> RED`, `warn -> AMBER`, else
`GREEN`. The declared quiet-window overlap is therefore discounted from the
SLA; raw age is not displayed here, so no display changed.

Everything else is preserved:

- `lastSuccessAt` null/absent/invalid still returns `UNKNOWN` (never-succeeded
  is not made healthy by a quiet window).
- `recentFailureCount >= 3` still forces `AMBER` even with a fresh success.
- A genuine daytime outage with no quiet-window overlap still crosses the same
  120m / 240m thresholds unchanged and still reads `AMBER`/`RED`.
- The `safety[]` warning path in `synthesizeJarvis` (which re-derives the
  verdict) is untouched and now inherits the same quiet-window-aware reason.
- No threshold, flag, pick, board or ledger surface changed. This surface is
  operator-only, so nothing public moved.

## Verification

- `__tests__/jarvis.test.ts` — 35 tests pass. The warn-band test was
  re-anchored to evaluate at `15:00 CT` (clear of the sleep window) so it still
  exercises the `120m..240m -> AMBER` band honestly, and two tests were added:
  - production shape (last success `01:48 CT`, evaluated `06:45 CT`, raw 297m,
    effective 57m) -> `GREEN`, not `RED`;
  - genuine daytime outage (`07:00 CT -> 15:00 CT`, 480m, zero overlap) ->
    `RED`.
- Consumer suites 261/261 pass: `jarvis` 35, `command-center` 20,
  `jarvis-alerts` 20, `cockpit-jarvis-api` 11, `jarvis-health-tile-coverage` 37,
  `jarvis-golden-master` 2, `jarvis-purity` 9, `jarvis-audit-log` 6,
  `jarvis-diff` 6, `jarvis-history` 10, `jarvis-intelligence-state` 18,
  `ask-jarvis` 38, `jarvis-memory-stages` 52, `jarvis-weak-spots` 10,
  `jarvis-type-shape` 5, `jarvis-loader-shape` 3, `jarvis-diff-badge` 6,
  `jarvis-diff-script` 5, `jarvis-operating-runtime-cockpit` 3.
- `eslint --max-warnings=0` on both changed files: exit 0.
- `trust-gate.mjs`: OK (4,895 files). `em-dash-scan.mjs`: OK (9 copy files).
  `apps/mobile/scripts/lint-rules.js`: 0 violations.
  `connected-workflow-dossier-guard.py`: PASS.
- `tsc -p apps/web`: 92 errors, identical to baseline, none in the changed file.

## Remaining consumer (named, not done)

`apps/web/lib/statking/king-standard.ts` `computeLiveFeeds` still scores the
`/stats` "Live Feeds" dimension linearly on **raw** age. That is a public
number, so changing it is an owner decision and it is left as-is. With Jarvis
now fixed, named-and-untouched raw-age consumers of the shared Refresh SLA are
down to that one owner-gated surface.
