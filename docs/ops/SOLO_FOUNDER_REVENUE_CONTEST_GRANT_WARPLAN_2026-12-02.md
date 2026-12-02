# Solo Founder 30-Day Revenue, Contest & Grant Warplan (2026-12-02)

Goal: Convert Galaxy Sports Edge (GSE) and Track B Clean-Room Research (`Beexly/gsi-research`) into immediate cashflow, public analyst distribution, non-dilutive grant capital, and competition prize opportunities on a one-person laptop budget.

---

## 1. Honest Red-Team Reality Check (Stop vs. Ship)

### STOP Doing Immediately
- **Freeze internal tooling UIs:** Do not spend another hour polishing local internal dashboards (`jarvis_command_room` pixel sprites/CSS). Every unshipped UI hour steals time from customer checkout, outreach, and Dec 16-17 grants.
- **Keep `$0` marginal spend:** Continue blocking metered cloud GPU/API overflow; run math vectorized locally and use existing free tiers / flat subscriptions only.

### Fixed & Upgraded Today
- **Stale Week 12 Homepage Fixed:** Updated `apps/web/app/page.tsx` metadata from Week 12 to active Week 13 NFL Board (`TNF KC @ LA`, Sunday 12 games, `SNF HOU @ PIT`, `MNF DAL @ SEA`) and added a direct front-door route to `/matchups`.
- **Interactive Viral Public Edge Lab (`/matchups`):** Shipped `<Week13XrayLab />` exposing 14-game public scouting previews (Team Grades vs `50` NFL Avg, Chaos / Early-Cashout Score, Sharpest Run-Defense Gap Mismatch, Turnover Luck Gap, Final-2-Min Coach Clock IQ, plus 1-click Copy X Scouting Card) with direct CTAs to `/packages` and `/record` and zero paid pick leaks.
- **Vegas-Grade Leaderboard Exporter:** Upgraded `generate_leaderboard_submission_packet.py` so `prediction_tracker_week13.csv` and `.txt` export true projected scores, home point spreads, and totals derived from quarter-by-quarter scoring & crowd adjustments alongside composite ratings.

---

## 2. Priority 1: Immediate Revenue & Viral Analysts (Days 1-7)

1. **Merge Open PRs & Go Live on `galaxysportsedge.com` (`main`):**
   - Merge PR #1315 -> #1316 -> #1314 -> #1317 -> #1313 -> current `feat/antigravity-overnight-deep-extraction-2026-12-02` branch so visitors landing on `galaxysportsedge.com` immediately see Week 13 + `/matchups` Matchup X-Ray + `/record` third-party verifier panel.
2. **Send Leaderboard Onboarding Emails (10 Minutes):**
   - Use `docs/ops/THIRD_PARTY_LEADERBOARD_VERIFICATION_PLAYBOOK_2026-12-02.md` + `C:\Users\Garrett\Downloads\GSE-Week13-Leaderboard-Kit\prediction_tracker_week13.csv` & `.txt` to register `Galaxy Sports Edge` on **The Prediction Tracker** (`thepredictiontracker.com`) and **NFL Pickwatch** (`nflpickwatch.com`), and claim `GalaxySportsEdge` on **Cappers Monitor**, **Covers**, **Betstamp** (free showcase only), and **Action Network** (free showcase only).
3. **Flip Social Drafts Live & Tag Deep Analysts:**
   - Unmute social publishing when ready (`MUTE_BOT=false`, `DRAFT_ONLY=false` in `workers/twitter-bot`) and post concise 1-edge visual cards (Chaos/Cashout score, Run-Gap mismatch `#2 vs #31`, Turnover Luck Gap) linking directly to `https://www.galaxysportsedge.com/matchups` -> `/packages` (`$39` Credit-Back Sunday Slate & `$149` Rest-of-Season Pass).
   - Engage sharp public analysts cleanly with verifiable data receipts nobody else surfaces cleanly (quarter scoring pace + weakest run gap + turnover-worthy throws vs actual INTs).

---

## 3. Priority 2: Non-Dilutive Grants & Research Capital (Days 2-35)

Full scientific details for Track B safety/embedded verification live strictly inside clean-room repo `Beexly/gsi-research/docs/grants/` (`clean_room_guard` = `0` cross-contamination hits):

