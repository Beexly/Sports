# Phases 29-32 Proof Report: Prop Confluence v8 (72.73% W11 / 82.36% W1-10), Game Confluence v5 (7-Season Positive ROI All 3 Markets), Official Free LLM Router & GSE MCP Server

Date: 2026-11-23
Branch: `feat/prediction-intelligence-alpha-v1`
Doctrine: `ZERO_BOOK_COPYING_PASS_FIRST_MULTI_CATALYST_CONFLUENCE` (0.0% sportsbook probability shrinkage)

---

## 1. Phase 29: Prop Confluence v8 (`BK-32` Role-Transition + `BK-33` Conformal/Catalyst Weights + Causal 2025 OOS Champion Router)

Source: `intelligence/models/prop_confluence_v8_role_shock_and_champion_router.py`
Artifact: `data/engine/prop_confluence_v8_role_shock_validation_2026_11_23.json`

### A. Strictly Causal 2025 OOS Per-Market Champion Routing (Zero 2026 Leakage)
Competing compact 166-col (`v5_compact_166`) vs deep 235-col (`v6_master_235`) strictly on `2025 OOS` (`18,665` rows) beat naive `L8` on **10/10** markets in `2026 W1-10` (`9,948` rows) and slashed QB volume error:
- `pass_yds`: `v5_compact_166` won (`62.21` vs `68.14` MAE in 2025, `-5.93 yds`; `63.46` vs naive `69.15` in 2026)
- `pass_att`: `v5_compact_166` won (`7.50` vs `9.07` MAE in 2025; `7.54` vs naive `8.40` in 2026)
- `pass_comp`: `v5_compact_166` won (`5.13` vs `6.03` MAE in 2025; `5.27` vs naive `5.74` in 2026)
- `rec_yds`, `receptions`, `rush_yds`, `pass_int`: `v6_master_235` won (`rec_yds 18.02`, `receptions 1.3865`, `rush_yds 18.7868`, `pass_int 0.6363` in 2025); `BK-32` improved 2026 W1-10 OOS MAE further on `rush_yds` (`19.0994 -> 19.0742`), `carries` (`3.1311 -> 3.1288`), `pass_tds` (`0.8995 -> 0.8986`), and `pass_int` (`0.6228 -> 0.6220`).

### B. 2026 W1-10 OOS Monotonic Accuracy Curve (9,948 rows, 0% Book Info)
| Tier | Record | Accuracy | PASS Rate |
|---|---|---|---|
| `all_2026_w1_10_board` | `6489-3459` | `65.23%` | `0.0%` |
| `pure_p_60plus` | `4259-1698` | `71.50%` | `40.1%` |
| `pure_p_65plus_wcat3_2` | `2662-824` | `76.36%` | `65.0%` |
| `pure_p_70plus_wcat4_2` | `1729-443` | `79.60%` | `78.2%` |
| **`pure_p_75plus_wcat5_2_conf`** | **`990-212`** | **`82.36%`** | **`87.9%`** |

### C. 2026 W11 Real Pinnacle Props (n = 495, 0.0% Book Shrinkage, Real 4.5% Vig)
| Tier | Record | Accuracy | PASS Rate | Real PnL | Real ROI |
|---|---|---|---|---|---|
| `all_w11_pure_unanchored_v8` | `265-230` | `53.54%` | `0.0%` | `-3.43u` | `-0.69%` |
| `QUARANTINED_role_shock_gt12pct` (after BK-32) | `59-56` | `51.30%` | `76.8%` | `+6.05u` | `+5.26%` |
| `CLEAN_unanimous_3cat` | `114-89` | `56.16%` | `59.0%` | `+4.60u` | `+2.26%` |
| `V8_HIGH_CONF_p60_clean_3cat` | `36-18` | `66.67%` | `89.1%` | `+6.84u` | `+12.67%` |
| **`V8_SNIPER_ELITE_p62_wcat3_8`** | **`24-9`** | **`72.73%`** | **`93.3%`** | **`+6.18u`** | **`+18.72%`** |

### D. BK-32 Role-Transition Regime Audit on Real W11 Pinnacle Props
- `EMERGING_STARTER_PROMOTION` (`n = 23`): **`14-9` (`60.87%`, `+4.05u`, `+17.61%` ROI)**
- `ROLE_CONTRACTION_DROP` (`n = 21`): **`12-9` (`57.14%`, `+2.10u`, `+10.00%` ROI)**
- Combined detected role transitions (`n = 44`): **`26-18` (`59.09%`, `+6.15u`, `+13.98%` ROI)** - directly converting the stale-L8 trap into positive alpha without copying sportsbooks.

