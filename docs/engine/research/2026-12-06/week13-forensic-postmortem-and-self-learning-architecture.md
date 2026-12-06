# Week 13 Forensic Postmortem & Closed-Loop Self-Learning Blueprint (2026-12-06)

## 1. Forensic Root Causes (Verified Pre-Kickoff Dec 6, 2026)

1. **Stale Week 10 Local Parquets Without Live Prior-Week Overlay (`R1_STALE_DATA`):**
   - `data/nflverse/stats_player_week_2026.parquet`, `pbp_2026_w1_w10.parquet`, and `snap_counts_2026.parquet` all ended at Week 10.
   - Because Weeks 11-12 were absent, the pipeline missed `Samaje Perine` out-carrying `Chase Brown` (`14-12` for `64 vs 27 yds` in Week 12 after Brown's `6 car / 6 yds` in Week 11) and used flat unweighted season averages.
2. **Drake Maye Out / Backup QB EPA Inheritance (`R6`):**
   - Although Stage 1 correctly identified `Drake Maye` as `Out` (`proj=0.0`) and `Tommy DeVito` as `NE` QB1, Stage 2 (`run_week13_gameday_all_hands_5stage.py`) penalized OL/skill outs without any starting-QB swap EPA haircut. `DeVito` inherited `Maye`'s Weeks 1-9 efficiency prior.
3. **Zero-Volume Backup RB Truthiness Bug (`R3 / R4`):**
   - `float(lg.get("rush_yds") or 20.0)` evaluated `0.0` as falsy, assigning `0`-carry RB2s (`Evan Hull`, `5%` snap) a weight of `20.0` (~27% of team rush volume) and generating artificial `+9%` prop edges.
4. **Silent Weather Fallback & Uncalibrated Gust/Rain Ignoring (`R2`):**
   - `_fetch_open_meteo_weather` caught exceptions silently and emitted `54.0F / 7.0 mph` with `precip_pct = 0.0` across outdoor venues, while Stage 2 only penalized sustained wind `> 12 mph`. Real kickoff weather had heavy rain (`JAX@CHI` 95%, `HOU@PIT` 86% 0.30 in/hr), storms (`WAS@TEN`), `35F` snow (`MIA@DEN`), and `31.8 mph` gusts (`CIN@CLE`). `PHI@ARI` also drifted between indoor and outdoor across files.
5. **Automation Gaps (Why Things Were Not Auto-Running):**
   - Nine core workflows in `.github/workflows/` (`gse-connected-5stage-gameday-orchestrator.yml`, `gse-nightly-self-learning.yml`, etc.) were commented out on `2026-11-23` citing private-repo `3,000`-minute billing limits, even though `Beexly/Sports` is currently public (`private: false`, free standard runners) -- meaning paid artifacts committed to `data/engine/` are also publicly readable before kickoff.
   - Three Windows Scheduled Tasks (`GSE-Foundry-ShardA-4to7-Worker`, `GSE-Master-Connector-Control-Plane`, `GSE-SiteWide-Autonomous-Fabric`) pointed to an abandoned Nov 21 worktree (`C:\Users\Garrett\Sports-worktrees\overnight-goal-2026-11-21`).

---

## 2. Hard-Coded Fixes Shipped in PR #1382 (Verification & Guardrails)

- Added `intelligence/guardrails/empirical_football_reality_gate.py` implementing Gates R1-R7:
  - **R1:** Fails loud if local parquet lags `current_week - 1` without a live ESPN overlay (`EmpiricalRealityGateError`).
  - **R2:** Canonical 32-stadium roof/coordinate table (`CANONICAL_NFL_STADIUM_ROOFS`), fail-loud weather integrity check blocking `blueprint_fallback` / collapsed `(54F, 7mph)` placeholders, real Open-Meteo rain/gust/snow log-odds penalties, and automatic blocking of passing/kicking/1Q `OVER` bets in severe weather.
  - **R3 & R4:** Removes Python `0.0 or fallback` inflation; scales zero-volume backups strictly by snap share (`<= 1.0` when `snap <= 10%`) and blocks `OVER` props when `RB snap < 30%` or `WR/TE snap < 42%`.
  - **R5:** Detects backfield committees (`detect_backfield_committee`) when RB2 approaches or exceeds RB1 carries over L2.
  - **R6:** Applies explicit EPA haircut (`compute_qb_swap_epa_haircut`) when an active QB has thrown `< 50%` of team season attempts.
  - **R7:** Enforces `max_ticket_exposure = 1` across multi-app boost portfolios (`assert_zero_overlap_tickets`).
- Added reusable `scripts/ops/live_sharp_pickem_scanner.py` querying open `Underdog v2` (`1.0x` lines) against `Pinnacle Arcadia` (`leagues/889` NFL and `leagues/487` NBA) with variance-aware calibrated probabilities instead of naive line-gap ratios.
- Fixed `all_aliases` `NameError` in `intelligence/data_sources/live_360_market_board.py:408`, fixed `joint_sgp_tail_probability` key mapping (`joint_prob` / `correlation_multiplier`), and reconciled `current-sealed-slate.json` header counts (`21 = 0 + 3 + 18`).

---

## 3. Target Weekly Self-Learning & Automation Cadence

- **Nightly (`02:30 AM CT`, post-Neon sleep window recovery):** Auto-grade every settled NFL/NBA pick, log CLV delta (`model_p - devig_close_p`), Brier score, and ECE; stage updates in `data/mind_staging/` only when `evaluate_three_leg_promotion_gate` passes Brier, CLV/ROI, and IQR bounds.
- **Tuesday (`10:00 AM CT`):** Pull updated nflverse / ESPN prior-week parquets + L4 rolling gamelogs so week-over-week backfield shifts (like `Perine` vs `Brown`) are reflected immediately.
- **Wednesday-Friday (`04:00 PM CT`):** Refresh practice/IR/QB-depth deltas and store R6 QB-swap adjustments.
- **Saturday (`09:00 PM CT`):** Code, deploy, and owner-allowlist freeze. No last-hour git worktree churn on Sunday morning.
- **Sunday (`09:00 AM CT` & `10:35 AM CT` & `Halftime`):** Run 5-stage simulation + R1-R7 Empirical Reality Gates + `live_sharp_pickem_scanner.py` + `157399`/`157298` DFS portfolio; publish member card to private member storage (Neon/R2) instead of public git commits.

---

## 4. Infrastructure Decision Matrix: 24/7 VM vs GitHub Actions

| Option | Monthly Cost | Specs & Reliability | Best Fit When |
|---|---:|---|---|
| **GitHub Actions (repo stays PUBLIC)** | **`$0`** | Unlimited standard Linux minutes, zero VM ops | Fastest right now -- *requires moving member cards out of public git commits to private Neon/R2 storage first.* |
| **Hetzner Cloud CX23 (x86 VPS)** | **`~$6/mo`** | `2 vCPU / 4 GB RAM / 40 GB NVMe`, systemd timers + cron | **Best overall if you make `Beexly/Sports` private** (eliminates GitHub 3,000-min cap + runs 24/7 NFL/NBA live scanners & graders). |
| **Oracle Cloud Always Free ARM** | **`$0`** | Up to `4 Ampere vCPU / 24 GB RAM` | Free 24/7 VPS if free-tier ARM capacity is available in your home region. |
| **Railway 24/7 Worker** | **`$5-$10+/mo`** | Metered CPU/RAM PaaS | Only useful if unifying alongside an HTTP service; worse cost/predictability than fixed-price VPS for cron jobs. |
