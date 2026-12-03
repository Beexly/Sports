# GSE & GSI Visual Alignment, Red-Team Scorecard & Credits Blueprint (2026-12-02)

Calm, plain-English master map showing where BOTH companies stand right now, what our hostile Red-Team audit uncovered and fixed, how to extract maximum value from every cloud/AI credit account, and your exact top 3 next moves.

---

## 1. Where You Are Right Now (Zero Limbo Map)

| Track | Currently LIVE to Customers / Reviewers | Built & Ready on Feature Branch | Honest Remaining Blocker |
| :--- | :--- | :--- | :--- |
| **Company 1: GSE (Galaxy Sports Edge)** | Production site serves **Week 12** (`galaxysportsedge.com`), GCP `$1/$25` budgets active, Neon capped `<= 1 CU`, PostHog `$50k` & Sentry `$5k` active, Stripe Checkout live, `43` Week 13 visual guides live in Google Drive (`1bP5ZpuozCIXx7hyle9FWPesesZt8QkwZ`) | Week 13 homepage metadata, `<Week13XrayLab />` on `/matchups`, `<ExternalVerifiersPanel />` on `/record`, Leaderboard Submission Kit (held safely behind `README_START_HERE.txt`), flagged 3-4 flagship social packs (`draft_only=true`) | `Beexly/Sports` `main` has `29` failing CI checks (`CI-ROOT-CAUSE-TASK-2026-12-02.md`), blocking PRs `#1313`-`#1318` & trapping Week 13 web files off-main; TNF `KC @ LA` awaits Wednesday odds + injuries + 5-stage run |
| **Company 2: GSI (Clean-Room Lab)** | `Beexly/gsi-research` clean-room verified (`32/32` pytest pass, `0` cross-contamination hits), interactive verification HTML (`gsi_open_verification_demo.html`), hand-written Emergent Ventures fact sheet, BDB 2027 `10 Hz` Pass-Set Distance & 510-rookie prototype | Mozilla Track II (`$125k`, Dec 17) & DOE Phase I (`$300k`, Dec 16) technical appendices, O'Shaughnessy prep (`$100k`, Jan 1) | `Beexly/gsi-research` and `Beexly/galaxy-math-core` are currently **`PRIVATE`** (404 to reviewers); `pdflatex` not installed locally; DOE Dec 16 requires active small-business `LLC + SAM.gov + UEI + ATI AMP` |

---

## 2. Hostile Red-Team Audit Scorecard (7 Real Cracks Caught Today)

1. **`[FIXED IN CODE / TRACKED]` Live Website vs. Branch Disconnect (`P0`):** Proved live `galaxysportsedge.com` still shows **Week 12** because `Beexly/Sports` `main` has 29 failing CI checks blocking `#1313`-`#1318`. Updated owner queue & Command Center to display exact branch vs. prod truth instead of "merge 5 PRs in 5 min".
2. **`[FIXED IN DOCS]` Private Grant Repo Links & Scope Drift (`P0`):** Scrubbed remaining off-topic module naming inside `doe_sbir_dec16_appendix.tex` -> `UPTE-EDGE`, linked complete `.bib` files, and flagged that `Beexly/gsi-research` & `Beexly/galaxy-math-core` are `PRIVATE` + DOE Dec 16 entity gate (`LLC/SAM/UEI`).
3. **`[FIXED WITH HOLD GUARD]` TNF `KC @ LA` Pre-5-Stage Leaderboard Guard (`P0`):** Added explicit `PRE_5STAGE_SEASON_BASELINE_HOLD_UNTIL_WED_INJURY_AND_ODDS_RUN` status + `README_START_HERE.txt` warning banner so naive season-average scores are held until Wednesday's real 5-stage + snap-by-snap run. Also removed forbidden phrases (`GRIND PACE`, `GROUND & CLOCK CONTROL`).
4. **`[FIXED LIVE]` Matchup Manifest SHA-256 Desync (`P0`):** Synced post-fix `social_manifest.json` (`KC @ LA` PDF hash `b0b7631b...`) cleanly across `Downloads`, `Sports_WT`, `agent-bus` inbox, and Google Drive.
5. **`[FIXED LIVE]` Command Room Overhaul (`P1`):** Replaced the cramped 1999 retro grid with a calm 2026 Studio UI, removed stale completed items (Orca, disk cleanup, Claude login), fixed `stage_social_handoff` self-dirtying git writes, fixed `btnSaveNote` silent wipe, fixed SSE header sync, and eliminated raw JSON dumps in chat.
6. **`[FIXED LIVE]` Social Optimizer Wrong-Day & Duplication Bugs (`P1`):** Fixed `"heading into Sunday"` leaking into Thursday `KC @ LA` and Monday `DAL @ SEA`, fixed `.).` punctuation and duplicated `Surprise Risk:` lines, and focused recommendations on 3-4 flagship games/week.
7. **`[FIXED LIVE]` `agent-bus` Split-Brain Sync (`P1`):** Reconciled `origin/main` commits (`781c98d0`, `ca9088b3`, `c82fc3b6`) with the Command Room branch and documented Motif's `CI-ROOT-CAUSE-TASK-2026-12-02.md` cleanly. (Note: `C:\Users\Garrett\Sports` Nov 11 checkout was untouched per safety rules.)

