# GSE & GSI Visual Alignment, Red-Team Scorecard & Credits Blueprint (2026-12-02)

Calm, plain-English master map showing where BOTH companies stand right now, what our hostile Red-Team audit uncovered and fixed, how to extract maximum value from every cloud/AI credit account, and your exact top 3 next moves.

---

## 1. Where You Are Right Now (Zero Limbo Map)

| Track | Currently LIVE to Customers / Reviewers | Built & Ready on Feature Branch | Honest Remaining Blocker |
| :--- | :--- | :--- | :--- |
| **Company 1: GSE (Galaxy Sports Edge)** | Website (`galaxysportsedge.com`) currently serves **Week 12**; Google Business Profile finished (awaiting verification); Drive **5:32 PM Week 13 guides** + **5:54 PM content pack** verified live; GCP `$1/$25`, Neon `<= 1 CU`, PostHog `$50k`, Sentry `$5k`, Stripe live | **Week 13** homepage metadata, `<Week13XrayLab />` on `/matchups`, `<ExternalVerifiersPanel />` on `/record`, Leaderboard Kit (held safely behind `README_START_HERE.txt`), 3-4 flagship social drafts (`draft_only=true`) | `Beexly/Sports` `main` CI fixes actively with fleet; Thursday `KC @ LA` card pulls straight from Drive once you set cadence; Wednesday injuries/odds + 5-stage run before unmuting plays |
| **Company 2: GSI (Clean-Room Lab)** | **IRS EIN issued**; `SAM.gov` entity registration active (paused at `Login.gov`); `Beexly/gsi-research` clean-room verified (`32/32` pytest pass, `0` leaks); `gsi_open_verification_demo.html` + hand-written Emergent Ventures fact sheet + BDB 2027 `10 Hz` Pass-Set Distance prototype | **DOE Phase I (`$300k-$306.5k`, Dec 16)** (`GO / IN MOTION`), **Mozilla Track II (`$125k`, Dec 17)** appendix, **O'Shaughnessy (`$100k`, Jan 1)** prep | Finish `Login.gov` ID check -> `SAM.gov` completion -> **ATI AMP portal** (DOE); host `gsi_open_verification_demo.html` publicly on HF Spaces / GitHub Pages (repos still `PRIVATE`) |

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
| **AWS (`$199.94`) + Kiro Decision** | Auto-Check Dec 4 (no card needed) | Activate filed/rejected today so Kiro trap never sprang; Kiro decision auto-checks Dec 4 | Zero action needed today |
| **Tinker (`TINKER_API_KEY` staged)** | Wired (`tinker` SDK optional) | Offload public-dataset LoRA/OCR bursts straight to Drive (`0` GB on `C:`) | **PUBLIC-class datasets only** (never proprietary edges/PII) |
| **PostHog (`$50k`) & Sentry (`$5k`)** | LIVE (10% sample guards) | Funnel drop-off & checkout error alerts across `galaxysportsedge.com` | Keep `0.1` sampling & `/health` exclusions intact |
| **Cloudflare (`$10k/yr`) & SaladCloud (`$1-2k`)** | Submitted Today (Auto-Check Dec 4) | Replies auto-checked Dec 4 (unlocks Workers, R2 `PROOF_EXPORTS`, and BDB 2027 GPUs) | Already submitted; wait for Dec 4 check |
| **NVIDIA Inception (`#1086418431979798`)** | DLI Done Except 1 Support Case | DLI courses complete except 1 ticket; open NVIDIA case auto-checks Dec 4 | Zero action today |
| **Neon Postgres (`<= 1 CU` capped)** | LIVE (`summer-brook` + `wild-tooth`) | Hot site picks, auth, Stripe checkout, settlement | Fleet CI unblocking **PR #1314** (`kills v5.3.0 ghost writer`) |
| **Anthropic Update & Card Status** | **Dec 5 Send** / **Replit & Read AI Cleared** | Send Anthropic update Dec 5 once your edits are in; Replit canceled & Read AI drops to free Dec 3 | Zero card action needed |

---

## 4. Calm 3-Step Path Forward (Reconciled Open Queue)

1. **Create `Login.gov` Password + ID Check for `SAM.gov`:** IRS EIN is issued and `SAM.gov` is waiting at `Login.gov`. Once your ID check clears, entity registration finishes automatically and unlocks the **ATI AMP portal** for DOE Dec 16 (`$300k-$306.5k`).
2. **Host Open Demo Before Dec 17 + Anthropic Edits Before Dec 5:** Put `gsi_open_verification_demo.html` on a public **Hugging Face Space** / GitHub Pages (repos currently `PRIVATE`), deliver your **Anthropic edits before Dec 5**, and hand-write **Emergent Ventures (`<1,500` words)** in your own voice.
3. **Two Quick 1-Minute Taps When Ready:** Pause browser extensions on `admin.google.com` for 1 minute to run the Workspace admin audit, and set your Thursday `KC @ LA` social cadence from the verified Drive pack. *(Dec 4 auto-checks handle Kiro, NVIDIA, Cloudflare & SaladCloud; Google Business Profile & fleet PR CI fixes are already in motion.)*