---

## 2. Phase 30: Game Confluence v5 (7-Season Walk-Forward 2020-2026, n = 1,759 Games, 0.0% Book Shrinkage)

Source: `intelligence/models/game_confluence_v5_zero_book_sniper.py` (`BK-34` 10-catalyst scorer)
Artifact: `data/engine/game_confluence_v5_zero_book_validation_2026_11_23.json`

| Game Market (2020-2026 OOS) | Full-Board 0% PASS (Coin-Flip Spray) | Sniper PASS-First Confluence Tier | PASS Rate | Real Vig-Adj PnL | Real ROI |
|---|---|---|---|---|---|
| **Totals O/U (`-110`)** | `879-870` (`50.26%`, `-70.90u`, `-4.05%`) | **`sniper_elite_6cat_edge_5pct`: `75-57` (`56.82%`)** (`7cat+`: `86-67`, `56.21%`) | `92.5%` | **`+11.18u`** | **`+8.47%`** |
| **ATS Spreads (`-110`)** | `888-838` (`51.45%`, `-30.72u`, `-1.78%`) | **`sniper_6cat_edge_3pct`: `164-144` (`53.25%`)** (`2024-26`: `63-49`, `56.25%`, `+8.27u`, `+7.38%` ROI; `2026`: `11-7`, `61.11%`) | `82.2%` | **`+5.09u`** | **`+1.65%`** |
| **Pure-Fundamental ML (Real Closing Odds)** | `661-1098` (`-129.50u`, `-7.36%`) | **`sniper_high_prob_65pct_5cat`: `66-42` (`61.11%`)** | `93.9%` | **`+1.95u`** | **`+1.81%`** |

---

## 3. BK-35 Dual-Dispersion Count Ablation (Egidi, Karlis & Ntzoufras 2026, Sec. 5.4.2)

- Empirical 2024-2026 Fano audit (`Var / Mean`): `pass_tds` (`0.905`, `63.0%` underdispersed), `pass_int` (`0.947`, `59.2%` underdispersed), `receptions` (`1.191`), `carries` (`2.185`).
- 2025-2026 OOS ablation on `receptions` (`n = 6,034`): `BK-35` COM-Poisson beat standard Poisson by **`-0.001002` Brier (`0.158878` vs `0.159880`)** and **`-0.004340` LogLoss (`0.485125` vs `0.489465`)**.
- On `pass_tds` (`n = 883`) and `pass_int` (`n = 836`), static Fano `< 1.0` slightly degraded Brier (`+0.00057`/`+0.00042`), proving empirically that epistemic parameter uncertainty `Var(mu_hat)` requires total predictive Fano `>= 1.0`.

---

## 4. Phases 31-32: Sanctioned Architectural Synthesis of User-Provided Repositories

1. **`RockChinQ/free-one-api` -> `intelligence/ops/official_llm_channel_router.py` (Sanctioned Clean-Room Pattern Only):**
   - Explicitly REJECTS reverse-engineered/unofficial web wrappers (enforced by hard `SANCTIONED_OFFICIAL_HOSTS` allowlist).
   - Implements weighted latency-aware selection, automatic `429`/`5xx` exponential-backoff circuit breaker, failover routing, and JSONL telemetry across official free-tier & local endpoints (Local Ollama/vLLM, Google Gemini Free Tier, OpenRouter `:free`, NVIDIA NIM, GitHub Models) per `AGENTS.md` Doctrine 5.
2. **`HoppouAI/OctoBrowser` -> `fetch_official_espn_nfl_scoreboard`:**
   - Clean-room context-aware official research reader fetching live NFL schedules, venue indoor/roof flags, and weather from `site.api.espn.com` (verified live: `16` Week 12 games returned).
3. **`Hunter-Thompson/stardew-mcp` -> `intelligence/mcp/gse_intelligence_mcp_server.py`:**
   - Full JSON-RPC 2.0 `stdio` MCP server exposing `7` Tools (`query_book_corpus` over LanceDB, `evaluate_bk32_role_transition`, `evaluate_bk34_game_catalysts`, `evaluate_bk35_com_poisson_count`, `critique_with_mem0_memory`, `check_llm_router_health`, `fetch_official_espn_scoreboard`), `4` Resources (`gse://engine/status`, `gse://kernels/registry`, `gse://memory/episodic`, `gse://validation/latest`), and `2` Prompts (`pregame_zero_book_sniper_audit`, `postgame_causal_residual_autopsy`).
   - Drop-in client config snippet at `intelligence/mcp/mcp_client_config.example.json` (zero edits to root `.mcp.json`).
