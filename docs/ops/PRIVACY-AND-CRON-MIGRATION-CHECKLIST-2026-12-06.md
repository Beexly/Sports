# Privacy & 5-Cron Migration Checklist (Beexly/Sports)

Last updated: 2026-12-07 UTC (Operator wired DATABASE_URL secret + IAM + 5 Cloud Run Jobs; container rebuild & Section 1 Step 3 scrub remain before private flip)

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
- [x] **Section 1 Step 1 (Seed initial v2 packet in Neon):** landed in commits `75376839` and `4977a391` (`ops-seed-member-card-v2.yml` + `data/published/active_member_commitment_v2.json`).
- [x] **Section 1 Step 2 (Switch member delivery routes to Neon async reader):** landed in commit `0d7e5d56` across `apps/web/app/picks/page.tsx`, `apps/web/app/api/packages/unlock/route.ts`, `apps/web/app/packages/[slug]/page.tsx`, and `apps/web/app/packages/success/page.tsx`.

### Remaining Operator Cutover Steps
- [ ] **Section 1 Step 3 (Scrub paid selection/member JSONs before visibility flip):**
  - Remove tracked paid card payloads from git (`data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json`, `data/engine/week13_tnf_calibrated_sniper_card_2026_12_03.json`, `data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json`, `data/engine/week12_thanksgiving_calibrated_sniper_card_2026_11_26.json`, `data/engine/mnf_cin_was_calibrated_sniper_card_2026_11_23.json`, `data/published/active_member_360_bundle.json`, `data/published/active_member_delivery_manifest.json`, `data/published/active_sniper_card.json`) while keeping `data/published/active_member_commitment_v2.json` and `data/engine/sniper_merkle_commitment_latest.json` commitment-only (verify `canonicalPayload` is absent/salted).

## Section 2 - 5 Active GHA Crons -> GCP `galaxysportsedge` Cloud Run Jobs + Cloud Scheduler

### Completed IaC, Secret Manager & Verification Foundation
- [x] **Manifest covering all 5 active GHA workflows (zero sleep-window overlap `08:30-12:30 UTC`, zero Oracle Cloud / Jules):**
  - `infra/gcp/cron-migration/jobs-manifest.json`
    1. `.github/workflows/ev-live-snapshot-publisher.yml` -> `gse-ev-live-snapshot-publisher` (`scripts/ops/gse_ev_pickem_scanner.py --upload-cloud --persist-neon`)
    2. `.github/workflows/nba-pinnacle-487-paper-loop.yml` -> `gse-nba-pinnacle-487-paper-loop` & `-settle` (`scripts/ops/capture_nba_pinnacle_closing_and_settle.py`)
    3. `.github/workflows/nfl-nba-hands-off-automation.yml` -> `gse-nfl-nba-hands-off-automation` (`scripts/ops/run_nfl_nba_hands_off_automation.py --mode health-audit --allow-missing-ml-service`)
    4. `.github/workflows/nba-daily-slate-refresh.yml` -> `gse-nba-daily-slate-refresh` (`sync_nba_live_cup_and_boxscores.py`, `export_nba_player_l10_logs.py`, `publish_nba_slate_to_neon.py --refresh-local`)
    5. `.github/workflows/self-site-security-audit.yml` -> `gse-self-site-security-audit` (pinned Katana v1.1.2 + Nuclei v3.8.0 against `https://www.galaxysportsedge.com`)
- [x] **Secret Manager `DATABASE_URL` created, IAM read access granted, and wired into all 5 Neon-touching Cloud Run Jobs (verified 2026-12-07 on job configs; mirrored via `--set-secrets DATABASE_URL=DATABASE_URL:latest` in `deploy-5-cron-jobs.sh`).**
- [x] **Updated `infra/gcp/Dockerfile.gse-jobs` & tests (`tests/unit/test_gcp_cron_migration_manifest.py`):** includes `psycopg[binary]`, `polars`, `duckdb`, `scipy`, `pymupdf`, `boto3`, `scripts/ops/`, `scripts/data/`, `intelligence/nba/`, `data/nba/*.json`, and `data/nba/lake/*.parquet` + today's `90b76c1c3` NBA FGA and EV scanner fixes.

### Remaining Operator Cutover Steps (Pre-Dec-9 Shadow Check & Visibility Flip)
1. **CRITICAL BEFORE DEC 9 SHADOW CHECK - Rebuild & push updated container image and re-apply job specs:**
   - Earlier `Dockerfile.gse-jobs` omitted `psycopg[binary]`, `polars`, `duckdb`, `scripts/ops/runtime_kill_switch.py`, 4 of the 5 job scripts, `intelligence/nba/`, and `data/nba/lake/*.parquet`. Rebuild from repo root and re-apply before evaluating Dec 9 logs:
     - `gcloud builds submit --config infra/gcp/cloudbuild.gse-jobs.yaml --project galaxysportsedge .`
     - `bash infra/gcp/cron-migration/deploy-5-cron-jobs.sh --apply`
2. **Smoke-test one manual execution per Neon job cleanly outside `08:30-12:30 UTC`:**
   - `gcloud run jobs execute gse-ev-live-snapshot-publisher --project galaxysportsedge --region us-central1 --wait`
   - `gcloud run jobs execute gse-nba-daily-slate-refresh --project galaxysportsedge --region us-central1 --wait`
   - `gcloud run jobs execute gse-nba-pinnacle-487-paper-loop --project galaxysportsedge --region us-central1 --wait`
   - `gcloud run jobs execute gse-nfl-nba-hands-off-automation --project galaxysportsedge --region us-central1 --wait`
3. **Dec 9 shadow verification (confirm GCP jobs are actually writing to Neon with zero `08:30-12:30 UTC` triggers):**
   - `gcloud scheduler jobs list --project galaxysportsedge --location us-central1`
   - `gcloud run jobs executions list --project galaxysportsedge --region us-central1 --limit 25`
   - Verify live `/api/ev` (`age_minutes < 15`) and `/api/props/nba` freshness against GCP execution timestamps.
4. **Pause the 5 migrated GHA `schedule:` triggers and flip `Beexly/Sports` to PRIVATE:**
   - Once the 5 migrated GHA crons (`125+` runs/day) pause, the 2 lightweight daily GHA workflows (`gse-daily-film-room-and-rl-learning.yml` at `13:30 UTC` + `gse-daily-site-health-and-links.yml` at `15:00 & 21:00 UTC`) consume ~150-180 min/mo (`<6%` of the `3,000` min/mo private Actions cap).
   - `gh repo edit Beexly/Sports --visibility private --accept-visibility-change-consequences`
