# Dual-Entity Operating, Engineering, Cadence & Revenue Execution Manual: Galaxy Sports Network LLC and Galaxy Science Institute

> **Filing:** `docs/engine/research/2026-11-21/dual-entity-gsn-llc-gsi-operating-manual.md` (Zero-PII & Zero-Secrets canonical technical specification).
> **Patent Priority Lock:** `Beexly/gse-gsi`, `Beexly/galaxy-math-core`, and `Beexly/gsi-research` remain `PRIVATE` until USPTO Micro-Entity Provisional filings are submitted.

## 1. Three-Zone Clean-Room Architecture

| Architectural Zone | Controlling Entity & Tax Track | Repository & Visibility | Hosted Systems & Workloads | Permitted Inbound / Outbound Bridges |
|---|---|---|---|---|
| Zone A: Commercial SaaS & SBIR Prime | Galaxy Sports Network LLC (TX SOS #0806617184, For-Profit SBC & NTDC) | `Beexly/Sports` (Private) | Vercel + Cloudflare R2 Edge (<15 ms), 8-table Neon Postgres core, Modal burst workers, Stripe + Whop entitlements | Imports private commercial wheels/WASM from `galaxy-math-core`; exports irreversibly de-identified kinematics `.parquet` to R2 |
| Zone B: Controlled Crossover Bridge | Galaxy Sports Network LLC (100% IP Owner; Licensor to GSI) | `Beexly/galaxy-math-core` (Private; immutable SemVer tags) | `#![no_std]` Rust/C99/Python/WASM kernels: CEPT, finite-sample CRC, 3-mode Prony/Ogden, sheaf `kappa_min`, Sinkhorn/Brenier + Haugh-Singal | One-way commercial build to `Beexly/Sports`; one-way royalty-free non-commercial Humanitarian License (`IMRHLA`) to `Beexly/gsi-research` |
| Zone C: Pure Clinical & Physical Science | Galaxy Science Institute (TX SOS #15050850840001 pending; IRS 501(c)(3) pending) | `Beexly/gsi-research` (Held Private until Provisionals; MIT License on release) | `UPTE-CLINICAL` C99 (<=3.11 KB `.text`, 264 B RAM, <1 us/tick), ICU CRC, 21 CFR section 866.5830 CT triage, STM32H7 HIL | Consumes pinned `galaxy-math-core` artifacts + sanitized kinematics; hard firewall blocks all odds, DFS, or cash/IP flow to LLC |

## 2. Five Preempted Failure Modes

1. **Patent Priority Preservation (35 U.S.C. section 102 / section 123):** Hold `Beexly/gse-gsi`, `Beexly/galaxy-math-core`, and `Beexly/gsi-research` private until two `$65` Micro-Entity USPTO Provisionals (`galaxy-math-core` + `UPTE-CLINICAL`) are filed.
2. **uv Private Release Redirect 404 Mitigation (`astral-sh/uv#18978`) & IEEE-754 Determinism:** Serve wheels via Cloudflare R2 static PEP 503 Simple Indexes (`scripts/publish_pep503_r2_index.py`), compile `#![no_std]` + `libm` / `-ffp-contract=off -fno-fast-math`, normalize `-0.0 -> +0.0`, and assert identical SHA-256 digests via `tools/check_determinism.py`.
3. **Neon Compute Sleep & Zero-Cron Window (`02:30-06:30 CT`):** Pruned to 1 active branch (`main`) on `gse-postgres`, enforced `02:30-06:30 CT` zero-cron sleep window (Tuesday seal moved to `06:35 CT`), and prepared `packages/db/sql/v2_8table_bitemporal_core.sql` + R2 edge bundles.
4. **Federal SBIR/STTR Related-Party & Time-Effort Compliance:** GSN LLC files as SBIR/OTA Prime (>=66.67% Phase I cost basis in-house; 0% NTDC cost-share on MTEC-26-04) with arm's-length Texas Medical Center Co-PIs; `scripts/ops/stamp_2cfr200_effort_ledger.py` enforces 100% weekly `2 CFR section 200.430(g)` effort partitioning and NSF `<= 19.6 h/wk` outside-work limits.
5. **Embedded Stripe + Literal-Secret Whop V1 + SGP Hidden-Vig Funnel:** Gated Terminal V2 pricing (`$0 Open Field` / `$39 ($299/yr) GSE Pro` / `$79 ($599/yr) GSE Elite`), `gse_ent_v2` HttpOnly cookie, `/api/v2/entitlements/confirm-session`, literal-UTF8 `ws_...` `/api/v2/webhooks/whop`, and `/tools/sgp-hidden-vig-calculator`.

## 3. Repository Artifacts Implemented (2026-11-21)

- `packages/db/sql/v2_8table_bitemporal_core.sql` -- 8-table bitemporal PostgreSQL 17 DDL + `public.get_bitemporal_state_as_of(p_game_id, p_as_of_ts)` excluding `DIAGNOSTIC_REF_CLOSE`.
- `scripts/ops/stamp_2cfr200_effort_ledger.py` -- Weekly `2 CFR section 200.430` SHA-256 effort stamper.
- `scripts/ops/sanitize_30tb_collision_kinematics.py` -- 15-column `gsi_collision_kinematics_v1` clean-room sanitizer (`k >= 15`, `closing_speed_mps <= 12.5`, quasi-identifier blocker).
- `scripts/ops/acquire_repo_mutex.py` & `scripts/ops/reap_zombie_crons.py` -- Monotonic `fence_token` lease mutex and 7-day zero-yield cron reaper.
- `apps/web/lib/pricing/terminal-v2-tiers.ts`, `apps/web/lib/auth/gse-ent-v2-cookie.ts`, `apps/web/app/api/v2/entitlements/confirm-session/route.ts`, `apps/web/app/api/v2/webhooks/whop/route.ts`, `apps/web/lib/tools/sgp-frechet-hoeffding.ts`, `apps/web/app/tools/sgp-hidden-vig-calculator/page.tsx`.
