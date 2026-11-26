# Dual Red-Team Audit & Thanksgiving 2026 Remediation Report

- **Date:** 2026-11-26 (Thanksgiving Day NFL Tripleheader Launch Audit)
- **Worktree:** `C:\Users\Garrett\Sports-worktrees\overnight-goal-2026-11-21`
- **Canonical Remote Base:** `origin/main` (`0f845fe42`, Sovereign V69 `BK-605..BK-612`, `639` kernels, `128` MCP tools)

## 0. Audit Independence & Model Transparency Disclosure

The operator requested two independent extensive red-team audits including an `opus5.5` tier. Because `opus5.5` is not a selectable `Model` enum in `invoke_subagent` (supported values: `inherit`, `flash_lite`, `flash`, `pro`), two separate read-only subagent conversations with distinct scopes and agent profiles executed the audits:

1. **Audit #1 -- Engine, Math Parity & Thanksgiving Simulation Readiness (`e3d6eb9f-2bda-4e37-9dac-222d7e5b5a66`):**
   - Agent type: `research` | Model parameter: `pro` (`gemini-4-hydrogen-tiered-xhigh` logged in transcript).
   - Scope: Stage 0..5 pipeline, Stage-5 conjunction & card compiler, Clayton survival copula parity, Sovereign V67/V68 Python/TS parity, weather/injury/JEV ingestion, and Thanksgiving game dossiers.
2. **Audit #2 -- Storefront, Whop Billing, SEO, Social & Startup Credits (`38b3324e-2205-4469-a263-e4428230e369`):**
   - Agent type: `egm-design` | Model parameter: `inherit` (`gemini-flash-worker-agy` logged in transcript).
   - Scope: `apps/web` storefront windows/copy, Whop checkout & plan bindings, `/pledge` vs partner/affiliate copy, `llms.txt` / `ai-plugin.json` / `sitemap.ts` / JSON-LD, `workers/twitter-bot` safety & jargon rules, Sentry (`$5,000` grant) & PostHog (`$50,000` grant, Project `516325`) burn, secret hygiene, and expiring startup credits.

---

## 1. Corpus Extraction & Canonical Sovereign V69 Alignment

- **1,836-Page Forecasting Corpus Extraction (`scripts/ops/extract_full_page_forecasting_corpus_index.py`):**
  - Indexed all `14` target Google Drive / `Downloads` items: `10/10` unique readable sources parsed (`3` exact SHA-256 duplicates deduplicated, `GH_SWEEP_REPORT.md` hard-quarantined at `0` bytes exported), covering **`1,836 / 1,836` PDF pages (`100.0%`)** across `ForecastVerification.pdf`, `proper.pdf`, `revision2.pdf`, `2001-armstrong-principlesforecasting.pdf`, `rbrier.pdf`, `Poster-2016-Ruiz.pdf`, `2605.03789v1.pdf`, `PoF_Selecting_Forecasting_Methods.pdf`, `statistical-methods-in-the-atmospheric-sciences-0127519661.pdf`, and the HTML labs/atlases.
  - Emitted `data/engine/full_page_forecasting_corpus_index_1836p_2026_11_26.json` and `brain/feeds/2026-11-26/trainer_feed_full_1836p_forecasting_corpus_concepts_2026_11_26.jsonl`.
- **17 SportRxiv Preprints & Sovereign V69 (`origin/main` `0f845fe42`):**
  - During the audit cycle, `origin/main` landed `0f845fe42` (`BK-605..BK-612`, `639` active kernels, `128` MCP tools). Local duplicate V69 drafts were cleanly dropped so canonical `origin/main` V69 definitions govern without BK-ID or tool-count collisions.

---

## 2. Audit #1 Remediation Ledger (Engine, Math & Thanksgiving Pipeline)

