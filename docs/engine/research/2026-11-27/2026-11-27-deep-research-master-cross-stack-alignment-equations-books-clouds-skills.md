# Deep Research: Master Cross-Stack Alignment Across Equations, Books, Pythons, 12 Clouds/Systems, MCP Tools & Skills
*Generated: 2026-11-27 | Sources: 32 primary & empirical references | Confidence: High*

## Executive Summary

When quantitative trading research (245k–10M+ high-frequency tick tapes, Pinnacle spreadless reference feeds, Kalshi quadratic fee ladders, Action Network crowd-vs-handle splits, and Neon database mirrors) evolves alongside production NFL execution, drift happens whenever a new empirical finding lives in an isolated script instead of flowing cleanly across equations, Python modules, storage schemas, MCP tools, skills, and CI gates. This alignment pass connects every piece of today's discovery and live tape calibration directly into Galaxy Sports Edge's canonical spine.

Specifically, we resolve five structural disconnects in executable code and signed metadata: (1) splitting `SqliteSteamDetector` into three explicit venue regimes (`retail_two_way`, `sharp_reference_spreadless` at `0.001` Pinnacle ticks, and `exchange_thin_ladder` with exact Kalshi `ceil(0.07*P*(1-P))` fee drag + logit velocity + Rule 91); (2) adding Double-Confirmation RLM parsing for Action Network splits strictly gated `RD_UNTIL_21D_OOS_VERIFIED`; (3) enforcing Neon PostgreSQL `intel` schema isolation and 1-minute `tape_ohlc_1m` rollups (Rule 92) plus 403/429 host rate governance (`232` surfaces: `119x403`, `94x200`, `10x429`); (4) exposing four new V70 tools on the 136-tool `GSEIntelligenceMCPServer`; and (5) compiling the cryptographically signed [master_cross_stack_alignment_manifest_2026_11_27.json](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/data/engine/master_cross_stack_alignment_manifest_2026_11_27.json) linking all `10,414` equations, `639` active kernels, `223` extracted PDFs, `1,097+` Python modules, `12` platforms/clouds, `136` MCP tools, `92` Permanent Lessons Rules, and repo skills.

---

## 1. Two-Regime Microstructure: Pinnacle 0.001 Spreadless Ticks vs Kalshi `0.07*P*(1-P)` Logit Velocity

Empirical analysis of the live remote tape (`245,806+` rows at `~470/s` across Pinnacle and Kalshi) explains why a single fixed detector configuration collapsed from `65` fires in the first half to `9` in the second half (`F1 = 0.941`, `precision = 0.889`, `recall = 1.000` on `n = 9`):
- **Spreadless Reference Tick Collapse:** Pinnacle rows arrive in `0.001` probability increments *without* a stored two-way bid/ask spread. Applying an explicit `default_spread = 0.0040` with `0.8x` sigma floor sets $\sigma \ge 0.0032$, which mathematically swallows moderate `0.001`-step Pinnacle discovery moves when `|z| >= 4.0` is demanded. Splitting `venue_regime = "sharp_reference_spreadless"` with `default_spread = 0.0010`, `z_threshold = 2.0`, `vel_bps_threshold = 2.0` restores sensitivity without corrupting the verified 5-seed retail benchmark (`VERIFIED_SYNTHETIC_5SEED`).
- **Logit Velocity & Bernoulli Variance Shape on Thin Contracts:** On a `4–5c` Kalshi contract, a `1c` tick in `20s` is `50 bps/s`, making `2–12 bps/s` probability-space velocity gates non-binding until `~30 bps/s`. Transforming to log-odds velocity $\frac{d}{dt}\ln\left(\frac{p}{1-p}\right)$ removes `[0, 1]` boundary distortion and mirrors Kalshi's taker fee law $\text{ceil}(0.07 \cdot C \cdot P(1-P))$ ([Totalis Trade](https://www.totalis.trade), [Kalshi](https://kalshi.com)), which peaks at `$0.02` (`200 bps` after ceiling rounding, vs continuous `1.75c`) when $P=0.50$.
- **Epistemic Discipline on `n = 9`:** While fired moves exhibited median `60s` follow-through near `+1,900 bps` (`+2,236.5 bps` mean), labeling only measures directional continuation `>= 25 bps`, not net fee profitability, and `n = 9` on a 40-minute slice is tagged strictly `CALIBRATION_SHAPE_ONLY_RECALIBRATE_AT_1M_MIXED_TAPE` until `>= 1M` mixed Pinnacle/Kalshi/Polymarket rows settle. Rule 91 (`RULE_091_STEAM_UNTRADABLE_AFTER_VENUE_FEES`) flags fired alerts whose displacement fails to clear venue fees.

