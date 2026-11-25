# The /stats "Live Feeds" score now honours the Neon quiet window

**Date:** 2026-11-25
**Author:** Hermes takeover cycle
**Subject:** `apps/web/lib/statking/king-standard.ts`

## The defect

This is the fifth and final raw-age consumer of the shared 240m Refresh SLA,
after `/api/health` (`HERMES-HEALTH-QUIET-01`), the traffic heartbeat
(`HERMES-TRAFFIC-QUIET-01`), the public picks-surface stale gate
(`HERMES-PUBLIC-FRESHNESS-QUIET-01`) and cockpit Jarvis
(`HERMES-JARVIS-QUIET-01`). All four of those now discount the declared
`02:30-06:30 CT` Neon quiet window. `computeLiveFeeds` was left deciding on
**raw** age:

    const freshness = classifyRefreshFreshness(signal.lastSuccessAt ?? null, now);
    const score = clampScore(round(100 - (freshness.ageMinutes / REFRESH_STALE_AFTER_MINUTES) * 100));

`computeLiveFeeds` produces the `liveFeeds` dimension of the "King Standard",
rendered as a public 0-100 score on `/stats` and `/stats/proof` — the pages
whose stated purpose is "the honest proof layer". That dimension is an
input to the equal-weighted `computeOverall`, so its error moved the headline
`King Standard: N / 100` too.

Because no odds-refresh cron is scheduled inside the quiet window by design,
the last odds-inserting success (production: `07:48Z` = `01:48 CT`) ages across
it every night. Raw age crosses 240m at about `05:48 CT` and the next refresh
lands at `07:00 CT`, so for roughly **72 minutes every night** a pipeline
behaving exactly as designed scored the "Live Feeds" dimension at **0** (the
`100 - (297/240)*100` term clamps to 0) and depressed the public King Standard
overall.

## The fix

`computeLiveFeeds` now classifies with
`classifyRefreshFreshnessQuietWindowAware(...)` and scores on
`effectiveAgeMinutes` — the raw age minus the part of the interval that fell
inside the declared quiet window. Exactly the same contract the other four
consumers adopted.

Everything else is preserved:

- `reachable === false` still returns `notMeasured` (no honest runtime signal).
- A never-succeeded ingestion history still scores 0 (a genuine measurement).
- A genuine daytime outage with no quiet-window overlap falls back to the plain
  120m / 240m SLA — the effective age equals the raw age and the same
  thresholds apply.
- The raw age is still what the basis string prints (the truth stays visible);
  a non-zero quiet-window discount now appends
  `(raw Nm, Mm inside the overnight quiet window, effective Pm)` so the number
  is never silently re-based.
- No threshold, flag, pick, board or ledger surface changed. The shared
  classifier and its quiet-window bounds are untouched.

## Scope note (owner visibility)

Unlike the four prior consumers, this one moves a **public** number: during the
quiet-window tail the `/stats` "Live Feeds" dimension and the King Standard
overall rise from a false 0 to their true value. The change *corrects* a
nightly false depression on the honest-proof surface rather than inventing a
new number, and it is a strict, reversible two-file change — but it is flagged
here explicitly because it is publicly visible.

## Verification

- `__tests__/king-standard.test.ts` — 20 tests pass. `NOW` was re-anchored to
  `2026-07-16T20:00Z` (15:00 CT), clear of the sleep window, so the linear
  freshness tests still exercise the plain SLA honestly; two tests added:
  - production shape (last success `01:48 CT`, evaluated `06:45 CT`, raw 297m,
    240m quiet-window overlap, effective 57m) -> score 76, not 0;
  - genuine daytime outage (`07:00 CT -> 15:00 CT`, 480m, zero overlap) ->
    score 0, no quiet-window note.
- Statking consumer suites 43/43: `king-standard` 20,
  `king-standard-loader-gate` 2, `statking-product-depth` 6,
  `statking-compare-resolution` 6, `statking-autonomous-integrity` 5,
  `statking-hardening` 4.
- `eslint --max-warnings=0` on both changed files: exit 0.
- `trust-gate.mjs`: OK (4,895 files). `em-dash-scan.mjs`: OK (9 copy files).
  `apps/mobile/scripts/lint-rules.js`: 0 violations.
  `connected-workflow-dossier-guard.py`: PASS.
- `tsc -p apps/web`: 92 errors, identical to baseline, none in the changed file.

## Vein status

With this change, every consumer of the shared Refresh SLA classifies on the
quiet-window-aware effective age. The vein the last five cycles worked is
exhausted: no raw-age consumer of the shared SLA remains.
