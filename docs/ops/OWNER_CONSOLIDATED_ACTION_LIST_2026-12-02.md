# Consolidated Owner Action List (2026-12-02)

Pure human-only actions remaining after our 2026-12-02 autonomous FinOps hardening, Command Room build, and fleet verification. Everything buildable or automatable via CLI/repos/Hermes was executed and verified below.

---

## Completed Autonomously Today (Zero Owner Action Needed)
- **Live `JARVIS x OBSIDIAN MIND` Dual-Wing Command Room (`http://127.0.0.1:8787`):** Built and launched real-time animated pixel-art 8-captain command floor separating GSE Ops Wing from clean-room GSI Research Wing, with real tool calling (`gpt-4.1`, `claude-sonnet-5.5`, `gemini-4-hydrogen`, Vertex `$10` cap), Obsidian Markdown vault (`~/.agent-bus-state/jarvis_vault/`), SSE live stream, and 1-click desktop launcher `C:\Users\Garrett\Downloads\Launch_GSE_Jarvis_Command_Room.bat`.
- **GCP, Neon & Paid Subscriptions Hardened Live:** Created `$25/mo` GCP hard budget alert (`52db073c-40b5-4ea5-8823-3d34cfc60c50`) alongside existing `$1/mo` guard (`e34ca799`); verified `gse-ml-service` `maxScale=2`/`1vCPU`/`1Gi`, all 4 Cloud Run jobs `EXECUTION_SUCCEEDED`, `0` GKE/`Vertex AI`/`Cloud SQL`; added fail-closed optional `GSE_ML_API_KEY` auth middleware in `gse-ml-service/app/main.py`; capped `wild-tooth-31983487` (`sports-db`) to `0.25-1 CU` matching `summer-brook-99380762`; verified GitHub Copilot (`53` models HTTP 200) and HF Pro (`isPro=True`, fail-closed `$0` overage) in `hf_pro_and_copilot_router.py`.
- **Automated FinOps Sentinel, Hermes Repairs & Vitest Drift Fix:** Repaired stale `overnight-goal` paths across `jobs.json` (`16` enabled jobs), registered daily `$0-LLM` sentinel cron `gsecostguard01` (`0 8 * * *`, live `all_ok=True`), fixed transient retry handling in `gse_auto_pregame.py`, fixed `public-picks-enabled-readers.t21.spec.ts` line shift (`5/5 PASS`), and wrote unified guide `docs/ops/GSE_FOUNDER_COMMAND_CENTER_2026-12-02.md`.
- **Visual 1-Page Matchup Guides + Social + Hermes Cron:** Approved `DAL @ SEA` template batched across **all 14 Week 13 NFL games** (`14` exact 1-page PDFs, `14` `1632x2112` Page 1 PNGs, `14` `1200x675` X preview cards, `social_manifest.json`) exported to `C:\Users\Garrett\Downloads\GSE-Week13-Visual-Matchup-Guides\`, scheduled via `gse13visual01` (`15 7 * * 2,4,0`).

---

## Remaining Human-Only Owner Taps (Verified Unblocked 2026-12-02 Evening)

### 1. Immediate Decisions & Urgent Cutoffs (Dec 3-6)
1. **Cancel Expiring Card Drains & Check DLI Codes (Dec 3-6):** Cancel Read AI Pro before Dec 3 renewal, cancel Replit (`$21.32/mo`), chase Experiential Labs (`$39.00` refund), review Higgsfield Plus before Dec 6, and check remaining 14 NVIDIA DLI codes (Org ID `1086418431979798`, expire Dec 5).
2. **Unblock Live Website (`galaxysportsedge.com` Still Shows Week 12):** Ask Motif/Claude to run `CI-ROOT-CAUSE-TASK-2026-12-02.md` on `Beexly/Sports` `main` (29 failing checks blocking `#1313`-`#1318` and Week 13 web files), then merge `#1315 -> #1316 -> #1314 (stops Neon ghost rows) -> #1317 -> #1313 -> Week 13 Web`.
3. **Hold Prediction Tracker Emails Until Wednesday Sim Completes:** Keep `GSE-Week13-Leaderboard-Kit` on hold (`README_START_HERE.txt`) until Wednesday injury reports, live odds & 5-stage simulation complete, then email CSV/TXT and set `NEXT_PUBLIC_VERIFIER_*_URL` handles.
4. **Keep Social Gate Locked Until Reviewed & Post Top 3-4 Matchups Only:** Keep `MUTE_BOT=true` / `DRAFT_ONLY=true` / `MUSE_X_PUBLISH_APPROVED=false` until ready, focusing only on `KC @ LA`, `HOU @ PIT`, `DAL @ SEA` + top Sunday chaos game linking `/matchups` -> `/packages`.

### 2. Cloud, Credits & Security Taps (Do NOT Trigger AWS Order Trap)
1. **AWS `$199.94` + Kiro (`$960-$4,800`, Closes Dec 31) -> Activate:** Add payment method to `hq@` AWS (`034220092205`) with `$20-$50` budget cap -> apply **Kiro Startup Credits FIRST before Dec 31** -> ONLY AFTER Kiro applies, apply AWS Activate Portfolio via NVIDIA Inception (`Activate` first disqualifies Kiro).
2. **Finish Paused Startup Credit Logins (`$11,000+` Pool):** Complete paused Cloudflare for Startups (`$10,000/yr`) 2FA login (unlocks R2 `PROOF_EXPORTS` + Workers) and submit SaladCloud (`$1,000-$2,000` GPU credits) for Big Data Bowl `10 Hz` bursts.
3. **Cloud Run Key Lock & Account Security Hygiene:** Set shared `GSE_ML_API_KEY` on Cloud Run `gse-ml-service` + Vercel, rotate `freepublicapis.com` password + `summer-brook-99380762` creds after gitleaks check, click Save on `hermes-chat-events-sub` (`hq@`), and track Google for Startups (`Case #00318218`).

### 3. Clean-Room Track B Grants & Contests (`Beexly/gsi-research` Separate Repo)
1. **Fix Private GitHub Repo `404` Links Before Dec 17:** `Beexly/gsi-research` and `Beexly/galaxy-math-core` are currently **`PRIVATE`**. Deploy `Beexly/gsi-research/docs/grants/gsi_open_verification_demo.html` to a public Hugging Face Space (free on Pro) or GitHub Pages before submitting Mozilla Track II.
2. **Mozilla Track II (`$125,000`, Dec 17) & Emergent Ventures (`$10k-$50k+`, Rolling):** Zero corporate entity needed -- submit Mozilla LOI with public demo link, and write Emergent Ventures `<1,500` words **100% by hand** from `Emergent_Ventures_Fact_Sheet_For_Garrett.md`.
3. **DOE SBIR (`$300k-$306.5k`, Dec 16) Entity Gate:** Requires active `LLC/Corp` + `SAM.gov` / `UEI` + `ATI AMP` portal access + Fall 2026 topic ID; if not already active this week, **SKIP DOE Dec 16 cleanly** and focus on Mozilla Dec 17 + O'Shaughnessy (`Jan 1`) + BDB 2027 (`Jan 6`).

*(Completed earlier today and removed from open blockers: Tailscale `Orca` node already gone; `Claude Pro` active through Dec 28; `7.67 GB` reclaimed on `C:`; `43` Week 13 visual guides uploaded to Google Drive.)*