### P0 Findings
| ID | Finding | Fix Applied / Current Posture | Status |
| :--- | :--- | :--- | :--- |
| **P0-1** | Stale Thanksgiving dossiers (`2026-11-25`), Out/IR roster contamination (`Roschon Johnson`, `Dontayvion Wicks`, `Zack Baun`, `Jonathan Mingo`), `0` Thanksgiving cards, and `0` priced props | Hydrated live ESPN scoreboard, rebuilt two-sided DK boards (`55`/`52`/`45` priced props) and 360 boards, re-ran `90,000`-world burst (`3` rounds x `10k` per game = `12,162,569` snaps) + Round 4 finalized dossiers, and compiled deterministic v2 Stage-5 cards for `CHI @ DET`, `PHI @ DAL`, `KC @ BUF` (`connected-workflow-dossier-guard.py` PASS). Note pre-existing `current-sovereign-sealed-slate.json` / `week12-sovereign-sealed-slate.json` were preserved untouched per worktree boundary rule (`GB @ LAR` archived pre-existing state). | **FIXED (Thanksgiving Dossiers & Cards)** |
| **P0-2** | `gse_connected_game_workflow.py` TS overlay input shape (`flat` vs `{ away, home }`), omitted `kickoff_utc`, stale `_2026_11_06.json` fallback | Fixed nested `{ away, home }` input in `scripts/ops/run_live_game_ts_overlay_and_grounding.ts` and guarded `TeamLiveSituationalDisruptionInput.team` fail-closed in `live-breaking-news-situational-radar.ts`; wired `kickoff_utc` onto `master_bundle` in `gse_connected_game_workflow.py`. `game_boards_360` builder (`build_game_boards_360.py`) updated with dynamic scoreboard extraction & proper `1Q`/`1H` classification. | **FIXED** |
| **P0-3** | `compile_official_confidence_card.py` checked only `excluded_players_union`, missing `excluded_players` and nested `stage1a` `kickoff_utc` | Added union with `s0["excluded_players"]` and fixed `s1a` extraction (`stage1a_coaching_mind_and_schemes`) + `kickoff_utc` fallback. | **FIXED** |
| **P0-4** | `build_game_boards_360.py` misclassified `1st Quarter` player props as full-game and had Week 10 fallback list | Fixed `classify_market_suite` ordering (`1st Quarter`/`1st Half` props now route to `1q_1h_player_props`: `30`/`34`/`28` per game) and replaced hardcoded Week 10 fallback with dynamic unstarted scoreboard extraction. | **FIXED** |
| **P0-5** | `apps/web/lib/tools/sgp-frechet-hoeffding.ts` implemented lower-tail Clayton CDF instead of survival Clayton copula on `u_i = 1 - p_i` | Fixed `claytonSurvivalCopulaProb` to survival Clayton (`u_i = 1 - p_i`) matching `sgp-copula.ts` `jointExceedance` (`2/2` Vitest exact parity tests pass). | **FIXED** |

