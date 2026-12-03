# GSE & GSI Visual Alignment, Red-Team Scorecard & Credits Blueprint (2026-12-02)

Calm, plain-English master map showing where BOTH companies stand right now, what our hostile Red-Team audit uncovered and fixed, how to extract maximum value from every cloud/AI credit account, and your exact top 3 next moves.

---

## 1. Where You Are Right Now (Zero Limbo Map)

| Track | Currently LIVE to Customers / Reviewers | Built & Ready on Feature Branch | Honest Remaining Blocker |
| :--- | :--- | :--- | :--- |
| **Company 1: GSE (Galaxy Sports Edge)** | Website (`galaxysportsedge.com`) serves **Week 12**; **PostHog `$50k`** (dashboard/cohorts/alerts/weekly digest/replay live, 97% CTA drop-off & `/fantasy/dfs` + `/picks` identified); Google Business Profile verifying; **HERMES Chat saved**; Week 13 guides + content pack on Drive; GCP **`$0` net** (no big VMs, mystery project unbilled, `evilginx` VM+disk deleted); Stripe & Neon `<= 1 CU` live | **Week 13** metadata, **GA4 (`G-X3K91S6GFJ`) + PostHog `1.455.2` + money events + `/packages` nav & sticky-page CTAs** (verified by Motif on branch), `<Week13XrayLab />`, `<ExternalVerifiersPanel />`, Leaderboard Kit (held cleanly), social drafts (`draft_only=true`) | `Beexly/Sports` `main` CI merge + Vercel `NEXT_PUBLIC_GA_MEASUREMENT_ID`; **verify AWS alert emails** (`$50` limit removed); check **`signal.origin`** for Cloudflare DNS; pick **Option A/B** calm PDF redesign + Thursday cadence; Wed run before unmuting |
| **Company 2: GSI (Clean-Room Lab)** | **IRS EIN issued**; **Texas Comptroller entity record pulled**; **GSI Open Verification Demo LIVE on Hugging Face** (Mozilla Dec 17 blocker cleared!); **`SAM.gov` SUBMITTED (validation pending)**; `Beexly/gsi-research` clean-room verified (`32/32` pytest pass, `0` leaks); Emergent Ventures fact sheet + BDB 2027 `10 Hz` Pass-Set Distance prototype | **DOE Phase I (`$300k-$306.5k`, Dec 16)** (`SUBMITTED / VALIDATING`), **Mozilla Track II (`$125k`, Dec 17)** (demo LIVE on HF!), **O'Shaughnessy (`$100k`, Jan 1)** prep | Remaining `SAM.gov` steps + **Grants.gov** locked until SAM validation clears -> **ATI AMP portal** (DOE); **`$1` certified formation copy (Friday)**; hand-write Emergent Ventures (`<1,500` words) |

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
| **HF Pro (`$9/mo`) + ZeroGPU Spaces** | `isPro=True` (**GSI Demo LIVE on HF Spaces**) | **Mozilla Dec 17 public-demo blocker CLEARED** -- GSI Open Verification Demo is live on Hugging Face Spaces | Stay fail-closed on Serverless API `403`; skip `$1/10m` overage |
| **GCP (`galaxysportsedge`)** | **`$0` Net Everywhere** + `$118.33` Credits | `gse-ml-service` (`maxScale=2`), 4 Cloud Run jobs, BigQuery; **November Foundry scare closed** (`0` big VMs), **mystery project has no billing attached**, **`evilginx` VM + disk deleted** | Add `GSE_ML_API_KEY` on Cloud Run + Vercel; avoid uncapped Deep Research |
| **AWS (`$199.85` Credits, Exp `Nov 11, 2027`)** | **`$0` Net / `$50` CAP REMOVED** | `$0` net billed, zero Bedrock usage, all 3 org accounts mapped, locked-out account standalone, credits valid to **Nov 11, 2027** | **ACTION: Advanced features deleted `$50` spend limit; only alert-only budgets remain with unverified emails -- verify them now** |
| **Tinker (`TINKER_API_KEY` staged)** | Wired (`tinker` SDK optional) | Offload public-dataset LoRA/OCR bursts straight to Drive (`0` GB on `C:`) | **PUBLIC-class datasets only** (never proprietary edges/PII) |
| **PostHog (`$50k`), GA4 & Sentry (`$5k`)** | PostHog LIVE + **GA4/CTA Fixes Verified on Branch** | Dashboard, cohorts, alerts, digest & AI funnel insights live; GA4 (`G-X3K91S6GFJ`) + `posthog-js` `1.455.2` + `/packages` CTAs verified on branch | Flips live on branch merge + Vercel GA4 ID entry; invite `hq@` to PostHog org for alerts |
| **Cloudflare (`$10k/yr`) & SaladCloud (`$1-2k`)** | Submitted (Auto-Check Dec 4) / **DNS Clue** | Replies auto-checked Dec 4 (Workers/R2 & BDB 2027 GPUs). `galaxysportsedge.com` DNS is on Cloudflare outside the 3 checked accounts -> check **`signal.origin`** | Credits need zero action today; check **`signal.origin`** login for the DNS zone |
| **NVIDIA Inception (`#1086418431979798`)** | DLI Done Except 1 Support Case | DLI courses complete except 1 ticket; open NVIDIA case auto-checks Dec 4 | Zero action today |
| **Neon Postgres (`<= 1 CU` capped)** | LIVE (`summer-brook` + `wild-tooth`) | Hot site picks, auth, Stripe checkout, settlement | Fleet CI unblocking **PR #1314** (`kills v5.3.0 ghost writer`) |
| **Anthropic Update & Card Status** | **Dec 5 Send** / **Replit & Read AI Cleared** | Send Anthropic update Dec 5 once your edits are in; Replit canceled & Read AI drops to free Dec 3 | Zero card action needed |

---

## 4. Calm 3-Step Path Forward (Reconciled Dec 2 Closeout)

1. **Verify AWS Budget Alert Emails (30-Second Safety Check):** AWS confirmed `$0` net billed and `$199.85` credits valid to **Nov 11, 2027**, but enabling advanced features **deleted your `$50` auto-pause spend limit**. Only alert-only budgets remain with unverified emails -- click to verify them so alerts actually deliver.
2. **Check `signal.origin` for Cloudflare DNS + Enter Vercel GA4 ID on Merge (+ `hq@` in PostHog):** Your domain's Cloudflare zone isn't in the 3 checked accounts -- check **`signal.origin`**. Invite `hq@galaxysportsedge.com` to the PostHog org, and enter `G-X3K91S6GFJ` in Vercel once the branch PR merges.
3. **Pick `Option A` (Calm 2-Page Spread) or `Option B` (1-Page Glance Card) for PDFs + Remaining Owner Taps:** Choose your calm Week 13 PDF redesign for Thursday `KC @ LA` first; deliver Dec 5 Anthropic edits; pause extensions 1 min on `admin.google.com`; grab your **`$1` certified copy Friday** once `SAM.gov` finishes validating (unlocks **Grants.gov** + **ATI AMP**); and hand-write Emergent Ventures (`<1,500` words). *(GSI Hugging Face demo, GCP cleanup, and `evilginx` deletion are all DONE.)*
