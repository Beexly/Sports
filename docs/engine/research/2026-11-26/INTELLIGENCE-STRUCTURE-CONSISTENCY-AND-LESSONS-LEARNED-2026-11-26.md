# GSE Intelligence Structure, Consistency & Lessons Learned (2026-11-26)

- **Date (CT):** 2026-11-26
- **Live Storefront Release Verified Prior to Hardening:** [`e31cca09c`](https://github.com/Beexly/Sports/commit/e31cca09c4237bc97186c6f32984b02d6671b560)
- **Permanent Rules Recorded:** `LL-2026-11-26-069` .. `LL-2026-11-26-075` in [lessons_learned_permanent_ledger.jsonl](file:///C:/Users/Garrett/Sports-worktrees/thanksgiving-v69-full360-2026-11-26/data/engine/lessons_learned_permanent_ledger.jsonl)

---

## 1. Seven Verified Lessons Learned (Nov 25 - Nov 26, 2026)

1. **`LL-069` (`GB @ LAR` Forensic Autopsy -> Pre-Sim Enforcement):**
   - Never override `sniper_stage5_eligible=False` (9/10 bypassed picks on 11/25 drove the `-2.9339u` loss).
   - Auto-escalate opposing run/TOP priors when T-85m ESPN inactives rule out starting defenders (`Zaire Franklin`), apply EWMA decay (`lambda=0.65`) to recent role flips (`Blake Corum`), retain `V65` causal logits (`Brier 0.1855` vs `V61 0.2955`), and monetize `4/4` Kicking / `7/10` IDP play-volume props.
2. **`LL-070` (Merkle Pre-Kickoff Split & Timestamp Sync):**
   - Separate started games into `started_historical_sniper_items` before `write_commitment_bundle()`, and refresh `fiveStageReceipt.merkleCommittedAt` inside `active_sniper_card.json` on every rebuild so timestamps match `frozenAtUtc`.
3. **`LL-071` (Storefront-to-Deliverable Split-Brain -> Auto-Rotating Manifest):**
   - An open `$14` pack door (`active_sniper_card.json`) with zero route callers for the calibrated card (`a6c5b8732`) breaks member fulfillment.
   - Resolved via selection-free `data/published/active_member_delivery_manifest.json` -> [member-sniper-card-server.ts](file:///C:/Users/Garrett/Sports-worktrees/thanksgiving-v69-full360-2026-11-26/apps/web/lib/packages/member-sniper-card-server.ts) -> [member-delivery.ts](file:///C:/Users/Garrett/Sports-worktrees/thanksgiving-v69-full360-2026-11-26/apps/web/lib/packages/member-delivery.ts), traced in [next.config.mjs](file:///C:/Users/Garrett/Sports-worktrees/thanksgiving-v69-full360-2026-11-26/apps/web/next.config.mjs), failing closed if `expected_merkle_root != merkle_root`.
4. **`LL-072` (Closed CTA Elimination & `forSale: false` Server Gate):**
   - Closed primetime CTAs bounced users to `?checkout=closed`, while `/api/packages/checkout` still allowed direct POSTs for `tnf-all-in-pack`. Now enforced both in UI bars and server-side (`HTTP 410`).
5. **`LL-073` (Canonical Team Crosswalk & 360 Market Math):**
   - Expanded `TEAM_ALIASES` (`KAN->KC`, `GBP->GB`, `NEP->NE`, `NOS->NO`, `SFO->SF`, `TBB->TB`, `ARZ->ARI`, `BLT->BAL`, `CLV->CLE`, `HST->HOU`) so Bovada/Odds API joins never drop two-sided props; locked Stage-5 `0.780` probability ceiling and 2-way period ML push return.
6. **`LL-074` (Windows Tooling & Pre-Push Budget):**
   - Never copy Next.js `[slug]` paths with PowerShell `Copy-Item` without `-LiteralPath` (use Python `shutil.copy2`); never redirect patches with PowerShell `>` (UTF-16LE BOM); resolve `PYTHON_BIN` dynamically in Vitest cross-language parity suites instead of hardcoding `"python3"`.
7. **`LL-075` (Closed-Loop Merkle Auto-Grader + Hedge Weighting):**
   - Shipped [gse_closed_loop_slate_grader.py](file:///C:/Users/Garrett/Sports-worktrees/thanksgiving-v69-full360-2026-11-26/scripts/ops/gse_closed_loop_slate_grader.py) to cryptographically verify pre-kickoff leaves, grade final scores cleanly without mutating the card, compute Murphy 3-term Brier decomposition, and update model ensemble weights via Hedge (`min_weight >= 0.05`).

---

## 2. Structural Consistency Upgrades

- **10-Check Hard Audit (`scripts/ops/audit_structure_and_consistency.py`):**
  - Upgraded Check `#4` to V69 (`>= 639` kernels + dynamic full `list_tools` MCP check `>= 128`).
  - Added Check `#7` (`member_delivery_manifest_and_merkle_parity`), Check `#8` (`storefront_checkout_cta_and_forsale_integrity`), Check `#9` (`canonical_team_alias_and_stage5_contract_parity`), and Check `#10` (`permanent_lessons_ledger_freshness_and_schema`).
- **Zero-Orphan Wiring Guard (`scripts/guardrails/wiring-integrity-guard.py`):**
  - Enforces that `member-sniper-card-server.ts` routes through `buildMemberSlateAccessPayload`, all 3 storefront delivery entrypoints call `loadVerifiedMemberSniperCard`, and `/api/packages/checkout` rejects `pkg.forSale === false`.

---

## 3. High-Leverage Roadmap (Tonight -> Sunday Week 12 -> Playoffs)

1. **Tonight after `KC @ BUF` Final (~10:30 PM CT):** Run `python scripts/ops/gse_closed_loop_slate_grader.py --live --out data/engine/week12_thanksgiving_settlement_2026_11_26.json` to cryptographically grade `CHI -1.5` & `PHI +8.5` and feed Brier/Hedge telemetry to the trainer.
2. **Sunday Week 12 Auto-Rotation:** Point `build_sunday_sniper_card` at `active_member_delivery_manifest.json` so Sunday cards deploy zero-touch without code edits in `apps/web`.
3. **Decouple `current-sovereign-sealed-slate.json` from `GB @ LAR` (`F2` Follow-Up):** Parameterize `compile_week12_sovereign_sealed_slate_and_receipt.py` for multi-game Thanksgiving/Sunday dossiers once the cryptographic fixture is intentionally rotated.
4. **Whop Billing Config (`biz_jzvuDvevsatKWi`):** Swap `plan_lyi84loo2aMJ0` (`$149` Rest-of-Season Pass) from recurring monthly to a one-time charge inside the Whop dashboard.
