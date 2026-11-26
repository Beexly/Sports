# Member Delivery Gap - Week 12 Thanksgiving Window (audit only, no picks published)

Run time: 2026-11-26 10:40-11:25 CST (16:40-17:25 UTC), ~35-80 min before CHI@DET kickoff.
Repo state audited: `origin/main` = `bf8603f4bbaf32ae194de3127b687eb740216af2`.
Production audited: `https://www.galaxysportsedge.com/api/health` -> `deployment.sha` =
`bf8603f4bbaf32ae194de3127b687eb740216af2` (production current with main), `ok:true`,
database/ingestion/settlement/nflverse-reports/checkout all `healthy`, ingestion age 4 min.

Automation executed **zero** publish actions in this pass: no pick, side, line, confidence,
ledger row, feature flag, SKU, price, or gate was changed. Everything below is verification
plus this document.

## F1 (CRITICAL, open) - the $14 Thanksgiving pack is on sale while the member deliverable is unwired

Evidence chain, all read from `origin/main` at `bf8603f4b`:

1. `data/engine/week12_thanksgiving_calibrated_sniper_card_2026_11_26.json`
   (`generated_at_utc: 2026-11-26T15:53:00Z`) holds the official Thanksgiving card:
   2 `sniper_card` spread plays, each `p_low_90` above the -110 breakeven + 0.015 hurdle,
   `edge` 0.0654 / 0.0629 (inside the +3.5%..+12.0% band), and a matching
   `data/engine/week12_thanksgiving_merkle_commitment.json`
   (`merkle_root efc819cd0843deaf96e42a8b7ff9d5101e1f2bf6482c9f26f4c6bac740a9b6df`,
   `committed_count: 2`).
2. `data/published/active_sniper_card.json` carries the same two pickIds as **selection-free
   stubs** (`id`, `gameId`, `market`, `isPublished`, `result`, `commenceTime`,
   `fiveStageReceipt` only). No side, no line, no confidence, no edge, no engine receipt.
3. `apps/web/lib/packages/stage5-gate.ts` counts those two stubs as official plays
   (predicate needs only `fiveStageReceipt.schemaVersion` + `gatePassed === true`), so
   `getStage5GateStatus()` reports `2 official plays ... (0 live database, 2 sealed member card)`
   and `checkoutEnabled: true`.
4. `apps/web/lib/packages/two-door-offers.ts` ships live Whop checkout defaults
   (`WHOP_CHECKOUT_THANKSGIVING_STANDARD` = `plan_7PAdKsKwd0I4e`, credit-back
   `plan_5xNuUDR90Q8u3`), so `SingleSlateCard` renders an enabled
   "Get Week 12 Thanksgiving Holiday Slate Pack - $14" control.
5. The member lander after purchase is `/picks` (`apps/web/app/packages/[slug]/page.tsx`
   member banner: "Open Full Picks Card ->"). `/picks` renders:
   - `board.zone1 = 0 public plays` (live DB holds 0 rows matching the gate predicate),
   - the 4 GB@LAR documented passes,
   - `counts.sealed_member_plays` text.
   `apps/web/lib/slate/sovereign-week12-loader.ts` `sealed_plays` are **never rendered by any
   component** (`git grep sealed_plays apps/web/app apps/web/components` -> no hits).
6. `apps/web/lib/packages/member-delivery.ts` (`buildMemberSlateAccessPayload`, the only
   server-gated member slate/CSV delivery helper) has **zero production callers** - the only
   references are its own unit test, and `trackConversionFunnelEvent` from the checkout route.
   Nothing in `apps/web` imports `week12_thanksgiving_calibrated_sniper_card_2026_11_26.json`.