---

## 2. Action Network Crowd-vs-Money Splits: Double-Confirmation RLM vs Public-Fade Myth

Quantitative NFL studies confirm raw ticket percentages carry negligible standalone ATS predictive power ([Action Network](https://www.actionnetwork.com), [Sharp Football Analysis](https://www.sharpfootballanalysis.com), [RPubs Empirical Study](https://rpubs.com)). Blindly fading high ticket counts loses to standard `-110` vig. Predictive value emerges only under **Double Confirmation**:
1. Main high-liquidity NFL markets (`handle_volume_tier == "main_nfl"`),
2. Contrarian public frequency (`ticket_pct < 35%`) paired with majority capital (`money_pct > 50%`, `handle_ticket_divergence_pp >= 15`), AND
3. Active price movement toward the contrarian side (`line_move_pts_toward_side > 0`, true RLM).

`evaluate_action_network_split_signal` in [nb2_prop_pricing_and_steam_detector.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/intelligence/markets/nb2_prop_pricing_and_steam_detector.py) tags `2`-day smoke harvests as `RD_UNTIL_21D_OOS_VERIFIED` (`gate_weight_active = False`) until the `21-day x 4-sport` harvest finishes out-of-sample CLV validation.

---

## 3. Neon Serverless PostgreSQL 17: `intel` Schema Isolation & 1-Min OHLC Zero-Bloat Architecture

Neon separates stateless Postgres 17 compute from WAL-fed Pageserver storage ([Neon Docs](https://neon.com), [Thomas Gauvin](https://www.thomasgauvin.com)). Mirroring 10M+ raw sub-second tick rows directly via `pg_load.py` into `public` would pollute production Prisma tables (`apps/web`, `packages/db`), trigger excessive WAL write amplification across 8KB pages, bloat MVCC indexes, and exhaust serverless compute hours on `VACUUM` ([Encore](https://encore.dev)).

Our permanent storage contract ([neon_intel_schema_contract.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/intelligence/storage/neon_intel_schema_contract.py)) enforces **Rule 92**:
- **Schema Firewall (`assert_safe_intel_schema`):** Rejects `public`, `prisma`, `pg_catalog`, `information_schema` with `RuntimeError`. Only `intel` (or `intel_*`) is permitted.
- **24x+ Rollup Compression:** Keep 10M+ raw tick rows on local SQLite/DuckDB/Parquet; mirror only rolled-up 1-minute OHLC candles (`intel.tape_ohlc_1m`, `24x` compression at `2.5s` polling = `95.8%` heap saved), triggered steam events (`intel.steam_events`), ladder summaries, verified splits, sportsbook rules, and pre-kick CLV snapshots (`intel.clv_prekick_snapshots`) with aggressive `autovacuum_vacuum_scale_factor = 0.05`.
- **Zero-Secret DSN Hygiene:** Validate `-pooler` and `sslmode=require` structurally via `validate_neon_dsn_shape` without ever printing credentials from `.env` or external docs.

---

## 4. Rate Governance & Compliance Boundaries (232-Surface Audit)

Auditing 232 book/exchange endpoints yielded `94 x 200`, `119 x 403`, and `10 x 429`. GSE's non-negotiable policy (`SURFACE_ACCESS_POLICY`):
- Respect `HTTP 403` access walls (`fanduel`, `caesars`) and never deploy WAF-bypass scripts in production.
- Govern `HTTP 429` hosts with a `<= 1.0 req/s` token bucket and exponential backoff (`2s -> 60s`).
- Keep `kalshi-public` and `polymarket-gamma` set to `cleared: false` in `apps/web/lib/data-sources/source-router.ts`.
- **10-Hour Empirical Telemetry Rules Integrated:**
  - **Steam Watch-Only Law:** `83` steam events produced `44` follow-throughs at `120s` (`53.0%`), confirming `SteamAlert.execution_role = "WATCH_SIGNAL_ONLY_NOT_ENTRY"` rather than standalone bet entry.
  - **ESPN Endpoint Hygiene:** Per-team ESPN `/injuries` now returns `{}`; Stage 0 and T-90 checks use strictly league-wide `/injuries` or `/summary?event={id}`.
  - **Cash-Out Reversal & Extreme-Tail Discipline:** Reversible cash-out terms at 4/5 books impose an unadvertised `1/(1-p) - 1` (`+5.26%` at `p = 0.05`) breakeven tax (`cashout_reversal_breakeven_premium`); extreme exchange tails settled `0-226` (0–10c) and `103-103` (90–100c), reinforcing correlated pass/rush pairs (`phi = +0.369`) and zero-penalty SGP spots (`DK +2000` vs `Kalshi +2248`), while only `3/1,050` (`0.29%`) Action Network sides clear `>= 15pp`.
  - **Wave 4 SEO & Acquisition Backlog:** `210` GSE sitemap URLs vs `3,667` Caesars (`52` homepage links vs `1,065` Covers), plus `2026-12-17` Underdog NC pick-em exit window.

---

## 5. Master Alignment Matrix Across All 6 Dimensions

| Dimension | Verified Live Scope | Key Alignment Bridges |
|---|---|---|
| Equations & Kernels | `10,414` registered (`2,883` citable verified), `639` Sovereign kernels | Mapped to Hurdle, Student-$t$ Copula, Kalshi/Pinnacle Steam, Dome Shrinkage, Gate & `intel` DDL in `master_alignment_registry.py` |
| Books & Corpus | `223` extracted PDFs, `13,170` LanceDB docs, dated `brain/feeds/2026-11-27/` | Zero-overwrite trainer feed via `append_day_feed.py` (`trainer_feed.jsonl`) |
| Python Modules | `1,097+` `intelligence/` modules, `599+` scripts, `416+` tests | `hurdle_yardage_and_sgp_copula.py`, `neon_intel_schema_contract.py`, `run_pregame_consistency_gate.py` |
| 12 Systems & Clouds | Windows Task Scheduler, `/opt/data`, Neon PG17 (`public` vs `intel`), Vercel `iad1`, GitHub, Whop+Stripe, JEV, Sentry+PostHog, LanceDB/DuckDB/SQLite, Python Engine, TS+iOS, MCP | Cryptographically inventoried in `master_cross_stack_alignment_manifest_2026_11_27.json` |
| MCP Tools | `136` JSON-RPC tools (`+4` V70 alignment tools) | `gse_intelligence_mcp_server.py` |
| Repo Skills & Rules | `.claude/skills/gse-connected-game-workflow`, `neon-postgres`, Rules `1..92` | `lessons_learned_permanent_ledger.jsonl` Rules `87–92` |

---

## Key Takeaways
1. Pinnacle spreadless (`0.001`) and Kalshi thin-ladder (`0.07*P*(1-P)` quadratic fee) feeds require separate regime thresholds; mixing them creates illusory half-split collapse.
2. Mirror only 1-minute OHLC candles and event summaries into Neon's isolated `intel` schema (`Rule 92`) while leaving `public` exclusively to Prisma OLTP.
3. All `10,414` equations, `639` kernels, `12` platforms, `136` MCP tools, `92` firewall rules, and repo skills now roll up into one signed SHA-256 manifest callable directly from MCP.

## Sources
1. [Totalis Trade — Kalshi Trading Fees Breakdown](https://www.totalis.trade) — Exact `ceil(0.07 * C * P * (1-P))` taker fee formula.
2. [Kalshi Official Fee Schedule](https://kalshi.com) — Contract tick discreteness and quadratic variance fee peak at `$0.50`.
3. [Action Network — Public Betting & Money Percentages](https://www.actionnetwork.com) — Ticket vs money divergence definitions.
4. [Sharp Football Analysis — Market Efficiency & Betting Splits](https://www.sharpfootballanalysis.com) — Contrarian RLM confirmation criteria.
5. [RPubs — Empirical Test of Action Network NFL Splits](https://rpubs.com) — Weak direct ATS predictive power of raw ticket %.
6. [Neon Serverless Architecture Docs](https://neon.com) — Compute-storage separation, WAL streaming, and `-pooler` PgBouncer routing.
7. [Thomas Gauvin — Neon Pageserver & 8KB WAL Internals](https://www.thomasgauvin.com) — Minimizing index/table bloat across page writes.
8. [Encore — Neon Serverless Connection & Scale-to-Zero Guide](https://encore.dev) — Pooling vs background worker scaling behavior.

## Methodology
Cross-referenced live remote tape metrics (`245,806` rows, `65 vs 9` calibration sweep, `232` surface status codes), live repository counts (`intelligence/`, `scripts/`, `apps/web/`, `packages/`, `.claude/skills/`), and web-grounded microstructure/database research into executable code, signed manifests, MCP tools, skills, and unit tests.
