# Owner Morning Taps Checklist (2026-12-02)

Pure action checklist ranked by immediate dollar, security, and production leverage. All technical build steps were completed and verified overnight across `feat/antigravity-overnight-deep-extraction-2026-12-02`.

## 1. Highest-Urgency Repo, Cost & Security Taps
1. **Merge PR #1314 on GitHub** (`fix/f7-canonical-model-version-2026-12-01`) -- halts the Neon `v5.3.0` ghost-writer rows.
2. **Cancel / Audit Active Billing Leaks:**
   - Cancel **Replit** (`$21.32/mo` active charge).
   - Follow up on **Experiential Labs** (`$39.00` refund).
   - Rotate breach-flagged `freepublicapis.com` password and revoke `Orca` in **Tailscale**.
3. **Optional Neon Cold Purge (`8,378,331` `odds_pre_oct` + `298,864` `corpus_chunk`):**
   - Both cold targets were exported cleanly before `02:00 CST`, verified row-for-row in DuckDB, and moved to `gdrive:GSE-Ultra-30TB-Vault/neon-cold-archive-2026-12-02/` with `rclone lsjson` `REMOTE_PARITY: True` (see `docs/ops/neon_cold_offload_receipt_2026_12_02.json`).
   - Run manual batched `--purge` using `archive_neon_cold_tables_to_parquet.py` + `db/migrations/cold_offload_verify.sql` outside peak hours if ready to reclaim ~7.4 GB of Neon heap.
4. **Rotate Neon `summer-brook-99380762` Credentials** after verifying `gitleaks_history_report.json` cleanup.

## 2. Unlock Waiting Startup Credits & Assets (`$10,000+/yr`)
1. **Cloudflare for Startups (`$10,000/yr`):** finish the paused login tab and set `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `CLOUDFLARE_R2_ENDPOINT`, and `PROOF_EXPORTS` Wrangler secret.
2. **SaladCloud (`$1,000-$2,000` GPU credits):** activate via CreditForStartups.
3. **Databricks / Neon Startup Program & Scaleway Voucher:** check voucher expiration date and bind credits.
4. **Anthropic Startups (`$50K+` perks) & TechSoup:** advance verification queue.
5. **Hugging Face Login:** inspect `timesfm-3.0-pytorch-bucket` while logged in.

## 3. Non-Dilutive Funding Deadlines (Separate Repo: `Beexly/gsi-research`)
- Full pre-drafted responses and clean-room scientific sprint materials live in **`Beexly/gsi-research/docs/grants/gsi_funding_sprint_dec2026.md`** (with 5/5 OpenAlex DOIs verified in `docs/grants/openalex_doi_audit_2026_12_02.json` and 20 rescued research items in `docs/grants/gsi_tier1_rescued_inventory_2026_12_02.json`):
  - **Wednesday, Dec 16, 2026 @ 2:00 PM ET:** DOE Fall 2026 SBIR/STTR Phase I pitch (`ATI AMP` account prerequisite must be requested immediately!).
  - **Thursday, Dec 17, 2026 @ 11:59 PM PST:** Mozilla Fellowship 2027/2028 Track II Independent LOI (`$125,000`).

## 4. Local Workstation One-Tap Ops
1. **Start Docker Desktop** to spin up `deploy/gse-cloud-stack.docker-compose.yml` (7 local services verified YAML-valid).
2. **Cloud Console Google Chat App 1-Click Save:** complete the one-time Chat App save (`hq@galaxysportsedge.com`) for `hermes-chat-events-sub`.
3. **Claude Pro OAuth Reactivation:** run one-time `claude auth login` so Hermes's DirectSDK subscription lane resumes.
4. **Week 13 TNF (`KC @ LAR`, Thu `2026-12-03 20:15 ET` at SoFi Stadium):** run live pregame odds + Wednesday injury ingestion before flipping `data/engine/week13_tnf_kc_lar_game_sheet_2026_12_02.json` from `PASS` (`UNPRICED_PENDING_LIVE_PREGAME_ODDS`).
