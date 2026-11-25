# AGENTS.md — Galaxy Sports Edge (GSE) Sovereign Operating Contract

Auto-loaded by Gemini, Codex, Grok, and Claude Code (`@AGENTS.md` in `CLAUDE.md`).
Full historical session logs (pre-2026-11-23) are archived in `docs/archive/AGENTS_HISTORY_2026_11.md`.

---

## 1. Repository & Bucket Map

- **Docs filing law:** New research goes strictly into dated bucket inboxes (`<bucket>/research/<YYYY-MM-DD>/`, pure 7-bit ASCII, standard `-` not em-dash):
  - `docs/dfs/` (DK DFS slates, lineups, pick'em)
  - `docs/predictions/` (NFL spreads, totals, MLs, game audits)
  - `docs/props/` (player props, 360-degree boards, consensus)
  - `docs/fantasy/` (season-long projections, rankings)
  - `docs/engine/` (calibration, HMNN, JEV, architecture, cept)
  - `docs/data-sources/` (nflverse, FTN, ESPN, Odds API, charters)
  - `docs/arxiv-program/` (paper evaluations)
- **Sacred files (NEVER edit or stage):** `data/nflverse/pbp_2026_w1_w10.parquet`, `data/nflverse/pbp_2026_w1_w11.parquet`, `brain/mind.jsonl` (single-writer Windows trainer owns it), frozen `2026_11_21` Cycle 16 artifacts, `Beexly/gse-gsi`, and `gsi-research`.
- **Visibility law:** `Beexly/Sports` stays strictly **PRIVATE**. Only clean-room public NFL post-game tables live in public `Beexly/gse-public-nfl-feed` (MIT).

---

## 2. Standing Core Doctrines (Non-Negotiable)

1. **Direct-to-Mind & Repo:** Land verified code, tests, and trainer feeds (`brain/feeds/<YYYY-MM-DD>/`) directly on remote branch/`origin/main` same day. Zero local hoarding.
2. **Wire-First Sequencing:** `research -> wire -> weight -> calibrate -> test -> polish`. Never judge old history as model progress; evaluate calibration strictly walk-forward after full wiring.
3. **Mind-First & Ingest-and-Learn:** Never dismiss untested sources as dead; default to `UNTESTED - QUEUED FOR EVALUATION`. Commercial feeds are learn-only unless explicitly licensed for redistribution.
4. **Reasoning Doctrine & The Stack:** Layer 1 is the live market consensus (respected foundation, never rebuilt from zero). Layer 2 is situational, coaching, injury, and Bayesian sequential reasoning on top (`base + reasoning`). Measure success via walk-forward CLV, calibration (ECE/Brier), and disciplined `PASS` selection — never by spraying volume.
5. **Uncompressed Zero-Waste Cost Doctrine:**
   - Route workhorse parsing/checks to free Gemini / OpenRouter / NVIDIA NIM / local fast endpoints; reserve frontier reasoning for hard synthesis.
   - Preserve Sentry grant (`tracesSampleRate: 0.1`), Neon PostgreSQL health, and Odds API daily credit caps.
   - Run vectorized NumPy/DuckDB/Sinkhorn math locally or on credited GCP `galaxysportsedge` Cloud Run Jobs (`$110.47` + `$70.70/mo` GEAR credits) — never Oracle Cloud (permanently excluded) and never permanent jobs on Google Jules (sunsets `2026-12-31`).
   - Fish Audio requests MUST carry header `model: s2.1-pro-free` through `2026-11-30`.
6. **Neon Sleep Window (`02:30-06:30 America/Chicago` / `08:30-12:30 UTC`):** Zero DB queries or cron wakeups during the sleep window. Public reads hit Vercel ISR + Cloudflare R2 / public feed CDN.
7. **GSE vs GSI Separation & 30-Day Project Freeze:** GSE (`galaxysportsedge.com`) is the daily multi-sport `+EV` software + Sniper 5 cash business; GSI (`21 CFR 866.5830(b)(2)` TBI IP) is ring-fenced for clinical/grant compliance (`Dec 10` TX-SOS, `Dec 16` DOE SBIR). Do not mix clinical/academic copy into consumer GSE pages.

---

## 3. Dual Profit Engine & Stage-5 Release Law

### Engine A — Multi-Sport Soft-Book & Pick'em `+EV` Scanner (`/ev`)
- Compares live unauthenticated **PrizePicks** (`partner-api.prizepicks.com`, NFL/NBA/NHL/CFB) and **Underdog v2** (`api.underdogfantasy.com/v2/over_under_lines`) lines against de-vigged sharp Pinnacle consensus (`>= +3.0%` EV vs 5/6-flex breakeven, `< 15 min` fresh).

### Engine B — "Sniper 5" Bottom-Up Card (`/picks`) + JEV 5-Stage Gate
1. **Stage 1 (Real Fresh Context):** Live ESPN inactives/depth charts (`RosterFreshnessError` if stale), coaching tendencies (`PROE`, motion, blitz/pressure-to-sack), real `player_gp`, weather, rest/elevation. Never read stale October CSVs.
2. **Stage 2 (Situational Firewall First):** Run situational aggregator, 80-rule misleading-stat check, and cognitive router priors BEFORE any simulation.
3. **Stage 3 (Score-State Conditioned JEV + Vectorized Sim):** Sequential snap simulation via `jevkit.client.ask` (`~typesafe/jev-latest`) conditioned on live `score_diff` (`leading_7plus`, `neutral_within_6`, `trailing_7plus`) + Sinkhorn-Knopp optimal transport. Never unconditioned `rng.normal` shortcuts.
4. **Stage 4 (Compact HMNN Filter & Dome/Outdoor Calibration):** Sequential causal Bayesian updates across Weeks `1..W-1` (`hmnn_sequential_filter.py`) with DropConnect 90% credible interval `[p_low_90, p_high_90]` and separate `indoor_dome` vs `outdoor` calibration heads.
5. **Stage 5 (Sniper 5 Hard Conjunction Gate):**
   - **Volume cap:** `3-8` max official NFL plays/week, strictly `<= 1` play per game.
   - **Banned until multi-week OOS proof:** `1Q` periods, parlays/SGPs, MLs worse than `-175`, `FG Made`, `Pass Yds`, `Pass Att`, un-catalyzed `Totals UNDER`.
   - **`>12%` Edge Quarantine:** Any claimed edge `> 12.0%` vs Pinnacle auto-quarantines (`PASS_MODEL_DIVERGENCE_AUDIT`); eligible band is `+3.5%` to `+12.0%`.
   - **Credible Interval Gate:** `p_low_90 >= market_breakeven + 0.015`, else auto-`PASS`. Zero fake CLV floors.

---

## 4. Customer Surface, Security & Deployment Laws

- **Human Football Copy Only:** Zero internal jargon (`JEV`, `Sinkhorn`, `Cholesky`, `HMNN`, `DropConnect`, `tau_hat`, `Romano CQR`, `10,000 worlds`) or banned hype words on public UI. Always display conviction as integer `XX/100` (never `%` win-probability badges before calibrated gate clearance).
- **Zero Fake Data or Unwired Claims:** Zero hardcoded Week strings (`ACTIVE_SLATE_META` resolves dynamically from calendar/DB), zero synthetic Stage-5 placeholder picks, zero false `"FanDuel"` claims until FD salaries exist, zero leaked paid picks before kickoff.
- **Affiliate-Free Site:** Honor `apps/web/lib/pledge/affiliate-free.ts` — zero sportsbook or DFS operator affiliate links on `galaxysportsedge.com`.
- **Single-Checkout & Ledger Consistency:** `/pricing` and `/packages` share one Whop two-door offer ladder (`GSE Pro $29/mo` + `Auto-Rotating Single-Slate Pack $9/$14`) with durable Neon webhook fulfillment. `/record` separates transparent Pre-Turnaround Archive from the Sniper 5 Era; never cite the voided Nov 5 `62-23-1` batch.
- **Autonomy Kernel Safety:** Never flip `LIVE_BOARD`, `PUBLISH_LEDGER`, `PUBLIC_PICKS_ENABLED`, or `PERFORMANCE_STATS` from automation crons; `planAutonomyCycle()` stays 100% pure/deterministic.
- **Pre-Push Verification Gate:** Before pushing to `origin/main`, pass:
  1. `node scripts/trust-gate.mjs`
  2. `node apps/mobile/scripts/lint-rules.js`
  3. `python scripts/guardrails/connected-workflow-dossier-guard.py`
  4. `npm run guardrails` and relevant Vitest / pytest suites
  5. Live verification on `https://www.galaxysportsedge.com/api/health` after Vercel build completes.

---

## 5. Cross-Agent Truth, Social Safety & Game-Day Lessons (2026-11-25 - HARD)

1. **Social & X Spam-Label Protection (Cancelled DM / Reply Rules):**
   - Affiliate / micro-creator cold DM waves were explicitly cancelled by Garrett on Nov 20 and remain banned unless directly re-authorized.
   - NEVER recommend or execute promo links, `$0` Proof Room pitches, or sales funnels inside X replies or slip-audit replies to strangers (keeps clean account reputation ahead of spam-label retests). Keep conversion CTAs strictly on own timeline posts or owned channels.
   - NEVER hardcode volatile live counts (e.g. `/ev` edge count or live player totals) in social prompts or web banners; fetch live at render or phrase evergreen (`open preview edges`).
2. **External State vs Repo Config Law:**
   - Static repo files (`apps/web/lib/integrations/whop-live-catalog.json`, offline fallback JSONs) NEVER prove live third-party SaaS state (promo codes, affiliate `%`, Whop storefront titles/prices). Always tag repo-only values as unverified unless confirmed against the live platform/API, and include the exact `file://` or URL provenance whenever reconciling across agents (e.g. nflverse `snap_counts_2026.parquet` for snap %, `stats_player_week_2026.parquet` for game logs, ESPN odds endpoint for live open/current line moves).
3. **Stage-0 & 360-Board Integrity (Jacobs / Parsons / `1Q-4Q` / Kicker / IDP Rules):**
   - **Book-Pulled Star Gate (`detect_book_pulled_stars`):** Any #1 depth-chart offensive skill starter missing from an active team prop board (`0` DK/PrizePicks props) is flagged `BOOK_PULLED_LIKELY_OUT` and never simulated as a healthy bellcow.
   - **Active/Questionable Returner Guard (`guard_questionable_active_returners`):** Never exclude a live `Questionable` / `Active` player purely for `0` prior-week snaps (`Micah Parsons`, `Zaire Franklin` rule).
   - **Recent-Snap & Role-Log Firewall (`audit_prop_candidate_traps`):** Audit actual W6-W10 game logs and `snap_counts` before carding any prop (`<35%` WR/TE snaps, high-snap 13-personnel blocking TE `<18y` L2 avg, co-starter `>=45%` RB hitting OVER in `>=3/4` L4, or `>=1.0` adverse line movement).
   - **Real 360-Degree Capture & Calibrated Ceiling:** Never synthesize fake `0.55x`/`0.50x` halves (`build_game_boards_360.py` + `refresh_live_dk_odds_and_props.py` capture real `1Q-4Q`, `1H`, Kicker, and IDP markets with `open_line` / `line_move`), and NEVER publish unshrunk raw `>78/100` simulation confidence onto tracked cards (`verify_official_confidence_cards`).
