# Consolidated Owner Action List (2026-12-02)

Pure human-only actions remaining after our 2026-12-02 autonomous fleet execution. Everything buildable or automatable via CLI/repos/Hermes was executed and verified below.

---

## Completed Autonomously Today (Zero Owner Action Needed)
- **Visual 1-Page Matchup Guides + Social + Hermes Cron:** Approved `DAL @ SEA` template upgraded and batched across **all 14 Week 13 NFL games** (`14` exact 1-page PDFs, `14` `1632x2112` Page 1 PNGs, `14` `1200x675` X preview cards, `social_manifest.json`) exported to `C:\Users\Garrett\Downloads\GSE-Week13-Visual-Matchup-Guides\`. Scheduled `gse-weekly-matchup-guides` (`15 7 * * 2,4,0`, `no_agent: true`) in Hermes `jobs.json` and posted zero-binary Motif/Muse manifest onto `Beexly/agent-bus`.
- **Disk & Health Checks:** Cleared `npm-cache`, `uv/cache`, `pip/cache`, and `hermes/cache/scratch` (`4.659 GB -> 6.7+ GB` free); verified `https://www.galaxysportsedge.com/api/health`, `/packages`, `/ev`, `/picks`, `/record` all return `HTTP 200`, Hermes `jobs.json` has `15` active crons with `0` Bedrock/Alibaba refs and `0` missing scripts.
- **84-Repo Wave-2 Engineering + Orphan Reduction:** Shipped tested modules across all 5 repos (`lsm_wal_bloom.py`, `moe_spectral_router.py`, `dst_entity_normalizer.py`, `kinematics_dst_benchmark.py`, `plannotator_nod_bridge.py`, `redline-echarts-specs.ts`) + wired 20 pure-TS orphan modules + landed `GSE-ORGANIC-KEYWORD-AND-CONTENT-GROWTH-PLAYBOOK-2026-12-02.md`.
- **Control-Plane Timeout Root-Cause Verified:** `gse_live_context_autosync.py --upload-cloud` and `gse_ev_pickem_scanner.py --upload-cloud` timed out at 60s in the connector audit only because multi-league scanning + synchronous GCS/R2 uploads inside that single 60s check exceeded 60s (while running from stale worktree path `overnight-goal-2026-11-21`). Local fail-safe fallbacks remain intact.

---

## Remaining Human-Only Owner Taps

### 1. Today (5 Minutes -- Highest Security & Revenue Impact)
1. **Merge Open Remediation PRs on GitHub:** Specifically review & merge **PR #1314** (`fix/f7-canonical-model-version-2026-12-01` -> halts Neon `v5.3.0` ghost-writer rows), **PR #1313** (`feat/mnf-w12-gate-remediation-2026-11-30`), **PR #1315/#1316** (`package-lock` + Python CI deps), and **PR #1317** (`fix/vercel-redeploy-same-sha-2026-12-01`).
2. **Reactivate Claude Pro OAuth (`hermes` DirectSDK):** Run one-time `claude auth login` in terminal so Hermes resumes your Claude subscription lane.
3. **Google Chat App 1-Click Save:** In Google Cloud Console (`hq@galaxysportsedge.com`), click Save on the paused Chat App page for `hermes-chat-events-sub`.
4. **Flip Social Publishing Gate ONLY When Ready for Live Posts:** Keep `MUTE_BOT=true` / `DRAFT_ONLY=true` / `MUSE_X_PUBLISH_APPROVED=false` for drafting, or tell Motif/Muse & flip `workers/twitter-bot` env vars when ready to auto-publish Week 13 cards to `@GalaxySportsHQ`.

### 2. This Week (Cost Leaks, Secrets & Startup Credits `$10,000+/yr`)
1. **Stop Active Leaks & Rotate Keys:** Cancel **Replit** (`$21.32/mo`), follow up on **Experiential Labs** (`$39.00` refund), revoke stale `Orca` node in **Tailscale**, rotate `freepublicapis.com` password, and rotate Neon `summer-brook-99380762` creds after `gitleaks_history_report.json` verification.
2. **Unlock Startup Credits & Secrets:** Complete paused **Cloudflare for Startups** (`$10,000/yr`) login and set `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `CLOUDFLARE_R2_ENDPOINT`, and `PROOF_EXPORTS`; claim **SaladCloud** (`$1,000-$2,000`), verify **Databricks/Neon/Scaleway** vouchers, advance **Anthropic Startups** / **TechSoup**, and sign into **Hugging Face** (`timesfm-3.0-pytorch-bucket`).
3. **Connect Growth Telemetry:** Authorize **Google Search Console** (`galaxysportsedge.com`) + optional **Semrush MCP** auth so `unknown` keyword volumes/KD metrics populate automatically; optionally pass `WHOP_API_KEY` if you want direct `api.whop.com/api/v5/products` sync alongside `/api/packages`.
4. **Optional Workstation / Cloud Cleanups:** Start **Docker Desktop** if running `deploy/gse-cloud-stack.docker-compose.yml` locally; run manual batched `--purge` via `archive_neon_cold_tables_to_parquet.py` outside peak hours to reclaim ~7.4 GB of Neon heap; set `GOOGLE_WEATHER_API_KEY` / `EARTH2STUDIO_ENDPOINT_URL` for live WeatherNext/Earth2Studio HTTP ensemble calls.
5. **Week 13 TNF (`KC @ LA`, Thu `2026-12-03 20:15 ET`):** Trigger live pregame odds + Wednesday injury ingest before moving `data/engine/week13_tnf_kc_lar_game_sheet_2026_12_02.json` off `PASS`.

### 3. Hard Non-Dilutive Grant Deadlines (`Beexly/gsi-research`, Clean-Room Track B)
1. **Before Wed, Dec 16, 2026 (`2:00 PM ET`):** Request `ATI AMP` portal access immediately and submit **DOE Fall 2026 SBIR/STTR Phase I** pitch (draft ready in `Beexly/gsi-research/docs/grants/gsi_funding_sprint_dec2026.md`).
2. **Before Thu, Dec 17, 2026 (`11:59 PM PST`):** Submit **Mozilla Fellowship 2027/2028 Track II Independent LOI** (`$125,000`).