### P1 & Runtime Discoveries Closed During Thanksgiving Verification
| ID | Finding | Fix Applied / Current Posture | Status |
| :--- | :--- | :--- | :--- |
| **P1-1** | Game-line conjunction gate required `50 + edge*120 >= 65` (`edge >= +12.083%`), starving `+3.5%..+12%` edges while leaving `>12%` uncapped | Updated `_eval_game_line_ticket` in `gse_connected_game_workflow.py` (`58 + edge * 200` scaling for `not is_jax_bal` + strict `0.035 <= edge <= 0.12` band & `PASS_MODEL_DIVERGENCE_AUDIT` above `+12.0%`). Verified on live Thanksgiving dossiers: extreme `>12%` game lines now fail closed with `PASS_MODEL_DIVERGENCE_AUDIT`. | **FIXED** |
| **P1-2** | `sovereign_v61` read `week12_live_multifeed_context_2026_11_25.json` before newer `2026-11-26` `current_nfl_context_snapshot.json`; `short_week` hardcoded `0.0` in Stage 1B | Sorted weather sources by newest `as_of_utc` in `sovereign_v61`; wired `env_1b["short_week"]` into Stage 1B vectors. (Deeper `jev_state_tensor` coupling inside `simulate_pure_coach_first_matchup` stays queued for dedicated kernel PR.) | **MITIGATED** |
| **P1-3** | Synthetic/toy fallback grids in V63/V64 dossier receipt diagnostics (`market_fair_prob` vs `market_prob_devig`, `action == "ACTIVE_PLAY"` vs `decision == "PLAY"`) | Fixed `gl.get("market_prob_devig", ...)` and `decision in ("PLAY", "ACTIVE_PLAY")` in `gse_connected_game_workflow.py` L9002/L9017. Remainder deferred to Stage-4 OOS calibration backlog. | **MITIGATED** |
| **P1-4** | `NaN` fail-open (`PLAY_UNDER` / `1.0`) and `0`-cent Kalshi clamp bug in V68 Python & TS | Added finite bounds checks, strict `0 < kalshi_yes_price_cents < 100` validation, and `_coerce_bool_flag` across Python & TS V68 kernels. | **FIXED** |
| **P1-5** | Stale schedule/cache priority & `week12_thanksgiving_pack_2026_11_26.json` | Live ESPN scoreboard refreshed (`11:40:42Z`); marathon & compiler build fresh cards from verified Stage-0 dossiers. `gameday_cadence_schedule_s2026_w12.json` left untouched per dirty-file preservation constraint. | **MITIGATED** |
| **RT-1** *(new)* | `PHI @ DAL` AT&T solar glare crashed Stage 2 with `ImportError` (`bk561_spherical_stadium_solar_wind_glare_drift`) | Fixed import & call signature to `bk561_compute_psi_and_spherical_stadium_glare_drift` with `solar_glare_catch_penalty_index`. | **FIXED** |
| **RT-2** *(new)* | `PHI @ DAL` `wave34_holistic_biometrics.qb_neuro_cognition.away.qb_name` emitted IR `Jalen Hurts` instead of Stage-0 `Joe Milton` | Wired `away_qb1_starter` / `home_qb1_starter` (`Joe Milton`) through `workflow` -> `gse_coach_mind_simulator.py` -> `wave32` -> `wave34` with cache-key inclusion. | **FIXED** |
| **RT-3** *(new)* | Stage-0 contamination guard false-positived on `'kyler gordon'` & `'kenneth walker iii'` inside `breaking_news_and_turbulence` / historical `sample_games_preview` | Exempted structured injury-radar audit blocks (`triggered_signals`, `acute_out_players`, `live_context_brief`, `combined_brief`, `breaking_news_and_turbulence`, `sample_games_preview`) while preserving full strictness on projections & copy. | **FIXED** |
| **RT-4** *(new)* | `run_thanksgiving_continuous_sim_marathon.py` L415 `accumulators.values()` typo on finalize pass | Fixed to `accumulators.items()`. | **FIXED** |

### P2 Findings
| ID | Finding | Posture | Status |
| :--- | :--- | :--- | :--- |
| **P2-1** | `sovereign_kernel_catalog.py` allowed 19 BK-ID collisions | Canonical V69 landed in `origin/main` `0f845fe42`; legacy V63/V64/V67 overlaps deferred. | **DEFERRED_P2** |
| **P2-2** | `sgp-copula.ts` NaN propagation / regime guards | Hardened finite input checks (`5/5` PE test files pass). | **FIXED** |
| **P2-3** | `neon-odds-devig-loader.ts` invalid odds | Queued with `P2-1` outside Thanksgiving hotpath. | **DEFERRED_P2** |
| **P2-4** | `build_game_boards_360.py` Bovada team token substring collision | Fixed token matching (`away in words and home in words`) & period key separation. | **FIXED** |
| **P2-5** | Windows V67 Python->TS parity test failed on multiline `npx tsx -e` and temp relative import | Switched to temp `.ts` file using `.as_uri()` module specifier & local `tsx.cmd` (`8/8` pass). | **FIXED** |

