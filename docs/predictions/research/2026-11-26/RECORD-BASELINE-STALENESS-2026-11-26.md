# /record "Active Release Baseline" is a hardcoded 0-0-0 that no longer matches the settled slate

Author: takeover-build-loop cron (Hermes). Read-only finding. No code, pick, line, price,
SKU, autonomy flag or gate was changed.

## Summary

`apps/web/app/record/page.tsx` hardcodes the Week 12 walk-forward record as the string
literal `0-0-0` in two places (line 85 heading, line 103 StatCard value). That was correct
when it was introduced on 2026-11-25 (see
`docs/engine/research/2026-11-25/sovereign-web-receipt-and-record-separation-audit-2026-11-25.md`:
"leads with the clean 0-0-0 walk-forward release baseline starting tonight"). It is now stale:
the first play on that slate settled and WON.

## Evidence (origin/main 19a2ab512; live deployment 741a35b6)

- `apps/web/app/record/page.tsx:85` renders `0-0-0 Walk-Forward Live Slate - Week 12
  Thanksgiving Tripleheader` (hardcoded heading).
- `apps/web/app/record/page.tsx:103` renders `value="0-0-0"` (label "Active release baseline").
- `data/engine/week12_chi_det_postgame_settlement_2026_11_26.json`:
  `graded_surfaces.merkle_sniper_card.record = "1-0-0"`; play
  `w12_tday_2026_12_chi_det_spread` (`CHI -1.5`) status `WIN` (final CHI 39 - DET 35,
  actual margin away 4).
- Live `https://www.galaxysportsedge.com/record` renders `0-0-0` while the settlement
  artifact in the same tree says `1-0-0`.
- The page's own doctrine forbids hardcoding here: the header of
  `apps/web/lib/ledger/verified-ledger-view.ts` says `/record` and `/calibration` "render
  only this artifact - never hardcoded numbers", and
  `apps/web/__tests__/dashboard-performance-gate.test.ts` pins "no hardcoded 0-0-0".

## Impact

Trust / record surface. The value understates (never overstates) the live slate, but a
public surface that advertises "graded against closing numbers after final whistle" should
not display `0-0-0` for a slate whose first play graded a WIN.

## Recommended fix (owner decision - NOT applied by this run)

Either:
(a) compute the Zone-1 W-L from the settlement / verified-ledger scope (mirror Zone 2, which
already reads `verifiedLedger`), or
(b) relabel the value as the frozen cutover anchor with no W-L claim, so it is not read as
the live record.

Do not hand-edit `0-0-0` to `1-0-0`: the next settled play would re-stale it.

## Resolved since the 11:09 run (continuity)

The 11:09 CRITICAL - the $14 Thanksgiving pack on sale with no wired member deliverable - is
now closed, verified live:

- `/packages` shows the Thanksgiving pack and every single-slate pack in PASS mode with
  "Checkout closed"; the free door reads "0 official plays cleared".
- That 0 is correct, not a defect: `apps/web/lib/packages/stage5-gate.ts` counts a row as an
  "official play" for checkout only when it is `isPublished`, `result === "PENDING"`, and its
  `commenceTime` is strictly in the future. Both committed card plays have passed kickoff, so
  they drop out and the door fails closed.
- Member delivery is wired: `apps/web/lib/packages/member-sniper-card-server.ts` loads the
  calibrated card, routes through `buildMemberSlateAccessPayload`, and fails closed on any
  merkle-root mismatch.
- No pick or line leaked on `/`, `/picks`, `/packages`, `/record` (probed live HTML; the only
  `-1.5` matches are Tailwind `space-y-1.5` / `mt-1.5` classes).

## Notes / not run

- Live `deployment.sha` = `741a35b6` is one commit behind `origin/main` (`19a2ab51`,
  a docs/infra "Cloud Quad" commit); the gap is timing, not a failure.
- No code, pick, line, confidence, ledger row, autonomy flag, SKU, price or gate was changed.
