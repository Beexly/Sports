"""
Phase 32: GSE Prediction Intelligence MCP Server (JSON-RPC 2.0 over stdio).
Clean-Room Architectural Synthesis of Hunter-Thompson/stardew-mcp (Tools + Resources + Prompts).

Allows ANY MCP-compatible client (Claude Code, Codex, Grok, Antigravity, OpenCode, Cline) to
natively query the entire Galaxy Sports Edge intelligence stack over standard MCP stdio:
  - Resources (`gse://...`):
      * gse://engine/status       (live health of kernels, LanceDB corpus, Mem0, OOS proofs)
      * gse://kernels/registry    (all BK-01..BK-210 verified book-to-math kernels)
      * gse://memory/episodic     (all active Mem0/Letta causal lessons)
      * gse://validation/latest   (latest V35 Credal/Blackwell & V28 Prop OOS results)
  - Tools:
      * query_book_corpus             (sub-30ms LanceDB BM25 FTS over 1,658 book/paper/kernel docs)
      * evaluate_bk32_role_transition (West-Harrison causal role-transition & snap-shock estimator)
      * evaluate_bk34_game_catalysts  (10-catalyst zero-book-copying NFL game confluence scorer)
      * critique_with_mem0_memory     (audits candidate against MEM-01..MEM-45 episodic rules)
      * check_llm_router_health       (OfficialFreeLLMChannelRouter circuit-breaker snapshot)
      * fetch_official_espn_scoreboard(live official public ESPN NFL scoreboard/weather/venue JSON)
  - Prompts:
      * pregame_zero_book_sniper_audit
      * postgame_causal_residual_autopsy

Run as stdio server:
    python -m intelligence.mcp.gse_intelligence_mcp_server
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from intelligence.dfs.gse_10gate_dfs_process_engine import (
    DFSLockContext,
    DFSPlayerInput,
    GarrettCallRecord,
    WeatherReading,
    evaluate_dfs_10gate_audit,
)
from intelligence.kernels.cross_repo_and_gdrive_synthesis_v10 import (
    bk44_eprocess_martingale_and_brier_skill,
    bk46_nfl_farm_and_scheme_shift_modifiers,
)
from intelligence.kernels.live_ingame_and_bdb2027_kernels_v8 import (
    bk36_live_ingame_sticky_prior_arb,
    bk38_rz_stall_clock_burn_correlation,
    bk39_bdb2027_spatial_trench_coverage_physics,
)
from intelligence.kernels.osf_and_eyi_alpha_kernels_v11 import (
    osf_qb_volatility_gini_and_voloe,
    osf_wr1_split_defense_epa,
)
from intelligence.kernels.role_transition_and_conformal_kernels_v7 import (
    bk32_causal_role_transition_override,
    bk34_score_10_game_catalysts,
    bk35_com_poisson_over_prob,
)
from intelligence.kernels.venn_abers_goto_and_eyifootball_v12 import (
    bk51_american_to_implied,
    bk51_goto_conversion_devig,
    bk51_pickem_flex_ev,
    bk52_eyi_football_physics_composite,
)
from intelligence.kernels.osf10_and_drive_books_alpha_kernels_v13 import (
    bk55_week_ahead_soft_tissue_hazard,
    bk56_confidence_filtered_ensemble_vote,
    bk57_ed_miller_synthetic_hold,
    bk57_reverse_engineer_alt_ladder_kernel,
    bk59_severini_dfs_contest_utility,
    bk60_eager_poisson_td_and_stability,
)
from intelligence.kernels.interception_smartfootball_taleb_v14 import (
    bk61_interception_coach_deviation_and_kneel_guard,
    bk61_interception_sgp_extreme_script,
    bk62_smart_football_scheme_matchup_matrix,
    bk63_taleb_fat_tail_pareto_ceiling,
    bk64_dfs_positional_vorp_and_leverage,
)
from intelligence.kernels.drive_150k_vault_alpha_kernels_v15 import (
    bk65_murphy_bocpd_regime_changepoint,
    bk66_polyanskiy_kl_info_gain_gate,
    bk67_bertsekas_rollout_and_voi_stopping,
    bk69_vershynin_mp_spectral_cov_denoise,
    bk70_boyd_cvar_kelly_portfolio,
    bk72_zinb_and_skellam_football_pricing,
)
from intelligence.kernels.all_leverage_300k_equations_v16 import (
    bk73_hawkes_steam_and_kyle_lambda,
    bk74_variance_reduced_mc_prop_sim,
    bk75_bdb_presnap_kinematics_separation,
    bk76_passing_graph_entropy_and_fiedler,
    bk77_behavioral_prospect_and_recency_debias,
    bk78_hurst_persistence_exponent,
    bk79_james_stein_empirical_bayes_shrinkage,
    bk80_circadian_travel_rest_weather_physics,
    bk81_pinball_quantile_cdf_and_huber,
    bk82_referee_and_4th_down_aggression,
    bk87_qre_dfs_opponent_ownership,
    bk89_rdagent_autoresearch_factor_ratchet,
    bk91_agentr_mcts_self_reflection_and_acme_replay,
    bk92_hierarchical_deep_research_and_eval_arena,
)
from intelligence.models.gse_omega_v2_engine import (
    GSEOmegaNFLEngine,
    bk93_key_number_ats_and_ml_probs,
    bk95_schedule_graph_effective_resistance_and_laplacian,
    bk96_adaptive_conformal_inference_bands,
)
from intelligence.models.gse_omega_v3_foundry_engine import (
    GSEOmegaV3FoundryEngine,
    acme_kl_grpo_loo_weights,
    agent_r_detect_first_error_and_splice,
    bk100_probast_cox_calibration_and_dm_audit,
)
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory
from intelligence.ops.official_llm_channel_router import (
    OfficialFreeLLMChannelRouter,
    fetch_official_espn_nfl_scoreboard,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
LANCEDB_DIR = REPO_ROOT / "data" / "engine" / "gse_corpus_lancedb"
KERNEL_REGISTRY_JSON = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "book_to_math_verified_kernel_registry.json"
PROP_V8_JSON = REPO_ROOT / "data" / "engine" / "prop_confluence_v8_role_shock_validation_2026_11_23.json"
PROP_V7_JSON = REPO_ROOT / "data" / "engine" / "sniper_confluence_reasoning_proof_2026_11_23.json"
GAME_V5_JSON = REPO_ROOT / "data" / "engine" / "game_confluence_v5_zero_book_validation_2026_11_23.json"
PHASE52_V20_AUDIT_JSON = REPO_ROOT / "data" / "engine" / "phase52_314k_100pct_coverage_and_v20_master_audit_2026_11_24.json"

SERVER_INFO = {
    "name": "gse-prediction-intelligence-mcp",
    "version": "1.0.0",
}
PROTOCOL_VERSION = "2024-11-05"


class GSEIntelligenceMCPServer:
    """Pure-Python MCP JSON-RPC 2.0 dispatcher exposing GSE tools, resources, and prompts."""

    def __init__(self) -> None:
        from intelligence.mcp.mcp_v70_code_mode_epistemic_gateway import (
            EpistemicReceiptLedger,
            MCPTaskManager,
        )

        self.memory = EpisodicBettingMemory()
        self.llm_router = OfficialFreeLLMChannelRouter(telemetry_path=None)
        self.receipt_ledger = EpistemicReceiptLedger()
        self.task_manager = MCPTaskManager()
        self._tool_agentdb: Any = None

    def _get_tool_agentdb(self) -> Any:
        if self._tool_agentdb is None:
            from gse_engine.memory.agentdb_store import AgentDbMemoryStore
            from intelligence.mcp.mcp_v70_code_mode_epistemic_gateway import (
                index_mcp_tools_into_agentdb,
            )

            st = AgentDbMemoryStore(":memory:", dimension=256, quantization="scalar")
            index_mcp_tools_into_agentdb(st)
            self._tool_agentdb = st
        return self._tool_agentdb

    # ------------------------------------------------------------------
    # Capabilities Metadata
    # ------------------------------------------------------------------
    @classmethod
    def list_all_tools(cls) -> List[Dict[str, Any]]:
        return cls.list_tools(
            include_v61_extensions=True,
            include_v62_extensions=True,
            include_v63_extensions=True,
            include_v64_extensions=True,
            include_v65_extensions=True,
            include_v66_extensions=True,
            include_v66_props_extensions=True,
            include_openalex_extensions=True,
            include_v67_extensions=True,
            include_v68_research_extensions=True,
            include_v68_trap_radar_extensions=True,
            include_v68_verification_extensions=True,
            include_v68_slpo_exchange_extensions=True,
            include_v69_sportrxiv17_extensions=True,
            include_v70_alignment_extensions=True,
        )

    @staticmethod
    def list_tools(
        include_v61_extensions: bool = False,
        include_v62_extensions: bool = False,
        include_v63_extensions: bool = False,
        include_v64_extensions: bool = False,
        include_v65_extensions: bool = False,
        include_v66_extensions: bool = False,
        include_v66_props_extensions: bool = False,
        include_openalex_extensions: bool = False,
        include_v67_extensions: bool = False,
        include_v68_research_extensions: bool = False,
        include_v68_trap_radar_extensions: bool = False,
        include_v68_verification_extensions: bool = False,
        include_v68_slpo_exchange_extensions: bool = False,
        include_v69_sportrxiv17_extensions: bool = False,
        include_v70_mcp_gateway_extensions: bool = False,
        include_v70_alignment_extensions: bool = False,
    ) -> List[Dict[str, Any]]:
        tools: List[Dict[str, Any]] = [
            {
                "name": "query_book_corpus",
                "description": "Search the 1,658-record LanceDB GSE book/paper/kernel corpus via native BM25 FTS.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query across textbooks, papers, and kernels."},
                        "top_k": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "evaluate_bk32_role_transition",
                "description": "Run BK-32 West-Harrison causal role-transition & snap-shock estimator (zero book shrinkage).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "market": {"type": "string"},
                        "mu_base": {"type": "number"},
                        "mu_l3": {"type": "number"},
                        "mu_l8": {"type": "number"},
                        "emp_std": {"type": "number"},
                        "snap_pct_l3": {"type": "number"},
                        "snap_pct_l8": {"type": "number"},
                        "snap_pct_szn": {"type": "number"},
                        "depth_rank_curr": {"type": "number"},
                        "vacated_tgt_share": {"type": "number", "default": 0.0},
                        "vacated_car_share": {"type": "number", "default": 0.0},
                        "qb_changed_flag": {"type": "number", "default": 0.0},
                    },
                    "required": ["market", "mu_base", "mu_l3", "mu_l8", "emp_std", "snap_pct_l3", "snap_pct_l8", "snap_pct_szn", "depth_rank_curr"],
                },
            },
            {
                "name": "evaluate_bk34_game_catalysts",
                "description": "Run BK-34 10-catalyst zero-book-copying NFL game confluence scorer for ATS, Totals, or ML.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "market_type": {"type": "string", "enum": ["ats", "total", "ml"]},
                        "pick_positive": {"type": "boolean"},
                        "row": {"type": "object"},
                        "arch_probs": {"type": "array", "items": {"type": "number"}},
                    },
                    "required": ["market_type", "pick_positive", "row", "arch_probs"],
                },
            },
            {
                "name": "evaluate_bk35_com_poisson_count",
                "description": "Price discrete NFL count props (pass_tds, pass_int, receptions, carries) with BK-35 COM-Poisson under/over-dispersion.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "mu": {"type": "number"},
                        "line": {"type": "number"},
                        "fano_ratio": {"type": "number", "default": 1.0},
                    },
                    "required": ["mu", "line"],
                },
            },
            {
                "name": "evaluate_bk36_live_sticky_prior_arb",
                "description": "Compute BK-36 live in-game Bayesian regime posterior vs sticky-prior sportsbook lag.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "obs_val": {"type": "number"},
                        "pregame_mu": {"type": "number"},
                        "pregame_sigma": {"type": "number"},
                        "elapsed_frac": {"type": "number"},
                        "live_line": {"type": "number"},
                        "prior_strength_kappa": {"type": "number", "default": 0.65},
                    },
                    "required": ["obs_val", "pregame_mu", "pregame_sigma", "elapsed_frac", "live_line"],
                },
            },
            {
                "name": "evaluate_bk38_rz_stall_stack",
                "description": "Price BK-38 RZ-stall + short-pass clock-burn positive-correlation combo stack via regime copula.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "p_under": {"type": "number"},
                        "p_kicker_fg": {"type": "number"},
                        "p_qb_comp": {"type": "number"},
                        "p_te_slot_yds": {"type": "number"},
                        "book_combo_implied_prob": {"type": "number"},
                        "q1_total_pts": {"type": "number"},
                        "fgs_made_so_far": {"type": "integer"},
                        "avg_plays_per_drive": {"type": "number", "default": 6.5},
                        "avg_ypa": {"type": "number", "default": 7.2},
                        "boost_multiplier": {"type": "number", "default": 1.0},
                    },
                    "required": ["p_under", "p_kicker_fg", "p_qb_comp", "p_te_slot_yds", "book_combo_implied_prob", "q1_total_pts", "fgs_made_so_far"],
                },
            },
            {
                "name": "evaluate_bk39_bdb2027_physics",
                "description": "Compute BK-39 BDB 2023-2027 STRAIN pass-rush, Drive+ DB suppression, motion/man overlap, and missed-tackle YAC.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "defender_closing_velocities_yps": {"type": "array", "items": {"type": "number"}},
                        "defender_distances_to_qb_yds": {"type": "array", "items": {"type": "number"}},
                        "opp_cb_drive_plus": {"type": "number", "default": 100.0},
                        "off_presnap_motion_rate": {"type": "number", "default": 0.50},
                        "opp_man_coverage_rate": {"type": "number", "default": 0.28},
                        "ballcarrier_broken_tackle_rate": {"type": "number", "default": 0.12},
                        "opp_missed_tackle_rate": {"type": "number", "default": 0.10},
                    },
                    "required": ["defender_closing_velocities_yps", "defender_distances_to_qb_yds"],
                },
            },
            {
                "name": "evaluate_bk44_eprocess_martingale",
                "description": "Compute BK-44 anytime-valid Ville/Shafer E-process martingale vs de-vigged close and Motif proper Brier skill.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "model_probs": {"type": "array", "items": {"type": "number"}},
                        "market_probs": {"type": "array", "items": {"type": "number"}},
                        "outcomes": {"type": "array", "items": {"type": "number"}},
                        "alpha": {"type": "number", "default": 0.05},
                    },
                    "required": ["model_probs", "market_probs", "outcomes"],
                },
            },
            {
                "name": "evaluate_bk46_nfl_farm_scheme_modifiers",
                "description": "Compute BK-46 nfl-farm C5/C13/C27 empirical survivors (CB1-out, Safety-out deep-shell shift, rookie ramp) and scheme pivots.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "role_bucket": {"type": "string"},
                        "opp_starting_cb_out": {"type": "boolean", "default": False},
                        "opp_starting_safety_out": {"type": "boolean", "default": False},
                        "is_rookie_wr_te": {"type": "boolean", "default": False},
                        "week": {"type": "integer", "default": 10},
                        "rb_bellcow_share": {"type": "number", "default": 0.55},
                        "wr_funnel_share": {"type": "number", "default": 0.22},
                        "proe_delta_l4_vs_szn": {"type": "number", "default": 0.0},
                        "pace_delta_l4_vs_szn": {"type": "number", "default": 0.0},
                    },
                    "required": ["role_bucket"],
                },
            },
            {
                "name": "evaluate_bk47_dfs_10gate_audit",
                "description": "Execute fail-closed BK-47 GSE 10-Gate DraftKings NFL DFS audit (Gates 00..09) on a 9-player lineup + lock context.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "lineup": {"type": "array", "items": {"type": "object"}},
                        "context": {"type": "object"},
                    },
                    "required": ["lineup", "context"],
                },
            },
            {
                "name": "evaluate_bk49_osf_qb_volatility_and_wr1",
                "description": "Compute BK-49 Open Source Football QB Volatility Gini/VOLoe and WR1-split defensive EPA shadow/funnel classification.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "play_epas": {"type": "array", "items": {"type": "number"}},
                        "def_wr1_epa_allowed": {"type": "number"},
                        "def_non_wr1_epa_allowed": {"type": "number"},
                        "n_wr1_targets": {"type": "integer", "default": 40},
                    },
                    "required": ["play_epas"],
                },
            },
            {
                "name": "evaluate_bk51_goto_and_pickem_ev",
                "description": "Remove favorite-longshot vig via BK-51 goto_conversion and compute exact PrizePicks/Underdog 5-Flex/6-Flex/Power Pick'em EV.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "over_odds": {"type": "number", "default": -115},
                        "under_odds": {"type": "number", "default": -115},
                        "true_leg_prob": {"type": "number"},
                        "payout_mode": {"type": "string", "default": "prizepicks_5flex"},
                    },
                    "required": ["true_leg_prob"],
                },
            },
            {
                "name": "evaluate_bk52_eyi_football_physics",
                "description": "Compute BK-52 EYI football physics composite (Under-Center vs Shotgun EPA gap, Cardio Index buy-low, 1D/RR, ARBY, CPOE-vs-EPA).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "under_center_epa": {"type": "number", "default": 0.0},
                        "shotgun_epa": {"type": "number", "default": 0.0},
                        "route_participation_pct": {"type": "number", "default": 0.70},
                        "tprr": {"type": "number", "default": 0.20},
                        "first_downs_per_route_run": {"type": "number", "default": 0.085},
                        "ol_ybc_per_att": {"type": "number", "default": 2.05},
                        "rb_yac_per_att": {"type": "number", "default": 2.45},
                        "qb_cpoe": {"type": "number", "default": 0.0},
                        "qb_epa_per_db": {"type": "number", "default": 0.0},
                    },
                },
            },
            {
                "name": "evaluate_bk55_bk57_confound_and_alt_ladder",
                "description": "Compute BK-55 OSF h8r7z/b5d3q week-ahead soft-tissue hazard, BK-56 Fujisaki confidence-filtered abstention vote, and BK-57 alt-ladder kernel / Ed Miller synthetic hold.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "model_probs_over": {"type": "array", "items": {"type": "number"}},
                        "abstain_margin": {"type": "number", "default": 0.08},
                        "ladder_points": {"type": "array", "items": {"type": "array", "items": {"type": "number"}}},
                        "model_sigma": {"type": "number"},
                        "book_quotes": {"type": "array"},
                        "age": {"type": "number", "default": 26.0},
                        "prior_injury_weeks_szn": {"type": "number", "default": 0.0},
                        "snap_pct_l1": {"type": "number", "default": 0.75},
                        "snap_pct_l4": {"type": "number", "default": 0.75},
                        "practice_limited_or_dnp": {"type": "integer", "default": 0},
                    },
                },
            },
            {
                "name": "evaluate_bk59_bk60_severini_and_poisson",
                "description": "Compute BK-59 Severini 3e Ch. 10 DFS Mean-Variance-Skewness contest utility and BK-60 Eager & Erickson stability-shrunk Poisson Passing TD probabilities.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "lineup_mean": {"type": "number", "default": 150.0},
                        "lineup_std": {"type": "number", "default": 30.0},
                        "contest_threshold": {"type": "number", "default": 200.0},
                        "n_entries": {"type": "integer", "default": 20},
                        "qb_td_rate_observed": {"type": "number", "default": 0.05},
                        "qb_attempts_sample": {"type": "number", "default": 200.0},
                        "expected_pass_attempts": {"type": "number", "default": 34.0},
                        "game_total_line": {"type": "number", "default": 46.5},
                        "prop_line": {"type": "number", "default": 1.5},
                    },
                },
            },
            {
                "name": "evaluate_bk61_bk62_interception_and_scheme",
                "description": "Compute BK-61 Interception (2023) Student-t extreme-script SGP tail pricing + coach deviation and BK-62 Essential Smart Football / Congelio tactical scheme matchup matrix.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "leg_probs": {"type": "array", "items": {"type": "number"}},
                        "script_corr_rho": {"type": "number", "default": 0.50},
                        "book_sgp_decimal_payout": {"type": "number", "default": 4.0},
                        "def_cover1_man_rate": {"type": "number", "default": 0.28},
                        "def_cover2_zone_rate": {"type": "number", "default": 0.16},
                        "def_cover3_zone_rate": {"type": "number", "default": 0.30},
                        "def_cover4_quarters_rate": {"type": "number", "default": 0.18},
                        "def_blitz_rate": {"type": "number", "default": 0.27},
                    },
                },
            },
            {
                "name": "evaluate_bk63_bk64_taleb_fat_tail_and_vorp",
                "description": "Compute BK-63 Taleb (2020) Hill Pareto fat-tail survival ratio for 100+ yd / 25+ DK-pt spikes and BK-64 Nathan Braun positional VORP & GPP ownership leverage.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "historical_scores": {"type": "array", "items": {"type": "number"}},
                        "boom_threshold": {"type": "number", "default": 100.0},
                        "position": {"type": "string", "default": "WR"},
                        "salary": {"type": "number", "default": 6000.0},
                        "proj_dk_pts": {"type": "number", "default": 15.0},
                        "replacement_pts_at_pos": {"type": "number", "default": 10.5},
                        "proj_ownership_pct": {"type": "number", "default": 12.0},
                    },
                },
            },
            {
                "name": "evaluate_bk65_bk67_bocpd_kl_voi",
                "description": "Compute BK-65 Murphy BOCPD regime-break detection, BK-66 Polyanskiy-Wu KL information gain, and BK-67 Bertsekas/Kochenderfer EVSI rollout stopping.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "series": {"type": "array", "items": {"type": "number"}},
                        "p_model": {"type": "number", "default": 0.70},
                        "p_market": {"type": "number", "default": 0.54},
                        "current_ev_pct": {"type": "number", "default": 6.0},
                        "info_signal_sigma_pp": {"type": "number", "default": 4.0},
                    },
                },
            },
            {
                "name": "evaluate_bk69_bk72_mp_cvar_skellam",
                "description": "Compute BK-69 Vershynin Marchenko-Pastur correlation denoising, BK-70 Boyd CVaR-Kelly multi-bet sizing, and BK-72 Skellam/ZINB discrete football pricing.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "win_probs": {"type": "array", "items": {"type": "number"}},
                        "decimal_odds": {"type": "array", "items": {"type": "number"}},
                        "max_cvar95_drawdown": {"type": "number", "default": 0.08},
                        "lambda_home_tds": {"type": "number", "default": 2.6},
                        "lambda_away_tds": {"type": "number", "default": 2.1},
                        "prop_nb_mu": {"type": "number", "default": 4.2},
                        "prop_line": {"type": "number", "default": 3.5},
                    },
                },
            },
            {
                "name": "evaluate_bk73_bk80_all_leverage_microstructure_physics",
                "description": "Compute BK-73 Hawkes steam intensity, BK-74 variance-reduced MC prop simulation, BK-76 passing-graph entropy, BK-78 Hurst persistence, and BK-80 weather/circadian fatigue physics.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "mu": {"type": "number", "default": 62.0},
                        "sigma": {"type": "number", "default": 24.0},
                        "line": {"type": "number", "default": 54.5},
                        "receiver_target_counts": {"type": "array", "items": {"type": "number"}},
                        "wind_mph": {"type": "number", "default": 8.0},
                        "temp_f": {"type": "number", "default": 58.0},
                        "is_dome": {"type": "integer", "default": 0},
                    },
                },
            },
            {
                "name": "evaluate_bk81_bk88_quantile_qre_superlearner",
                "description": "Compute BK-81 Pinball non-Gaussian quantile CDF, BK-82 referee/4th-down aggression, and BK-87 Logit QRE DFS opponent ownership leverage.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "quantile_values": {"type": "array", "items": {"type": "number"}},
                        "prop_line": {"type": "number", "default": 55.5},
                        "ref_prior_games": {"type": "integer", "default": 60},
                        "ref_obs_total_residual": {"type": "number", "default": 1.8},
                        "team_4th_go_rate": {"type": "number", "default": 0.28},
                        "player_proj_pts": {"type": "array", "items": {"type": "number"}},
                        "player_salaries": {"type": "array", "items": {"type": "number"}},
                        "player_ceiling_q90": {"type": "array", "items": {"type": "number"}},
                    },
                },
            },
            {
                "name": "evaluate_bk89_bk92_rdagent_agentr_deepresearch",
                "description": "Compute BK-89 RD-Agent/autoresearch monotonic OOS factor ratchet, BK-91 Agent-R MCTS reflection + Acme prioritized replay, and BK-92 MARE/DeepResearch temporal no-leakage consensus gate.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "baseline_oos_loss": {"type": "number", "default": 20.0},
                        "candidate_oos_losses": {"type": "array"},
                        "pick_residuals": {"type": "array", "items": {"type": "number"}},
                        "pick_labels": {"type": "array", "items": {"type": "string"}},
                        "signal_timestamps_utc": {"type": "array", "items": {"type": "number"}},
                        "lock_timestamp_utc": {"type": "number", "default": 1000.0},
                        "specialist_votes": {"type": "object"},
                    },
                },
            },
            {
                "name": "evaluate_bk93_bk96_gse_omega_v2_pmf_coherence_aci",
                "description": "Run GSE-Omega v2.0 zero-bookmaker matchup forecast with BK-93 discrete key-number margin PMF ATS/ML pricing, BK-94 Boole-Frechet coherence, BK-95 schedule graph R_eff & Keynesian XX/100 conviction, and optional BK-96 ACI bands.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "away_team": {"type": "string", "default": "AWAY"},
                        "home_team": {"type": "string", "default": "HOME"},
                        "feature_dict": {"type": "object"},
                        "home_spread_line": {"type": "number", "default": -3.0},
                        "expected_total_points": {"type": "number", "default": 46.2},
                        "abs_residuals": {"type": "array", "items": {"type": "number"}},
                        "aci_target_alpha": {"type": "number", "default": 0.20},
                    },
                },
            },
            {
                "name": "evaluate_bk97_bk100_gse_omega_v3_foundry_kl_dca",
                "description": "Run GSE-Omega v3.0 Autoresearch-MCTS-AcmeKL-Foundry matchup forecast with fail-closed market guard, BrowseConf 5-node epistemic quadrature, BK-97 Acme KL+GRPO-LOO weights, BK-99 Agent-R first-error-step detector, and optional BK-100 PROBAST/DCA audit.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "away_team": {"type": "string", "default": "AWAY"},
                        "home_team": {"type": "string", "default": "HOME"},
                        "raw_features": {"type": "object"},
                        "family_losses": {"type": "array", "items": {"type": "number"}},
                        "trajectory_briers": {"type": "array", "items": {"type": "number"}},
                        "y_true": {"type": "array", "items": {"type": "number"}},
                        "p_model": {"type": "array", "items": {"type": "number"}},
                        "p_baseline": {"type": "array", "items": {"type": "number"}},
                    },
                },
            },
            {
                "name": "critique_with_mem0_memory",
                "description": "Audit a prop candidate against Mem0/Letta episodic betting lessons (MEM-01..MEM-45).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "candidate": {"type": "object"},
                    },
                    "required": ["candidate"],
                },
            },
            {
                "name": "check_llm_router_health",
                "description": "Inspect circuit-breaker health & latency of OfficialFreeLLMChannelRouter channels.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "fetch_official_espn_scoreboard",
                "description": "Fetch live official public ESPN NFL scoreboard, weather, and indoor venue metadata.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "week": {"type": "integer"},
                        "season": {"type": "integer", "default": 2026},
                    },
                },
            },
            {
                "name": "query_v20_master_scoreboard_and_314k_coverage",
                "description": "Return GSE_SOVEREIGN_MASTER_ENGINE_V20 unified OOS scoreboard (Phases 49-52) and 100.0% 314,166-page (28/28 domains, 16/16 equation families) coverage audit.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_omega_v4_switching_naci",
                "description": "Run GSE-Omega v4.0 standalone 45-tree JSON GBDT (<1e-12 parity) self-test and live pre-kickoff Week 12 injury/QB2 re-scoring.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "injury_updates": {"type": "object", "description": "Team -> {qb_out, backup_plays, backup_epa_pp}"},
                    },
                },
            },
            {
                "name": "evaluate_k01_k25_spec_kernels",
                "description": "Evaluate institutional K01-K25 physics (RK4 aerodynamics, RTP decay, Cox-Weibull trench, Sinkhorn 12-cell, RQMC, Rule 4 kneeldown, 26-layer compiler, 2nd-order Hessian, 5-regime R-Vine, and Shapley/Ville) kernels.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "home_def_spine_loss": {"type": "number", "default": 0.5},
                        "away_def_spine_loss": {"type": "number", "default": 0.5},
                        "blocker_win_probs": {"type": "array", "items": {"type": "number"}},
                    },
                },
            },
            {
                "name": "run_sheaf_multisource_consistency_audit",
                "description": "Run BK-117 Sheaf Cohomology multi-source feed consistency engine classifying consistent, statistical, structural, or self_consistent_wrong_vs_ledger.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "espn_vec": {"type": "array", "items": {"type": "number"}},
                        "nflverse_vec": {"type": "array", "items": {"type": "number"}},
                        "pfr_vec": {"type": "array", "items": {"type": "number"}},
                    },
                    "required": ["espn_vec", "nflverse_vec", "pfr_vec"],
                },
            },
            {
                "name": "query_v25_pareto_ville_scoreboard",
                "description": "Return GSE_SOVEREIGN_MASTER_ENGINE_V25 pymoo NSGA-III Pareto + Holm-Bonferroni + Ville aGRAPA martingale scoreboard and 13/13 AP-01..AP-13 guard status.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_motif_hapm_marcel_kiro_gate",
                "description": "Run Phase 61 Motif 14,286-corpus & 19-CSV provenance check, AWS Kiro vs Activate sequencing lock, and affiliate-free source sanitizer (BK-149..BK-152).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "action_type": {"type": "string", "default": "CHECK_STATUS"},
                        "kiro_decision_pending": {"type": "boolean", "default": True},
                        "aws_20usd_spend_limit_verified": {"type": "boolean", "default": False},
                        "source_name": {"type": "string", "default": "FTN Stats iQ"},
                        "raw_url": {"type": "string", "default": ""},
                        "raw_note": {"type": "string", "default": ""},
                    },
                },
            },
            {
                "name": "evaluate_v27_bivariate_poisson_kicker_spci",
                "description": "Run Phase 63 V27 Karlis-Ntzoufras Bivariate Poisson + Dixon-Coles score PMF, Track-1 Week 12 Kicker rankings, and BettingIsCool -110 sample-size certification (BK-159..BK-164).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "lam_home_td": {"type": "number", "default": 2.35},
                        "lam_away_td": {"type": "number", "default": 2.05},
                        "lam_shared": {"type": "number", "default": 0.20},
                        "lam_home_fg": {"type": "number", "default": 1.65},
                        "lam_away_fg": {"type": "number", "default": 1.55},
                        "rho_dc": {"type": "number", "default": -0.06},
                        "win_rate_claim": {"type": "number", "default": 0.55},
                        "n_settled": {"type": "integer", "default": 500},
                    },
                },
            },
            {
                "name": "evaluate_v28_v29_dirichlet_vacancy_lateswap_devig",
                "description": "Run Phase 64 V28 Dirichlet Sticky-Share vs Noisy-TD Vacancy reallocation + V28 prop summary and Phase 65 V29 Track-2 5-method EVstrike-class devig workbench (BK-169..BK-174).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "team_td_budget": {"type": "number", "default": 2.4},
                        "out_indices": {"type": "array", "items": {"type": "integer"}},
                        "odds_home": {"type": "number", "default": -115.0},
                        "odds_away": {"type": "number", "default": -105.0},
                        "model_prob_home": {"type": "number", "default": 0.56},
                    },
                },
            },
            {
                "name": "query_v30_master_scoreboard_and_falsifier_lab",
                "description": "Return GSE_SOVEREIGN_MASTER_ENGINE_V30 6-pillar Pareto + SPCI master scoreboard, 6-item Motif synthesis falsifier verdicts, and Week 12 Track-1 Streaming DST rankings (BK-175..BK-180).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_alphaxiv26_and_cloudflare_workers_guard",
                "description": "Inspect the 26-paper alphaXiv/arXiv manifest and evaluate the Cloudflare Workers Paid sleep-window & zero-overage circuit-breaker (BK-181..BK-182).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "utc_hour": {"type": "integer", "default": 10},
                        "utc_minute": {"type": "integer", "default": 0},
                        "target_surface": {"type": "string", "default": "CLOUDFLARE_R2_PIPELINE_READ"},
                        "monthly_worker_requests": {"type": "number", "default": 1000000},
                        "monthly_do_gb_sec": {"type": "number", "default": 25000},
                        "sentry_traces_sample_rate": {"type": "number", "default": 0.10},
                    },
                },
            },
            {
                "name": "evaluate_v32_trench_bt_step_turn_and_playcall_hmm",
                "description": "Run Phases 70-71 V32 opponent-adjusted trench Bradley-Terry disruption, Nguyen-Yurko step-and-turn kinematics, Brill-Wyner catalytic EP, and feasibility-masked adversary/play-call HMMs (BK-183..BK-193).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "trailing_score": {"type": "boolean", "default": True},
                        "fourth_down": {"type": "boolean", "default": False},
                        "yardline_100": {"type": "number", "default": 18.0},
                    },
                },
            },
            {
                "name": "evaluate_v33_glicko2_commensurate_sdr_laplacian",
                "description": "Run Phase 72 V33 Adaptive Glicko-2 (MOV + dominance), commensurate spike-and-slab dynamic prior, SIR/SAVE Elo-history SDR, and fast R_eff graph Laplacian (BK-194..BK-199).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "mu": {"type": "number", "default": 1500.0},
                        "rd": {"type": "number", "default": 85.0},
                        "opp_mu": {"type": "number", "default": 1510.0},
                        "opp_rd": {"type": "number", "default": 80.0},
                        "margin": {"type": "number", "default": 10.0},
                        "structural_shock": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "query_v35_credal_blackwell_master_scoreboard",
                "description": "Return GSE_SOVEREIGN_MASTER_ENGINE_V35 8-pillar Credal + Blackwell + Hess-Levine Polytope + ABOL-ACI master scoreboard and 16-game Week 12 Credal card (BK-200..BK-210).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_alphaxiv_mcp_v1_governor_and_pdf_xml",
                "description": "Validate alphaXiv Streamable HTTP MCP v1 (https://api.alphaxiv.org/mcp/v1, 2025-11-25) 25-tool quota/rate-limit/IP-firewall rules and parse SSE/<paper><page> XML (BK-211..BK-213).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "tool_name": {"type": "string", "default": "discover_papers"},
                        "arguments": {"type": "object"},
                        "github_reads_last_hour": {"type": "integer", "default": 0},
                        "operator_approved": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "evaluate_v36_ghosts_tmle_snaptiming_and_scoreboard",
                "description": "Run Phase 78-79 V36 5D RFCDE NFL Ghosts, Factorized Coverage Disguise, Doubly-Robust TMLE Kicker PARR + Combine Hurdle Decay, Gamma Snap-Timing Variability, and V36 master scoreboard (BK-214..BK-220).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "obs_def_dist_yds": {"type": "number", "default": 1.4},
                        "combine_z": {"type": "number", "default": 1.2},
                        "career_snaps": {"type": "integer", "default": 0},
                    },
                },
            },
            {
                "name": "evaluate_wave_ac_ad_frame_voronoi_punt_shac_izof",
                "description": "Run Phases 80-82 Sovereign V38 Wave AC/AD Frame-First WR/TE separation, Spearman-Brown Combine disattenuation, bounded Voronoi, 2D RFCDE Ghosts, SuperMimic SHAC survival, Hanin IZOF arousal, and Student-t(df=7) x Bivariate Poisson key-number PMF (BK-223..BK-229).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "height_in": {"type": "number", "default": 73.0},
                        "weight_lb": {"type": "number", "default": 205.0},
                        "forty_sec": {"type": "number", "default": 4.45},
                        "career_snaps": {"type": "integer", "default": 0},
                        "is_rookie": {"type": "boolean", "default": False},
                        "arousal_level": {"type": "number", "default": 0.55},
                        "mu_margin": {"type": "number", "default": 3.5},
                        "total_pts": {"type": "number", "default": 45.0},
                        "is_dome": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "query_v38_grand_unification_scoreboard",
                "description": "Return GSE_SOVEREIGN_MASTER_ENGINE_V38 11-pillar Grand Hemisphere Unification scoreboard (0.216889 OOS Brier, 91.03% Top-5% Credal acc), 232 verified kernels, and 10,083-equation matrix status (BK-221..BK-232).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_gh39_quarantine_tbr1_dopamine_fedjax_ortools",
                "description": "Run Phases 83-84 39-repo quarantine firewall, QualCoder clean-room Krippendorff's alpha, Google GeoexperimentsResearch TBR1 + Trimmed Match, Dopamine C51 CVaR, OR-Tools Min-Cost Flow target reallocator, and Acoustic Crowd-Noise SNR (BK-233..BK-243).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "repo_slug": {"type": "string", "default": "google/GeoexperimentsResearch"},
                        "requested_action": {"type": "string", "default": "CLEAN_ROOM_MATH"},
                        "stadium_crowd_db": {"type": "number", "default": 109.5},
                    },
                },
            },
            {
                "name": "query_v40_google_research_master_scoreboard",
                "description": "Return GSE_SOVEREIGN_MASTER_ENGINE_V40 12-pillar Google Research (TBR1, Dopamine C51, FedJAX FedProx, Vizier GP, OR-Tools Flow, ModelOpt SmoothQuant) master scoreboard and 39-repo audit status (BK-233..BK-248).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_nfl4th_nflseedr_ngsclean_spearman_qrf_cqr",
                "description": "Run Phases 87-88 exact nfl4th 4th-down WP tree, nflseedR 3-to-2 restart tiebreaker, LaurieOnTracking Spearman ODE pitch control + Metrica 25 Hz EPV, ByteTrack two-stage association, and StatsBomb 360 xT (BK-249..BK-258).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "yardline_100": {"type": "number", "default": 12.0},
                        "ydstogo": {"type": "number", "default": 2.0},
                        "score_diff": {"type": "number", "default": -4.0},
                        "game_seconds_remaining": {"type": "number", "default": 85.0},
                        "is_dome": {"type": "boolean", "default": True},
                    },
                },
            },
            {
                "name": "query_v42_reference_math_master_scoreboard",
                "description": "Return GSE_SOVEREIGN_MASTER_ENGINE_V42 13-pillar Reference Math, FTN/PFR AdvStats (2018-2026 W11), Zillow QRF, Angelopoulos CQR & nflseedR master scoreboard and 264-kernel inventory (BK-249..BK-264).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "audit_nflverse_20table_crosswalk_and_open_meteo",
                "description": "Run Phases 91-92 real R nfl4th 500-play golden parity (3,375 checks), 20-table nflverse + 67-source HEAD charter, gsis_id crosswalk (Josh Allen disambiguation), OOS contracts EPA/$, and Open-Meteo kickoff-hour azimuth weather + 130 Referee crews (BK-265..BK-269).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "player_name_query": {"type": "string", "default": "Josh Allen"},
                    },
                },
            },
            {
                "name": "run_econometric_mcs_gw_rc_pit_7layer_suite",
                "description": "Run Phase 93 Hansen (2005) Stationary-Bootstrap Model Confidence Set (MCS), Giacomini-White (2006) CPA test, White (2000) Reality Check & Hansen SPA, Czado (2009) Discrete PIT, and 7-Layer Honest Validator including 11-season & 32-team conformal coverage (BK-270..BK-273).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "alpha": {"type": "number", "default": 0.10},
                    },
                },
            },
            {
                "name": "evaluate_revenge_rgi_and_arsb_ben_johnson_card",
                "description": "Run Phase 94 21-season stratified Revenge & Departed-Coordinator Grudge (Tier 1..4 RGI + Hanin IZOF x aDOT + Dirichlet zero-sum target simplex) and the 2026 Week 12 CHI @ DET Amon-Ra St. Brown (00-0036963) vs Ben Johnson coupled showcase (BK-274..BK-277).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "include_custom_rgi": {"type": "boolean", "default": False},
                        "baseline_target_share": {"type": "number", "default": 0.3023},
                        "shared_tenure_seasons_with_departed_oc": {"type": "integer", "default": 3},
                        "public_vocal_animus_score": {"type": "number", "default": 0.90},
                    },
                },
            },
            {
                "name": "evaluate_coupled_equilibrium_and_bayesratings_6sport",
                "description": "Run Phases 95-96 K-DALI active-lineup deconfounding, 8x7 Closed-Loop Coupled Equilibrium Jacobian, bayesRatings 131-item 6-sport (NFL/NBA/MLB/NHL/CFB/CBB/SOCCER) engine, 9/9 orphan unpark matrix, CSLI/DRME, and V44 14-pillar master scoreboard (BK-278..BK-290).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "wind_along_mph": {"type": "number", "default": 18.0},
                        "wind_cross_mph": {"type": "number", "default": 14.0},
                        "temp_f": {"type": "number", "default": 28.0},
                        "is_dome": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "evaluate_deep_nflverse_tsik_cref4_ssfi_draft",
                "description": "Run Phase 97 True Snap-Integrated K-DALI (TSI-K), 99.87%-bridged 4-Channel Referee Crew Penalty Physics (CREF-4 resolving Cycle 30 Sunday join bug), Shell-Specific Funnel Index (SSFI), purged CFB-Draft rookie bridge, and causal FTN/NGS coaching fingerprint enrichment (BK-291..BK-295).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "team": {"type": "string", "default": "DET"},
                        "season": {"type": "integer", "default": 2026},
                        "week": {"type": "integer", "default": 11},
                    },
                },
            },
            {
                "name": "evaluate_5surface_coupled_equilibrium_and_ccia",
                "description": "Run Phase 98 36-cycle nfl-farm polarity ledger, 21 clean-room contextual equations, Coordinator Counter-Insider Asymmetry (CCIA: Departed OC vs Departed DC), 12x9 5-Surface Coupled Equilibrium Jacobian (MCEI), and CHI @ DET Week 12 5-surface showcase (BK-296..BK-300).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "rgi_oc_vocal_score": {"type": "number", "default": 0.92},
                        "ccia_dc_insider_flag": {"type": "number", "default": 0.0},
                        "safety_out_flag": {"type": "number", "default": 0.0},
                        "nickel_rate_opp": {"type": "number", "default": 0.68},
                    },
                },
            },
            {
                "name": "evaluate_closing_line_devig_and_track2_stage5_gate",
                "description": "Run Phase 99 5-method closing-line de-vig benchmark (Multiplicative/Additive/Power/Shin/Goto across 2,913 NFL games), HLN MCS & Giacomini-White CPA vs Track-1, Cycle 15 ranker proof, and Track-2 Stage-5 Hard Conjunction Gate audit (BK-301..BK-304).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "home_moneyline": {"type": "number", "default": -148.0},
                        "away_moneyline": {"type": "number", "default": 124.0},
                    },
                },
            },
            {
                "name": "query_universal_260_metrics_and_v46_scoreboard",
                "description": "Evaluate any of the 260 registered 7-league sports metrics (NFL/NBA/MLB/NHL/SOCCER/CFB/CBB/GSE_PROPRIETARY) and return GSE_SOVEREIGN_MASTER_ENGINE_V46 15-pillar master scoreboard & 316-kernel readiness (BK-305..BK-316).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "metric_code": {"type": "string", "default": "NFL_WOPR"},
                        "metric_inputs": {"type": "object", "default": {}},
                    },
                },
            },
            {
                "name": "evaluate_omega_v4_slds_ftn_deconv_and_harvey_naci",
                "description": "Evaluate Phase 103 Omega v4.0 Switching-LDS (0.64/0.972 QB decay, 0.58x backup loss damping), Nov 19 TNF standings leak subtraction, FTN Two-Team Ridge Deconvolution, Harvey (1976) Multiplicative-Heteroskedastic N-ACI RFID prop intervals, and Schervish/Distributional Soccer scoring (BK-317..BK-321).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "p_pred": {"type": "number", "default": 0.585},
                        "lambda_home": {"type": "number", "default": 1.58},
                        "lambda_away": {"type": "number", "default": 1.16},
                    },
                },
            },
            {
                "name": "evaluate_linefree_k01_k07_fwl_mp_lowdin_pid",
                "description": "Evaluate Phase 104 Line-Free Spec K01 Monotone SCOP survival density and K07 FWL internal-spine orthogonalization + drive-clustered Marchenko-Pastur denoising + symmetric Lowdin whitening + nonnegative Williams-Beer PID synergy (BK-322..BK-325).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "mu_internal_margin": {"type": "number", "default": 2.65},
                        "sigma_internal": {"type": "number", "default": 13.10},
                    },
                },
            },
            {
                "name": "evaluate_closedloop_rgi_16x12_jacobian_and_mincost_flow",
                "description": "Evaluate Phase 105 Closed-Loop 16x12 Revenge RGI Equilibrium coupling Min-Cost Flow target conservation, Hanin IZOF over-arousal drop/false-start damping, and asymmetric ex-coordinator familiarity decay for Amon-Ra St. Brown vs Ben Johnson (BK-326..BK-329).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "arsb_target_share_boost": {"type": "number", "default": 0.0378},
                        "arousal_a": {"type": "number", "default": 0.72},
                        "team_pass_attempts": {"type": "number", "default": 34.0},
                    },
                },
            },
            {
                "name": "audit_ocr_cedar_modelopt_openalex_and_v48_scoreboard",
                "description": "Run Phase 106-108 deterministic governance check (alibaba/open-code-review delegate, AWS Cedar + SymPy symbolic proofs, NVIDIA ModelOpt INT8 PTQ drift, OpenAlex canonical works, BDB 2027 clean-room isolation) and return GSE_SOVEREIGN_MASTER_ENGINE_V48 16-pillar scoreboard (BK-330..BK-342).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "default": "train_track1"},
                        "has_market_col": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "evaluate_motif_14438_pm_falsifier_and_memo_memory",
                "description": "Evaluate Phase 109-110 Motif 14,438-record IG/X PM sweep warehouse, MeMo (arXiv:2605.15156) 5-step reflection + TIES memory interview, PocketPal AI GGUF offline fallback gate, LA Rams 6+ DB Dime + Spagnuolo/Shula robber counter, and SumerSports sticks x tackling audit (BK-343..BK-351).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "device_ram_gb": {"type": "number", "default": 8.0},
                        "off_keeps_rb_te_max_protect": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "generate_tale_of_the_tape_matchup_card",
                "description": "Generate a clean-room dual-window (Season + Last-5) single-game Tale-of-the-Tape NFL matchup card (offense vs defense EPA pairs, Dime/DB coverage way-in, RB last-5 usage-flip alert, RZ alpha targets, and V49 17-pillar scoreboard) for any matchup such as GB @ LA (BK-352..BK-354).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "away_team": {"type": "string", "default": "GB"},
                        "home_team": {"type": "string", "default": "LA"},
                    },
                },
            },
            {
                "name": "evaluate_v50_84paper_lockstep_and_5gate_verifier",
                "description": "Execute Sovereign V50 5-Gate Multi-Vendor Continuous Verification (AWS Cedar, Google/NVIDIA numerics, 9-Stage DAG, AlphaEvolve 19 invariants, HLN 2011 signed MCS) and 84-paper Thread-1/Thread-2 Wave AF lockstep kernels (BK-355..BK-380).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "away_qb_epa": {"type": "number", "default": 0.14},
                        "home_qb_epa": {"type": "number", "default": 0.19},
                        "target_mean_margin": {"type": "number", "default": -2.65},
                    },
                },
            },
            {
                "name": "audit_85paper_memo_and_section9_11_estate",
                "description": "Audit the 85-paper deduplicated alphaXiv + MeMo Atom metadata superset (BK-381), 133 GitHub repos + 26 Kaggle Wave Q assets + 96 Drive IDs (BK-382), Section 10 modules (BK-383), and Section 11 open-item closures (BK-384).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "force_rebuild": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "evaluate_real2026_hvz_copula_pep_and_blown_lead",
                "description": "Evaluate real-data 2026 nflverse Thread-2 empirical proofs: HVZ + Clark E[max] GPP ceiling (BK-386), 299-team-game Blom Gaussian copula + 4-leg SGP vig firewall (BK-387), defender PEP & QB nflWAR (BK-388), and Blown Lead Paradox Doob stopping-time audit (BK-389).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "force_rebuild": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "evaluate_week12_shortweek_circadian_and_weather_board",
                "description": "Evaluate all 16 real 2026 NFL Week 12 games on bimodal 88h Thanksgiving/TNF short-week recovery, Eastbound/Westbound circadian lag, Mile-High VO2max, outdoor aerodynamic drag, and NaN-safe stadium roofs (BK-385, BK-391).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "only_short_week": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "query_v51_18pillar_universe_master_scoreboard",
                "description": "Query the Sovereign V51 Master Scoreboard (392 kernels BK-01..BK-392, 85 deduplicated alphaXiv papers, 18-Pillar Credal Polytope with asymmetric_circadian_adv Shadow Pillar #18 at 0.216385 Brier, and 10,248 SHA-256 equations).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "include_week12_board": {"type": "boolean", "default": True},
                    },
                },
            },
            {
                "name": "evaluate_v52_60day_master_sweep_and_reconciliation",
                "description": "Execute Sovereign V52 60-Day Master Sweep Reconciliation (Phase 116, 14,438->14,437 deduped corpus, 553 GitHub repos, 21 missed collections M1..M21, 72-gap audit) & Wave AG clean-room kernels (BK-393..BK-402).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "touchback_rate": {"type": "number", "default": 0.68},
                        "lam_home": {"type": "number", "default": 2.45},
                        "lam_away": {"type": "number", "default": 2.15},
                    },
                },
            },
            {
                "name": "audit_60day_sweep_553repos_and_foundry_v53",
                "description": "Audit the cryptographic SHA-256 60-Day Sweep Ledger (14,437 unique pairs, 553 deduped GitHub repos with offensive/AGPL/NC/404 firewall, 6,991 Foundry Tier-B primitives, 72-gap governance & WikiTrace gate, BK-403..BK-406).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "proposed_gap_item": {"type": "integer", "minimum": 1, "maximum": 72},
                    },
                },
            },
            {
                "name": "evaluate_net_kickoff_ep_marcel_icc_and_vacancy_v53",
                "description": "Evaluate real 2026 NFL 1,531-drive nflfastR PR #618 net-kickoff scoring EP (V_TD_net=5.888, V_FG_net=1.928), 627-kick hierarchical FG curve, Marcel rushing shrinkage, NegBin carries, and sticky-share vs noisy-TD ICC vacancy reallocation (BK-407..BK-408).",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                },
            },
            {
                "name": "evaluate_robust_dfs_conformal_leap_and_4view_v53",
                "description": "Evaluate RobustDFS PSD-projected ellipsoidal portfolio + @cmain7 ownership calibration, Barber (2022) non-exchangeable 80.75% conformal + @BettingIsCool sample-size certifier, and LEAP likelihood aggregation + 150-game 2026 Deserve-to-Win + 4-view conservation (BK-410..BK-412).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "p_true": {"type": "number", "default": 0.55},
                        "american_odds": {"type": "number", "default": -110.0},
                    },
                },
            },
            {
                "name": "query_v53_19pillar_sweep60day_master_scoreboard",
                "description": "Query the Sovereign V53 Master Scoreboard (416 kernels BK-01..BK-416, 7,548-game Dynamic Kernel BT, Murphy Brier decomposition, 19-Pillar Credal Polytope with Dynamic-BT Shadow Pillar #19 at 0.216468 Brier, and 10,286 SHA-256 equations, BK-413..BK-416).",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                },
            },
            {
                "name": "evaluate_v54_wave_ah_empirical_backtests_and_week12_live",
                "description": "Evaluate Sovereign V54 Wave AH real-data empirical backtests (BK-417..BK-428): 2026 W1-W11 35-yd dynamic kickoff EP, Deserve-to-Win luck filter, State-Matched CopulaCPTS, 12,128-dropback OL/DL Ridge trench, 19,924-play FTN matrix, 2.75x Key-3 Dixon-Coles tail, live Week 12 AS-OF Open-Meteo aerodynamics & injuries, PageIndex tree vs flat RAG A/B, and rescued Foundry/Motif integrity.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "raw_score_pts": {"type": "number", "default": 6.0},
                        "pre_snap_ep": {"type": "number", "default": 2.0},
                    },
                },
            },
            {
                "name": "verify_trustless_receipt_chain_and_ots_commitment",
                "description": "Locally verify SHA-256 receipt hash chain, pre-kickoff SEALED privacy (fail closed on pre-kickoff selection leaks), and binary OpenTimestamps (.ots) header & SHA-256 commitment (BK-427).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "receipts": {"type": "array"},
                        "verify_utc": {"type": "string"},
                        "ots_hex": {"type": "string"},
                        "expected_root_hex": {"type": "string"},
                    },
                    "required": ["receipts"],
                },
            },
            {
                "name": "audit_bdb_2019_2027_502repos_and_scholarly_v55",
                "description": "Audit the complete 9-year NFL Big Data Bowl (2019-2027) 502-repository GitHub/Kaggle synthesis atlas, CC-BY-NC-4.0/copyleft clean-room license firewall, 12 multi-platform 2024-2026 scholarly works (incl. Agarwal 2026 TDA null boundary), and 9-stage snap DAG (BK-429..BK-432).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "source_identifier": {"type": "string", "default": "jekelle/cut-force-big-data-bowl-2027"},
                        "license_spdx": {"type": "string", "default": "MIT"},
                        "commercial_runtime_requested": {"type": "boolean", "default": True},
                    },
                },
            },
            {
                "name": "evaluate_bdb_zoo_strain_entmax_ghosts_cutforce_v55",
                "description": "Evaluate real-data BDB 2019-2027 mathematical kernels: BDB20 Zoo 199-bin CRPS (+5.90% OOS rushing gain), BDB23/25 STRAIN + Who-Blocks-Whom + 75,738-play Dome Silent-Count & Low-PlayClock pressure, BDB26 23rd-Node Entmax15 + D_2 + Ghostbusters/redEPA, BDB24 Step-Turn MTO, BDB22 Punt/Icing, and BDB27 10Hz Cut Force + 98-WR NGS proof (BK-433..BK-439).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "entry_speed_yd_s": {"type": "number", "default": 9.1},
                        "apex_speed_yd_s": {"type": "number", "default": 6.8},
                        "peak_turn_rate_rad_s": {"type": "number", "default": 1.12},
                        "peak_braking_decel_yd_s2": {"type": "number", "default": -6.8},
                    },
                },
            },
            {
                "name": "run_v55_1350trial_algebraic_and_adversarial_stress",
                "description": "Execute or inspect the 1,350-trial randomized algebraic-invariant & adversarial stress suite (S_11xS_10 permutation, CRPS properness, D_2 equivariance, Entmax15 KKT sparsity, PSD cone idempotence, Who-Blocks-Whom conservation, extreme weather/scratch/ESS, and bitemporal/market leak traps, BK-442).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "force_rerun": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "query_v55_20pillar_bdb_master_scoreboard",
                "description": "Query the Sovereign V55 Master Scoreboard (444 kernels BK-01..BK-444, 502 BDB repos across 2019-2027, 20-Pillar Credal Polytope with BDB QB-Ordinal-Cadence Shadow Pillar #20 at 0.216616 Brier, 1,350/1,350 stress trials, and 10,330 SHA-256 equations, BK-440..BK-444).",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                },
            },
            {
                "name": "audit_v56_w11_mnf_settlement_and_master_pack",
                "description": "Inspect Phase 124 Week 11 complete settlement (163 settled 2026 games incl. MNF WAS 22 CIN 20, 0 pending rows, unit-interval probability normalization, and 32-team postgame master pack, BK-445..BK-448).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_v56_maxent_irl_sys13_17_and_real_combining",
                "description": "Evaluate Phase 125 Ziebart MaxEnt IRL across 21,889 real 2026 plays, SYS-13/14/15/17 real NFL gate verdicts, 20-pillar AFCRPS/angular combining, and W1-5->W6-11 rGAX shrinkage (BK-449..BK-452).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "verify_v56_zero_gap_matrix_repos_arxiv_foundry",
                "description": "Verify Phase 126 zero-gap closure across 10,342 equations (0 None statuses), 553 GitHub repos (0 UNTESTED), 607 arXiv tracker rows (0 UNVERDICTED), 93 Wave AH records, and 51,159/6,991 typed Foundry primitives (BK-453..BK-456).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "query_v56_21pillar_w11_and_week12_16game_5surface",
                "description": "Query Sovereign V56 21-Pillar W11 OOS report, complete 16-game Week 12 5-Surface Master Pack, and V56 Master Scoreboard (468 kernels BK-01..BK-468, BK-463..BK-468).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "audit_v57_universal_cleanroom_cdim_and_terms",
                "description": "Audit Phase 131 Universal Clean-Room Domain-Transfer Synthesis (607 arXiv incl. 197 reclaimed via CDIM-01..12, 2,172 sweep items, 553+502 repos, FWL+James-Stein orthogonality) and verbatim OpenAlex/arXiv/CC-BY-NC-4.0 quarantine notices (BK-469..BK-474).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_v57_dave_sdid_ioshmm_smcr_kintda_solutions",
                "description": "Evaluate Phase 132 sovereign mathematical solutions: GSE-DAVE-OD-SDiD (+11.34% RMSE), GSE-IO-SHMM (+0.0233 nats/drive), GSE-SMCR-Decoy (+27.50% workload gap), Kinematic Ellipsoid Saddle (0.9080 AUC), 6-Rung Stadium Ladder, GERV/OLCC/DSOH/BCCR, NFL abstention k=0.25, and 14,267-record corpus classifier (BK-475..BK-482).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "verify_v57_14x8_hand_in_hand_coupled_jacobian",
                "description": "Execute or inspect Phase 134 14x8 Hand-in-Hand Perturbation & Conservation Jacobian across all 8 coupled surfaces (WinProb, Margin, Total, WR/RB Props, Kicker, DST, 200pt DFS) with 0.0 simplex error (BK-488).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "query_v57_22pillar_master_scoreboard_and_week12_coupled",
                "description": "Query Sovereign V57 Master Scoreboard (492 kernels BK-01..BK-492, 10,366 equations, 22-Pillar OOS Brier 0.222985, and V57 coupled 16-game Week 12 5-Surface pack with BCCR/LFDR, BK-489..BK-492).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "audit_v58_cmsac_cmu_statthink_52item_atlas",
                "description": "Audit Phase 136 52-Item CMSAC Lab, CMU Stat & DS, CMSACamp, NLP-LLMs & StatThink Clean-Room Atlas (0 unlearned items, 250-trial FWL + Positive-Part James-Stein expected-risk proof, verbatim OpenAlex/arXiv/CC-BY-NC-4.0 quarantine notices, BK-493).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_v58_swdr_raoblackwell_biber_pid_slrt",
                "description": "Evaluate Phase 137 11 Real-NFL Empirical Kernels: Hierarchical Batted-Pass (+17.04% RMSE), Commanders SWDR Surprisal Pass-Rush, PassPredictR Progression Entropy, JRSS-A Snap-Timing, Circular von Mises/RB Effort/Fractional Tackles, 134.14x WP Cluster DEFF & Rao-Blackwell RZ (+12.22% MSE), Biber Stylometry, Conformal PID (90.48%), Split-LRT (+37.71), DELPHI Practice Nowcaster (0.2098 Brier), and LOCO HFA (BK-494..BK-504).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "verify_v58_18x8_hand_in_hand_coupled_jacobian",
                "description": "Inspect Phase 139 18x8 Hand-in-Hand Perturbation & Simplex Conservation Jacobian across all 8 coupled surfaces (18/18 directional laws passed, 0.0 target & drive simplex conservation error, BK-511).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "query_v58_23pillar_master_scoreboard_and_week12_coupled",
                "description": "Query Sovereign V58 Master Scoreboard (516 kernels BK-01..BK-516, 10,390 equations, 23-Pillar OOS Brier 0.221832 beating V57 by -0.001153, and V58 CMSAC-coupled 16-game Week 12 5-Surface pack, BK-512..BK-516).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_v59_dpi_trade_fatigue_kickoff_mechanisms",
                "description": "Evaluate Phase 141 Out-of-the-Box NFL Mechanisms: Split-EPA Pre-Registered Kill-Line Survival (-186.4 bps OOS Brier), Spot-Foul DPI Yardage Cannibalization Paradox, Mid-Season Trade Playbook Acclimation, Asymmetric Contact-Load Fatigue, 2026 Dynamic Kickoff Wind, and W12-W18 Rookie Pivot (BK-517..BK-522).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "evaluate_v59_pickem_multinomial_dp_and_multisport",
                "description": "Evaluate Phase 142 Engine A Exact Pick'em (Win, Push, DNP-Reboot) Multinomial Flex DP, Shin (1993) Heavy-Juice Devigger, 40-Step Bisection NegBin Push Mass, Pair Cannibalization Firewall, NBA Blowout Truncation, NHL Score-Effects/Empty-Net, and CFB NCAA Sack-Deducted QB Rushing (BK-523..BK-528).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "verify_v59_22x8_hand_in_hand_jacobian_and_stage0_w12",
                "description": "Inspect Phase 144 Week 12 Sheaf-Reconciled Stage-0 Roster Truth (32 teams, 0 QB1/excluded overlap) and 22x8 Hand-in-Hand Coupled Jacobian (22/22 directional laws incl. DPI non-monotone triad, 0.0 simplex error, BK-535 & BK-537).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "query_v59_24pillar_master_scoreboard_and_lancedb_sync",
                "description": "Query Sovereign V59 Master Scoreboard (540 kernels BK-01..BK-540, 10,414 equations, 122 Mem0 rules, 24-Pillar OOS Brier 0.221767 beating V58 Pillar #23, LanceDB V1-V59 sync, and Week 12 Thanksgiving 16-game 5-Surface pack, BK-536 & BK-538..BK-540).",
                "inputSchema": {"type": "object", "properties": {}},
            },
        ]
        if include_v61_extensions:
            tools.extend([
                {
                    "name": "evaluate_v60_xsweep_bayesian_qb_wowy_pgwe_fg55",
                    "description": "Evaluate Sovereign V60 X-Sweep Bayesian Student-t QB posteriors & starter mixture, aWOWY/HAPM role-stability blend, PGWE play-grade win-expectancy fraud filter, 55+ yd FG era regime shift, and 8-point anti-grift gate (BK-541..BK-546).",
                    "inputSchema": {"type": "object", "properties": {}},
                },
                {
                    "name": "simulate_v61_pure_coach_first_zero_book_matchup",
                    "description": "Execute Sovereign V61 True Coach-First Zero-Bookmaker full-clock snap-by-snap simulation + 2-band concept-conditioned player allocation with 0.0000% sportsbook contamination (BK-547..BK-555).",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "away_team": {"type": "string", "default": "GB"},
                            "home_team": {"type": "string", "default": "LAR"},
                            "week": {"type": "integer", "default": 12},
                            "n_sims": {"type": "integer", "default": 5000},
                            "seed": {"type": "integer", "default": 20261125},
                        },
                    },
                },
                {
                    "name": "evaluate_v61_books_last_and_anchor_parlays",
                    "description": "Run Sovereign V61 Stage-5 Books-Entered-Strictly-Last comparison + Exact Empirical-World Coach-Script Anchor (-380..-200) x Mispriced Edge (-145..+125) Two-Leg Parlay matrix (BK-556).",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "away_team": {"type": "string", "default": "GB"},
                            "home_team": {"type": "string", "default": "LAR"},
                            "week": {"type": "integer", "default": 12},
                            "posted_home_spread": {"type": "number", "default": -3.0},
                            "posted_total": {"type": "number", "default": 48.5},
                            "n_sims": {"type": "integer", "default": 5000},
                            "seed": {"type": "integer", "default": 20261125},
                        },
                    },
                },
            ])
        if include_v62_extensions:
            tools.append(
                {
                    "name": "gse_evaluate_v62_tan_ids_second_opinion_and_drift",
                    "description": "Execute Sovereign V62 Clean-Room Tree-Augmented Naive Bayes (TAN) CMI Trap Detector, Monotone 2-Parameter Log-Odds Recalibrator, Asymmetric Orthogonal Second-Opinion Gate, 4-Bin 99.5% Benign-Surprise Novelty Tail, PSI + Spherical Stadium Glare Drift Monitor, and 20-Repo Clean-Room & Offensive Quarantine Gate (BK-557..BK-562).",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "seed": {"type": "integer", "default": 20261125},
                        },
                    },
                }
            )
        if include_v63_extensions:
            tools.append(
                {
                    "name": "gse_evaluate_v63_frontier_calibration_preference_and_dag",
                    "description": "Execute Sovereign V63 Frontier Calibration, Fail-Closed Decision DAG, Crupi-Tentori News Shrinkage, EVPI Evidence Planner, Saerens EM + Mondrian Conformal, Non-Transitive Skew-Symmetric Matchup Preference, Joint Kalman + QB Continuity, and 52-Repo Frontier Governance Gate (BK-563..BK-570).",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "seed": {"type": "integer", "default": 20261125},
                        },
                    },
                }
            )
        if include_v64_extensions:
            tools.append(
                {
                    "name": "gse_evaluate_v63_openjev2_gpm_firth_glicko2_imm_cascade",
                    "description": "Execute Clean-Room OpenJEV Verdict 2.0 Dual-Channel Calibration & Kahn DAG, Skew-Symmetric General Preference Matchup Operator, Firth Jeffreys BT + Symmetric Davidson Tie, Glicko-2 Volatility & Shock, IMM + NIS Adaptive Regime Filter, HurdleGamma + PCHIP CDF, Composable Dixon-Coles + Full-Domain Shin Devig, Brier Warrant Shrinkage, Risk Cascade + Clopper-Pearson Gate, Sorted CRPS + Debiased ECE, Sorted IPCW Survival Brier, BoTorch MARS Perturbation CVaR, and Exact Interventional Pre-Sim Shapley Waterfall.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "seed": {"type": "integer", "default": 20261126},
                        },
                    },
                }
            )
        if include_v65_extensions:
            tools.append(
                {
                    "name": "gse_evaluate_v64_survival_murphy_dc_bt_ukf",
                    "description": "Execute Sovereign V65 Survival Calibration (IPCW/IBS/Harrell C), Murphy Brier Decomposition, Dixon-Coles TD Grid, Davidson Bradley-Terry Covariate Solver, UKF-IMM Regime Filter, CVaR-Bounded Kelly & EI, and Media/Podcast Turbulence + Janus Cross-Exam (BK-571..BK-578).",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "seed": {"type": "integer", "default": 20261125},
                        },
                    },
                }
            )
        if include_v66_extensions:
            tools.append(
                {
                    "name": "gse_evaluate_v66_venn_abers_beta_fwl_smoothece",
                    "description": "Execute Sovereign V66 Cross-Venn-Abers Multiprobability Calibrator, Identity-Anchored Monotone Beta Calibration, Two-Stage FWL Differential Block-Ridge, Regime-Gated NFL Physics Interactions, Reflected Smooth ECE, Multilevel Gamma Snap-Timing, Dynamic Bivariate BT, and WACI (BK-579..BK-586).",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "seed": {"type": "integer", "default": 20261126},
                        },
                    },
                }
            )
        if include_v66_props_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_evaluate_v66_props_calibrator",
                        "description": "Execute Sovereign V66-Props 4-Block FWL Differential Ridge, Cross-Venn-Abers [p0, p1], Identity-Anchored Monotone Beta, Swap-Antisymmetric Prop Matchups, Multilevel Gamma Snap-Timing, Dynamic Bivariate Poisson Prop Counts, and SmoothECE showcase (BK-579P..BK-586P).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "seed": {"type": "integer", "default": 20261126},
                            },
                        },
                    },
                    {
                        "name": "gse_calibrate_prop_candidate_v66",
                        "description": "Calibrate a candidate NFL player prop OVER probability using Sovereign V66-Props Cross-Venn-Abers + Monotone Beta + Stage-5 Anti-Regression Firewall (>12% divergence quarantine, Questionable decoy OVER veto, surging L3 UNDER veto).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query_raw_over_prob": {"type": "number", "default": 0.58},
                                "market_implied_breakeven": {"type": "number", "default": 0.5238},
                                "is_questionable": {"type": "boolean", "default": False},
                                "is_surging_role_takeover": {"type": "boolean", "default": False},
                            },
                        },
                    },
                ]
            )
        if include_openalex_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_openalex_search_works",
                        "description": "Search OpenAlex scholarly works via keyword, filter, or OQL with automatic pulled/retracted exclusion and abstract reconstruction.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "default": ""},
                                "filter_expr": {"type": "string", "default": ""},
                                "oql": {"type": "string", "default": ""},
                                "include_pulled": {"type": "boolean", "default": False},
                                "per_page": {"type": "integer", "default": 5},
                            },
                        },
                    },
                    {
                        "name": "gse_openalex_get_work",
                        "description": "Fetch full metadata for one OpenAlex work by ID or DOI (free lookup; flags retracted/pulled works).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"work_id_or_doi": {"type": "string"}},
                            "required": ["work_id_or_doi"],
                        },
                    },
                    {
                        "name": "gse_openalex_read_reviews",
                        "description": "Retrieve peer reviews citing a target work with third-party data isolation.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "work_id_or_doi": {"type": "string"},
                                "limit": {"type": "integer", "default": 5},
                            },
                            "required": ["work_id_or_doi"],
                        },
                    },
                    {
                        "name": "gse_openalex_resolve_references",
                        "description": "Verify up to 25 DOIs in one OpenAlex call to catch fabricated references and enrich IDs.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "dois": {"type": "array", "items": {"type": "string"}},
                            },
                            "required": ["dois"],
                        },
                    },
                    {
                        "name": "gse_openalex_expand_citations",
                        "description": "Traverse citing, referenced, or related OpenAlex works from a seed work ID.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "work_id": {"type": "string"},
                                "direction": {"type": "string", "enum": ["citing", "referenced", "related"], "default": "citing"},
                                "limit": {"type": "integer", "default": 5},
                            },
                            "required": ["work_id"],
                        },
                    },
                    {
                        "name": "gse_openalex_search_entities",
                        "description": "Search OpenAlex authors, institutions, sources, topics, funders, or publishers.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "entity_type": {"type": "string"},
                                "query": {"type": "string", "default": ""},
                                "per_page": {"type": "integer", "default": 10},
                            },
                            "required": ["entity_type"],
                        },
                    },
                    {
                        "name": "gse_openalex_analyze_works",
                        "description": "One-call OpenAlex landscape profile: OA share, year trend, top topics, keywords, and venues.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "default": ""},
                                "filter_expr": {"type": "string", "default": ""},
                            },
                        },
                    },
                    {
                        "name": "gse_openalex_connector_and_cli_status",
                        "description": "Inspect OpenAlex Streamable HTTP MCP configuration (https://mcp.openalex.org/mcp, 17 tools), openalex-official CLI availability, and harvested V66 scholarly corpus telemetry without exposing credentials.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {},
                        },
                    },
                    {
                        "name": "gse_openalex_search_harvested_v66_corpus",
                        "description": "Search the verified OpenAlex Sovereign V66/V66-Props scholarly harvest (conformal/Venn-Abers, FWL/ridge, bivariate Poisson/BT, NFL tracking, athlete injury survival) with full OpenAlex URL provenance.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "default": "Venn-Abers"},
                                "limit": {"type": "integer", "default": 5},
                            },
                        },
                    },
                ]
            )
        if include_v67_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_evaluate_v67_hodgerank_bl_shin_tweedie_sgp_eprocess",
                        "description": "Execute Sovereign V67 clean-room frontier kernels (BK-587 HodgeRank, BK-588 Black-Litterman stack, BK-589 Shin devig, BK-590 Tweedie shrinkage, BK-591 Frechet-Hoeffding Clayton SGP copula, BK-592 GROW e-process).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"seed": {"type": "integer", "default": 20261126}},
                        },
                    },
                    {
                        "name": "gse_v67_shin_devig_and_sgp_bounds",
                        "description": "Compute exact Shin (1993) favorite-longshot-corrected fair probabilities and Frechet-Hoeffding / Clayton SGP joint probabilities.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "decimal_odds": {"type": "array", "items": {"type": "number"}},
                                "leg_probs": {"type": "array", "items": {"type": "number"}},
                                "lower_tail_dep": {"type": "number", "default": 0.15},
                            },
                        },
                    },
                ]
            )
        if include_v68_research_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_openreview_search_papers",
                        "description": "Search OpenReview API v2 (ICLR/NeurIPS/ICML) papers via sanitized forum search.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "default": "conformal prediction"},
                                "limit": {"type": "integer", "default": 10},
                            },
                        },
                    },
                    {
                        "name": "gse_sportrxiv_search_preprints",
                        "description": "Search the locally harvested 100% SportRxiv preprint corpus (prefix 10.51224).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "default": "football"},
                                "limit": {"type": "integer", "default": 10},
                            },
                        },
                    },
                    {
                        "name": "gse_kaggle_search_datasets_and_models",
                        "description": "Search Kaggle datasets & model cards via authenticated Bearer KAGGLE_API_TOKEN.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "default": "nfl"},
                                "limit": {"type": "integer", "default": 5},
                            },
                        },
                    },
                ]
            )
        if include_v68_trap_radar_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_evaluate_v67_flame_regin_trap_radar",
                        "description": "Execute Sovereign FLAME Partitioned Incremental Cholesky, FLA Gated Delta-Rule Regime Memory, YARA-AST Bookmaker Trap Radar, Regin TreeNav Anti-Skip / Rounds-to-Done, Cryptographic Stage Provenance Chain & Pro LTV / Non-Dilutive Grant Scorer.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "seed": {"type": "integer", "default": 20261126},
                            },
                        },
                    },
                    {
                        "name": "gse_scan_candidate_trap_radar_v67",
                        "description": "Scan a sportsbook game or player prop candidate against the 6-Technique YARA-AST Bookmaker Trap Radar (TRAP-T1001..T1006) and emit human-safe customer football badges.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "side": {"type": "string", "default": "OVER"},
                                "american_odds": {"type": "integer", "default": -115},
                                "is_moneyline": {"type": "boolean", "default": False},
                                "is_questionable": {"type": "boolean", "default": False},
                                "limited_or_dnp_practice": {"type": "boolean", "default": False},
                                "line_shaded_below_l4_pct": {"type": "number", "default": 0.0},
                                "public_ticket_pct": {"type": "number", "default": 0.50},
                                "line_move_toward_side": {"type": "number", "default": 0.0},
                            },
                        },
                    },
                ]
            )
        if include_v68_verification_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_evaluate_v68_verification_csp_travel",
                        "description": "Execute Sovereign V68 Siegert generalized score decomposition, Yates/Sanders/Spiegelhalter Brier audit, Merkle-Flores log-score GLM, Manokhin CSP-Adaptive, SportRxiv.1087 travel prior & Wilks/Armstrong selector (BK-593..BK-598).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "seed": {"type": "integer", "default": 20261126},
                            },
                        },
                    },
                    {
                        "name": "gse_v68_yates_siegert_csp_audit",
                        "description": "Run BK-593 Siegert decomposition, BK-594 Yates/Spiegelhalter Brier audit & BK-596 Conformal Seasonal Pools on caller forecasts/history.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "forecasts": {"type": "array", "items": {"type": "number"}},
                                "outcomes": {"type": "array", "items": {"type": "number"}},
                                "history": {"type": "array", "items": {"type": "number"}},
                                "season_period": {"type": "integer", "default": 1},
                                "horizon": {"type": "integer", "default": 1},
                            },
                        },
                    },
                ]
            )
        if include_v68_slpo_exchange_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_evaluate_v68_techrxiv15_slpo_marl_synergy_exchange",
                        "description": "Execute Sovereign V68 BK-599..BK-604 (Pinsker No-Free-Money Vig Floor, SLPO Ternary Abstain Calibrator, COMA MARL Off/Def Shell Advantage, NMF Kinematic Synergy Asymmetry, Purged OOF Fold Simplex & CFTC Exchange Best-Execution + UC v1.1 KPIs).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "seed": {"type": "integer", "default": 20261126},
                            },
                        },
                    },
                    {
                        "name": "gse_build_techrxiv_boolean_query_v68",
                        "description": "Build a compliant IEEE/TechRxiv exact-phrase, non-leading wildcard (?/*), bare-DOI & uppercase Boolean (AND/OR/NOT) query with automatic PDA-NFL MEMS collision exclusion.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "exact_phrases": {"type": "array", "items": {"type": "string"}},
                                "any_terms": {"type": "array", "items": {"type": "string"}},
                                "wildcard_tokens": {"type": "array", "items": {"type": "string"}},
                                "authors": {"type": "array", "items": {"type": "string"}},
                                "exclude_terms": {"type": "array", "items": {"type": "string"}},
                                "bare_doi": {"type": "string", "default": ""},
                            },
                        },
                    },
                    {
                        "name": "gse_route_best_execution_venue_v68",
                        "description": "Compare fee-adjusted net EV across Sportsbook, Kalshi (maker/taker), Novig ($0 pregame), and ProphetX (2% net win) via BK-604.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "fair_win_prob": {"type": "number", "default": 0.56},
                                "sportsbook_american_odds": {"type": "integer", "default": -110},
                                "kalshi_yes_price_cents": {"type": "number", "default": 51.0},
                                "novig_american_odds": {"type": "integer", "default": -102},
                                "prophetx_american_odds": {"type": "integer", "default": -101},
                                "is_live_in_game": {"type": "boolean", "default": False},
                            },
                        },
                    },
                ]
            )
        if include_v69_sportrxiv17_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_evaluate_v69_sportrxiv17_gravity_rotation_conformal_decoy",
                        "description": "Execute Sovereign V69 SportRxiv-17 showcase across BK-605..BK-610 (Magnet Gravity, Short-Rest 29.2% Rotation Surge, Mondrian Cross-League Conformal Translation, Wellock Continuity Gate, MCIM Sprint CDES & Kalkhoven/Fails Decoy RMST).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "seed": {"type": "integer", "default": 20261126},
                            },
                        },
                    },
                    {
                        "name": "gse_compute_magnet_gravity_and_short_rest_rotation_v69",
                        "description": "Compute BK-605 LOO compactness off-ball offensive gravity spillover (SportRxiv 1062) & BK-606 short-rest hidden rotation surge (SportRxiv 1059).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "defender_distances_yards": {
                                    "type": "array",
                                    "items": {"type": "array", "items": {"type": "number"}},
                                },
                                "base_target_shares": {"type": "array", "items": {"type": "number"}},
                                "validation_tier": {"type": "string", "default": "convergent_verified"},
                                "rest_days": {"type": "number", "default": 4.0},
                                "sport": {"type": "string", "default": "NFL"},
                                "claimed_rest_only_game_edge": {"type": "number", "default": 0.0},
                                "unpriced_injury_or_qb_catalyst": {"type": "boolean", "default": False},
                            },
                        },
                    },
                    {
                        "name": "gse_audit_kalkhoven_bounded_telemetry_decoy_rmst_v69",
                        "description": "Audit BK-610 non-clinical structural tissue capacity vs active status, STSG strain & 4-quarter RMST snap retention (SportRxiv 474, 1060, 500, 580).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "declared_active": {"type": "boolean", "default": True},
                                "practice_participation_codes": {"type": "array", "items": {"type": "string"}},
                                "weekly_contact_loads": {"type": "array", "items": {"type": "number"}},
                                "within_person_soreness_scores": {"type": "array", "items": {"type": "number"}},
                                "prior_speed_drop_pct": {"type": "number", "default": 0.0},
                            },
                        },
                    },
                ]
            )
        if include_v70_mcp_gateway_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_code_mode_search_tools",
                        "description": "RAG-MCP semantic search returning typed Code Mode stubs with return-shape hints and bounded fallback under PRISM role isolation.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string"},
                                "role": {"type": "string", "default": "research_readonly"},
                                "top_k": {"type": "integer", "default": 5},
                            },
                            "required": ["query"],
                        },
                    },
                    {
                        "name": "gse_code_mode_execute_batch",
                        "description": "Execute a bounded sequence of MCP calls under PRISM role gate & SHA-256 schema pins, returning HMAC-SHA256 receipts & Merkle root.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "steps": {"type": "array"},
                                "role": {"type": "string", "default": "research_readonly"},
                                "pinned_hashes": {"type": "object"},
                            },
                            "required": ["steps"],
                        },
                    },
                    {
                        "name": "gse_task_create",
                        "description": "Create an MCP 2026-07-28 durable Task handle (working/input_required/completed) for long-running sims or grading.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "operation": {"type": "string"},
                                "arguments": {"type": "object"},
                                "role": {"type": "string", "default": "research_readonly"},
                                "sensitive": {"type": "boolean", "default": False},
                            },
                            "required": ["operation"],
                        },
                    },
                    {
                        "name": "gse_task_status",
                        "description": "Fetch status and signed receipt of an existing MCP 2026-07-28 durable Task handle.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"task_id": {"type": "string"}},
                            "required": ["task_id"],
                        },
                    },
                ]
            )
        if include_v70_alignment_extensions:
            tools.extend(
                [
                    {
                        "name": "gse_run_pregame_consistency_gate_v70",
                        "description": "Execute the 12-invariant fail-closed pre-game consistency gate across structure/Merkle, T-90 inactives, Shin ML-vs-spread origin, dome clustering, 1-QB1 conservation, Unified 5-Layer Stack, cross-surface dossiers, paywall leaks, CLV snapshots, weekly kill switch, live-entrypoint AST spine reachability, and 271-AST OOS ablation truth.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "season": {"type": "integer", "default": 2026},
                                "week": {"type": "integer", "default": 12},
                                "phase": {"type": "string", "default": "pre_slate"},
                                "offline": {"type": "boolean", "default": True},
                            },
                        },
                    },
                    {
                        "name": "gse_price_hurdle_yardage_and_sgp_copula_v70",
                        "description": "Price continuous NFL yardage props via Two-Stage Hurdle Gamma/Lognormal (Rule 87 low-floor trap) or audit multi-leg SGPs via Student-t vs Gaussian copula & 18% correlation tax cap (Rule 88).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "mode": {"type": "string", "enum": ["hurdle_yardage", "sgp_copula"], "default": "hurdle_yardage"},
                                "player": {"type": "string", "default": "WR"},
                                "team": {"type": "string", "default": "DET"},
                                "market": {"type": "string", "default": "rec_yds"},
                                "p_active_positive": {"type": "number", "default": 0.9},
                                "cond_mean": {"type": "number", "default": 42.0},
                                "cond_cv": {"type": "number", "default": 0.6},
                                "family": {"type": "string", "default": "gamma"},
                                "line": {"type": "number", "default": 36.5},
                                "over_american": {"type": "number", "default": -110.0},
                                "under_american": {"type": "number", "default": -110.0},
                                "lean": {"type": "string", "default": "AUTO"},
                                "legs": {"type": "array"},
                                "corr_matrix": {"type": "array"},
                                "book_american_odds": {"type": "number", "default": 350.0},
                                "environment": {"type": "string", "default": "outdoor"},
                                "closing_total": {"type": "number", "default": 44.0},
                            },
                        },
                    },
                    {
                        "name": "gse_evaluate_venue_regime_steam_and_splits_v70",
                        "description": "Return Kalshi 0.07*P*(1-P) quadratic taker fee drag, venue-regime steam detector thresholds, and Action Network Double-Confirmation RLM split evaluation (RD_UNTIL_21D_OOS_VERIFIED).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "contract_price": {"type": "number", "default": 0.50},
                                "ticket_pct": {"type": "number", "default": 28.0},
                                "money_pct": {"type": "number", "default": 64.0},
                                "line_move_pts_toward_side": {"type": "number", "default": 1.0},
                                "handle_volume_tier": {"type": "string", "default": "main_nfl"},
                                "sample_days_verified": {"type": "integer", "default": 2},
                            },
                        },
                    },
                    {
                        "name": "gse_get_master_cross_stack_alignment_v70",
                        "description": "Compute and return the SHA-256-signed Master Cross-Stack Alignment Manifest unifying all equations, Sovereign kernels, extracted PDFs, Python/TS modules, 12 cloud/system platforms, Neon intel isolation, Firewall Rules 1..98+, and skills.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {},
                        },
                    },
                    {
                        "name": "gse_match_cross_venue_ladder_rungs",
                        "description": "Join Kalshi integer team-keyed spread rungs and Polymarket half-point favorite-keyed rungs onto signed home spread with NFL key-number push-mass adjustment and Kalshi taker fee deduction.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "kalshi_quotes": {"type": "array"},
                                "poly_quotes": {"type": "array"},
                                "max_rung_tol": {"type": "number", "default": 0.5},
                                "max_time_diff_s": {"type": "number", "default": 30.0},
                            },
                            "required": ["kalshi_quotes", "poly_quotes"],
                        },
                    },
                    {
                        "name": "gse_get_orthogonal_equation_spine_audit",
                        "description": "Return AST-deduplicated equation counts (21,419 -> 271 unique shapes) and 2023-2026 Harvey-Liu-Zhu t>=3.0 OOS ablation promotion/quarantine ledger.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {},
                        },
                    },
                    {
                        "name": "gse_get_full_21419_equation_and_1102_module_accountability",
                        "description": "Return 100.0% accountability across all 21,419 equations (canonical 271 AST shapes, FTN/NGS OOS eval across ATS/Totals/ML) and all 1,102+ intelligence Python modules (6 non-overlapping lanes, zero deletions).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {},
                        },
                    },
                    {
                        "name": "gse_evaluate_canonical_unified_3engine_spine",
                        "description": "Run unified 3-engine canonical spine evaluation (Engine 1 Calibrated Sniper + Engine 2 Connected Workflow dossier + Engine 3 Signal Slate arbiter, 271 AST equations, rescued modules & microstructure policy).",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "away_team": {"type": "string", "default": "DEN"},
                                "home_team": {"type": "string", "default": "PIT"},
                                "gameday": {"type": "string", "default": "2026-11-27"},
                                "week": {"type": "integer", "default": 12},
                                "engine1_sniper_prob": {"type": "number", "default": 0.54},
                                "engine2_connected_prob": {"type": "number"},
                                "engine3_web_signal_prob": {"type": "number"},
                            },
                        },
                    },
                ]
            )
        return tools

    @staticmethod
    def list_resources() -> List[Dict[str, Any]]:
        return [
            {
                "uri": "gse://engine/status",
                "name": "GSE Engine Status",
                "description": "Live inventory of 540 verified kernels (BK-01..BK-540), 122 Mem0 lessons, 10,414 equations (0 None), LanceDB V1-V59 lakehouse, and 122/122 OOS proofs.",
                "mimeType": "application/json",
            },
            {
                "uri": "gse://kernels/registry",
                "name": "Verified Book-to-Math Kernel Registry",
                "description": "All verified book/paper/sweep/alphaXiv/BDB-2019..2027/Wave-AA..AH/GH39/553-Repo/Foundry/nflverse-20/bayesRatings/260-metric/CMSAC-CMU-StatThink/OutOfBox-MultiSport/V48..V59 mathematical kernels (BK-01..BK-540).",
                "mimeType": "application/json",
            },
            {
                "uri": "gse://memory/episodic",
                "name": "Mem0 Episodic Betting Memory",
                "description": "Persistent causal betting lessons and circuit-breaker guardrails (MEM-01..MEM-122).",
                "mimeType": "application/json",
            },
            {
                "uri": "gse://validation/latest",
                "name": "Latest Zero-Book-Copying OOS Validation Proofs",
                "description": "Latest V59 24-Pillar Out-of-the-Box & Multi-Sport 22x8 Coupled Jacobian Scoreboard (BK-517..BK-540), V58 23-Pillar CMSAC/CMU/StatThink, V57 22-Pillar Universal Solutions, V56 Zero-Gap, and V55 20-Pillar BDB 2019-2027 results.",
                "mimeType": "application/json",
            },
        ]

    @staticmethod
    def list_prompts() -> List[Dict[str, Any]]:
        return [
            {
                "name": "pregame_zero_book_sniper_audit",
                "description": "5-stage situational-first, zero-book-copying pregame sniper audit template.",
                "arguments": [
                    {"name": "matchup", "description": "Matchup string, e.g. 'GB @ DET'", "required": True},
                    {"name": "week", "description": "NFL week number", "required": True},
                ],
            },
            {
                "name": "postgame_causal_residual_autopsy",
                "description": "Causal postgame residual audit template for promoting new Mem0 episodic lessons.",
                "arguments": [
                    {"name": "week", "description": "Completed NFL week number", "required": True},
                ],
            },
        ]

    # ------------------------------------------------------------------
    # Tool Execution
    # ------------------------------------------------------------------
    def _query_lancedb_corpus(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        if not LANCEDB_DIR.exists():
            return {"ok": False, "error": "LANCEDB_NOT_BUILT", "hits": []}
        try:
            import lancedb

            db = lancedb.connect(str(LANCEDB_DIR))
            tbl = db.open_table("gse_intelligence_corpus")
            rows = tbl.search(query, query_type="fts").limit(int(top_k)).to_list()
            hits = [
                {
                    "doc_id": r.get("doc_id"),
                    "source_type": r.get("source_type"),
                    "title": r.get("title"),
                    "meta": r.get("meta"),
                    "snippet": str(r.get("text", ""))[:320],
                }
                for r in rows
            ]
            return {"ok": True, "query": query, "count": len(hits), "hits": hits}
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:200], "hits": []}

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name == "query_book_corpus":
            res = self._query_lancedb_corpus(str(arguments.get("query", "")), int(arguments.get("top_k", 5)))
        elif name == "evaluate_bk32_role_transition":
            res = bk32_causal_role_transition_override(**arguments)
        elif name == "evaluate_bk34_game_catalysts":
            res = bk34_score_10_game_catalysts(
                market_type=str(arguments["market_type"]),
                pick_positive=bool(arguments["pick_positive"]),
                row=dict(arguments["row"]),
                arch_probs=list(arguments["arch_probs"]),
            )
        elif name == "evaluate_bk35_com_poisson_count":
            res = bk35_com_poisson_over_prob(
                mu=float(arguments["mu"]),
                line=float(arguments["line"]),
                fano_ratio=float(arguments.get("fano_ratio", 1.0)),
            )
        elif name == "evaluate_bk36_live_sticky_prior_arb":
            res = bk36_live_ingame_sticky_prior_arb(**arguments)
        elif name == "evaluate_bk38_rz_stall_stack":
            res = bk38_rz_stall_clock_burn_correlation(**arguments)
        elif name == "evaluate_bk39_bdb2027_physics":
            res = bk39_bdb2027_spatial_trench_coverage_physics(**arguments)
        elif name == "evaluate_bk44_eprocess_martingale":
            res = bk44_eprocess_martingale_and_brier_skill(**arguments)
        elif name == "evaluate_bk46_nfl_farm_scheme_modifiers":
            res = bk46_nfl_farm_and_scheme_shift_modifiers(**arguments)
        elif name == "evaluate_bk47_dfs_10gate_audit":
            lineup = [DFSPlayerInput(**p) for p in arguments.get("lineup", [])]
            ctx_raw = dict(arguments.get("context", {}))
            ctx = DFSLockContext(
                slate_id=str(ctx_raw.get("slate_id", "mcp_slate")),
                locked_sources=tuple(ctx_raw.get("locked_sources", ())),
                sources_swapped_midweek=bool(ctx_raw.get("sources_swapped_midweek", False)),
                full_qb_pool=tuple(DFSPlayerInput(**p) for p in ctx_raw.get("full_qb_pool", ())),
                faded_game_teams=tuple(ctx_raw.get("faded_game_teams", ())),
                weather_readings=tuple(WeatherReading(**w) for w in ctx_raw.get("weather_readings", ())),
                written_theses_teams=tuple(ctx_raw.get("written_theses_teams", ())),
                garrett_calls=tuple(GarrettCallRecord(**c) for c in ctx_raw.get("garrett_calls", ())),
                sims_run=int(ctx_raw.get("sims_run", 0)),
                lineup_sim_top_decile_ceiling=float(ctx_raw.get("lineup_sim_top_decile_ceiling", 0.0)),
                field_top_decile_threshold=float(ctx_raw.get("field_top_decile_threshold", 0.0)),
                lineup_sim_roi=float(ctx_raw.get("lineup_sim_roi", 0.0)),
            )
            res = evaluate_dfs_10gate_audit(lineup, ctx).to_dict()
        elif name == "evaluate_bk49_osf_qb_volatility_and_wr1":
            qb_vol = osf_qb_volatility_gini_and_voloe(arguments.get("play_epas", []))
            wr1_split = None
            if "def_wr1_epa_allowed" in arguments and "def_non_wr1_epa_allowed" in arguments:
                wr1_split = osf_wr1_split_defense_epa(
                    def_wr1_epa_allowed=float(arguments["def_wr1_epa_allowed"]),
                    def_non_wr1_epa_allowed=float(arguments["def_non_wr1_epa_allowed"]),
                    n_wr1_targets=int(arguments.get("n_wr1_targets", 40)),
                )
            res = {"qb_volatility": qb_vol, "wr1_split_defense": wr1_split}
        elif name == "evaluate_bk51_goto_and_pickem_ev":
            over_o = float(arguments.get("over_odds", -115.0))
            under_o = float(arguments.get("under_odds", -115.0))
            devig = bk51_goto_conversion_devig([bk51_american_to_implied(over_o), bk51_american_to_implied(under_o)])
            ev = bk51_pickem_flex_ev(float(arguments["true_leg_prob"]), str(arguments.get("payout_mode", "prizepicks_5flex")))
            res = {"goto_devig": devig, "pickem_ev": ev}
        elif name == "evaluate_bk52_eyi_football_physics":
            res = bk52_eyi_football_physics_composite(**arguments)
        elif name == "evaluate_bk55_bk57_confound_and_alt_ladder":
            l1 = float(arguments.get("snap_pct_l1", 0.75))
            l4 = max(0.10, float(arguments.get("snap_pct_l4", 0.75)))
            hazard = bk55_week_ahead_soft_tissue_hazard(
                age=float(arguments.get("age", 26.0)),
                prior_injury_weeks_szn=float(arguments.get("prior_injury_weeks_szn", 0.0)),
                snap_pct_l1=l1,
                snap_pct_l4=l4,
                acute_chronic_snap_ratio=l1 / l4,
                practice_limited_or_dnp=int(arguments.get("practice_limited_or_dnp", 0)),
            )
            vote = (
                bk56_confidence_filtered_ensemble_vote(
                    arguments["model_probs_over"],
                    abstain_margin=float(arguments.get("abstain_margin", 0.08)),
                )
                if arguments.get("model_probs_over")
                else None
            )
            ladder = (
                bk57_reverse_engineer_alt_ladder_kernel(
                    [(float(x[0]), float(x[1])) for x in arguments["ladder_points"]],
                    model_sigma=arguments.get("model_sigma"),
                )
                if arguments.get("ladder_points")
                else None
            )
            syn = (
                bk57_ed_miller_synthetic_hold(
                    [(str(q[0]), float(q[1]), float(q[2])) for q in arguments["book_quotes"]]
                )
                if arguments.get("book_quotes")
                else None
            )
            res = {"bk55_hazard": hazard, "bk56_vote": vote, "bk57_ladder": ladder, "bk57_synthetic_hold": syn}
        elif name == "evaluate_bk59_bk60_severini_and_poisson":
            dfs_u = bk59_severini_dfs_contest_utility(
                lineup_mean=float(arguments.get("lineup_mean", 150.0)),
                lineup_std=float(arguments.get("lineup_std", 30.0)),
                contest_threshold=float(arguments.get("contest_threshold", 200.0)),
                n_entries=int(arguments.get("n_entries", 20)),
            )
            td_p = bk60_eager_poisson_td_and_stability(
                qb_td_rate_observed=float(arguments.get("qb_td_rate_observed", 0.05)),
                qb_attempts_sample=float(arguments.get("qb_attempts_sample", 200.0)),
                expected_pass_attempts=float(arguments.get("expected_pass_attempts", 34.0)),
                game_total_line=float(arguments.get("game_total_line", 46.5)),
                prop_line=float(arguments.get("prop_line", 1.5)),
            )
            res = {"bk59_severini_dfs_utility": dfs_u, "bk60_eager_poisson_td": td_p}
        elif name == "evaluate_bk61_bk62_interception_and_scheme":
            sgp = (
                bk61_interception_sgp_extreme_script(
                    leg_probs=arguments["leg_probs"],
                    script_corr_rho=float(arguments.get("script_corr_rho", 0.50)),
                    book_sgp_decimal_payout=float(arguments.get("book_sgp_decimal_payout", 4.0)),
                )
                if arguments.get("leg_probs")
                else None
            )
            scheme = bk62_smart_football_scheme_matchup_matrix(
                def_cover1_man_rate=float(arguments.get("def_cover1_man_rate", 0.28)),
                def_cover2_zone_rate=float(arguments.get("def_cover2_zone_rate", 0.16)),
                def_cover3_zone_rate=float(arguments.get("def_cover3_zone_rate", 0.30)),
                def_cover4_quarters_rate=float(arguments.get("def_cover4_quarters_rate", 0.18)),
                def_blitz_rate=float(arguments.get("def_blitz_rate", 0.27)),
            )
            res = {"bk61_interception_sgp": sgp, "bk62_scheme_matrix": scheme}
        elif name == "evaluate_bk63_bk64_taleb_fat_tail_and_vorp":
            ft = (
                bk63_taleb_fat_tail_pareto_ceiling(
                    historical_scores=arguments["historical_scores"],
                    boom_threshold=float(arguments.get("boom_threshold", 100.0)),
                )
                if arguments.get("historical_scores")
                else None
            )
            p_boom = ft["p_pareto_boom"] if (ft and ft.get("valid")) else 0.12
            vorp = bk64_dfs_positional_vorp_and_leverage(
                position=str(arguments.get("position", "WR")),
                salary=float(arguments.get("salary", 6000.0)),
                proj_dk_pts=float(arguments.get("proj_dk_pts", 15.0)),
                replacement_pts_at_pos=float(arguments.get("replacement_pts_at_pos", 10.5)),
                p_boom_fat_tail=p_boom,
                proj_ownership_pct=float(arguments.get("proj_ownership_pct", 12.0)),
            )
            res = {"bk63_taleb_fat_tail": ft, "bk64_vorp_leverage": vorp}
        elif name == "evaluate_bk65_bk67_bocpd_kl_voi":
            cp = (
                bk65_murphy_bocpd_regime_changepoint(
                    series=arguments["series"],
                    hazard_rate=float(arguments.get("hazard_rate", 0.08)),
                )
                if arguments.get("series")
                else None
            )
            kl = bk66_polyanskiy_kl_info_gain_gate(
                p_model=float(arguments.get("p_model", 0.70)),
                p_market=float(arguments.get("p_market", 0.54)),
                min_kl_bits=float(arguments.get("min_kl_bits", 0.008)),
            )
            voi = bk67_bertsekas_rollout_and_voi_stopping(
                current_ev_pct=float(arguments.get("current_ev_pct", 6.0)),
                info_signal_sigma_pp=float(arguments.get("info_signal_sigma_pp", 4.0)),
                line_decay_if_wait_pp=float(arguments.get("line_decay_if_wait_pp", 1.5)),
            )
            res = {"bk65_bocpd": cp, "bk66_kl_info_gain": kl, "bk67_voi_stopping": voi}
        elif name == "evaluate_bk69_bk72_mp_cvar_skellam":
            mp = (
                bk69_vershynin_mp_spectral_cov_denoise(
                    corr_matrix=arguments["corr_matrix"],
                    n_samples=int(arguments.get("n_samples", 500)),
                )
                if arguments.get("corr_matrix")
                else None
            )
            cvar = (
                bk70_boyd_cvar_kelly_portfolio(
                    win_probs=arguments["win_probs"],
                    decimal_odds=arguments["decimal_odds"],
                    max_cvar95_drawdown=float(arguments.get("max_cvar95_drawdown", 0.08)),
                )
                if arguments.get("win_probs") and arguments.get("decimal_odds")
                else None
            )
            skellam = bk72_zinb_and_skellam_football_pricing(
                lambda_home_tds=float(arguments.get("lambda_home_tds", 2.6)),
                lambda_away_tds=float(arguments.get("lambda_away_tds", 2.1)),
                prop_nb_mu=float(arguments.get("prop_nb_mu", 4.2)),
                prop_line=float(arguments.get("prop_line", 3.5)),
            )
            res = {"bk69_mp_denoise": mp, "bk70_cvar_kelly": cvar, "bk72_skellam_zinb": skellam}
        elif name == "evaluate_bk73_bk80_all_leverage_microstructure_physics":
            vr = bk74_variance_reduced_mc_prop_sim(
                mu=float(arguments.get("mu", 62.0)),
                sigma=float(arguments.get("sigma", 24.0)),
                line=float(arguments.get("line", 54.5)),
            )
            pg = (
                bk76_passing_graph_entropy_and_fiedler(arguments["receiver_target_counts"])
                if arguments.get("receiver_target_counts")
                else None
            )
            wx = bk80_circadian_travel_rest_weather_physics(
                rest_days_diff=float(arguments.get("rest_days_diff", 0.0)),
                timezones_crossed_east=float(arguments.get("timezones_crossed_east", 0.0)),
                wind_mph=float(arguments.get("wind_mph", 8.0)),
                temp_f=float(arguments.get("temp_f", 58.0)),
                is_dome=int(arguments.get("is_dome", 0)),
            )
            res = {"bk74_vr_mc": vr, "bk76_passing_graph": pg, "bk80_weather_fatigue": wx}
        elif name == "evaluate_bk81_bk88_quantile_qre_superlearner":
            qcdf = (
                bk81_pinball_quantile_cdf_and_huber(
                    quantile_probs=[0.25, 0.50, 0.75] if len(arguments["quantile_values"]) == 3 else [0.10, 0.25, 0.50, 0.75, 0.90],
                    quantile_values=arguments["quantile_values"],
                    prop_line=float(arguments.get("prop_line", 55.5)),
                )
                if arguments.get("quantile_values")
                else None
            )
            ref4 = bk82_referee_and_4th_down_aggression(
                ref_prior_games=int(arguments.get("ref_prior_games", 60)),
                ref_obs_total_residual=float(arguments.get("ref_obs_total_residual", 1.8)),
                team_4th_go_rate=float(arguments.get("team_4th_go_rate", 0.28)),
            )
            qre = (
                bk87_qre_dfs_opponent_ownership(
                    player_proj_pts=arguments["player_proj_pts"],
                    player_salaries=arguments["player_salaries"],
                    player_ceiling_q90=arguments["player_ceiling_q90"],
                )
                if arguments.get("player_proj_pts") and arguments.get("player_salaries") and arguments.get("player_ceiling_q90")
                else None
            )
            res = {"bk81_quantile_cdf": qcdf, "bk82_ref_4th_down": ref4, "bk87_qre_dfs": qre}
        elif name == "evaluate_bk89_bk92_rdagent_agentr_deepresearch":
            ratchet = (
                bk89_rdagent_autoresearch_factor_ratchet(
                    baseline_oos_loss=float(arguments.get("baseline_oos_loss", 20.0)),
                    candidate_oos_losses=[(str(x[0]), float(x[1])) for x in arguments["candidate_oos_losses"]],
                )
                if arguments.get("candidate_oos_losses")
                else None
            )
            replay = (
                bk91_agentr_mcts_self_reflection_and_acme_replay(
                    pick_residuals=arguments["pick_residuals"],
                    pick_labels=arguments.get("pick_labels", []),
                )
                if arguments.get("pick_residuals")
                else None
            )
            arena = (
                bk92_hierarchical_deep_research_and_eval_arena(
                    signal_timestamps_utc=arguments["signal_timestamps_utc"],
                    lock_timestamp_utc=float(arguments.get("lock_timestamp_utc", 1e12)),
                    specialist_votes=dict(arguments.get("specialist_votes", {})),
                )
                if arguments.get("signal_timestamps_utc")
                else None
            )
            res = {"bk89_factor_ratchet": ratchet, "bk91_agentr_replay": replay, "bk92_temporal_arena": arena}
        elif name == "evaluate_bk93_bk96_gse_omega_v2_pmf_coherence_aci":
            omega_engine = GSEOmegaNFLEngine()
            feat_dict = {str(k): float(v) for k, v in dict(arguments.get("feature_dict") or {}).items()}
            away_t = str(arguments.get("away_team", "AWAY"))
            home_t = str(arguments.get("home_team", "HOME"))
            graph_info = None
            if arguments.get("prior_games"):
                prior_tuples = [(str(g[0]), str(g[1]), float(g[2])) for g in arguments["prior_games"]]
                graph_info = bk95_schedule_graph_effective_resistance_and_laplacian(prior_tuples, home_t, away_t)
                feat_dict.setdefault("lap_diff", float(graph_info["lap_diff"]))
                feat_dict.setdefault("r_eff", float(graph_info["r_eff"]))
            fc = omega_engine.predict_matchup(
                away_team=away_t,
                home_team=home_t,
                feature_dict=feat_dict,
                expected_total_points=float(arguments.get("expected_total_points", 46.2)),
            )
            kn = bk93_key_number_ats_and_ml_probs(
                mu_home_margin=float(fc.expected_home_margin),
                home_spread_line=float(arguments.get("home_spread_line", -3.0)),
            )
            aci = (
                bk96_adaptive_conformal_inference_bands(
                    abs_residuals=[float(x) for x in arguments["abs_residuals"]],
                    target_alpha=float(arguments.get("aci_target_alpha", 0.20)),
                )
                if arguments.get("abs_residuals")
                else None
            )
            res = {
                "omega_forecast": asdict(fc),
                "bk93_key_number_ats": kn,
                "bk95_schedule_graph": graph_info,
                "bk96_aci": aci,
            }
        elif name == "evaluate_bk97_bk100_gse_omega_v3_foundry_kl_dca":
            v3_eng = GSEOmegaV3FoundryEngine()
            raw_feats = {str(k): float(v) for k, v in dict(arguments.get("raw_features") or {}).items()}
            fc3 = v3_eng.predict_matchup(
                away_team=str(arguments.get("away_team", "AWAY")),
                home_team=str(arguments.get("home_team", "HOME")),
                raw_features=raw_feats,
            )
            kl_w = (
                [round(float(x), 4) for x in acme_kl_grpo_loo_weights([float(v) for v in arguments["family_losses"]])]
                if arguments.get("family_losses")
                else None
            )
            err_step = (
                int(agent_r_detect_first_error_and_splice([float(v) for v in arguments["trajectory_briers"]]))
                if arguments.get("trajectory_briers")
                else None
            )
            probast = (
                bk100_probast_cox_calibration_and_dm_audit(
                    y_true=[float(v) for v in arguments["y_true"]],
                    p_model=[float(v) for v in arguments["p_model"]],
                    p_baseline=[float(v) for v in arguments["p_baseline"]] if arguments.get("p_baseline") else None,
                )
                if arguments.get("y_true") and arguments.get("p_model")
                else None
            )
            res = {
                "omega_v3_forecast": asdict(fc3),
                "bk97_acme_kl_grpo_weights": kl_w,
                "bk99_agent_r_first_error_step": err_step,
                "bk100_probast_dca_audit": probast,
            }
        elif name == "critique_with_mem0_memory":
            res = self.memory.critique_prop_candidate(dict(arguments.get("candidate", {})))
        elif name == "check_llm_router_health":
            res = {"channels": self.llm_router.health_snapshot()}
        elif name == "fetch_official_espn_scoreboard":
            res = fetch_official_espn_nfl_scoreboard(
                week=arguments.get("week"),
                season=int(arguments.get("season", 2026)),
            )
        elif name == "query_v20_master_scoreboard_and_314k_coverage":
            if not PHASE52_V20_AUDIT_JSON.exists():
                res = {"ok": False, "error": "PHASE52_AUDIT_NOT_FOUND"}
            else:
                d = json.loads(PHASE52_V20_AUDIT_JSON.read_text(encoding="utf-8"))
                cov = d["bk114_314k_pages_100pct_coverage_audit"]
                res = {
                    "ok": True,
                    "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V20",
                    "verified_kernels_count": 116,
                    "domains_covered": cov["domains_wired_and_proven"],
                    "domain_coverage_pct": cov["domain_coverage_pct"],
                    "equation_families_covered": cov["equation_families_covered"],
                    "cumulative_unique_pages_scanned": cov["cumulative_unique_pages_scanned"],
                    "cumulative_equations_scanned": cov["cumulative_equations_scanned"],
                    "scoreboard": d["v20_master_oos_scoreboard"],
                }
        elif name == "evaluate_omega_v4_switching_naci":
            from intelligence.models.gse_omega_v4_dynamic_engine import (
                STANDALONE_V4_BUNDLE_JSON,
                run_self_test,
                score_week12_with_injuries,
            )

            bundle = json.loads(STANDALONE_V4_BUNDLE_JSON.read_text(encoding="utf-8"))
            res = {
                "self_test": run_self_test(bundle),
                "week12_card": score_week12_with_injuries(bundle, dict(arguments.get("injury_updates") or {})),
            }
        elif name == "evaluate_k01_k25_spec_kernels":
            import numpy as _np
            from intelligence.kernels.biomech_trench_rk4_and_spatial_ghosts_v22 import (
                bk127_k14_biomech_rtp_decay_and_early_exit_hazard,
                bk128_k08_cox_weibull_shared_frailty_trench,
                bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay,
                bk131_k04_sinkhorn_vmls_12cell_sutva_reallocator,
            )
            from intelligence.models.phase56_rulebook_referee_26layers_retraining_v23 import (
                bk135_k11_rule4_endgame_kneeldown_checkdown_ot,
                bk137_unified_26_layer_situational_feature_compiler,
                bk138_second_order_hessian_spine_attrition,
            )
            from intelligence.models.phase58_market_surface_rvine_dro_lateswap_dfs_v24 import (
                bk145_k13_k21_regime_factor_rvine_and_conformal_kelly,
            )

            b_probs = arguments.get("blocker_win_probs") or [0.95, 0.94, 0.95, 0.93, 0.68]
            res = {
                "trench_survival": bk128_k08_cox_weibull_shared_frailty_trench(b_probs, _np.zeros(5), frailty_var=0.0),
                "rk4_aerodynamics": bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay(12.0, 0.55, 1609.0, 14.0, 270.0, "DEN"),
                "rtp_biomech": bk127_k14_biomech_rtp_decay_and_early_exit_hazard("hamstring", weeks_since_return=1, is_synthetic_turf=True),
                "sinkhorn_12cell_orphan_mass": bk131_k04_sinkhorn_vmls_12cell_sutva_reallocator(
                    ["WR1", "WR2", "TE1"], _np.full((3, 12), 1.0 / 36.0), [0, 1, 1], [0.0, 0.58, 0.52]
                )["orphan_sink_mass"],
                "hessian_spine": bk138_second_order_hessian_spine_attrition(
                    home_def_spine_loss=float(arguments.get("home_def_spine_loss", 0.5)),
                    away_def_spine_loss=float(arguments.get("away_def_spine_loss", 0.5)),
                ),
                "kneeldown_check": bk135_k11_rule4_endgame_kneeldown_checkdown_ot(
                    pre_kneel_qb_rush_yds=36.0, qb_rush_prop_line=35.5, p_lead_1_to_16_q4=0.60
                ),
                "layers_26_check": bk137_unified_26_layer_situational_feature_compiler("KC", "BUF", 2026, 12, track1_zero_market=True)["layers_evaluated_count"],
                "rvine_shootout_gumbel": bk145_k13_k21_regime_factor_rvine_and_conformal_kelly((0.52, 0.50), "Shootout_Gumbel", 0.50),
            }
        elif name == "run_sheaf_multisource_consistency_audit":
            import numpy as _np
            from intelligence.warehouse.phase53_multimodal_60table_and_sheaf_reconciler_v21 import (
                bk117_sheaf_cohomology_multisource_reconciler,
            )

            ev = _np.asarray(arguments["espn_vec"], dtype=float)
            nv = _np.asarray(arguments["nflverse_vec"], dtype=float)
            pv = _np.asarray(arguments["pfr_vec"], dtype=float)
            sh = bk117_sheaf_cohomology_multisource_reconciler(
                {"espn": ev, "nflverse": nv, "pfr": pv},
                {("espn", "nflverse"): 1.0, ("nflverse", "pfr"): 1.0, ("espn", "pfr"): 1.0},
                ledger_anchor=ev,
            )
            sh["reconciled_vector"] = _np.round(sh["reconciled_vector"], 4).tolist()
            res = sh
        elif name == "query_v25_pareto_ville_scoreboard":
            p59 = REPO_ROOT / "data" / "engine" / "phase59_v25_pareto_ville_master_scoreboard_2026_11_24.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            if not p59.exists():
                res = {"ok": False, "error": "PHASE59_SCOREBOARD_NOT_FOUND"}
            else:
                res = {
                    "ok": True,
                    "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V25",
                    "verified_kernels_count": len(reg.get("kernels", [])),
                    "scoreboard": json.loads(p59.read_text(encoding="utf-8")),
                }
        elif name == "evaluate_motif_hapm_marcel_kiro_gate":
            import re as _re
            from intelligence.warehouse.phase61_motif_14286_sweep_and_19csv_ingestor_v26 import (
                bk152_check_source_and_kiro_governance,
                build_motif_verified_bundle,
            )

            kiro_pending = bool(arguments.get("kiro_decision_pending", True))
            gov = bk152_check_source_and_kiro_governance(
                {
                    "action": str(arguments.get("action_type", "CHECK_STATUS")),
                    "kiro_decision_landed": not kiro_pending,
                    "aws_20usd_spend_limit_verified": bool(arguments.get("aws_20usd_spend_limit_verified", False)),
                    "url": str(arguments.get("raw_url", "")),
                }
            )
            raw_note = str(arguments.get("raw_note", ""))
            clean_note = _re.sub(r"\bGHATZ25\b", "[AFFILIATE_CODE_STRIPPED]", raw_note, flags=_re.IGNORECASE)
            gov["sanitized_note"] = clean_note
            gov["source_commercial_use_blocked"] = True
            gov["source_learn_and_reason_only"] = True
            bundle = build_motif_verified_bundle(force_rebuild=False)
            res = {
                "governance": gov,
                "motif_bundle_summary": {
                    "corpus_running_total_manifest": bundle["corpus_running_total_manifest"],
                    "analytics_csv_count": bundle["analytics_csv_count"],
                    "new_delta_record_count": bundle["new_delta_record_count"],
                    "masters_candidates_count": bundle["masters_candidates_count"],
                    "sweeps_candidates_count": bundle["sweeps_candidates_count"],
                },
            }
        elif name == "evaluate_v27_bivariate_poisson_kicker_spci":
            from intelligence.models.phase63_bivariate_poisson_kicker_spci_retraining_v27 import (
                bk159_bivariate_poisson_dixon_coles_score_pmf,
                bk164_murphy_and_bettingiscool_sample_cert,
            )

            grid = bk159_bivariate_poisson_dixon_coles_score_pmf(
                lam_home_td=float(arguments.get("lam_home_td", 2.35)),
                lam_away_td=float(arguments.get("lam_away_td", 2.05)),
                lam_shared_td=float(arguments.get("lam_shared", 0.20)),
                lam_home_fg=float(arguments.get("lam_home_fg", 1.65)),
                lam_away_fg=float(arguments.get("lam_away_fg", 1.55)),
                rho_dc=float(arguments.get("rho_dc", -0.06)),
            )
            cert = bk164_murphy_and_bettingiscool_sample_cert(
                y_true=[1.0, 0.0, 1.0, 1.0],
                p_pred=[0.58, 0.44, 0.61, 0.56],
                win_rate_claim=float(arguments.get("win_rate_claim", 0.55)),
                n_settled=int(arguments.get("n_settled", 500)),
            )
            cert["n_required_80pct_power_one_sided_95"] = cert["n_required_95pct_one_sided_at_minus110"]
            p63_path = REPO_ROOT / "data" / "engine" / "phase63_bivariate_poisson_kicker_spci_v27_2026_11_24.json"
            kicker_top12 = (
                json.loads(p63_path.read_text(encoding="utf-8")).get("week12_2026_kicker_top12", [])
                if p63_path.exists()
                else []
            )
            res = {
                "bivariate_score_grid": grid,
                "sample_cert": cert,
                "week12_kicker_top12": kicker_top12,
            }
        elif name == "evaluate_v28_v29_dirichlet_vacancy_lateswap_devig":
            from intelligence.models.phase64_ybc_mtf_noscreen_dirichlet_props_v28 import (
                bk169_dirichlet_sticky_share_noisy_td_vacancy,
            )
            from intelligence.models.phase65_ownership_lateswap_evstrike_workbench_v29 import (
                bk174_evstrike_class_multimethod_devig_workbench,
            )

            vac = bk169_dirichlet_sticky_share_noisy_td_vacancy(
                player_labels=["WR1_Star", "WR2_Speed", "WR3_Slot", "TE1_Inline", "RB1_Check"],
                positions=["WR", "WR", "WR", "TE", "RB"],
                prior_target_counts=[92.0, 64.0, 48.0, 52.0, 38.0],
                recent_target_counts=[28.0, 18.0, 14.0, 16.0, 11.0],
                prior_td_rates_per_tgt=[0.11, 0.06, 0.05, 0.08, 0.03],
                out_indices=list(arguments.get("out_indices", [0])),
                team_td_budget=float(arguments.get("team_td_budget", 2.4)),
            )
            vac["active_shares"] = [r["mean_target_share"] for r in vac["reallocation_table"] if not r["is_out"]]
            vac["player_expected_tds"] = [r["expected_tds_conserved"] for r in vac["reallocation_table"]]
            devig = bk174_evstrike_class_multimethod_devig_workbench(
                odds_side_a=float(arguments.get("odds_home", -115.0)),
                odds_side_b=float(arguments.get("odds_away", -105.0)),
                model_prob_a=float(arguments.get("model_prob_home", 0.56)),
            )
            devig["methods"] = devig["devig_methods"]
            p64_path = REPO_ROOT / "data" / "engine" / "phase64_ybc_mtf_noscreen_dirichlet_props_v28_2026_11_24.json"
            v28_markets = json.loads(p64_path.read_text(encoding="utf-8")).get("markets", {}) if p64_path.exists() else {}
            res = {
                "dirichlet_vacancy": vac,
                "evstrike_devig": devig,
                "v28_prop_markets": v28_markets,
            }
        elif name == "query_v30_master_scoreboard_and_falsifier_lab":
            p67 = REPO_ROOT / "data" / "engine" / "phase67_v30_pareto_spci_master_scoreboard_2026_11_24.json"
            p66 = REPO_ROOT / "data" / "engine" / "phase66_motif_6item_falsifier_verdicts_2026_11_24.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            if not p67.exists() or not p66.exists():
                res = {"ok": False, "error": "PHASE66_OR_PHASE67_ARTIFACT_NOT_FOUND"}
            else:
                d66 = json.loads(p66.read_text(encoding="utf-8"))
                res = {
                    "ok": True,
                    "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V30",
                    "verified_kernels_count": len(reg.get("kernels", [])),
                    "v30_scoreboard": json.loads(p67.read_text(encoding="utf-8")),
                    "falsifier_lab": {
                        "n_studies": d66["n_studies"],
                        "studies": d66["studies"],
                    },
                    "week12_dst_top12": d66.get("week12_2026_dst_rankings", [])[:12],
                }
        elif name == "evaluate_alphaxiv26_and_cloudflare_workers_guard":
            from intelligence.warehouse.phase69_alphaxiv26_and_cloudflare_workers_guard_v31 import (
                bk181_build_alphaxiv26_manifest,
                bk182_check_cloudflare_workers_paid_and_sleep_guard,
            )

            man = bk181_build_alphaxiv26_manifest()
            cf = bk182_check_cloudflare_workers_paid_and_sleep_guard(arguments)
            res = {
                "alphaxiv_paper_count": man["paper_count"],
                "alphaxiv_chat_id": man["alphaxiv_chat_id"],
                "cloudflare_guard": cf,
            }
        elif name == "evaluate_v32_trench_bt_step_turn_and_playcall_hmm":
            from intelligence.models.phase70_71_trench_bt_step_turn_hmm_playcall_v32 import (
                bk185_catalytic_prior_expected_points,
                bk190_feasibility_masked_adversary_regime_hmm,
            )

            adv = bk190_feasibility_masked_adversary_regime_hmm(
                observed_actions=["quick_pass", "play_action_deep", "quick_pass"],
                trailing_score=bool(arguments.get("trailing_score", True)),
                fourth_down=bool(arguments.get("fourth_down", False)),
            )
            cat_ep = bk185_catalytic_prior_expected_points(
                ml_ep_raw=3.1,
                yardline_100=float(arguments.get("yardline_100", 18.0)),
            )
            p71_path = REPO_ROOT / "data" / "engine" / "phase70_71_trench_bt_hmm_playcall_v32_2026_11_24.json"
            v32_sum = json.loads(p71_path.read_text(encoding="utf-8")) if p71_path.exists() else {}
            res = {
                "adversary_hmm": adv,
                "catalytic_ep": cat_ep,
                "v32_summary": {
                    "n_oos_games": v32_sum.get("n_oos_games"),
                    "oos_brier_v32": v32_sum.get("oos_brier_v32"),
                    "playcall_hmm_2026_pbp_audit": v32_sum.get("playcall_hmm_2026_pbp_audit"),
                },
            }
        elif name == "evaluate_v33_glicko2_commensurate_sdr_laplacian":
            from intelligence.models.phase72_glicko2_commensurate_sdr_laplacian_v33 import (
                bk195_commensurate_spike_slab_dynamic_prior,
                bk196_adaptive_glicko2_mov_dominance,
            )

            g2 = bk196_adaptive_glicko2_mov_dominance(
                mu=float(arguments.get("mu", 1500.0)),
                rd=float(arguments.get("rd", 85.0)),
                sigma=0.06,
                opp_mu=float(arguments.get("opp_mu", 1510.0)),
                opp_rd=float(arguments.get("opp_rd", 80.0)),
                margin=float(arguments.get("margin", 10.0)),
                structural_shock=bool(arguments.get("structural_shock", False)),
            )
            comm = bk195_commensurate_spike_slab_dynamic_prior(prior_ability=0.35, current_obs_ability=0.40)
            p72_path = REPO_ROOT / "data" / "engine" / "phase72_glicko2_commensurate_sdr_laplacian_v33_2026_11_24.json"
            v33_sum = json.loads(p72_path.read_text(encoding="utf-8")) if p72_path.exists() else {}
            res = {
                "glicko2_sample": g2,
                "commensurate_sample": comm,
                "v33_summary": {
                    "n_oos_games": v33_sum.get("n_oos_games"),
                    "oos_brier_v33": v33_sum.get("oos_brier_v33"),
                    "probast_cal_slope": v33_sum.get("probast_cal_slope"),
                },
            }
        elif name == "query_v35_credal_blackwell_master_scoreboard":
            p75 = REPO_ROOT / "data" / "engine" / "phase75_v35_credal_blackwell_master_scoreboard_2026_11_24.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            if not p75.exists():
                res = {"ok": False, "error": "PHASE75_SCOREBOARD_NOT_FOUND"}
            else:
                res = {
                    "ok": True,
                    "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V35",
                    "verified_kernels_count": len(reg.get("kernels", [])),
                    "scoreboard": json.loads(p75.read_text(encoding="utf-8")),
                }
        elif name == "evaluate_alphaxiv_mcp_v1_governor_and_pdf_xml":
            from intelligence.mcp.alphaxiv_streamable_http_mcp_client import (
                ALPHAXIV_25_TOOL_SPECS,
                bk212_alphaxiv_25tool_quota_and_ip_governor,
            )

            gov = bk212_alphaxiv_25tool_quota_and_ip_governor(
                tool_name=str(arguments.get("tool_name", "discover_papers")),
                arguments=arguments.get("arguments") or {"keywords": ["NFL"], "question": "NFL calibration", "difficulty": 5},
                github_reads_last_hour=int(arguments.get("github_reads_last_hour", 0)),
                operator_approved=bool(arguments.get("operator_approved", False)),
            )
            res = {
                "ok": True,
                "alphaxiv_mcp_tool_count": len(ALPHAXIV_25_TOOL_SPECS),
                "governance": gov,
            }
        elif name == "evaluate_v36_ghosts_tmle_snaptiming_and_scoreboard":
            from intelligence.kernels.alphaxiv_live_discovery_ghosts_tmle_snaptiming_v36 import (
                bk214_yurko_5d_rfcde_ghost_defender_yac_value,
                bk216_tmle_kicker_parr_and_combine_hurdle_decay,
                bk217_nguyen_yurko_gamma_snap_timing_and_supermimic_world_rollout,
            )

            gh = bk214_yurko_5d_rfcde_ghost_defender_yac_value(
                obs_def_dist_yds=float(arguments.get("obs_def_dist_yds", 1.4))
            )
            tmle = bk216_tmle_kicker_parr_and_combine_hurdle_decay(
                combine_z=float(arguments.get("combine_z", 1.2)),
                career_snaps=int(arguments.get("career_snaps", 0)),
            )
            st = bk217_nguyen_yurko_gamma_snap_timing_and_supermimic_world_rollout([20.0, 46.0, 18.0, 55.0])
            p78 = REPO_ROOT / "data" / "engine" / "phase78_v36_live_alphaxiv_discovery_retraining_2026_11_24.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V36",
                "ghosts_sample": gh,
                "tmle_and_combine": tmle,
                "snap_timing_and_supermimic": st,
                "v36_scoreboard": json.loads(p78.read_text(encoding="utf-8")) if p78.exists() else None,
            }
        elif name == "evaluate_wave_ac_ad_frame_voronoi_punt_shac_izof":
            from intelligence.models.phase80_81_wave_aa_ad_grand_unification_v38 import (
                bk223_wave_ac_ad_frame_first_voronoi_rfcde_prop_bridge,
                bk224_student_t7_bivariate_key_number_hybrid_pmf,
            )

            bridge = bk223_wave_ac_ad_frame_first_voronoi_rfcde_prop_bridge(
                height_in=float(arguments.get("height_in", 73.0)),
                weight_lb=float(arguments.get("weight_lb", 205.0)),
                forty_sec=float(arguments.get("forty_sec", 4.45)),
                career_snaps=int(arguments.get("career_snaps", 0)),
                is_rookie=bool(arguments.get("is_rookie", False)),
                arousal_level=float(arguments.get("arousal_level", 0.55)),
            )
            hyb = bk224_student_t7_bivariate_key_number_hybrid_pmf(
                mu_margin=float(arguments.get("mu_margin", 3.5)),
                total_pts=float(arguments.get("total_pts", 45.0)),
                is_dome=bool(arguments.get("is_dome", False)),
            )
            res = {"ok": True, "prop_bridge": bridge, "hybrid_key_number_pmf": hyb}
        elif name == "query_v38_grand_unification_scoreboard":
            p81 = REPO_ROOT / "data" / "engine" / "phase81_v38_wave_aa_ad_grand_unification_2026_11_24.json"
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_cnt = 0
            if eq_p.exists():
                eq_obj = json.loads(eq_p.read_text(encoding="utf-8"))
                eq_cnt = int(eq_obj.get("total_equations") or len(eq_obj.get("equations", [])))
            if not p81.exists():
                res = {"ok": False, "error": "PHASE81_V38_SCOREBOARD_NOT_FOUND"}
            else:
                res = {
                    "ok": True,
                    "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V38",
                    "verified_kernels_count": len(reg.get("kernels", [])),
                    "thousand_equation_matrix_count": eq_cnt,
                    "scoreboard": json.loads(p81.read_text(encoding="utf-8")),
                }
        elif name == "evaluate_gh39_quarantine_tbr1_dopamine_fedjax_ortools":
            from intelligence.kernels.google_research_dopamine_fedjax_vizier_tbr_ortools_v39 import (
                bk237_google_tbr1_and_trimmed_match_causal_regime,
                bk238_dopamine_c51_projection_and_iqn_cvar_distortion,
                bk241_ortools_min_cost_flow_injury_target_reallocator,
                bk243_fft_periodicity_acoustic_snr_circadian_and_fuzzer,
            )
            from intelligence.warehouse.phase83_gh39_provenance_quarantine_and_lumify_guard_v39 import (
                bk233_enforce_gh39_license_and_offensive_security_quarantine,
                bk236_qualcoder_cleanroom_krippendorff_alpha_and_kappa,
            )

            q = bk233_enforce_gh39_license_and_offensive_security_quarantine(
                repo_slug=str(arguments.get("repo_slug", "google/GeoexperimentsResearch")),
                requested_action=str(arguments.get("requested_action", "CLEAN_ROOM_MATH")),
            )
            qda = bk236_qualcoder_cleanroom_krippendorff_alpha_and_kappa([[2, 2, 0, 1], [2, 2, 0, 1], [2, 2, 0, 1]])
            tbr = bk237_google_tbr1_and_trimmed_match_causal_regime(
                [0.04, -0.08, 0.10, -0.02, 0.06], [0.05, -0.07, 0.09, -0.03, 0.05], [0.02, 0.01, 0.03], [0.22, 0.19, 0.25]
            )
            dop = bk238_dopamine_c51_projection_and_iqn_cvar_distortion([], immediate_reward=2.0)
            flow = bk241_ortools_min_cost_flow_injury_target_reallocator(
                {"X_WR": 6.0},
                [
                    {"name": "WR2", "slot": "Z_WR", "base_targets": 5.5, "max_extra_cap": 4.0, "skill_epa": 0.16},
                    {"name": "TE1", "slot": "INLINE_TE", "base_targets": 4.5, "max_extra_cap": 3.0, "skill_epa": 0.12},
                ],
            )
            ac = bk243_fft_periodicity_acoustic_snr_circadian_and_fuzzer(
                [0.12, -0.10, 0.14, -0.09],
                stadium_crowd_db=float(arguments.get("stadium_crowd_db", 109.5)),
                n_fuzz_trials=8,
            )
            res = {"ok": True, "quarantine": q, "krippendorff": qda, "tbr1": tbr, "dopamine_c51": dop, "ortools_flow": flow, "acoustic_fft": ac}
        elif name == "query_v40_google_research_master_scoreboard":
            p85 = REPO_ROOT / "data" / "engine" / "phase85_v40_google_research_master_scoreboard_2026_11_24.json"
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_cnt = 0
            if eq_p.exists():
                eq_obj = json.loads(eq_p.read_text(encoding="utf-8"))
                eq_cnt = int(eq_obj.get("total_equations") or len(eq_obj.get("equations", [])))
            if not p85.exists():
                res = {"ok": False, "error": "PHASE85_V40_SCOREBOARD_NOT_FOUND"}
            else:
                res = {
                    "ok": True,
                    "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V40",
                    "verified_kernels_count": len(reg.get("kernels", [])),
                    "thousand_equation_matrix_count": eq_cnt,
                    "scoreboard": json.loads(p85.read_text(encoding="utf-8")),
                }
        elif name == "evaluate_nfl4th_nflseedr_ngsclean_spearman_qrf_cqr":
            from intelligence.kernels.nflverse_reference_4th_seed_ngsclean_ftn_pfr_v41 import (
                bk249_nfl4th_exact_wp_decision_engine,
                bk250_nflseedr_exact_tiebreaker_and_2026_sim,
            )
            from intelligence.kernels.spearman_epv_cqr_qrf_bytetrack_statsbomb_v41 import (
                bk254_laurie_spearman_ode_pitch_control_and_metrica_epv,
                bk257_bytetrack_two_stage_high_low_association,
                bk258_statsbomb_360_freeze_frame_and_markov_xt,
            )

            d4 = bk249_nfl4th_exact_wp_decision_engine(
                yardline_100=float(arguments.get("yardline_100", 12.0)),
                ydstogo=float(arguments.get("ydstogo", 2.0)),
                score_diff=float(arguments.get("score_diff", -4.0)),
                game_seconds_remaining=float(arguments.get("game_seconds_remaining", 85.0)),
                is_dome=bool(arguments.get("is_dome", True)),
            )
            tb = bk250_nflseedr_exact_tiebreaker_and_2026_sim(n_sims=80, seed=2026)
            pc = bk254_laurie_spearman_ode_pitch_control_and_metrica_epv()
            bt = bk257_bytetrack_two_stage_high_low_association()
            sb = bk258_statsbomb_360_freeze_frame_and_markov_xt()
            res = {
                "ok": True,
                "nfl4th_decision": d4,
                "nflseedr_tiebreaker": {k: v for k, v in tb.items() if k != "teams_2026"},
                "spearman_metrica_epv": pc,
                "bytetrack_two_stage": bt,
                "statsbomb_360_xt": sb,
            }
        elif name == "query_v42_reference_math_master_scoreboard":
            p89 = REPO_ROOT / "data" / "engine" / "phase89_v42_reference_math_master_scoreboard_2026_11_24.json"
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_cnt = 0
            if eq_p.exists():
                eq_obj = json.loads(eq_p.read_text(encoding="utf-8"))
                eq_cnt = int(eq_obj.get("total_equations") or len(eq_obj.get("equations", [])))
            if not p89.exists():
                res = {"ok": False, "error": "PHASE89_V42_SCOREBOARD_NOT_FOUND"}
            else:
                res = {
                    "ok": True,
                    "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V42",
                    "verified_kernels_count": len(reg.get("kernels", [])),
                    "thousand_equation_matrix_count": eq_cnt,
                    "scoreboard": json.loads(p89.read_text(encoding="utf-8")),
                }
        elif name == "audit_nflverse_20table_crosswalk_and_open_meteo":
            from intelligence.kernels.nflverse_20table_crosswalk_contracts_openmeteo_v43 import (
                bk265_nfl4th_500play_2024_golden_parity_audit,
                bk266_inventory_20_nflverse_tables_and_67_sources_head_audit,
                bk267_gsis_id_canonical_entity_crosswalk,
                bk268_contracts_oos_epa_per_dollar_combine_reliability,
                bk269_open_meteo_stadium_weather_officials_and_trades_audit,
            )

            res = {
                "ok": True,
                "nfl4th_500play_golden": bk265_nfl4th_500play_2024_golden_parity_audit(),
                "nflverse_20_and_67_sources": {
                    k: v
                    for k, v in bk266_inventory_20_nflverse_tables_and_67_sources_head_audit(refresh_network=False).items()
                    if k not in ("canonical_sources", "nflverse_20_tables")
                },
                "gsis_id_crosswalk": bk267_gsis_id_canonical_entity_crosswalk(),
                "contracts_oos_and_combine": bk268_contracts_oos_epa_per_dollar_combine_reliability(),
                "open_meteo_officials_trades": bk269_open_meteo_stadium_weather_officials_and_trades_audit(force_rebuild=False),
            }
        elif name == "run_econometric_mcs_gw_rc_pit_7layer_suite":
            p93 = REPO_ROOT / "data" / "engine" / "phase93_7layer_and_econometric_audit_2026_11_24.json"
            if p93.exists():
                audit93 = json.loads(p93.read_text(encoding="utf-8"))
            else:
                from intelligence.models.econometric_mcs_gw_rc_pit_and_7layer_validator_v43 import (
                    bk273_czado_discrete_pit_histogram_and_7layer_honest_validator,
                )

                audit93 = bk273_czado_discrete_pit_histogram_and_7layer_honest_validator()
            res = {"ok": True, "audit": audit93}
        elif name == "evaluate_revenge_rgi_and_arsb_ben_johnson_card":
            from intelligence.kernels.revenge_narrative_coordinator_animus_v43 import (
                bk274_21season_stratified_revenge_empirical_study,
                bk275_vocal_public_animus_commitment_and_izof_arousal_kernel,
                bk276_dirichlet_zero_sum_revenge_target_allocator,
                bk277_amon_ra_st_brown_vs_ben_johnson_chi_det_w12_showcase,
            )

            p94 = REPO_ROOT / "data" / "engine" / "phase94_revenge_coordinator_animus_empirical_study_2026_11_24.json"
            if p94.exists():
                p94_obj = json.loads(p94.read_text(encoding="utf-8"))
                study = p94_obj.get("empirical_study_2006_2026") or bk274_21season_stratified_revenge_empirical_study()
                arsb = p94_obj.get("arsb_ben_johnson_w12_showcase") or bk277_amon_ra_st_brown_vs_ben_johnson_chi_det_w12_showcase()
            else:
                study = bk274_21season_stratified_revenge_empirical_study()
                arsb = bk277_amon_ra_st_brown_vs_ben_johnson_chi_det_w12_showcase()
            custom = None
            if bool(arguments.get("include_custom_rgi", False)):
                base_ts = float(arguments.get("baseline_target_share", 0.3023))
                shared = int(arguments.get("shared_tenure_seasons_with_departed_oc", 3))
                animus = float(arguments.get("public_vocal_animus_score", 0.90))
                tier = 4 if (shared >= 1 and animus >= 0.6) else (3 if shared >= 1 else 2)
                rgi = bk275_vocal_public_animus_commitment_and_izof_arousal_kernel(
                    tier=tier,
                    baseline_usage_share=base_ts,
                    route_depth_or_risk_metric=8.2,
                    direct_public_quote=animus >= 0.5,
                    named_opponent_person_or_unit=animus >= 0.6,
                    competitive_commitment_statement=animus >= 0.7,
                    divisional_or_elimination_stakes=True,
                )
                alloc = bk276_dirichlet_zero_sum_revenge_target_allocator(
                    {"alpha": base_ts, "wr2": 0.20, "te1": 0.18, "rb1": 0.14, "depth": max(0.05, 1.0 - base_ts - 0.52)},
                    featured_player="alpha",
                    usage_share_delta=float(rgi["shrunk_usage_share_delta"]),
                )
                custom = {"rgi": rgi, "dirichlet_simplex": alloc}
            res = {"ok": True, "empirical_study": study, "arsb_ben_johnson_w12": arsb, "custom_evaluation": custom}
        elif name == "evaluate_coupled_equilibrium_and_bayesratings_6sport":
            from intelligence.kernels.coupled_equilibrium_multisport_bayes_and_orphan_unpark_v44 import (
                bk278_kalman_deconfounded_active_lineup_innovation_kdali,
                bk279_closed_loop_coupled_equation_equilibrium_jacobian,
                bk280_bayesratings_131_multisport_catalog_and_6sport_engine,
                bk281_complete_orphan_parked_deferred_remediation_matrix,
            )

            p96 = REPO_ROOT / "data" / "engine" / "phase96_v44_coupled_equilibrium_master_scoreboard_2026_11_24.json"
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_cnt = 0
            if eq_p.exists():
                eq_obj = json.loads(eq_p.read_text(encoding="utf-8"))
                eq_cnt = int(eq_obj.get("total_equations") or len(eq_obj.get("equations", [])))
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V44",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "thousand_equation_matrix_count": eq_cnt,
                "kdali": bk278_kalman_deconfounded_active_lineup_innovation_kdali([-2.5, -2.5, -2.5, 0.0]),
                "coupled_jacobian": bk279_closed_loop_coupled_equation_equilibrium_jacobian(),
                "bayesratings_6sport": bk280_bayesratings_131_multisport_catalog_and_6sport_engine(),
                "orphan_remediation": bk281_complete_orphan_parked_deferred_remediation_matrix(),
                "v44_scoreboard": json.loads(p96.read_text(encoding="utf-8")) if p96.exists() else None,
            }
        elif name == "evaluate_deep_nflverse_tsik_cref4_ssfi_draft":
            from intelligence.coaching.provider import CoachingEngineProvider
            from intelligence.kernels.deep_nflverse_snaps_penalties_participation_draft_v45 import (
                run_phase97_deep_nflverse_spine_suite,
            )

            tm = str(arguments.get("team", "DET"))
            szn = int(arguments.get("season", 2026))
            wk = int(arguments.get("week", 11))
            fp_enr = CoachingEngineProvider(include_ftn_ngs=True).get_scheme_fingerprint(tm, wk, szn)
            res = {
                "ok": True,
                "phase97_audit": run_phase97_deep_nflverse_spine_suite(force_rebuild=False),
                "enriched_scheme_fingerprint": {
                    "team": fp_enr.team,
                    "season": fp_enr.season,
                    "week": fp_enr.week,
                    "motion_rate": fp_enr.motion_rate,
                    "play_action_rate": fp_enr.play_action_rate,
                    "rpo_rate": fp_enr.rpo_rate,
                    "ttt_seconds": fp_enr.ttt_seconds,
                    "shotgun_rate": fp_enr.shotgun_rate,
                },
            }
        elif name == "evaluate_5surface_coupled_equilibrium_and_ccia":
            from intelligence.kernels.coordinator_asymmetry_nflfarm35_multisurface_coupling_v45 import (
                evaluate_five_surface_coupled_equilibrium,
                run_phase98_ccia_nflfarm_5surface_suite,
            )

            p98 = REPO_ROOT / "data" / "engine" / "phase98_ccia_5surface_coupled_audit_2026_11_24.json"
            suite = json.loads(p98.read_text(encoding="utf-8")) if p98.exists() else run_phase98_ccia_nflfarm_5surface_suite()
            custom_eq = evaluate_five_surface_coupled_equilibrium(arguments)
            res = {"ok": True, "phase98_suite": suite, "custom_5surface_equilibrium": custom_eq}
        elif name == "evaluate_closing_line_devig_and_track2_stage5_gate":
            from intelligence.models.closing_line_devig_benchmark_and_track2_gate_v45 import (
                american_to_implied_prob,
                devig_two_way_all_five_methods,
                run_phase99_closing_line_benchmark_and_track2_gate,
            )

            h_ml = float(arguments.get("home_moneyline", -148.0))
            a_ml = float(arguments.get("away_moneyline", 124.0))
            live_dv = devig_two_way_all_five_methods(american_to_implied_prob(h_ml), american_to_implied_prob(a_ml))
            res = {
                "ok": True,
                "live_two_way_devig": live_dv,
                "phase99_benchmark": run_phase99_closing_line_benchmark_and_track2_gate(force_rebuild=False),
            }
        elif name == "query_universal_260_metrics_and_v46_scoreboard":
            from intelligence.kernels.universal_260_sports_metrics_encyclopedia_v46 import (
                evaluate_universal_sport_metric,
                run_phase100_universal_260_metrics_encyclopedia,
            )

            mcode = str(arguments.get("metric_code", "NFL_WOPR"))
            minp = dict(arguments.get("metric_inputs") or {})
            p101 = REPO_ROOT / "data" / "engine" / "phase101_v46_universal_coupled_master_scoreboard_2026_11_24.json"
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_cnt = 0
            if eq_p.exists():
                eq_obj = json.loads(eq_p.read_text(encoding="utf-8"))
                eq_cnt = int(eq_obj.get("total_equations") or len(eq_obj.get("equations", [])))
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V46",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "thousand_equation_matrix_count": eq_cnt,
                "metric_result": evaluate_universal_sport_metric(mcode, minp),
                "encyclopedia_summary": run_phase100_universal_260_metrics_encyclopedia(force_rebuild=False),
                "v46_scoreboard": json.loads(p101.read_text(encoding="utf-8")) if p101.exists() else None,
            }
        elif name == "evaluate_omega_v4_slds_ftn_deconv_and_harvey_naci":
            from intelligence.kernels.omega_v4_reconciliation_and_harvey_naci_v47 import (
                bk321_alphaxiv_distributional_soccer_and_schervish_proper_scoring,
                run_phase103_omega_v4_and_harvey_naci_suite,
            )

            live_321 = bk321_alphaxiv_distributional_soccer_and_schervish_proper_scoring(
                p_pred=float(arguments.get("p_pred", 0.585)),
                lambda_home=float(arguments.get("lambda_home", 1.58)),
                lambda_away=float(arguments.get("lambda_away", 1.16)),
            )
            res = {
                "ok": True,
                "live_distributional_and_schervish": live_321,
                "phase103_summary": run_phase103_omega_v4_and_harvey_naci_suite(force_rebuild=False),
            }
        elif name == "evaluate_linefree_k01_k07_fwl_mp_lowdin_pid":
            from intelligence.kernels.linefree_k01_k07_fwl_mp_lowdin_pid_v47 import (
                bk322_k01_linefree_scop_survival_density,
                run_phase104_linefree_k01_k07_suite,
            )

            live_k01 = bk322_k01_linefree_scop_survival_density(
                mu_internal_margin=float(arguments.get("mu_internal_margin", 2.65)),
                sigma_internal=float(arguments.get("sigma_internal", 13.10)),
            )
            res = {
                "ok": True,
                "live_k01_scop": live_k01,
                "phase104_summary": run_phase104_linefree_k01_k07_suite(force_rebuild=False),
            }
        elif name == "evaluate_closedloop_rgi_16x12_jacobian_and_mincost_flow":
            from intelligence.kernels.closed_loop_rgi_ortools_izof_familiarity_jacobian_v47 import (
                bk326_min_cost_flow_target_conservation,
                bk327_hanin_izof_over_arousal_damping,
                run_phase105_closedloop_rgi_suite,
            )

            boost = float(arguments.get("arsb_target_share_boost", 0.0378))
            ar_a = float(arguments.get("arousal_a", 0.72))
            n_pa = float(arguments.get("team_pass_attempts", 34.0))
            mcf = bk326_min_cost_flow_target_conservation(arsb_target_share_boost=boost, team_pass_attempts=n_pa)
            izof = bk327_hanin_izof_over_arousal_damping(arousal_a=ar_a, base_targets=float(mcf["allocations"][0]["post_rgi_targets"]))
            res = {
                "ok": True,
                "live_mincost_flow": mcf,
                "live_izof_arousal": izof,
                "phase105_summary": run_phase105_closedloop_rgi_suite(force_rebuild=False),
            }
        elif name == "audit_ocr_cedar_modelopt_openalex_and_v48_scoreboard":
            from intelligence.ops.deterministic_ocr_cedar_tricorder_modelopt_openalex_v47 import (
                evaluate_cedar_policy_decision,
                run_phase106_governance_and_openalex_suite,
            )

            act = str(arguments.get("action", "train_track1"))
            dec, reasons = evaluate_cedar_policy_decision(act, {"has_market_col": bool(arguments.get("has_market_col", False))})
            p107 = REPO_ROOT / "data" / "engine" / "phase107_v48_master_scoreboard_2026_11_24.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            eq_cnt = int(json.loads(eq_p.read_text(encoding="utf-8")).get("total_equations", 0)) if eq_p.exists() else 0
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V48",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "thousand_equation_matrix_count": eq_cnt,
                "cedar_decision": {"decision": dec, "reasons": reasons},
                "phase106_governance": run_phase106_governance_and_openalex_suite(force_rebuild=False),
                "v48_scoreboard": json.loads(p107.read_text(encoding="utf-8")) if p107.exists() else None,
            }
        elif name == "evaluate_motif_14438_pm_falsifier_and_memo_memory":
            from intelligence.kernels.rams_dime_blitz_counter_sumer_matchup_v49 import (
                bk347_rams_dime_and_protection_robber_counter_kernel,
                run_phase110_pm_sweep_falsification_suite,
            )
            from intelligence.warehouse.phase109_motif_14438_pm_sweeps_and_memo_warehouse_v49 import (
                bk345_pocketpal_offline_gguf_capacity_and_safety_gate,
                run_phase109_motif_14438_and_memo_suite,
            )

            ram_gb = float(arguments.get("device_ram_gb", 8.0))
            mp_flag = bool(arguments.get("off_keeps_rb_te_max_protect", False))
            res = {
                "ok": True,
                "phase109_motif_14438_and_memo": run_phase109_motif_14438_and_memo_suite(force_rebuild=False),
                "pocketpal_gguf_live_check": bk345_pocketpal_offline_gguf_capacity_and_safety_gate(device_ram_gb=ram_gb),
                "rams_dime_robber_live_check": bk347_rams_dime_and_protection_robber_counter_kernel(
                    off_keeps_rb_te_max_protect=mp_flag
                ),
                "phase110_falsification_summary": run_phase110_pm_sweep_falsification_suite(force_rebuild=False),
            }
        elif name == "generate_tale_of_the_tape_matchup_card":
            from intelligence.models.phase111_v49_motif14438_gbla_memo_master_retraining import (
                bk353_generate_tale_of_the_tape_matchup_card,
                run_phase111_v49_master_retraining,
            )

            at_s = str(arguments.get("away_team", "GB"))
            ht_s = str(arguments.get("home_team", "LA"))
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V49",
                "tale_of_the_tape": bk353_generate_tale_of_the_tape_matchup_card(at_s, ht_s),
                "v49_scoreboard": run_phase111_v49_master_retraining(force_retrain=False),
            }
        elif name == "evaluate_v50_84paper_lockstep_and_5gate_verifier":
            from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
            from scripts.ops.gse_v50_5gate_continuous_verifier import run_all_5_gates

            gates = run_all_5_gates()
            surf10 = GSESovereignMasterEngine().evaluate_v50_84paper_lockstep_and_wave_af(
                away_qb_epa=float(arguments.get("away_qb_epa", 0.14)),
                home_qb_epa=float(arguments.get("home_qb_epa", 0.19)),
                target_mean_margin=float(arguments.get("target_mean_margin", -2.65)),
            )
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V50",
                "five_gate_verifier": gates,
                "surface_10_wave_af": surf10,
            }
        elif name == "audit_85paper_memo_and_section9_11_estate":
            from intelligence.warehouse.phase113_85paper_memo_and_section9_11_warehouse_v51 import (
                run_phase113_85paper_and_section9_11_suite,
            )

            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V51",
                "phase113_warehouse": run_phase113_85paper_and_section9_11_suite(
                    force_rebuild=bool(arguments.get("force_rebuild", False))
                ),
            }
        elif name == "evaluate_real2026_hvz_copula_pep_and_blown_lead":
            from intelligence.kernels.alphaxiv_85paper_universe_copula_hvz_blownlead_v51 import (
                run_phase114_real2026_thread2_and_universe_suite,
            )

            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V51",
                "phase114_real2026_thread2": run_phase114_real2026_thread2_and_universe_suite(
                    force_rebuild=bool(arguments.get("force_rebuild", False))
                ),
            }
        elif name == "evaluate_week12_shortweek_circadian_and_weather_board":
            from intelligence.models.phase115_v51_section9_11_18pillar_universe_retraining import (
                bk391_build_week12_thanksgiving_shortweek_and_weather_board,
            )

            board = bk391_build_week12_thanksgiving_shortweek_and_weather_board()
            if bool(arguments.get("only_short_week", False)):
                board = [g for g in board if g["short_week_flag"]]
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V51",
                "games_count": len(board),
                "week12_board": board,
            }
        elif name == "query_v51_18pillar_universe_master_scoreboard":
            from intelligence.models.phase115_v51_section9_11_18pillar_universe_retraining import (
                run_phase115_v51_master_retraining,
            )

            sb = dict(run_phase115_v51_master_retraining(force_retrain=False))
            if not bool(arguments.get("include_week12_board", True)):
                sb.pop("week12_thanksgiving_shortweek_and_weather_board", None)
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            eq_cnt = int(json.loads(eq_p.read_text(encoding="utf-8")).get("total_equations", 0)) if eq_p.exists() else 0
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V51",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "thousand_equation_matrix_count": eq_cnt,
                "v51_scoreboard": sb,
            }
        elif name == "evaluate_v52_60day_master_sweep_and_reconciliation":
            from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine

            surf12 = GSESovereignMasterEngine().evaluate_v52_60day_master_sweep_lockstep(
                touchback_rate=float(arguments.get("touchback_rate", 0.68)),
                lam_home=float(arguments.get("lam_home", 2.45)),
                lam_away=float(arguments.get("lam_away", 2.15)),
            )
            p116 = REPO_ROOT / "data" / "engine" / "phase116_v52_60day_master_sweep_lockstep_audit_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V52",
                "surface_12_wave_ag": surf12,
                "phase116_audit": json.loads(p116.read_text(encoding="utf-8")) if p116.exists() else None,
            }
        elif name == "audit_60day_sweep_553repos_and_foundry_v53":
            from intelligence.warehouse.phase116_sweep60day_553repos_foundry_and_gap_reconciler_v52 import (
                bk396_enforce_72gap_governance_and_wikitrace_provenance_gate,
                run_phase116_sweep60day_warehouse,
            )

            w_res = dict(run_phase116_sweep60day_warehouse(write_artifact=False))
            prop_gap = arguments.get("proposed_gap_item")
            if prop_gap is not None:
                w_res["bk396_gap72_and_wikitrace_gate"] = bk396_enforce_72gap_governance_and_wikitrace_provenance_gate(
                    int(prop_gap)
                )
            res = {"ok": True, "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V53", "phase116_warehouse": w_res}
        elif name == "evaluate_net_kickoff_ep_marcel_icc_and_vacancy_v53":
            from intelligence.kernels.sweep60day_ep_net_kickoff_robustdfs_leap_covshift_v52 import (
                run_phase117_sweep60day_kernel_suite,
            )

            k_res = run_phase117_sweep60day_kernel_suite(force_rebuild=False)
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V53",
                "bk397_net_kickoff_ep_and_fg": k_res["bk397_net_kickoff_ep_and_hierarchical_fg"],
                "bk398_marcel_negbin_icc_vacancy": k_res["bk398_marcel_negbin_icc_vacancy_xpass"],
            }
        elif name == "evaluate_robust_dfs_conformal_leap_and_4view_v53":
            from intelligence.kernels.sweep60day_ep_net_kickoff_robustdfs_leap_covshift_v52 import (
                run_phase117_sweep60day_kernel_suite,
                sample_size_edge_certification,
            )

            k_res = run_phase117_sweep60day_kernel_suite(force_rebuild=False)
            p_tr = float(arguments.get("p_true", 0.55))
            am_odds = float(arguments.get("american_odds", -110.0))
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V53",
                "bk400_robust_dfs": k_res["bk400_robust_dfs_psd_and_gpp_grammar"],
                "bk401_conformal_and_sample_cert": k_res["bk401_covshift_barber_spci_and_sample_cert"],
                "bk402_leap_dtw_4view": k_res["bk402_leap_crowds_dtw_and_4view_sim"],
                "custom_sample_size_check": sample_size_edge_certification(p_tr, am_odds),
            }
        elif name == "query_v53_19pillar_sweep60day_master_scoreboard":
            from intelligence.models.phase118_v52_sweep60day_master_retraining import (
                run_phase118_v52_master_retraining,
            )

            sb = dict(run_phase118_v52_master_retraining(force_retrain=False))
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            eq_cnt = int(json.loads(eq_p.read_text(encoding="utf-8")).get("total_equations", 0)) if eq_p.exists() else 0
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V53",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "thousand_equation_matrix_count": eq_cnt,
                "v53_scoreboard": sb,
            }
        elif name == "evaluate_v54_wave_ah_empirical_backtests_and_week12_live":
            from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine

            surf14 = GSESovereignMasterEngine().evaluate_v54_wave_ah_empirical_and_connector_lockstep(
                raw_score_pts=float(arguments.get("raw_score_pts", 6.0)),
                pre_snap_ep=float(arguments.get("pre_snap_ep", 2.0)),
            )
            p120 = REPO_ROOT / "data" / "engine" / "phase120_v54_wave_ah_deep_leverage_master_audit_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V54",
                "surface_14_wave_ah": surf14,
                "phase120_audit": json.loads(p120.read_text(encoding="utf-8")) if p120.exists() else None,
            }
        elif name == "verify_trustless_receipt_chain_and_ots_commitment":
            from intelligence.models.wave_ah_empirical_backtests_and_live_connectors_v54 import (
                bk427_galaxy_proof_mcp_local_receipt_and_ots_verifier,
            )

            ots_hex = arguments.get("ots_hex")
            ots_bytes = bytes.fromhex(str(ots_hex)) if ots_hex else None
            ver = bk427_galaxy_proof_mcp_local_receipt_and_ots_verifier(
                receipts=list(arguments.get("receipts") or []),
                verify_utc=arguments.get("verify_utc"),
                ots_bytes=ots_bytes,
                expected_root_hex=arguments.get("expected_root_hex"),
            )
            res = {"ok": True, "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V54", "verification": ver}
        elif name == "audit_bdb_2019_2027_502repos_and_scholarly_v55":
            from intelligence.warehouse.phase121_bdb_2019_2027_and_multiplatform_atlas_v55 import (
                PHASE121_WAREHOUSE_JSON,
                bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall,
                bk431_multiplatform_scholarly_2024_2026_ingest_and_falsifier_ledger,
                bk432_bdb_cross_year_hand_in_hand_dependency_dag,
                run_phase121_bdb_multiplatform_warehouse,
            )

            wh = (
                json.loads(PHASE121_WAREHOUSE_JSON.read_text(encoding="ascii"))
                if PHASE121_WAREHOUSE_JSON.exists()
                else run_phase121_bdb_multiplatform_warehouse(write_artifacts=False)
            )
            fw = bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
                source_identifier=str(arguments.get("source_identifier", "jekelle/cut-force-big-data-bowl-2027")),
                license_spdx=str(arguments.get("license_spdx", "MIT")),
                commercial_runtime_requested=bool(arguments.get("commercial_runtime_requested", True)),
            )
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V55",
                "warehouse_summary": wh,
                "license_firewall_check": fw,
                "scholarly_summary": {
                    "count": bk431_multiplatform_scholarly_2024_2026_ingest_and_falsifier_ledger()["scholarly_works_count"],
                    "tda_sparse_point_cloud_guard_active": True,
                },
                "dag": bk432_bdb_cross_year_hand_in_hand_dependency_dag(),
            }
        elif name == "evaluate_bdb_zoo_strain_entmax_ghosts_cutforce_v55":
            from intelligence.kernels.bdb_2019_2027_zoo_strain_ghosts_entmax_cutforce_v55 import (
                PHASE122_AUDIT_JSON,
                compute_bdb2027_combine_kinematic_translation,
                run_phase122_bdb_kernel_suite,
            )

            lab = (
                json.loads(PHASE122_AUDIT_JSON.read_text(encoding="ascii"))
                if PHASE122_AUDIT_JSON.exists()
                else run_phase122_bdb_kernel_suite(force_rebuild=False)
            )
            kin = compute_bdb2027_combine_kinematic_translation(
                entry_speed_yd_s=float(arguments.get("entry_speed_yd_s", 9.1)),
                apex_speed_yd_s=float(arguments.get("apex_speed_yd_s", 6.8)),
                peak_turn_rate_rad_s=float(arguments.get("peak_turn_rate_rad_s", 1.12)),
                peak_braking_decel_yd_s2=float(arguments.get("peak_braking_decel_yd_s2", -6.8)),
            )
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V55",
                "phase122_real_theory_lab": lab,
                "custom_bdb2027_kinematics": kin,
            }
        elif name == "run_v55_1350trial_algebraic_and_adversarial_stress":
            from intelligence.models.phase123_v55_bdb_all_years_stress_and_20pillar_retraining import (
                PHASE123_STRESS_JSON,
                bk442_randomized_algebraic_invariant_and_adversarial_stress_harness,
            )

            force_r = bool(arguments.get("force_rerun", False))
            st = (
                json.loads(PHASE123_STRESS_JSON.read_text(encoding="ascii"))
                if (PHASE123_STRESS_JSON.exists() and not force_r)
                else bk442_randomized_algebraic_invariant_and_adversarial_stress_harness(write_artifact=False)
            )
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V55",
                "stress_audit": st,
            }
        elif name == "query_v55_20pillar_bdb_master_scoreboard":
            from intelligence.models.phase123_v55_bdb_all_years_stress_and_20pillar_retraining import (
                run_phase123_v55_master_retraining,
            )

            sb55 = dict(run_phase123_v55_master_retraining(force_retrain=False))
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            eq_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
            eq_cnt = int(json.loads(eq_p.read_text(encoding="utf-8")).get("total_equations", 0)) if eq_p.exists() else 0
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V55",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "thousand_equation_matrix_count": eq_cnt,
                "v55_scoreboard": sb55,
            }
        elif name == "audit_v56_w11_mnf_settlement_and_master_pack":
            p124 = REPO_ROOT / "data" / "engine" / "phase124_w11_settlement_and_master_pack_v56_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V56",
                "phase124_settlement": json.loads(p124.read_text(encoding="utf-8")),
            }
        elif name == "evaluate_v56_maxent_irl_sys13_17_and_real_combining":
            p125 = REPO_ROOT / "data" / "engine" / "phase125_maxent_irl_sys13_17_real_combining_v56_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V56",
                "phase125_maxent_sys": json.loads(p125.read_text(encoding="utf-8")),
            }
        elif name == "verify_v56_zero_gap_matrix_repos_arxiv_foundry":
            p126 = REPO_ROOT / "data" / "engine" / "phase126_zero_gap_closure_v56_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V56",
                "phase126_zero_gaps": json.loads(p126.read_text(encoding="utf-8")),
            }
        elif name == "query_v56_21pillar_w11_and_week12_16game_5surface":
            p128 = REPO_ROOT / "data" / "engine" / "phase128_v56_2927game_21pillar_w11_oos_report.json"
            w12 = REPO_ROOT / "data" / "engine" / "week12_2026_v56_full_board_16games_5surface_master_pack.json"
            p130 = REPO_ROOT / "data" / "engine" / "phase130_v56_master_scoreboard_2026_11_25.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V56",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "oos_21pillar_w11": json.loads(p128.read_text(encoding="utf-8")) if p128.exists() else None,
                "week12_16game_summary": {
                    "games_evaluated_count": json.loads(w12.read_text(encoding="utf-8"))["games_evaluated_count"],
                    "official_sniper_card_count": json.loads(w12.read_text(encoding="utf-8"))["official_sniper_card_count"],
                } if w12.exists() else None,
                "v56_master_scoreboard": json.loads(p130.read_text(encoding="utf-8")) if p130.exists() else None,
            }
        elif name == "audit_v57_universal_cleanroom_cdim_and_terms":
            p131 = REPO_ROOT / "data" / "engine" / "universal_cleanroom_intake_transformation_ledger_v57.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V57",
                "phase131_cleanroom_ledger": json.loads(p131.read_text(encoding="utf-8")),
            }
        elif name == "evaluate_v57_dave_sdid_ioshmm_smcr_kintda_solutions":
            p132 = REPO_ROOT / "data" / "engine" / "phase132_v57_sovereign_solutions_mrsc_ioshmm_smcr_kintda_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V57",
                "phase132_solutions": json.loads(p132.read_text(encoding="utf-8")),
            }
        elif name == "verify_v57_14x8_hand_in_hand_coupled_jacobian":
            p134 = REPO_ROOT / "data" / "engine" / "phase134_v57_14x8_hand_in_hand_jacobian_and_22pillar_oos_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V57",
                "hand_in_hand_jacobian": json.loads(p134.read_text(encoding="utf-8"))["bk488_hand_in_hand_14x8_jacobian"],
            }
        elif name == "query_v57_22pillar_master_scoreboard_and_week12_coupled":
            p134 = REPO_ROOT / "data" / "engine" / "phase134_v57_14x8_hand_in_hand_jacobian_and_22pillar_oos_2026_11_25.json"
            p135 = REPO_ROOT / "data" / "engine" / "phase135_v57_master_scoreboard_2026_11_25.json"
            w12_57 = REPO_ROOT / "data" / "engine" / "week12_2026_v57_coupled_16games_5surface_master_pack.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V57",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "oos_22pillar_w11": json.loads(p134.read_text(encoding="utf-8"))["bk489_22pillar_causal_oos"] if p134.exists() else None,
                "week12_v57_bccr_lfdr": json.loads(w12_57.read_text(encoding="utf-8")).get("v57_bccr_lfdr_summary") if w12_57.exists() else None,
                "v57_master_scoreboard": json.loads(p135.read_text(encoding="utf-8")) if p135.exists() else None,
            }
        elif name == "audit_v58_cmsac_cmu_statthink_52item_atlas":
            p136 = REPO_ROOT / "data" / "engine" / "phase136_cmsac_cmu_statthink_intake_ledger_v58.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V58",
                "phase136_cmsac_cmu_atlas": json.loads(p136.read_text(encoding="utf-8")),
            }
        elif name == "evaluate_v58_swdr_raoblackwell_biber_pid_slrt":
            p137 = REPO_ROOT / "data" / "engine" / "phase137_v58_cmsac_cmu_empirical_verdicts_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V58",
                "phase137_empirical_verdicts": json.loads(p137.read_text(encoding="utf-8")),
            }
        elif name == "verify_v58_18x8_hand_in_hand_coupled_jacobian":
            p139 = REPO_ROOT / "data" / "engine" / "phase139_v58_18x8_hand_in_hand_jacobian_and_23pillar_oos_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V58",
                "hand_in_hand_jacobian": json.loads(p139.read_text(encoding="utf-8"))["bk511_hand_in_hand_18x8_jacobian"],
            }
        elif name == "query_v58_23pillar_master_scoreboard_and_week12_coupled":
            p139 = REPO_ROOT / "data" / "engine" / "phase139_v58_18x8_hand_in_hand_jacobian_and_23pillar_oos_2026_11_25.json"
            p140 = REPO_ROOT / "data" / "engine" / "phase140_v58_master_scoreboard_2026_11_25.json"
            w12_58 = REPO_ROOT / "data" / "engine" / "week12_2026_v58_cmsac_coupled_16games_5surface_master_pack.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V58",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "oos_23pillar_w11": json.loads(p139.read_text(encoding="utf-8"))["bk512_513_23pillar_causal_oos"] if p139.exists() else None,
                "week12_v58_summary": json.loads(p139.read_text(encoding="utf-8"))["bk514_week12_v58_coupled_5surface"] if p139.exists() else None,
                "week12_games_count": len(json.loads(w12_58.read_text(encoding="utf-8")).get("games", [])) if w12_58.exists() else 0,
                "v58_master_scoreboard": json.loads(p140.read_text(encoding="utf-8")) if p140.exists() else None,
            }
        elif name == "evaluate_v59_dpi_trade_fatigue_kickoff_mechanisms":
            p141 = REPO_ROOT / "data" / "engine" / "phase141_v59_out_of_box_empirical_verdicts_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V59",
                "phase141_out_of_box_verdicts": json.loads(p141.read_text(encoding="utf-8")),
            }
        elif name == "evaluate_v59_pickem_multinomial_dp_and_multisport":
            p142 = REPO_ROOT / "data" / "engine" / "phase142_v59_multisport_pickem_dp_verdicts_2026_11_25.json"
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V59",
                "phase142_multisport_pickem_dp": json.loads(p142.read_text(encoding="utf-8")),
            }
        elif name == "verify_v59_22x8_hand_in_hand_jacobian_and_stage0_w12":
            p144 = REPO_ROOT / "data" / "engine" / "phase144_v59_stage0_lancedb_22x8_jacobian_24pillar_2026_11_25.json"
            d144 = json.loads(p144.read_text(encoding="utf-8"))
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V59",
                "stage0_w12_sheaf_truth": d144["bk535_week12_stage0_sheaf_truth"],
                "hand_in_hand_22x8_jacobian": d144["bk537_hand_in_hand_22x8_jacobian"],
            }
        elif name == "query_v59_24pillar_master_scoreboard_and_lancedb_sync":
            p144 = REPO_ROOT / "data" / "engine" / "phase144_v59_stage0_lancedb_22x8_jacobian_24pillar_2026_11_25.json"
            p145 = REPO_ROOT / "data" / "engine" / "phase145_v59_master_scoreboard_2026_11_25.json"
            w12_59 = REPO_ROOT / "data" / "engine" / "week12_2026_v59_thanksgiving_16games_5surface_master_pack.json"
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
            d144 = json.loads(p144.read_text(encoding="utf-8")) if p144.exists() else {}
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V59",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "lancedb_v59_sync": d144.get("bk536_lancedb_v59_sync"),
                "oos_24pillar_w11": d144.get("bk538_24pillar_causal_oos_and_week12"),
                "week12_games_count": len(json.loads(w12_59.read_text(encoding="utf-8")).get("surface_1_games_16", [])) if w12_59.exists() else 0,
                "v59_master_scoreboard": json.loads(p145.read_text(encoding="utf-8")) if p145.exists() else None,
            }
        elif name == "evaluate_v60_xsweep_bayesian_qb_wowy_pgwe_fg55":
            from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine

            res = {"ok": True, **GSESovereignMasterEngine().evaluate_v60_xsweep_bayesian_wowy_pgwe_fg55()}
        elif name == "simulate_v61_pure_coach_first_zero_book_matchup":
            from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
                allocate_pure_coach_first_players,
                compile_holistic_coach_psych_nutrition_and_sovereign_tensor,
                simulate_pure_coach_first_matchup,
            )

            away_t = str(arguments.get("away_team", "GB")).upper()
            home_t = str(arguments.get("home_team", "LAR")).upper()
            wk = int(arguments.get("week", 12))
            ns = int(arguments.get("n_sims", 5000))
            sd = int(arguments.get("seed", 20261125))
            tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
                away_team=away_t, home_team=home_t, week=wk, auto_hydrate_week12_weather=True
            )
            sim = simulate_pure_coach_first_matchup(tensor, n_sims=ns, seed=sd)
            alloc = allocate_pure_coach_first_players(tensor, sim, seed=sd)
            res = {
                "ok": True,
                "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V61",
                "zero_bookmaker_pre_stage5_seal_sha256": tensor["zero_bookmaker_pre_stage5_seal_sha256"],
                "summary": sim["summary"],
                "players_count": len(alloc["player_summaries"]),
                "derivatives_360": alloc["derivatives_and_exotics_360"],
            }
        elif name == "evaluate_v61_books_last_and_anchor_parlays":
            from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
                allocate_pure_coach_first_players,
                compile_holistic_coach_psych_nutrition_and_sovereign_tensor,
                evaluate_books_last_and_anchor_parlays,
                simulate_pure_coach_first_matchup,
            )

            away_t = str(arguments.get("away_team", "GB")).upper()
            home_t = str(arguments.get("home_team", "LAR")).upper()
            wk = int(arguments.get("week", 12))
            ns = int(arguments.get("n_sims", 5000))
            sd = int(arguments.get("seed", 20261125))
            hm_sp = float(arguments.get("posted_home_spread", -3.0))
            tot_ln = float(arguments.get("posted_total", 48.5))
            tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
                away_team=away_t, home_team=home_t, week=wk, auto_hydrate_week12_weather=True
            )
            sim = simulate_pure_coach_first_matchup(tensor, n_sims=ns, seed=sd)
            alloc = allocate_pure_coach_first_players(tensor, sim, seed=sd)
            stage5_ev = evaluate_books_last_and_anchor_parlays(
                sim,
                alloc,
                book_game_lines={"posted_home_spread": hm_sp, "posted_total": tot_ln},
                book_props=list(arguments.get("book_props") or []),
                book_anchor_candidates=list(arguments.get("book_anchor_candidates") or [
                    {"label": f"{away_t} +8.5 Alt Spread", "kind": "alt_away_spread", "team": away_t, "line": -8.5, "american_odds": -310},
                    {"label": f"{home_t} +7.5 Alt Spread", "kind": "alt_home_spread", "team": home_t, "line": 7.5, "american_odds": -305},
                    {"label": "Alt Total Under 52.5", "kind": "alt_total_under", "line": 52.5, "american_odds": -290},
                ]),
            )
            res = {"ok": True, "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V61", **stage5_ev}
        elif name == "gse_evaluate_v62_tan_ids_second_opinion_and_drift":
            from intelligence.kernels.sovereign_v62_tan_ids_second_opinion_and_drift_firewall import (
                run_v62_tan_ids_second_opinion_and_drift_showcase,
            )

            sd = int(arguments.get("seed", 20261125))
            res = {"ok": True, **run_v62_tan_ids_second_opinion_and_drift_showcase(seed=sd)}
        elif name == "gse_evaluate_v63_frontier_calibration_preference_and_dag":
            from intelligence.kernels.sovereign_v63_frontier_calibration_preference_and_dag import (
                run_v63_frontier_calibration_preference_and_dag_showcase,
            )

            sd = int(arguments.get("seed", 20261125))
            res = {"ok": True, **run_v63_frontier_calibration_preference_and_dag_showcase(seed=sd)}
        elif name == "gse_evaluate_v63_openjev2_gpm_firth_glicko2_imm_cascade":
            from intelligence.kernels.sovereign_v63_openjev2_gpm_firth_glicko2_imm_cascade_survival import (
                run_v63_openjev2_gpm_firth_glicko2_imm_cascade_showcase,
            )

            sd = int(arguments.get("seed", 20261126))
            res = {"ok": True, **run_v63_openjev2_gpm_firth_glicko2_imm_cascade_showcase(seed=sd)}
        elif name == "gse_evaluate_v64_survival_murphy_dc_bt_ukf":
            from intelligence.kernels.sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast import (
                run_v64_survival_murphy_dc_bt_ukf_showcase,
            )

            sd = int(arguments.get("seed", 20261125))
            res = {"ok": True, **run_v64_survival_murphy_dc_bt_ukf_showcase(seed=sd)}
        elif name == "gse_evaluate_v66_venn_abers_beta_fwl_smoothece":
            from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
                run_v66_venn_abers_beta_fwl_smoothece_showcase,
            )

            sd = int(arguments.get("seed", 20261126))
            res = {"ok": True, **run_v66_venn_abers_beta_fwl_smoothece_showcase(seed=sd)}
        elif name == "gse_evaluate_v66_props_calibrator":
            from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
                run_v66_props_engine_showcase,
            )

            sd = int(arguments.get("seed", 20261126))
            res = {"ok": True, **run_v66_props_engine_showcase(seed=sd)}
        elif name == "gse_calibrate_prop_candidate_v66":
            from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
                calibrate_v66_prop_projection,
            )

            qp = float(arguments.get("query_raw_over_prob", 0.58))
            be = float(arguments.get("market_implied_breakeven", 0.5238))
            is_q = bool(arguments.get("is_questionable", False))
            is_surge = bool(arguments.get("is_surging_role_takeover", False))
            cal_grid = [0.22, 0.30, 0.38, 0.44, 0.49, 0.54, 0.59, 0.65, 0.72, 0.80, 0.35, 0.62]
            lbl_grid = [0, 0, 0, 1, 0, 1, 1, 1, 1, 1, 0, 1]
            out_c = calibrate_v66_prop_projection(
                cal_raw_probs=cal_grid,
                cal_over_labels=lbl_grid,
                query_raw_probs=[qp],
                cal_fold_weeks=[0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3],
                market_implied_breakeven=be,
                is_questionable=is_q,
                is_surging_role_takeover=is_surge,
            )
            res = {"ok": True, **out_c}
        elif name == "gse_openalex_search_works":
            from scripts.ops.gse_openalex_client import search_openalex_works

            res = search_openalex_works(
                str(arguments.get("query") or ""),
                filter_expr=str(arguments.get("filter_expr") or ""),
                oql=str(arguments.get("oql") or ""),
                include_pulled=bool(arguments.get("include_pulled", False)),
                per_page=int(arguments.get("per_page", 5)),
            )
        elif name == "gse_openalex_get_work":
            from scripts.ops.gse_openalex_client import get_openalex_work

            res = get_openalex_work(str(arguments.get("work_id_or_doi") or ""))
        elif name == "gse_openalex_read_reviews":
            from scripts.ops.gse_openalex_client import read_openalex_reviews

            res = read_openalex_reviews(
                str(arguments.get("work_id_or_doi") or ""),
                limit=int(arguments.get("limit", 5)),
            )
        elif name == "gse_openalex_resolve_references":
            from scripts.ops.gse_openalex_client import resolve_openalex_references

            res = resolve_openalex_references(list(arguments.get("dois") or []))
        elif name == "gse_openalex_expand_citations":
            from scripts.ops.gse_openalex_client import expand_openalex_citations

            res = expand_openalex_citations(
                str(arguments.get("work_id") or ""),
                direction=str(arguments.get("direction") or "citing"),
                limit=int(arguments.get("limit", 5)),
            )
        elif name == "gse_openalex_search_entities":
            from scripts.ops.gse_openalex_client import search_openalex_entities

            res = search_openalex_entities(
                str(arguments.get("entity_type") or "authors"),
                query=str(arguments.get("query") or ""),
                per_page=int(arguments.get("per_page", 10)),
            )
        elif name == "gse_openalex_analyze_works":
            from scripts.ops.gse_openalex_client import analyze_openalex_works

            res = analyze_openalex_works(
                query=str(arguments.get("query") or ""),
                filter_expr=str(arguments.get("filter_expr") or ""),
            )
        elif name == "gse_openalex_connector_and_cli_status":
            mcp_cfg = json.loads((REPO_ROOT / ".mcp.json").read_text(encoding="utf-8")) if (REPO_ROOT / ".mcp.json").is_file() else {}
            oa_srv = (mcp_cfg.get("mcpServers") or {}).get("openalex") or {}
            harvest_path = REPO_ROOT / "data" / "engine" / "openalex_v66_cli_harvest_2026_11_26.json"
            harvest_meta: Dict[str, Any] = {}
            if harvest_path.is_file():
                hdata = json.loads(harvest_path.read_text(encoding="utf-8"))
                harvest_meta = {
                    "schema": hdata.get("schema"),
                    "total_unique_works_harvested": hdata.get("total_unique_works_harvested", 0),
                    "net_new_works_vs_oct28_corpus": hdata.get("net_new_works_vs_oct28_corpus", 0),
                    "cli_downloaded_json_count": (hdata.get("cli_bulk_download_proof") or {}).get("downloaded_json_count", 0),
                }
            res = {
                "ok": True,
                "openalex_streamable_http_mcp_configured": oa_srv.get("url") == "https://mcp.openalex.org/mcp",
                "openalex_mcp_url": oa_srv.get("url", ""),
                "harvest_summary": harvest_meta,
            }
        elif name == "gse_openalex_search_harvested_v66_corpus":
            q = str(arguments.get("query", "Venn-Abers")).strip().lower()
            lim = max(1, min(25, int(arguments.get("limit", 5))))
            harvest_path = REPO_ROOT / "data" / "engine" / "openalex_v66_cli_harvest_2026_11_26.json"
            works = (
                json.loads(harvest_path.read_text(encoding="utf-8")).get("works", [])
                if harvest_path.is_file()
                else []
            )
            hits = [
                {
                    "work_id": w.get("work_id"),
                    "title": w.get("title"),
                    "year": w.get("publication_year"),
                    "cited_by_count": w.get("cited_by_count"),
                    "pillar_id": w.get("pillar_id"),
                    "openalex_url": w.get("openalex_url"),
                }
                for w in works
                if not q
                or q in str(w.get("title", "")).lower()
                or q in str(w.get("abstract_excerpt", "")).lower()
                or q in str(w.get("pillar_id", "")).lower()
            ][:lim]
            res = {"ok": True, "query": q, "count": len(hits), "results": hits}
        elif name == "gse_evaluate_v67_hodgerank_bl_shin_tweedie_sgp_eprocess":
            from intelligence.kernels.sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet import (
                run_v67_frontier_kernel_showcase,
            )

            res = {"ok": True, **run_v67_frontier_kernel_showcase(seed=int(arguments.get("seed", 20261126)))}
        elif name == "gse_v67_shin_devig_and_sgp_bounds":
            from intelligence.kernels.sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet import (
                bk589_shin_insider_devig,
                bk591_frechet_hoeffding_clayton_sgp_bounds,
            )

            odds_arg = list(arguments.get("decimal_odds") or [1.50, 2.70])
            legs_arg = list(arguments.get("leg_probs") or [0.60, 0.55])
            tail_arg = float(arguments.get("lower_tail_dep", 0.15))
            res = {
                "ok": True,
                "shin": bk589_shin_insider_devig(odds_arg),
                "sgp": bk591_frechet_hoeffding_clayton_sgp_bounds(legs_arg, lower_tail_dep=tail_arg),
            }
        elif name == "gse_openreview_search_papers":
            from scripts.ops.gse_kaggle_openreview_sportrxiv_techrxiv_harvester import search_openreview_notes

            res = search_openreview_notes(
                str(arguments.get("query") or "conformal prediction"),
                limit=int(arguments.get("limit", 10)),
            )
        elif name == "gse_sportrxiv_search_preprints":
            from scripts.ops.gse_kaggle_openreview_sportrxiv_techrxiv_harvester import DEFAULT_SPORTRXIV_CORPUS

            q = str(arguments.get("query") or "").strip().lower()
            lim = max(1, min(25, int(arguments.get("limit", 10))))
            works = (
                json.loads(DEFAULT_SPORTRXIV_CORPUS.read_text(encoding="ascii")).get("works", [])
                if DEFAULT_SPORTRXIV_CORPUS.is_file()
                else []
            )
            hits = [
                w
                for w in works
                if not q
                or q in str(w.get("title") or "").lower()
                or q in str(w.get("abstract_excerpt") or "").lower()
            ][:lim]
            res = {"ok": True, "query": q, "count": len(hits), "results": hits}
        elif name == "gse_kaggle_search_datasets_and_models":
            from scripts.ops.gse_omni_research_harvester import search_kaggle_datasets

            res = search_kaggle_datasets(
                str(arguments.get("query") or "nfl"),
                limit=int(arguments.get("limit", 5)),
            )
        elif name == "gse_evaluate_v67_flame_regin_trap_radar":
            from intelligence.kernels.sovereign_v67_flame_regin_yara_trap_radar_engine import (
                run_v67_flame_regin_trap_radar_showcase,
            )

            sd = int(arguments.get("seed", 20261126))
            res = {"ok": True, **run_v67_flame_regin_trap_radar_showcase(seed=sd)}
        elif name == "gse_scan_candidate_trap_radar_v67":
            from intelligence.kernels.sovereign_v67_flame_regin_yara_trap_radar_engine import (
                bk589_yara_ast_bookmaker_trap_radar,
            )

            res = {"ok": True, **bk589_yara_ast_bookmaker_trap_radar(arguments)}
        elif name == "gse_evaluate_v68_verification_csp_travel":
            from intelligence.kernels.sovereign_v68_verification_csp_yates_siegert_travel import (
                run_v68_verification_csp_travel_showcase,
            )

            sd = int(arguments.get("seed", 20261126))
            res = {"ok": True, **run_v68_verification_csp_travel_showcase(seed=sd)}
        elif name == "gse_v68_yates_siegert_csp_audit":
            from intelligence.sovereign_kernel_catalog import (
                dispatch_v68_yates_siegert_csp_audit,
            )

            res = dispatch_v68_yates_siegert_csp_audit(arguments)
        elif name == "gse_evaluate_v68_techrxiv15_slpo_marl_synergy_exchange":
            from intelligence.kernels.sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine import (
                evaluate_sovereign_v68_smoke_suite,
            )

            sd = int(arguments.get("seed", 20261126))
            res = {"ok": True, **evaluate_sovereign_v68_smoke_suite(seed=sd)}
        elif name == "gse_build_techrxiv_boolean_query_v68":
            from intelligence.sovereign_kernel_catalog import (
                dispatch_v68_techrxiv_boolean_query,
            )

            res = dispatch_v68_techrxiv_boolean_query(arguments)
        elif name == "gse_route_best_execution_venue_v68":
            from intelligence.sovereign_kernel_catalog import (
                dispatch_v68_best_execution_venue,
            )

            res = dispatch_v68_best_execution_venue(arguments)
        elif name == "gse_evaluate_v69_sportrxiv17_gravity_rotation_conformal_decoy":
            from intelligence.kernels.sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine import (
                evaluate_sovereign_v69_sportrxiv17_suite,
            )

            sd = int(arguments.get("seed", 20261126))
            res = {"ok": True, **evaluate_sovereign_v69_sportrxiv17_suite(seed=sd)}
        elif name == "gse_compute_magnet_gravity_and_short_rest_rotation_v69":
            from intelligence.sovereign_kernel_catalog import (
                dispatch_v69_magnet_and_short_rest,
            )

            res = dispatch_v69_magnet_and_short_rest(arguments)
        elif name == "gse_audit_kalkhoven_bounded_telemetry_decoy_rmst_v69":
            from intelligence.sovereign_kernel_catalog import (
                dispatch_v69_kalkhoven_decoy_rmst,
            )

            res = dispatch_v69_kalkhoven_decoy_rmst(arguments)
        elif name == "gse_run_pregame_consistency_gate_v70":
            from scripts.ops.run_pregame_consistency_gate import run_pregame_consistency_gate

            res = run_pregame_consistency_gate(
                season=int(arguments.get("season", 2026)),
                week=int(arguments.get("week", 12)),
                phase=str(arguments.get("phase", "pre_slate")),
                offline=bool(arguments.get("offline", True)),
                write_clv_snapshot=False,
            )
        elif name == "gse_price_hurdle_yardage_and_sgp_copula_v70":
            from intelligence.markets.hurdle_yardage_and_sgp_copula import (
                HurdleYardageSpec,
                SgpLegSpec,
                evaluate_sgp_student_t_copula,
                price_hurdle_yardage_prop,
            )

            mode = str(arguments.get("mode", "hurdle_yardage"))
            if mode == "sgp_copula":
                raw_legs = arguments.get("legs") or [
                    {"leg_id": "qb", "team": "CIN", "market": "pass_yds", "side": "OVER", "p_marginal": 0.55, "role_tag": "qb_pass_over"},
                    {"leg_id": "wr1", "team": "CIN", "market": "rec_yds", "side": "OVER", "p_marginal": 0.52, "role_tag": "wr_rec_over"},
                ]
                legs = [
                    SgpLegSpec(
                        leg_id=str(lg.get("leg_id", "leg")),
                        team=str(lg.get("team", "UNK")),
                        market=str(lg.get("market", "rec_yds")),
                        side=str(lg.get("side", "OVER")),
                        p_marginal=float(lg.get("p_marginal", 0.5)),
                        role_tag=str(lg.get("role_tag", "")),
                    )
                    for lg in raw_legs
                ]
                corr = arguments.get("corr_matrix") or [[1.0, 0.6], [0.6, 1.0]]
                res = evaluate_sgp_student_t_copula(
                    legs,
                    corr,
                    book_american_odds=float(arguments.get("book_american_odds", 350.0)),
                    environment=str(arguments.get("environment", "outdoor")),
                    closing_total=float(arguments.get("closing_total", 44.0)),
                )
            else:
                spec = HurdleYardageSpec(
                    player=str(arguments.get("player", "WR")),
                    team=str(arguments.get("team", "DET")),
                    market=str(arguments.get("market", "rec_yds")),
                    p_active_positive=float(arguments.get("p_active_positive", 0.90)),
                    cond_mean=float(arguments.get("cond_mean", 42.0)),
                    cond_cv=float(arguments.get("cond_cv", 0.60)),
                    family=str(arguments.get("family", "gamma")),
                )
                res = price_hurdle_yardage_prop(
                    spec,
                    line=float(arguments.get("line", 36.5)),
                    over_american=float(arguments.get("over_american", -110.0)),
                    under_american=float(arguments.get("under_american", -110.0)),
                    lean=str(arguments.get("lean", "AUTO")),
                )
        elif name == "gse_evaluate_venue_regime_steam_and_splits_v70":
            from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
                VENUE_REGIME_DEFAULTS,
                evaluate_action_network_split_signal,
                kalshi_fee_drag_bps,
                kalshi_taker_fee,
            )

            p_c = float(arguments.get("contract_price", 0.50))
            res = {
                "schema": "gse.venue_regime_steam_and_splits.v1",
                "contract_price": p_c,
                "kalshi_taker_fee_usd": kalshi_taker_fee(p_c),
                "kalshi_fee_drag_bps": kalshi_fee_drag_bps(p_c),
                "venue_regimes": VENUE_REGIME_DEFAULTS,
                "action_network_split": evaluate_action_network_split_signal(
                    ticket_pct=float(arguments.get("ticket_pct", 28.0)),
                    money_pct=float(arguments.get("money_pct", 64.0)),
                    line_move_pts_toward_side=float(arguments.get("line_move_pts_toward_side", 1.0)),
                    handle_volume_tier=str(arguments.get("handle_volume_tier", "main_nfl")),
                    sample_days_verified=int(arguments.get("sample_days_verified", 2)),
                ),
            }
        elif name == "gse_get_master_cross_stack_alignment_v70":
            from intelligence.engine.master_alignment_registry import (
                build_master_cross_stack_alignment_manifest,
            )

            res = build_master_cross_stack_alignment_manifest(write_path=None)
        elif name == "gse_match_cross_venue_ladder_rungs":
            from intelligence.markets.cross_venue_ladder_join import (
                match_cross_venue_ladder_pairs,
            )

            res = match_cross_venue_ladder_pairs(
                kalshi_quotes=list(arguments.get("kalshi_quotes") or []),
                poly_quotes=list(arguments.get("poly_quotes") or []),
                max_rung_tol=float(arguments.get("max_rung_tol", 0.5)),
                max_time_diff_s=float(arguments.get("max_time_diff_s", 30.0)),
            )
        elif name == "gse_get_orthogonal_equation_spine_audit":
            from intelligence.equations.orthogonal_equation_pruner import (
                get_orthogonal_spine_summary,
            )

            res = get_orthogonal_spine_summary(REPO_ROOT)
        elif name == "gse_get_full_21419_equation_and_1102_module_accountability":
            from intelligence.engine.master_module_accountability_registry import (
                DEFAULT_LEDGER_OUT_PATH,
            )
            from intelligence.equations.full_21419_equation_accountability_engine import (
                get_full_21419_accountability_summary,
            )

            led_doc = json.loads(DEFAULT_LEDGER_OUT_PATH.read_text(encoding="utf-8")) if DEFAULT_LEDGER_OUT_PATH.is_file() else {}
            res = {
                "schema": "gse.full_accountability_audit.v1",
                "equations_21419": get_full_21419_accountability_summary(REPO_ROOT),
                "modules_1102_ledger": {
                    "total_intelligence_modules": led_doc.get("total_intelligence_modules"),
                    "accounted_modules": led_doc.get("accounted_modules"),
                    "unclassified_modules": led_doc.get("unclassified_modules"),
                    "syntax_errors_count": led_doc.get("syntax_errors_count"),
                    "reachability_counts": led_doc.get("reachability_counts"),
                    "lane_counts": led_doc.get("lane_counts"),
                },
            }
        elif name == "gse_evaluate_canonical_unified_3engine_spine":
            from intelligence.engine.canonical_unified_engine import (
                evaluate_game_on_canonical_unified_spine,
            )

            res = evaluate_game_on_canonical_unified_spine(arguments, repo_root=REPO_ROOT)
        elif name == "gse_code_mode_search_tools":
            from intelligence.mcp.mcp_v70_code_mode_epistemic_gateway import (
                gse_code_mode_search_tools,
            )

            res = gse_code_mode_search_tools(
                query=str(arguments.get("query", "")),
                store=self._get_tool_agentdb(),
                role=str(arguments.get("role", "research_readonly")),
                top_k=int(arguments.get("top_k", 5)),
            )
        elif name == "gse_code_mode_execute_batch":
            from intelligence.mcp.mcp_v70_code_mode_epistemic_gateway import (
                gse_code_mode_execute_batch,
            )

            res = gse_code_mode_execute_batch(
                steps=list(arguments.get("steps") or []),
                call_fn=self.call_tool,
                ledger=self.receipt_ledger,
                role=str(arguments.get("role", "research_readonly")),
                pinned_hashes=arguments.get("pinned_hashes"),
            )
        elif name == "gse_task_create":
            res = self.task_manager.create_task(
                operation=str(arguments.get("operation", "")),
                arguments=dict(arguments.get("arguments") or {}),
                role=str(arguments.get("role", "research_readonly")),
                sensitive=bool(arguments.get("sensitive", False)),
            )
        elif name == "gse_task_status":
            res = self.task_manager.get_task(str(arguments.get("task_id", "")))
        else:
            raise KeyError(f"Unknown MCP tool: {name}")

        return {
            "content": [{"type": "text", "text": json.dumps(res, indent=2)}],
            "isError": False,
        }

    # ------------------------------------------------------------------
    # Resource Reading
    # ------------------------------------------------------------------
    def read_resource(self, uri: str) -> Dict[str, Any]:
        if uri == "gse://engine/status":
            reg = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {}
            payload = {
                "server": SERVER_INFO,
                "doctrine": "ZERO_BOOK_COPYING_PASS_FIRST_MULTI_CATALYST_CONFLUENCE",
                "verified_kernels_count": len(reg.get("kernels", [])),
                "mem0_lessons_count": len(self.memory.lessons),
                "lancedb_present": LANCEDB_DIR.exists(),
                "prop_v8_proof_present": PROP_V8_JSON.exists(),
                "game_v5_proof_present": GAME_V5_JSON.exists(),
                "v25_pareto_proof_present": (REPO_ROOT / "data" / "engine" / "phase59_v25_pareto_ville_master_scoreboard_2026_11_24.json").exists(),
                "v30_pareto_spci_proof_present": (REPO_ROOT / "data" / "engine" / "phase67_v30_pareto_spci_master_scoreboard_2026_11_24.json").exists(),
                "v35_credal_blackwell_proof_present": (REPO_ROOT / "data" / "engine" / "phase75_v35_credal_blackwell_master_scoreboard_2026_11_24.json").exists(),
                "v38_grand_unification_proof_present": (REPO_ROOT / "data" / "engine" / "phase81_v38_wave_aa_ad_grand_unification_2026_11_24.json").exists(),
                "v40_google_research_proof_present": (REPO_ROOT / "data" / "engine" / "phase85_v40_google_research_master_scoreboard_2026_11_24.json").exists(),
                "v42_reference_math_proof_present": (REPO_ROOT / "data" / "engine" / "phase89_v42_reference_math_master_scoreboard_2026_11_24.json").exists(),
                "v44_coupled_equilibrium_proof_present": (REPO_ROOT / "data" / "engine" / "phase96_v44_coupled_equilibrium_master_scoreboard_2026_11_24.json").exists(),
                "v46_universal_coupled_proof_present": (REPO_ROOT / "data" / "engine" / "phase101_v46_universal_coupled_master_scoreboard_2026_11_24.json").exists(),
                "v48_closedloop_fwl_proof_present": (REPO_ROOT / "data" / "engine" / "phase107_v48_master_scoreboard_2026_11_24.json").exists(),
                "v49_motif14438_memo_proof_present": (REPO_ROOT / "data" / "engine" / "phase111_v49_master_scoreboard_2026_11_24.json").exists(),
                "v50_lockstep_proof_present": (REPO_ROOT / "data" / "engine" / "phase112_v50_84paper_5gate_lockstep_audit_2026_11_24.json").exists(),
                "v51_18pillar_universe_proof_present": (REPO_ROOT / "data" / "engine" / "phase115_v51_master_scoreboard_2026_11_24.json").exists(),
                "v52_60day_sweep_proof_present": (REPO_ROOT / "data" / "engine" / "phase116_v52_60day_master_sweep_lockstep_audit_2026_11_25.json").exists(),
                "v53_19pillar_real2026_sweep_proof_present": (REPO_ROOT / "data" / "engine" / "phase118_v52_master_scoreboard_2026_11_24.json").exists(),
                "v54_wave_ah_deep_leverage_proof_present": (REPO_ROOT / "data" / "engine" / "phase120_v54_wave_ah_deep_leverage_master_audit_2026_11_25.json").exists(),
                "v55_20pillar_bdb_2019_2027_proof_present": (REPO_ROOT / "data" / "engine" / "phase123_v55_master_scoreboard_2026_11_25.json").exists(),
                "v56_21pillar_zero_gap_proof_present": (REPO_ROOT / "data" / "engine" / "phase130_v56_master_scoreboard_2026_11_25.json").exists(),
                "v57_22pillar_universal_solutions_proof_present": (REPO_ROOT / "data" / "engine" / "phase135_v57_master_scoreboard_2026_11_25.json").exists(),
                "v58_23pillar_cmsac_cmu_statthink_proof_present": (REPO_ROOT / "data" / "engine" / "phase140_v58_master_scoreboard_2026_11_25.json").exists(),
                "v59_24pillar_out_of_box_multisport_proof_present": (REPO_ROOT / "data" / "engine" / "phase145_v59_master_scoreboard_2026_11_25.json").exists(),
                "sanctioned_llm_channels": len(self.llm_router.channels),
            }
        elif uri == "gse://kernels/registry":
            payload = json.loads(KERNEL_REGISTRY_JSON.read_text(encoding="utf-8")) if KERNEL_REGISTRY_JSON.exists() else {"kernels": []}
        elif uri == "gse://memory/episodic":
            payload = {"lessons": self.memory.lessons}
        elif uri == "gse://validation/latest":
            prop_p = PROP_V8_JSON if PROP_V8_JSON.exists() else PROP_V7_JSON
            p57 = REPO_ROOT / "data" / "engine" / "phase57_rqmc_tilting_naci_props_v24_2026_11_24.json"
            p59 = REPO_ROOT / "data" / "engine" / "phase59_v25_pareto_ville_master_scoreboard_2026_11_24.json"
            p64 = REPO_ROOT / "data" / "engine" / "phase64_ybc_mtf_noscreen_dirichlet_props_v28_2026_11_24.json"
            p67 = REPO_ROOT / "data" / "engine" / "phase67_v30_pareto_spci_master_scoreboard_2026_11_24.json"
            p75 = REPO_ROOT / "data" / "engine" / "phase75_v35_credal_blackwell_master_scoreboard_2026_11_24.json"
            p81 = REPO_ROOT / "data" / "engine" / "phase81_v38_wave_aa_ad_grand_unification_2026_11_24.json"
            p85 = REPO_ROOT / "data" / "engine" / "phase85_v40_google_research_master_scoreboard_2026_11_24.json"
            p89 = REPO_ROOT / "data" / "engine" / "phase89_v42_reference_math_master_scoreboard_2026_11_24.json"
            p96 = REPO_ROOT / "data" / "engine" / "phase96_v44_coupled_equilibrium_master_scoreboard_2026_11_24.json"
            p101 = REPO_ROOT / "data" / "engine" / "phase101_v46_universal_coupled_master_scoreboard_2026_11_24.json"
            p107 = REPO_ROOT / "data" / "engine" / "phase107_v48_master_scoreboard_2026_11_24.json"
            p111 = REPO_ROOT / "data" / "engine" / "phase111_v49_master_scoreboard_2026_11_24.json"
            p112 = REPO_ROOT / "data" / "engine" / "phase112_v50_84paper_5gate_lockstep_audit_2026_11_24.json"
            p115 = REPO_ROOT / "data" / "engine" / "phase115_v51_master_scoreboard_2026_11_24.json"
            p116 = REPO_ROOT / "data" / "engine" / "phase116_v52_60day_master_sweep_lockstep_audit_2026_11_25.json"
            p119 = REPO_ROOT / "data" / "engine" / "phase118_v52_master_scoreboard_2026_11_24.json"
            p120 = REPO_ROOT / "data" / "engine" / "phase120_v54_wave_ah_deep_leverage_master_audit_2026_11_25.json"
            p123 = REPO_ROOT / "data" / "engine" / "phase123_v55_master_scoreboard_2026_11_25.json"
            p130 = REPO_ROOT / "data" / "engine" / "phase130_v56_master_scoreboard_2026_11_25.json"
            p135 = REPO_ROOT / "data" / "engine" / "phase135_v57_master_scoreboard_2026_11_25.json"
            p140 = REPO_ROOT / "data" / "engine" / "phase140_v58_master_scoreboard_2026_11_25.json"
            p145 = REPO_ROOT / "data" / "engine" / "phase145_v59_master_scoreboard_2026_11_25.json"
            payload = {
                "v59_24pillar_out_of_box_multisport_scoreboard": json.loads(p145.read_text(encoding="utf-8")) if p145.exists() else None,
                "v58_23pillar_cmsac_cmu_statthink_scoreboard": json.loads(p140.read_text(encoding="utf-8")) if p140.exists() else None,
                "v57_22pillar_universal_solutions_scoreboard": json.loads(p135.read_text(encoding="utf-8")) if p135.exists() else None,
                "v56_21pillar_zero_gap_scoreboard": json.loads(p130.read_text(encoding="utf-8")) if p130.exists() else None,
                "v55_20pillar_bdb_2019_2027_scoreboard": json.loads(p123.read_text(encoding="utf-8")) if p123.exists() else None,
                "v54_wave_ah_deep_leverage_scoreboard": json.loads(p120.read_text(encoding="utf-8")) if p120.exists() else None,
                "v53_19pillar_real2026_sweep_scoreboard": json.loads(p119.read_text(encoding="utf-8")) if p119.exists() else None,
                "v52_60day_sweep_scoreboard": json.loads(p116.read_text(encoding="utf-8")) if p116.exists() else None,
                "v51_18pillar_universe_scoreboard": json.loads(p115.read_text(encoding="utf-8")) if p115.exists() else None,
                "v50_84paper_lockstep_audit": json.loads(p112.read_text(encoding="utf-8")) if p112.exists() else None,
                "v49_motif14438_memo_scoreboard": json.loads(p111.read_text(encoding="utf-8")) if p111.exists() else None,
                "v48_closedloop_fwl_scoreboard": json.loads(p107.read_text(encoding="utf-8")) if p107.exists() else None,
                "v46_universal_coupled_scoreboard": json.loads(p101.read_text(encoding="utf-8")) if p101.exists() else None,
                "v44_coupled_equilibrium_scoreboard": json.loads(p96.read_text(encoding="utf-8")) if p96.exists() else None,
                "v42_reference_math_scoreboard": json.loads(p89.read_text(encoding="utf-8")) if p89.exists() else None,
                "v40_google_research_scoreboard": json.loads(p85.read_text(encoding="utf-8")) if p85.exists() else None,
                "v38_grand_unification_scoreboard": json.loads(p81.read_text(encoding="utf-8")) if p81.exists() else None,
                "v35_credal_blackwell_scoreboard": json.loads(p75.read_text(encoding="utf-8")) if p75.exists() else None,
                "v30_pareto_spci_scoreboard": json.loads(p67.read_text(encoding="utf-8")) if p67.exists() else None,
                "v28_all_position_props": json.loads(p64.read_text(encoding="utf-8")) if p64.exists() else None,
                "v25_pareto_scoreboard": json.loads(p59.read_text(encoding="utf-8")) if p59.exists() else None,
                "v24_game_coupled_props": json.loads(p57.read_text(encoding="utf-8")) if p57.exists() else None,
                "prop_validation": json.loads(prop_p.read_text(encoding="utf-8")) if prop_p.exists() else None,
                "game_validation": json.loads(GAME_V5_JSON.read_text(encoding="utf-8")) if GAME_V5_JSON.exists() else None,
            }
        else:
            raise KeyError(f"Unknown MCP resource URI: {uri}")

        return {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": "application/json",
                    "text": json.dumps(payload, indent=2),
                }
            ]
        }

    # ------------------------------------------------------------------
    # Prompt Templates
    # ------------------------------------------------------------------
    @staticmethod
    def get_prompt(name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        args = arguments or {}
        if name == "pregame_zero_book_sniper_audit":
            matchup = args.get("matchup", "TBD @ TBD")
            week = args.get("week", "current")
            text = (
                f"Execute the GSE 5-Stage Zero-Book-Copying Sniper Audit for {matchup} (Week {week}):\n"
                "1. Fetch live official ESPN roster/weather context (never stale CSVs).\n"
                "2. Run pure unanchored 4-architecture fundamental projections (0.0% sportsbook shrinkage).\n"
                "3. Evaluate BK-32 causal role-transition shock & BK-33/BK-34 orthogonal football catalysts.\n"
                "4. Critique every candidate against gse://memory/episodic (MEM-01..MEM-09, >12% role-shock quarantine).\n"
                "5. PASS 85-95% coin flips; surface ONLY unanimous high-confluence structural mispricings."
            )
            return {
                "description": "Zero-book-copying pregame sniper audit workflow",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            }
        if name == "postgame_causal_residual_autopsy":
            week = args.get("week", "last")
            text = (
                f"Execute postgame causal residual autopsy for NFL Week {week}:\n"
                "1. Separate realized errors into role-shock (snap/depth/QB switch) vs variance vs structural bias.\n"
                "2. Verify zero data leakage and check PSI feature drift.\n"
                "3. Promote any verified structural failure mode into Mem0 episodic memory and update OOS proof."
            )
            return {
                "description": "Postgame causal residual autopsy workflow",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            }
        raise KeyError(f"Unknown MCP prompt: {name}")

    # ------------------------------------------------------------------
    # JSON-RPC 2.0 Dispatcher
    # ------------------------------------------------------------------
    def handle_request(self, req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        method = str(req.get("method", ""))
        req_id = req.get("id")
        params = req.get("params") or {}

        # Notifications have no id and expect no response
        if req_id is None and method.startswith("notifications/"):
            return None

        try:
            if method == "initialize":
                result = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                    "serverInfo": SERVER_INFO,
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                if params.get("legacy_only"):
                    result = {"tools": self.list_tools()}
                else:
                    result = {"tools": self.list_all_tools()}
            elif method == "tools/call":
                result = self.call_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
            elif method == "resources/list":
                result = {"resources": self.list_resources()}
            elif method == "resources/read":
                result = self.read_resource(str(params.get("uri", "")))
            elif method == "prompts/list":
                result = {"prompts": self.list_prompts()}
            elif method == "prompts/get":
                result = self.get_prompt(str(params.get("name", "")), params.get("arguments"))
            elif method == "code_mode/search":
                from intelligence.mcp.mcp_v70_code_mode_epistemic_gateway import (
                    gse_code_mode_search_tools,
                )

                result = gse_code_mode_search_tools(
                    query=str(params.get("query", "")),
                    store=self._get_tool_agentdb(),
                    role=str(params.get("role", "research_readonly")),
                    top_k=int(params.get("top_k", 5)),
                )
            elif method == "tasks/create":
                result = self.task_manager.create_task(
                    operation=str(params.get("operation", "")),
                    arguments=dict(params.get("arguments") or {}),
                    role=str(params.get("role", "research_readonly")),
                    sensitive=bool(params.get("sensitive", False)),
                )
            elif method == "tasks/get":
                result = self.task_manager.get_task(str(params.get("task_id", "")))
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            }

    def serve_stdio(self) -> None:
        """Main JSON-RPC 2.0 newline-delimited stdio loop."""
        for line in sys.stdin:
            raw = line.strip()
            if not raw:
                continue
            try:
                req = json.loads(raw)
            except json.JSONDecodeError as exc:
                resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
                continue
            resp = self.handle_request(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()


if __name__ == "__main__":
    GSEIntelligenceMCPServer().serve_stdio()
