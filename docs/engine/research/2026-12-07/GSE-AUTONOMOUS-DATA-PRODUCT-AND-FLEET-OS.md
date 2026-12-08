# GSE Autonomous Data-Product & Fleet Operating Charter

- **Date:** 2026-12-07
- **Primary Sources Synthesized:**
  1. `ebook-data-trends-2026-ACME_updated.pdf` (Consolidation over tool sprawl, composable single-truth pipelines, AI-ready governed semantics)
  2. `ebook-the-essential-guide-to-real-time-analytics-r04.pdf` (Sub-second interactive analytics paired with AI execution at the governed data layer)
  3. `the-ai-native-data-engineer-foundations-for-autonomous-data-engineering-with-snowflake-coco.pdf` (Transition from reactive, brittle scripts to governed Data Products with deterministic semantic contracts, quality SLAs, and automated verification against AI slop)
  4. `2026-12-07-hermesagent-opensourceai-90d.md` (5,621 posts / 85 dossiers across r/hermesagent and r/OpenSourceAI)
  5. `sports-situational-data-sources-2026-12-07.md` (31 situational sources across NFL, NBA, MLB, NHL, soccer)

---

## 1. Core Architectural Shift: From Brittle Scripts to Governed Data Products

GSE previously treated critical pipelines (pregame picks, DFS optimization, X drafting, Neon health monitoring) as isolated scripts across disconnected branches and local cron files. This charter binds every pipeline to four non-negotiable Data Product contracts:

| Data Product | Owner Surface / Path | Deterministic Gate & SLA Contract | Verified Failure Guard |
| :--- | :--- | :--- | :--- |
| **NFL Stage-5 Play Card** | `scripts/ops/gse_sniper_card.py` | Fresh roster verified, DropConnect `p_low_90 - breakeven >= +1.5%`, generic divergence `<= 12%`, **Pinnacle drift `<= 4.0%`** unless `>= 2` independent signals + rush-scheme stress test pass. | Quarantines Dec 7 `SEA TT U30.5` style overfitting (`QUARANTINE_PINNACLE_DRIFT`). |
| **Predictions Ticket Guardrail** | `intelligence/gates/learning_loop_w9_w13_guardrails.py` | Core tickets capped at `<= 2` legs unless explicitly marked `LOTTERY` (`<= 0.15u`); blocks `Total UNDER` + `2+ Rec Yds OVER` same-game contradictions and garbage-time QB Unders. | Eliminates 0-for-8 3-5 leg parlay drag (`CORE_PARLAY_TWO_LEG_CAP_BLOCK`). |
| **DFS Lineup Optimizer** | `scripts/ops/dfs_stochastic_milp_optimizer.py` | Max 1 sub-$4k non-DST punt, blocking-TE / <55% route / <12% target-share veto, post-surgery `<60%` snap-cap block up to `$5,000`, cheap-QB `>= 44.5` total floor, punt-DST `< 24.5` opp total cap. | Eliminates dead minimum-salary punts and `$4k-$5k` snap-cap traps. |
| **Layer 4/5 Situational Computer** | `intelligence/situational/layer4_5_situational_features.py` | Pure $0 schedule computation for all 32 NFL clubs: rest differential, short week/bye, Haversine travel miles, timezone shift direction, body-clock kickoff hour, and Denver altitude (`5,280 ft`). | Supplies market-independent Layer 4/5 inputs before odds ever enter. |
| **Storefront & X Outbox** | `apps/web/app/packages/_components/two-door-checkout.tsx`, `apps/web/app/api/cron/bot-outbox/route.ts` | Paused Door-2 cards route leads cleanly to `/waitlist`; `/api/cron/bot-outbox` enforces bearer secret + 3-flag fail-closed `DRAFT_ONLY_HELD` contract. | Stops dead conversion traffic on `PASS_ONLY` slates and eliminates worker 404s. |
| **FinOps & Reliability Sentinel** | Local Hermes `cost_and_reliability_guard.py` + `jobs.json` | 13 active local crons (18 dead legacy jobs pruned); Neon CU check with timeout-safe CLI + REST fallback; honest `/api/health?strict=1` and `/api/packages/checkout?action=status` checks. | Ends silent 5-day sentinel failures and stale Nov 18 repo pointing. |

---

## 2. Layer 4/5 Situational Data Test Order (Highest Signal, Lowest Cost First)

Grounded in `docs/data-sources/research/2026-12-07/sports-situational-data-sources-2026-12-07.md`:
1. **Karmane HF Rest/Travel Diff Harness (`nfl-rest-advantage-travel-spot-research-sample`):** Validate `layer4_5_situational_features.py` outputs across one full nflverse season before trusting any external field (recomputation rule: publish nothing GSE did not recompute).
2. **SDQL Query Bake-Off (`SportsDatabase.com` vs `KillerSports`):** Run 10 canonical rest/travel/divisional spots on free tiers and cross-check 20 rows against nflverse + PFR; treat KillerSports `Subsets` outputs strictly as out-of-sample hypotheses due to multiple-comparison risk.
3. **Officials Join (`Football Zebras` + `RotoWire` + `NFL Savant`):** Join weekly mid-week crew assignments to significance-tested penalty-type and points-vs-close tables.
4. **NBA Mirror (`hoopR` schedules + L2M + `Basketball-Reference` referee register):** Compute B2B/3-in-4/altitude spots and test crew FTA-rate vs closing totals residuals.
5. **WeatherNext Ensemble Distributions:** Pair Google DeepMind 50-member ensembles (`gs://weathernext/126478713_1_0/zarr`) with roof gating and stadium wind sensitivity.

**Explicit Negative Findings (Do Not Re-Investigate):**
- `api.clubelo.com` returned 502 / closed auth; `ClubElo` API is retired.
- `FBref` advanced stats (Opta xG feed) ended Jan 20, 2026; use Understat (`soccerdata`) + StatsBomb Open Data for soccer xG.
- `GimmeTheDog` standalone site is retired and now lives inside `SportsDatabase`.
- `Firecrawl` billing cycle credits sit at `-2 / 1,000` until Dec 22, 2026 renewal; primary-page verification runs via local/curl/index tools in the interim.

---

## 3. Hermes Fleet & Supervision Protocol (Zero-Human-Babysitting Rules)

Grounded in the 90-day Hermes ecosystem sweep (`5,621` posts, `85` dossiers):
1. **Single-Spine Consolidation:** Keep 13 active cron schedules cleanly synchronized against `origin/main` rather than fragmented branch copies.
2. **Operator Escalation (`hermes-conduit` pattern):** Escalate to the founder only on hard actionable anomalies (CI red on `main`, Neon quota breach, billing spike, or live game-day gate failure) via gateway-backed mobile alerts -- never noise.
3. **Prompt-Injection & Credential Egress Hygiene (`otsoa-dubief/airlock`):** Scrub API tokens/connection strings at tool boundaries and keep `workers/twitter-bot` fail-closed until explicit publish approval flags are set.
4. **Post-Run Autopsy Loop (`run_post_mnf_dal_sea_autopsy.py` + `diagnosing-superpowers`):** Grade every ticket systematically after final whistle, update `MEMORY.md`, and codify recurring losses directly into deterministic gates rather than prose reminders.
5. **GSI Track B R&D Evaluation Queue:** Benchmark `Fintan-9B` (partitioned continual weight-space learning) and `MonMem`/`OneMemory` (held-write rollback memory) strictly on isolated offline harnesses before promoting any weight updates.
