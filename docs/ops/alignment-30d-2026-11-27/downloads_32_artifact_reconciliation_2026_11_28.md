# Downloads 32-Artifact SHA-256 Reconciliation Ledger (2026-11-28)

- **Reconciled Against:** `Beexly/Sports` `origin/main` (`C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26`)
- **Run ID:** `gse-32artifact-master-reconcile-2026-11-28`
- **Rule:** Non-GSE offensive security JSONs (`#2`, `#5`) are strictly `OUT_OF_SCOPE_QUARANTINED` (never read, ingested, staged, or committed).

| # | Filename | Bytes | SHA-256 (16-hex) | Disposition | Mapped Wave / Verification Anchor |
|---:|---|---:|---|---|---|
| 1 | `gse_gsi_v45_master_reconciliation_and_lockstep_kit.zip` | 23,842 | `83a6d0e6b6e77024` | `PARTIAL_GAP -> WAVE 2` | Surfaced `CF-17` (`opencodereview` GSI/WolfPrime rules inside `Beexly/Sports`) remediated in `w2-s01`. |
| 2 | `mini-s-offensive-knowledge-base-on-ish-local-d6 (1).json` | 10,258,827 | `c993bc0db56ff65c` | `OUT_OF_SCOPE_QUARANTINED` | Non-GSE offensive KB; never read, ingested, staged, or committed. |
| 3 | `Unified Portfolio Revenue Masterplan.docx` | 5,269,327 | `adcafe6a453ca18e` | `ACTIVE_EXECUTION -> WAVES 1-4` | Storefront/margin/CF-33/CF-32/CF-22/CF-29 fixes, pricing desk, PRs `#1311` + `gse-ml-service #1/#2`. |
| 4 | `SKILL.md` | 10,976 | `2ff3dac05155ade0` | `ACTIVE_EXECUTION -> WAVES 1-4` | Skill Librarian `v1.0.0` (`Beexly/agent-bus` PR `#12` merged in Wave 3 `w3-s01`). |
| 5 | `mini-s-offensive-knowledge-base-on-ish-local-d6.json` | 10,253,758 | `1dacedaef50a7e20` | `OUT_OF_SCOPE_QUARANTINED` | Non-GSE offensive KB; never read, ingested, staged, or committed. |
| 6 | `11_27_26.docx` | 356,156 | `05c2f9a7a3892050` | `ACTIVE_EXECUTION -> WAVES 1-4` | Captures `gse-ml-service` pricing desk, `dfs_metrics.py`, `pinnacle_props.py`, `economics.ts` reconciled in Wave 3. |
| 7 | `gse-cloud-stack.env.example` | 804 | `60bfc039b83fb4a5` | `PATCH_REQUIRED -> WAVE 2` | Hardened & landed in `infra/cloud-stack/.env.example` (`w2-s04`, Resend SMTP + `act_runner` placeholders, zero secrets). |
| 8 | `gse-cloud-stack.docker-compose.yml` | 5,718 | `95a589b83e5da065` | `PATCH_REQUIRED -> WAVE 2` | Patched all 7 `CF-21` defects into `infra/cloud-stack/docker-compose.yml` (`w2-s04`, strictly GSE/Non-Sports only). |
| 9 | `claude-desktop-config.json` | 9,613 | `08989460cc05c427` | `REJECTED_KEEP_MINIMAL_US_EAST_2` | Rejected 51-server stdio bloat / `AWS_REGION=us-east-1`; keep minimal `us-east-2` `.mcp.json` (`CF-24`, `w4-s01`). |
| 10 | `vscode-mcp.json` | 10,102 | `dab8088298317e3a` | `REJECTED_KEEP_MINIMAL_US_EAST_2` | Same `CF-24` 51-server stdio bloat / wrong `us-east-1` rejection. |
| 11 | `mcp.json` | 8,942 | `3c3acef43b4340d3` | `REJECTED_KEEP_MINIMAL_US_EAST_2` | Same `CF-24` rejection. |
| 12 | `mcp_setup_guide.md` | 8,010 | `bde4523499171102` | `REJECTED_KEEP_MINIMAL_US_EAST_2` | Same `CF-24` rejection. |
| 13 | `Poster-2016-Ruiz.pdf` | 836,724 | `45784066bc10a448` | `VERIFIED_LANDED_V68_BK593_598` | Compiled clean-room into `BK-596`; verified via `test_sovereign_v68_verification_csp_travel.py`. |
| 14 | `2605.03789v1.pdf` | 474,243 | `ecfecf3f433100f5` | `VERIFIED_LANDED_V68_BK593_598` | Manokhin Conformal Seasonal Pools -> `BK-596`. |
| 15 | `PoF_Selecting_Forecasting_Methods.pdf` | 125,279 | `d5f0642ae6816b94` | `VERIFIED_LANDED_V68_BK593_598` | Armstrong selector (`LEARN_AND_REASON_ONLY`) -> `BK-598`. |
| 16 | `2001-armstrong-principlesforecasting (2).pdf` | 13,182,742 | `f907b3fadbeb79e2` | `VERIFIED_LANDED_V68_BK593_598` | Armstrong 2001 (862p, `LEARN_AND_REASON_ONLY`) -> `BK-598`. |
| 17 | `statistical-methods-in-the-atmospheric-sciences-0127519661.pdf` | 7,280,411 | `33920669a2acd08b` | `VERIFIED_LANDED_V68_BK593_598` | Wilks (649p, `LEARN_AND_REASON_ONLY`) -> `BK-598`. |
| 18 | `ForecastVerification.pdf` | 2,653,109 | `72d29ea1bbbb27d1` | `VERIFIED_LANDED_V68_BK593_598` | Jolliffe & Stephenson 2e (247p, `LEARN_AND_REASON_ONLY`) -> `BK-598`. |
| 19 | `proper.pdf` | 1,383,571 | `471b5a701443b6fd` | `VERIFIED_LANDED_V68_BK593_598` | Merkle & Flores -> `BK-595`. |
| 20 | `revision2.pdf` | 326,630 | `9123296581ef98d2` | `VERIFIED_LANDED_V68_BK593_598` | Siegert QJRMS decomposition -> `BK-593`. |
| 21 | `2001-armstrong-principlesforecasting (1).pdf` | 13,182,742 | `f907b3fadbeb79e2` | `EXACT_DUPLICATE` | Exact SHA-256 duplicate of `#16`. |
| 22 | `2001-armstrong-principlesforecasting.pdf` | 13,182,742 | `f907b3fadbeb79e2` | `EXACT_DUPLICATE` | Exact SHA-256 duplicate of `#16`. |
| 23 | `rbrier.pdf` | 179,353 | `699f225b538fb6c2` | `VERIFIED_LANDED_V68_BK593_598` | Yates / Sanders / Spiegelhalter -> `BK-594`. |
| 24 | `GSE_Sovereign_V66_Props_Walkforward_Lab.html` | 12,969 | `9502743d3ae2a8d6` | `VERIFIED_LANDED_V68` | Landed V66 FWL + Venn-Abers props lab. |
| 25 | `GSE Pre-Game & Pre-Simulation Master Atlas (Sovereign V64).pdf` | 401,058 | `c040056dca869d77` | `PARTIAL_GAP -> WAVE 2` | Superseded by V69; surfaced `CF-17`/`CF-18` in `unified-corpus-and-gsi-wiring-bridge.ts` (`w2-s01`). |
| 26 | `GSE_PreGame_PreSim_Master_Atlas.html` | 97,265 | `ae705cfcb500b956` | `PARTIAL_GAP -> WAVE 2` | HTML twin of `#25`; `CF-17`/`CF-18` remediated in `w2-s01`. |
| 27 | `gse_gsi_sovereign_v54_72_gap_closure_dual_agent_cross_swap_command_hub.html` | 48,095 | `2f2ca1dcb3d8a963` | `PARTIAL_GAP -> WAVE 2` | V54 gap hub superseded by `config/sweep_60day_master_reconciliation_registry.json` & V69; P0 gaps closed in Wave 2. |
| 28 | `gse_week12_primetime_conversion_and_og_patch_kit.zip` | 10,459 | `7183ebdf505ed142` | `SUPERSEDED_DO_NOT_REAPPLY` | Superseded by `origin/main` (contains retired Whop plan IDs `plan_LPIZ56mbxu2sX`, `plan_lyi84loo2aMJ0`). |
| 29 | `SWEEP-60DAY-MASTER-2026-11-24 (1).md` | 50,185 | `69748fe7f6a475ef` | `VERIFIED_LANDED_V68` | Exact match on `origin/main:docs/data-sources/research/2026-11-14/sweep-ingestion/60-day-sweep-2026-11-24/SWEEP-60DAY-MASTER-2026-11-24.md`. |
| 30 | `SWEEP-60DAY-MASTER-2026-11-24.md` | 40,162 | `dbfdb0becd7760d5` | `VERIFIED_LANDED_V68` | Pre-addendum revision of `#29`; superseded by landed `#29`. |
| 31 | `gse_gsi_v45_master_reconciliation_and_lockstep_kit_84papers.zip` | 23,842 | `83a6d0e6b6e77024` | `EXACT_DUPLICATE` | Exact SHA-256 duplicate of `#1`. |
| 32 | `GSE-GSI Sovereign V45 Master Audit & Lockstep Pack (2026-11-24)-20261125T034657Z-1-001.zip` | 272,891 | `c91bc6404b7ce14e` | `PARTIAL_GAP -> WAVE 2` | Contains `#1`, `#31`, `alphaxiv` registries, and V45 receipt; `CF-17` remediated in `w2-s01`. |
