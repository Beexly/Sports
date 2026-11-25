# Stage-5 gate count: provenance honesty on /picks and /packages

Date: 2026-11-25 (America/Chicago)
Owner: hermes
Status: DONE

## What the public surfaces said

Verified on the live site at 2026-11-25T16:40Z (~10:40 CT), before any change:

- `/picks`, Free Public Pass Log card: `0 public plays - 16 documented passes`, with
  the board below it saying "No official plays qualify right now."
- `/picks`, same card, second line: `Live database Stage-5 gate reports 3 pending
  published play(s).`
- `/packages`, gate band: `Stage-5 gate - open` and `3 official plays published`.

Those three claims cannot all be true as written. The play count was real; the
provenance and the word "published" were not.

## What was actually true

`getStage5GateStatus()` (`apps/web/lib/packages/stage5-gate.ts`) merges two sources:
rows from the live Neon DB and plays parsed out of the sealed card on disk
(`data/published/active_sniper_card.json`). It returned a single total, so every
caller had to guess where that total came from, and two of them guessed in public
copy.

Production evidence at 2026-11-25T16:41Z:

- Direct read of the live DB with the gate's own predicate
  (`isPublished = true`, `result = 'PENDING'`, `games.commenceTime > now()`):
  **0 rows**.
- The sealed card on disk: **3 plays**, `status: "ACTIVE"`, `unlocked: true`,
  `generated_at_utc: 2026-11-24T02:05:23Z`:
  - `w12_tday_2026_12_chi_det_spread`, kickoff `2026-11-26T18:00:00Z`
  - `w12_tday_2026_12_gb_la_spread`, kickoff `2026-11-26T01:00:00Z`
  - `w12_tday_2026_12_phi_dal_spread`, kickoff `2026-11-26T21:30:00Z`
- The model card that regenerated the same slate at `2026-11-25T10:53:45Z` carries
  the matching three sides (`CHI -2.5`, `GB +2.5`, `PHI +8.5`) at edges 6.51-6.66%,
  all inside the +3.5% to +12.0% eligible band, one play per game, 3 of the weekly
  3-8 cap. The gate is correct to clear them.

So the honest statement is: **3 plays cleared the five-stage check; all 3 came from
the sealed member card, none from the live database, and none has been published.**
The public copy said the opposite on both counts.

## What changed

`stage5-gate.ts`

- Every candidate row now carries its provenance: `source?: "database" |
  "sealed_member_card"` (untagged injected rows count as database rows, which keeps
  the existing pure tests honest).
- `Stage5GateStatus` gained `databaseOfficialPlayCount`,
  `sealedMemberCardOfficialPlayCount` and `source: "database" | "sealed_member_card"
  | "mixed" | "none"`. `officialPlayCount` and `checkoutEnabled` semantics are
  unchanged.
- `countOfficialStage5PlaysBySource(rows, now)` is the pure split; the reason string
  now prints the split: `N official play(s) have cleared the five-stage check for an
  upcoming slate (D from the live database, S from the sealed member card).`
- Fail-closed hardening: the sealed artifact is parsed by the new pure
  `parseSealedSniperCard(doc)`, which returns zero rows unless the card declares
  `status === "ACTIVE"` **and** `unlocked === true`. A kill-switched or locked card
  can no longer open checkout just because it still contains stale play entries, and
  malformed plays are skipped rather than guessed.

`apps/web/app/picks/page.tsx`

- `Live database Stage-5 gate reports N pending published play(s).` is replaced with
  `Stage-5 gate: N official play(s) cleared for the member slate (D live-database,
  S sealed-card).` The adjacent `0 public plays` line now reads as the free-surface
  fact it is, not a contradiction.

`apps/web/app/packages/page.tsx`

- The gate badge and its aria-label say `cleared` / `cleared the five-stage check`
  instead of `published`. "Published" was a claim the database could not support.

Nothing else moved: no threshold, flag, pick, board, ledger, checkout price, Whop
SKU, or public pick selection changed. The sealed card still leaks zero selections
to the web tier.

## Verification

- `stage5-gate.test.ts`: 20 tests (13 existing + 7 new) - sealed-only provenance,
  mixed provenance, untagged-as-database, the pure source split, locked card
  refused, non-ACTIVE card refused, malformed documents refused, malformed plays
  dropped, receipt contract still enforced on sealed rows.
- New `apps/web/__tests__/picks-gate-source-honesty.test.ts`: 5 tests pinning
  "no surface attributes the count to the live database alone", "never called
  published", and "/picks renders both counts".
- Focused suites: 50/50 across stage5-gate, picks-gate-source-honesty,
  picks-page-policy-gate, picks-paywall-copy-truth, packages-storefront.
- Wider picks/packages net: 209 tests, 202 pass; the 7 failures are byte-identical
  to the same 7 on the pre-change tree (verified by stashing the change and
  re-running; board-picks-route-equivalence 1, packages-storefront-paywall 1,
  packages-two-door-storefront 5).
- eslint `--max-warnings=0` exit 0 on all five touched files.
- `tsc -p apps/web`: 101 errors before the change and 101 after, none in a changed
  file (this worktree's baseline; the older 92 figure was the pre-V57 merge tree).
- trust-gate OK (4,900 files); mobile lint-rules 0 violations; dossier-guard PASS;
  `npm run guardrails` 37/39 with only the two standing failures
  (`node-container-parity`, `node-runtime-pin-test`), unchanged.

## Residual risk / open items

- The sealed card shard is still counted by kickoff time only. All three plays
  expire from the count at their own kickoff, which is correct for a pending-play
  gate, but there is no "card younger than X hours" bound. That is deliberate: the
  merkle receipt is meant to stay stable across the week.
- The `3` on the deployed site is the pre-V59 commit (`4a945274cf`); the fix ships
  on `origin/main` and lands with the next successful Vercel build.