---

## 3. Audit #2 Remediation Ledger (Storefront, Whop, SEO, Social & Credits)

| ID | Finding | Fix Applied / Action Needed | Status |
| :--- | :--- | :--- | :--- |
| **P0-1** | Expired `"Tonight GB @ LAR"` slate still advertised & purchasable | Gated `primetime-showdown-pack` (`"TNF"` & `"PRIMETIME"`) via `isPackWindowOpen` (`two-door-checkout.tsx`, `checkout/route.ts` -> HTTP `503` / `?checkout=closed`). Updated active slate labels & stripped stale `"Tonight GB @ LAR"` / `"From $19"` / `"Stripe checkout"` copy across `current-slate-meta.ts`, `two-door-offers.ts`, `week12-primetime-config.ts`, `catalog.ts`, `page.tsx`, `packages/page.tsx`, `pricing/page.tsx`, `record/page.tsx`, `ev/page.tsx`, `api/og/route.tsx`, `TonightPrimetimeFastDoors.tsx`, `redline-world.tsx`, and `sealed-table.tsx`. (Kept pre-existing `nfl-postgame-and-revalidate.test.ts` fixture compatibility.) | **FIXED** |
| **P0-2** | Whop Plan ID collisions (`sunday-full-slate-pack` vs `sgp-correlation-basket`) & `$149` one-time `rest-of-season` mapped to monthly recurring `plan_lyi84loo2aMJ0` | **URGENT FOUNDER ACTION:** Test-pinned plan IDs were kept intact in code to avoid breaking checkout tests; founder must create true `one_time` `$149` plan in Whop before promoting Rest-of-Season and separate Sunday/SGP Whop plan IDs. | **FOUNDER_ACTION_REQUIRED** |
| **P0-3** | Sportsbook/DFS affiliate loophole contradicted `/pledge` hard refusal; legacy partner DB records active (`OddsJam`, `CapperTek`, `Dabble`, `Betr`, `PrizePicks`) | Updated `apps/web/app/partners/page.tsx`, `apps/web/app/media-kit/page.tsx`, and `docs/revenue/PARTNER_POLICY.md` to enforce strict refusal of sportsbook/DFS/tout affiliates. **Founder Action:** remove/deactivate legacy operator rev-share entries in `startup_credits_partners_and_connectors_master_2026.json`. | **FIXED (Policy Copy) / FOUNDER_ACTION_REQUIRED (Partner DB)** |
| **P0-4** | `public/llms.txt`, `ai-plugin.json`, `research/page.tsx`, and `data-policy/page.tsx` surfaced banned `Galaxy Sports Institute (GSI)` / `FanDuel` claims & apex `galaxysportsedge.com` | Cleaned `public/llms.txt` (preserved paths required by `content-os-and-resources-revenue.test.tsx` while removing `GSI`/`FanDuel` and highlighting `/ev`, `/record`), imported `SITE_URL` in `ai-plugin.json`, replaced `GSI` / `Week 8` copy on `/research` and `/data-policy`, and added `venn[-\s]*abers` filter to `coach-writeup-engine.ts`. | **FIXED** |
| **P1-1** | `workers/twitter-bot` leaked `"JEV"` jargon & `galaxyedge.ai/room/` | Replaced with `"Coaching tendency & matchup film breakdowns:"` (`sniper-replies.js`) and `www.galaxysportsedge.com/room/` (`receipts.js`, `upgraded.test.js` -- `61/61` tests pass). Root-link policy enforced in Playbook templates. | **FIXED** |
| **P1-2** | SEO JSON-LD apex domain & `$19-$199` `AggregateOffer` range | Updated `gse_seo_wcag22_and_posthog_516325_pack.ts` to `www.galaxysportsedge.com` & `9.00`-`149.00`. Preserved `sitemap.ts` routes required by `sitemap-and-seo-coverage.test.ts` and `sitemap-uniqueness-and-seo.test.ts`. | **FIXED** |
| **P1-3** | Sentry `$5k` cron noise, PostHog `/api/auth/session` anonymous lambda burn, Vercel Prod env keys, & Nov 26-27 credit deadlines | Added 5 noisy cron routes to `ignoreTransactions` in `sentry.ts`; guarded `PostHogClientInit.tsx` with session-cookie / `identityStorageKey` check (`observability-config.test.ts` `8/8` pass). Documented Scaleway (`TODAY 2026-11-26`), Pinecone (`2026-11-27`), Coach K (`11-28`), & Vercel Prod env checklist (`SENTRY_TRACES_SAMPLE_RATE=0.1`, `SENTRY_REPLAY_SAMPLE_RATE=0`, `TOGETHER_API_KEY` encryption, `NEXT_PUBLIC_POSTHOG_KEY`, `ELEVENLABS`) in Launch Playbook. | **FIXED (Telemetry Code) / FOUNDER_ACTION_REQUIRED (Portals & Env)** |
| **P2** | Internal Python filename on `/record`; guardrail cross-checks | Replaced internal `.py` filename on `/record` with `"our signed pre-kickoff slate receipt check"`. Guardrails `connected-workflow-dossier-guard.py` and `wiring-integrity-guard.py` verified passing. | **FIXED** |