---

## 3. Complete Cloud, Compute & AI Credits Leverage Table (`$0` Surprise Spend)

| Platform / Program | Current Posture | Highest Bang-for-Buck Use | Critical Rule / Warning |
| :--- | :--- | :--- | :--- |
| **GitHub Copilot (`53` models)** | LIVE (flat sub, `75/day` guard) | Default `$0` backend for JARVIS Command Center & Hydrogen sub-workers | Keep heavy bulk PBP loops local in NumPy/DuckDB |
| **OpenRouter `:free` & OpenCode Free** | LIVE (16 Hermes crons) | Background monitoring, file scans, public schema audits (`$0`) | Public-class data only; never send crown secrets/PII |
| **Claude Pro (`DirectSDK`)** | LIVE (active to `2026-12-28`) | Hard architectural debugging, Stage-5 gate logic, grant rigor | Never burn on health checks, polling, or Emergent Ventures prose |
| **Google AI Ultra (20x) + Stitch** | LIVE (official Google apps) | Deep 2M-ctx cross-repo planning (`Antigravity`) + free daily Stitch store mockups | Never scrape consumer OAuth tokens into scripts |
| **HF Pro (`$9/mo`) + ZeroGPU Spaces** | `isPro=True` (API `403` blocked; `40m/day` ZeroGPU separate) | Host `gsi_open_verification_demo.html` Space publicly for Mozilla Dec 17 | Stay fail-closed on Serverless API `403`; skip `$1/10m` overage |
| **GCP (`galaxysportsedge`)** | `$118.33` credits + `$1/$25` budgets | `gse-ml-service` (`maxScale=2`), 4 Cloud Run jobs, BigQuery Always-Free | Add `GSE_ML_API_KEY` on Cloud Run + Vercel; avoid uncapped Deep Research |
| **AWS (`$199.94`) + Kiro -> Activate** | Partial (needs payment method + `$20-$50` limit) | Claim **Kiro (`$960-$4,800`, closes Dec 31)** FIRST, then **Activate Portfolio** | **NEVER claim Activate before Kiro** (disqualifies Kiro!); keep Bedrock off sandboxes |
| **Tinker (`TINKER_API_KEY` staged)** | Wired (`tinker` SDK optional) | Offload public-dataset LoRA/OCR bursts straight to Drive (`0` GB on `C:`) | **PUBLIC-class datasets only** (never proprietary edges/PII) |
| **PostHog (`$50k`) & Sentry (`$5k`)** | LIVE (10% sample guards) | Funnel drop-off & checkout error alerts across `galaxysportsedge.com` | Keep `0.1` sampling & `/health` exclusions intact |
| **Cloudflare (`$10k/yr`) & SaladCloud (`$1-2k`)** | Login/Submit Pending | Finish Cloudflare 2FA for Workers + R2; SaladCloud GPUs for BDB 2027 | Finish paused browser login / submission |
| **NVIDIA Inception (`#1086418431979798`)** | APPROVED | Referral key for AWS Activate + Datadog; **14 DLI codes left (expire Dec 5)** | Redeem DLI before **Dec 5**; do not start Datadog trial organically |
| **Neon Postgres (`<= 1 CU` capped)** | LIVE (`summer-brook` + `wild-tooth`) | Hot site picks, auth, Stripe checkout, settlement | **Merge PR #1314** ASAP (`kills v5.3.0 ghost writer`) |
| **Urgent Cash Leak Cuts (Dec 3-6)** | URGENT | Cancel **Read AI Pro (Dec 3)**, cancel **Replit (`$21.32/mo`)**, review **Higgsfield (Dec 6)**, chase **Experiential (`$39`)** | Direct monthly cash savings on day 1 |

---

## 4. Calm 3-Step Path Forward (Your Only 3 Moves)

1. **Today (5 min cash/deadline protection):** Cancel **Read AI Pro (before Dec 3)** & **Replit (`$21.32/mo`)**, and check if you want any **NVIDIA DLI courses before Dec 5**.
2. **This Week (Unblock Revenue Site + Credits):** Tell Motif/Claude to run `CI-ROOT-CAUSE-TASK-2026-12-02.md` on `Beexly/Sports` `main` so PRs `#1315 -> #1316 -> #1314 -> #1317 -> #1313 -> Week 13 Web` go LIVE on `galaxysportsedge.com`; finish the paused **Cloudflare `$10k`** 2FA tab; add AWS payment method + claim **Kiro before Dec 31** (then Activate).
3. **Grant Focus Before Dec 17 (Zero Overwhelm):** Write **Emergent Ventures** (`<1,500` words) in your own voice using `Emergent_Ventures_Fact_Sheet_For_Garrett.md`, publish `gsi_open_verification_demo.html` publicly on **Hugging Face Spaces / GitHub Pages**, and submit **Mozilla Track II (`$125k`, Dec 17)**. Only submit **DOE Dec 16** if an active `LLC + SAM.gov + UEI + ATI AMP` account already exists.