| Deadline | Days Left (from Dec 2) | Program | Capital / Prize | Immediate Action |
| :--- | :--- | :--- | :--- | :--- |
| **Rolling** | Open Now | **Emergent Ventures** (`mercatus.org/emergent-ventures`) | `$10,000-$50,000+` | No company needed. Submit `<1,500`-word individual moonshot proposal. **Garrett MUST write 100% by hand** (Mercatus runs AI detectors and disqualifies AI prose). |
| **Dec 16, 2026** | `14d` (`CRITICAL`) | **DOE Fall 2026 SBIR/STTR Phase I** | `$300,000` (`$306,500` w/ TABA) | Request ATI AMP portal access IMMEDIATELY. Updated `doe_sbir_dec16_appendix.tex` focuses cleanly on deterministic `264`-byte C99 safety & grid/structural wave surrogates (ARM Cortex-R/M7 / TI C2000) with zero sports scope creep. |
| **Dec 17, 2026** | `15d` (`CRITICAL`) | **Mozilla Fellowship Track II Independent** | `$125,000` | Submit LOI at `mozillafoundation.tfaforms.net/w/fellowshipsLOI` highlighting open conformal & zero-peek verification tooling (`galaxy-math-core`). |
| **Jan 1 - Apr 30, 2027** | Opens `30d` | **O'Shaughnessy Ventures Fellowships** | `$100k` (x10) / `$10k+` (x20) | Rolling solo-builder fellowships starting Jan 1, 2027. Prepare 1-page open demo link ahead of New Year opening. |
| **Jan 5, 2027** | `34d` (`SOON`) | **Federal R&D Track B Cycle I** (`Beexly/gsi-research`) | `$300,000+` Phase I | Verify SAM.gov, SBA Company Registry, and portal prerequisites cleanly ahead of holiday freeze. |
| **Rolling -> Mar 4, 2027** | `92d` | **NSF SBIR/STTR Project Pitch** | `$275,000+` Phase I | Submit short Project Pitch for deterministic embedded math & uncertainty verification. |

---

## 4. Priority 3: High-Visibility Cash Contests (`GO` vs `HARD SKIP`) & Free Research Connectors

### Ruthless Verdict: Where We Compete vs. What We Skip
| Contest / Event | Verdict | Pool / Deadline | Why |
| :--- | :---: | :--- | :--- |
| **NFL Big Data Bowl 2027 (`Kaggle`)** | **GO** | `$100k` / **Jan 6, 2027** | Direct synergy with our proprietary Pass-Set Distance & 10 Hz kinematics prototype (`scripts/ops/bdb2027_pass_set_distance_prototype.py`); top finalist stage at NFL Scouting Combine drives instant GSE & GSI credibility. |
| **Metaculus AI Forecasting Benchmark** | **DEFER / <=2h Cap** | `$50k/qtr` / Rolling | Worth entering ONLY as a lightweight calibrated wrapper (`<=2` hours). Do not burn bespoke engineering weeks. |
| **Google Physical-Engineering Last Exam (`Kaggle`)** | **HARD SKIP** | `$400k` | Dominated by funded frontier AI labs; zero direct carryover to GSE revenue or Dec 16-17 grants. |
| **Santa 2026 & Name That LLM (`Kaggle`)** | **HARD SKIP** | `$50k` | NP-hard C++ combinatorial / NLP Grandmaster grind with zero GSE/GSI product overlap. Skip 100%. |

### Proprietary Pass-Set Distance & Pocket-Hold Efficiency (`PSDE`)
- Not an existing standardized public NFL/NGS or PFF stat: official trackers measure Time to Throw, Pressure Rate, and Separation, whereas our **Frechet Pass-Set Curve Similarity (`EQ-B8-08`) + Depth Attainment (`>=1.10 yds`) + Pocket Anchor Efficiency (`1 - depth_conceded / 3.80 yds`) + 10 Hz Edge Arc Length** measures how cleanly a tackle holds his arc and protects pocket radius.
- Built today in pure stdlib Python at `scripts/ops/bdb2027_pass_set_distance_prototype.py` (`3/3` unit tests) for both NFL Big Data Bowl 2027 (`10 Hz` Combine-to-field) and future viral NFL analyst breakdowns.

### New Research & Code Connectors Beyond OpenAlex / Kaggle / arXiv
- **alphaXiv MCP (`https://api.alphaxiv.org/mcp/v1`):** Direct full-text paper search, PDF table querying, and paper-to-GitHub repository inspection (`claude mcp add --transport http alphaxiv https://api.alphaxiv.org/mcp/v1`).
- **Automated Zero-Cost Scout (`agent-bus/scripts/frontier_opportunity_scout.py`):** Pulls live **HuggingFace Daily Papers**, **arXiv -> alphaXiv**, **OpenAlex**, and **GitHub Trending** sports/ML repos directly into `C:\Users\Garrett\Downloads\GSE-GSI-Frontier-Opportunities-2026-12-02.md`.
- Also bookmark **OpenReview**, **Semantic Scholar API**, and **CrunchDAO** (`crunchdao.com` legal quantitative skill tournaments).

---

## 5. Immediate Burn Cuts & Laptop Disk Recovery (~30 Minutes)
1. **Cut Direct Cash Drain:** Cancel Replit (`$21.32/mo`), recover `$39.00` Experiential Labs refund, rotate `freepublicapis.com` & DB keys.
2. **Claim Already-Eligible Infrastructure Credits:** Finish paused **Cloudflare for Startups (`$10,000/yr`)** login and **SaladCloud (`$1,000-$2,000` GPU credits)**.
3. **Free `~10-14 GB` Safely on `C:`:** Remove `node_modules` only inside the 7 clean (`DirtyCount=0`) idle worktrees under `C:\Users\Garrett\Sports-worktrees\`.
