# Consolidated Owner Action List (2026-12-02)

Pure human-only actions remaining after our 2026-12-02 autonomous FinOps hardening, Command Room build, and fleet verification. Everything buildable or automatable via CLI/repos/Hermes was executed and verified below.

---

## Completed Autonomously Today (Zero Owner Action Needed)
- **Live `JARVIS x OBSIDIAN MIND` Dual-Wing Command Room (`http://127.0.0.1:8787`):** Built and launched real-time animated pixel-art 8-captain command floor separating GSE Ops Wing from clean-room GSI Research Wing, with real tool calling (`gpt-4.1`, `claude-sonnet-5.5`, `gemini-4-hydrogen`, Vertex `$10` cap), Obsidian Markdown vault (`~/.agent-bus-state/jarvis_vault/`), SSE live stream, and 1-click desktop launcher `C:\Users\Garrett\Downloads\Launch_GSE_Jarvis_Command_Room.bat`.
- **GCP, Neon & Paid Subscriptions Hardened Live:** Created `$25/mo` GCP hard budget alert (`52db073c-40b5-4ea5-8823-3d34cfc60c50`) alongside existing `$1/mo` guard (`e34ca799`); verified `gse-ml-service` `maxScale=2`/`1vCPU`/`1Gi`, all 4 Cloud Run jobs `EXECUTION_SUCCEEDED`, `0` GKE/`Vertex AI`/`Cloud SQL`; added fail-closed optional `GSE_ML_API_KEY` auth middleware in `gse-ml-service/app/main.py`; capped `wild-tooth-31983487` (`sports-db`) to `0.25-1 CU` matching `summer-brook-99380762`; verified GitHub Copilot (`53` models HTTP 200) and HF Pro (`isPro=True`, fail-closed `$0` overage) in `hf_pro_and_copilot_router.py`.
- **Automated FinOps Sentinel, Hermes Repairs & Vitest Drift Fix:** Repaired stale `overnight-goal` paths across `jobs.json` (`16` enabled jobs), registered daily `$0-LLM` sentinel cron `gsecostguard01` (`0 8 * * *`, live `all_ok=True`), fixed transient retry handling in `gse_auto_pregame.py`, fixed `public-picks-enabled-readers.t21.spec.ts` line shift (`5/5 PASS`), and wrote unified guide `docs/ops/GSE_FOUNDER_COMMAND_CENTER_2026-12-02.md`.
- **Visual 1-Page Matchup Guides + Social + Hermes Cron:** Approved `DAL @ SEA` template batched across **all 14 Week 13 NFL games** (`14` exact 1-page PDFs, `14` `1632x2112` Page 1 PNGs, `14` `1200x675` X preview cards, `social_manifest.json`) exported to `C:\Users\Garrett\Downloads\GSE-Week13-Visual-Matchup-Guides\`, scheduled via `gse13visual01` (`15 7 * * 2,4,0`).

---

## Remaining Human-Only Owner Taps

### 1. Today (5 Minutes -- Highest Security & Revenue Impact)
1. **Merge Open Remediation PRs on GitHub:** Specifically merge in order: **PR #1315** -> **PR #1316** (`lockfile` + Python CI deps) -> **PR #1314** (`fix/f7-canonical-model-version-2026-12-01`, halts Neon `v5.3.0` ghost-writer rows) -> **PR #1317** (`fix/vercel-redeploy-same-sha-2026-12-01`) -> **PR #1313** (`feat/mnf-w12-gate-remediation-2026-11-30`).
2. **Optional Cloud Run ML Service Shared Key Lock:** Set a random `GSE_ML_API_KEY` env var on Cloud Run service `gse-ml-service` (`us-central1`) and matching `GSE_ML_API_KEY` in Vercel so external public callers get `HTTP 401` while `apps/web` + `/health` keep working.
3. **Flip Social Publishing Gate ONLY When Ready for Live Posts:** Keep `MUTE_BOT=true` / `DRAFT_ONLY=true` / `MUSE_X_PUBLISH_APPROVED=false` for drafting, or tell Motif/Muse & flip `workers/twitter-bot` env vars when ready to auto-publish Week 13 cards to `@GalaxySportsHQ`.
4. **Reactivate Claude Pro OAuth & Google Chat Save:** Run `claude auth login` in terminal if Hermes DirectSDK expires, and click Save on paused `hermes-chat-events-sub` Chat App page in Google Cloud Console (`hq@galaxysportsedge.com`).

### 2. This Week (Cost Leaks, Disk Space & Startup Credits)
1. **Stop Active Card Leaks & Rotate Keys:** Cancel **Replit** (`$21.32/mo`), follow up on **Experiential Labs** (`$39.00` refund), revoke stale `Orca` node in **Tailscale**, rotate `freepublicapis.com` password, and rotate Neon `summer-brook-99380762` creds after `gitleaks_history_report.json` check.
2. **Optional ~8-12 GB Disk Reclaim (Zero Dirty Code Touched):** Remove `node_modules` inside the 7 clean (`DirtyCount=0`) idle worktrees under `C:\Users\Garrett\Sports-worktrees\` (`dfs-stale-slate-2026-11-28`, `feat-offer-economics`, `og-receipt-fix-2026-11-26`, `takeover-2026-11-30`, `w12-banner-2026-11-29`, `w12-matchups-2026-11-27`, `_ship_aws_bedrock_converse_audit`) to lift `C:` free headroom from ~5.2 GB to ~14+ GB.
3. **Unlock Startup Credits & Growth Telemetry:** Finish paused **Cloudflare for Startups** (`$10,000/yr`) login and set `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `CLOUDFLARE_R2_ENDPOINT`, and `PROOF_EXPORTS`; claim **SaladCloud** (`$1,000-$2,000`); authorize **Google Search Console** (`galaxysportsedge.com`); trigger live pregame odds + Wednesday injury ingest before moving `week13_tnf_kc_lar_game_sheet_2026_12_02.json` off `PASS`.
4. **Claim Third-Party Leaderboard Profiles (Discovery Funnel, Zero Paywall Leaks):** Send outreach / claim `GalaxySportsEdge` handles using `docs/ops/THIRD_PARTY_LEADERBOARD_VERIFICATION_PLAYBOOK_2026-12-02.md` and `C:\Users\Garrett\Downloads\GSE-Week13-Leaderboard-Kit\`, then paste claimed URLs into `NEXT_PUBLIC_VERIFIER_*_URL` Vercel env vars to light up `/record` and `/proof` automatically.

### 3. Hard Non-Dilutive Grant Deadlines (`Beexly/gsi-research`, Clean-Room Track B)
1. **Before Wed, Dec 16, 2026 (`2:00 PM ET`):** Request `ATI AMP` portal access and submit **DOE Fall 2026 SBIR/STTR Phase I** pitch (draft in `Beexly/gsi-research/docs/grants/gsi_funding_sprint_dec2026.md`).
2. **Before Thu, Dec 17, 2026 (`11:59 PM PST`):** Submit **Mozilla Fellowship 2027/2028 Track II Independent LOI** (`$125,000`).
