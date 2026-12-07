# Privacy & 5-Cron Migration Checklist (Beexly/Sports)

Last updated: 2026-12-07 UTC (Wave 10 foundation landed on main; repo remains PUBLIC until operator cutover completes)

## Section 1 - Member Card JSONs -> Neon/R2 + Salted Merkle v2

### Completed Code & Verification Foundation
- [x] **Cross-language salted Merkle v2 parity library:**
  - TypeScript: `apps/web/lib/packages/salted-merkle.ts` (`SALTED_MERKLE_SCHEMA_V2`, `computeSaltedLeafHash`, `buildPublicSaltedCommitment`, `verifySaltedMerkleCommitment`, legacy `v1` support)
  - Python: `intelligence/verification/salted_merkle.py` (`compute_salted_leaf_hash`, `build_public_salted_commitment`, `verify_salted_merkle_commitment`)
  - Unit tests (verified identical SHA-256 golden vectors): `apps/web/lib/packages/__tests__/salted-merkle.test.ts`, `tests/unit/test_salted_merkle_and_neon_card_publisher.py`
- [x] **Neon member card publisher:**
  - `scripts/ops/publish_member_card_to_neon.py` (upserts `id="member_sniper_card_v1_latest"` into `"nba_sealed_slate_packets"`, honors `08:30-12:30 UTC` Neon sleep window, emits selection-free/salt-free `gse_merkle_slate_commitment_v2`)
- [x] **Async fail-closed Neon reader + transition bridge:**
  - `apps/web/lib/packages/member-sniper-card-server.ts` (`loadVerifiedMemberSniperCardAsync` verifies Neon packet via `verifySaltedMerkleCommitment`, fails closed on tamper, falls back to disk `loadVerifiedMemberSniperCard(true)` only during sleep/stub/unseeded transition)

### Remaining Operator Cutover Steps
1. Seed initial v2 packet in Neon during awake hours (`12:30-08:30 UTC`):
   - `python scripts/ops/publish_member_card_to_neon.py --write-public-commitment data/published/active_member_commitment_v2.json --upload-cloud`
2. Switch async member delivery routes (`apps/web/app/picks/page.tsx`, `apps/web/app/api/packages/unlock/route.ts`, `apps/web/app/packages/[slug]/page.tsx`, `apps/web/app/packages/success/page.tsx`) to `loadVerifiedMemberSniperCardAsync` once Neon seed is verified across production.
3. Scrub paid selection JSONs (`data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json`, legacy member card JSONs) from git tracking and verify `git log`/PR cleanup before visibility flip.

## Section 2 - 5 Active GHA Crons -> GCP `galaxysportsedge` Cloud Run Jobs + Cloud Scheduler

### Completed IaC & Manifest Foundation
- [x] **Manifest covering all 5 active GHA workflows (zero sleep-window overlap `08:30-12:30 UTC`, zero Oracle Cloud / Jules):**
  - `infra/gcp/cron-migration/jobs-manifest.json`
    1. `.github/workflows/ev-live-snapshot-publisher.yml` -> `gse-ev-live-snapshot-publisher` (`scripts/ops/gse_ev_pickem_scanner.py --upload-cloud --persist-neon`)
    2. `.github/workflows/nba-pinnacle-487-paper-loop.yml` -> `gse-nba-pinnacle-487-paper-loop` & `-settle` (`scripts/ops/capture_nba_pinnacle_closing_and_settle.py`)
    3. `.github/workflows/nfl-nba-hands-off-automation.yml` -> `gse-nfl-nba-hands-off-automation` (`scripts/ops/run_nfl_nba_hands_off_automation.py --mode health-audit --allow-missing-ml-service`)
    4. `.github/workflows/nba-daily-slate-refresh.yml` -> `gse-nba-daily-slate-refresh` (`sync_nba_live_cup_and_boxscores.py`, `export_nba_player_l10_logs.py`, `publish_nba_slate_to_neon.py --refresh-local`)
    5. `.github/workflows/self-site-security-audit.yml` -> `gse-self-site-security-audit` (pinned Katana v1.1.2 + Nuclei v3.8.0 against `https://www.galaxysportsedge.com`)
- [x] **Idempotent deploy script & verification tests:**
  - `infra/gcp/cron-migration/deploy-5-cron-jobs.sh` (defaults to `--dry-run`, uses `galaxysportsedge` / `us-central1`)
  - `tests/unit/test_gcp_cron_migration_manifest.py`

### Remaining Operator Cutover Steps
1. Build and push updated jobs container image (`infra/gcp/Dockerfile.gse-jobs`) via Cloud Build (`infra/gcp/cloudbuild.gse-jobs.yaml`) in project `galaxysportsedge`.
2. Provision Cloud Run Jobs + Cloud Scheduler triggers:
   - `bash infra/gcp/cron-migration/deploy-5-cron-jobs.sh --apply`
3. Verify 48-hour parallel shadow execution in GCP Cloud Run logs (`0` sleep-window triggers, `/api/ev` freshness `<15m`).
4. Disable the 5 GHA workflow `schedule:` triggers and flip `Beexly/Sports` repository visibility to **PRIVATE**.