Net effect: a buyer pays $14 for a pack whose promised "Stage-5 Sniper plays" exist only as a
data artifact no route serves, and whose selections never reach an entitled viewer. That
contradicts the package copy ("You are not paying for a guess. Checkout opens automatically when
a play clears all five stages") and the 30-Day Positive-CLV Pledge, because the deliverable for
the open door is an empty card.

Severity is capped at "no deliverable", not "leaked pick": the public pack pages were probed
(`/packages`, `/packages/thanksgiving-5game-pack`, `/packages/primetime-showdown-pack`) and
carry no selection string (`CHI -1.5`, `PHI +8.5`, `CHI@DET`, `PHI@DAL` all absent from HTML).

### Recommended fix (owner decision - deliberately NOT executed by automation)

- Option A (preferred, preserves revenue and honesty): wire `member-delivery.ts` into the
  package unlock path, sourcing `sniperCard` from the calibrated card artifact and serving it
  only to a verified purchase/membership session. This publishes the owner's own official card
  to paying members - a publish decision, which this cron must not make unilaterally.
- Option B (if wiring cannot be verified before kickoff): close the Thanksgiving door until it
  is wired, by making the gate require that the member deliverable exist (a real selection +
  line + pre-kickoff time on a member-readable artifact), not a selection-free stub.

Do not do both half-way: an open door with no delivery is worse than a closed door with the
free PASS reasoning that `PassReasoningPanel` already renders.

## F2 (HIGH, open) - member-slate counts on /picks and /record describe a completed game

`apps/web/lib/slate/current-sovereign-sealed-slate.json` (`generated_at 2026-11-26T15:53:47Z`)
carries `sealed_member_plays: 10`, `evaluated: 72`, `documented_passes: 4`, and 5
`sealed_plays` rows that are all `GB @ LAR` - a game that kicked off `2026-11-26T01:00:00Z` and
finished before this run. Row edges are 0.1394..0.3489, i.e. 13.9%-34.9%, far outside the
+3.5%..+12.0% eligible band; they are held at `publishAllowed: false`, so no surface renders
them, but /picks prints "10 member markets sealed (72 evaluated)" and /record prints
"10 member plays sealed behind pre-kickoff receipt" beside them.

The compiler that writes this file
(`scripts/ops/compile_week12_sovereign_sealed_slate_and_receipt.py`) derives the payload from
`connected_workflow_dossier_gb_lar_week12.json` only, so today's games
(`CHI_DET`, `PHI_DAL`, `KC_BUF`, `DEN_PIT` dossiers are all present with
`gates_1_to_5_pass: true`) never reach the member slate. The forensic record for that game is
already in-repo (`brain/feeds/2026-11-25/week12_gb_lar_settlement_and_forensic_lessons_2026_11_25.jsonl`,
SG-01: "All 9 top singles carried sniper_stage5_eligible=False ... yet 9/10 official card picks
ignored that rejection"), so the slate is not just stale, it is stale on a card class the repo
itself flagged CRITICAL.

Not executed here: regenerating the slate means re-running the Sovereign engine and producing
selections - a publish action. Flagged for owner/lane decision.

## F3 (INFO, by design) - /api/picks returns 503

`/api/picks` answers HTTP 503 `{"error":"Public picks is disabled by feature gate."}`. That is
the `PUBLIC_PICKS_ENABLED` gate, not an outage; the previous week-11 forensic note that called
this a defect is superseded. No action taken (automation must never flip that flag).

## Live surface sweep (all 200, no stale-week residue)

`/`, `/picks`, `/packages`, `/fantasy/dfs`, `/pricing`, `/ev`, `/record`,
`/packages/thanksgiving-5game-pack`, `/packages/primetime-showdown-pack` all HTTP 200.
"Thanksgiving" copy is present on every commerce surface; no "Week 11" slab was found on
`/picks`, `/packages`, `/pricing`, `/ev`, `/record`. Remaining `Week 11` hits (4 on `/`,
4 on `/fantasy/dfs`) are data-basis lines ("final results through Week 11"), not slate labels.
`/ev` renders 22 live NFL edges with top 5-flex values 12.0% / 10.2% / 9.9%, inside the band.

## Verification commands used

- `curl -s https://www.galaxysportsedge.com/api/health` -> sha `bf8603f4b...`, all healthy.
- `curl -o page -w '%{http_code}'` per surface, then strip tags and grep for week/team tokens.
- `git show origin/main:<artifact>` for the card, merkle commitment, sealed slate, gate,
  offers, package page, picks page, loader, member-delivery.
- `git grep -n "calibrated_sniper_card|merkle_commitment" origin/main -- apps/web` -> 0 hits.
- `git grep -n "sniperCard" origin/main -- apps/web` -> only `member-delivery.ts` + its test.