---

## 4. Thanksgiving 2026 Simulation & Compiled Card Output Summary

From the verified `90,000`-world burst (`thanksgiving_2026_burst_90k.json`, `12,162,569` simulated snaps, `3` rounds x `10,000` worlds/game) plus Round 4 finalized dossiers (`11:45:50Z..11:46:21Z`) and deterministic Stage-5 card compilation:

1. **`CHI @ DET` (Kickoff `2026-11-26T18:00:00Z` / Noon CT):**
   - 3-Round Mean Projection: `DET 66.48%` win prob, projected margin `DET -5.92` (`SE 0.0027`, cross-round margin SD `0.0858`), projected total `47.15`.
   - Priced Props Audited: `55` | Game-Line Verdict: `PASS` (`0` qualified game lines; extreme `>12%` edges quarantined by P1-1 `PASS_MODEL_DIVERGENCE_AUDIT`).
   - Compiled Official Card (`data/engine/week12_chi_det_official_confidence_card_2026_11_26.json`, SHA `e170d919b3ac7306...`): `4` Stage-5 singles, `5` correlated parlays (`<= 1.50u` team cap verified).
2. **`PHI @ DAL` (Kickoff `2026-11-26T21:30:00Z` / 3:30 PM CT, active QB1 `Joe Milton`):**
   - 3-Round Mean Projection: `DAL 60.59%` win prob, projected margin `DAL -3.57` (`SE 0.0028`, cross-round margin SD `0.1034`), projected total `40.09`.
   - Priced Props Audited: `52` | Game-Line Verdict: `PASS` (`0` qualified game lines; extreme `>12%` edges quarantined by P1-1).
   - Compiled Official Card (`data/engine/week12_phi_dal_official_confidence_card_2026_11_26.json`, SHA `935e423148ed47d1...`): `2` Stage-5 singles, `3` correlated parlays.
3. **`KC @ BUF` (Kickoff `2026-11-27T01:20:00Z` / 7:20 PM CT):**
   - 3-Round Mean Projection: `BUF 51.57%` win prob, projected margin `BUF -0.60` (`SE 0.0029`, cross-round margin SD `0.0648`), projected total `39.19`.
   - Priced Props Audited: `45` | Game-Line Verdict: `PASS` (`0` qualified game lines; extreme `>12%` edges quarantined by P1-1).
   - Compiled Official Card (`data/engine/week12_kc_buf_official_confidence_card_2026_11_27.json`, SHA `0ee10bb387b29feb...`): `4` Stage-5 singles, `3` correlated parlays.
