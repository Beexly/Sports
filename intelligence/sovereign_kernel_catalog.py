#!/usr/bin/env python3
"""Declarative Sovereign Kernel & MCP Surface Catalog (V62..V67 + Trap-Radar).

Single declarative specification uniting kernel surface metadata, BK-ID ranges,
proof artifacts, and MCP tool dispatch specifications so readiness checks,
collision audits, and parity suites query one module rather than manually
synchronizing parallel definitions across the sovereign spine.

Pure 7-bit ASCII.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class CatalogToolSpec:
    """Metadata and dispatch specification for a cataloged MCP tool."""

    tool_name: str
    module_path: str
    callable_name: str
    description: str
    default_args: dict[str, Any]
    arg_mode: str = "seed_only"


@dataclass(frozen=True)
class KernelSurfaceSpec:
    """Declarative metadata for one Sovereign Engine surface release."""

    surface_id: str
    engine_tag: str
    bk_range: str
    declared_bk_ids: tuple[str, ...]
    kernel_count: int
    module_path: str
    showcase_callable: str
    proof_artifacts: tuple[str, ...]
    tools: tuple[CatalogToolSpec, ...]


def _bk_seq(prefix: str, start: int, end: int, suffix: str = "") -> tuple[str, ...]:
    return tuple(f"{prefix}{idx}{suffix}" for idx in range(start, end + 1))


def dispatch_v66_prop_candidate(arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch `gse_calibrate_prop_candidate_v66` cleanly with default calibration grid."""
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
    return {"ok": True, **out_c}


def dispatch_v67_shin_and_sgp_bounds(arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch `gse_v67_shin_devig_and_sgp_bounds` combining BK-589 and BK-591."""
    from intelligence.kernels.sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet import (
        bk589_shin_insider_devig,
        bk591_frechet_hoeffding_clayton_sgp_bounds,
    )

    odds_arg = list(arguments.get("decimal_odds") or [1.50, 2.70])
    legs_arg = list(arguments.get("leg_probs") or [0.60, 0.55])
    tail_arg = float(arguments.get("lower_tail_dep", 0.15))
    return {
        "ok": True,
        "shin": bk589_shin_insider_devig(odds_arg),
        "sgp": bk591_frechet_hoeffding_clayton_sgp_bounds(legs_arg, lower_tail_dep=tail_arg),
    }


def dispatch_v67_trap_radar_candidate(arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch `gse_scan_candidate_trap_radar_v67` directly against BK-589 YARA-AST Trap Radar."""
    from intelligence.kernels.sovereign_v67_flame_regin_yara_trap_radar_engine import (
        bk589_yara_ast_bookmaker_trap_radar,
    )

    return {"ok": True, **bk589_yara_ast_bookmaker_trap_radar(dict(arguments))}


def dispatch_v68_yates_siegert_csp_audit(arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch `gse_v68_yates_siegert_csp_audit` combining BK-593, BK-594, and BK-596."""
    from intelligence.kernels.sovereign_v68_verification_csp_yates_siegert_travel import (
        bk593_siegert_generalized_score_decomposition,
        bk594_yates_sanders_spiegelhalter_brier_audit,
        bk596_manokhin_conformal_seasonal_pools,
    )

    fc = list(arguments.get("forecasts") or [0.70, 0.30, 0.80, 0.20, 0.65, 0.35, 0.75, 0.25])
    yo = list(arguments.get("outcomes") or [1, 0, 1, 0, 1, 0, 1, 0])
    hist = list(arguments.get("history") or [20.0, 23.0, 21.0, 24.0, 22.0, 25.0, 21.5, 24.5])
    sp = int(arguments.get("season_period", 4))
    hz = int(arguments.get("horizon", 2))
    return {
        "ok": True,
        "bk593_siegert": bk593_siegert_generalized_score_decomposition(fc, yo),
        "bk594_yates_spiegelhalter": bk594_yates_sanders_spiegelhalter_brier_audit(fc, yo),
        "bk596_csp": bk596_manokhin_conformal_seasonal_pools(hist, season_period=sp, horizon=hz),
    }


def dispatch_v68_techrxiv_boolean_query(arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch `gse_build_techrxiv_boolean_query_v68` against Wave-3.5 harvester."""
    from scripts.ops.gse_kaggle_openreview_sportrxiv_techrxiv_harvester import (
        build_techrxiv_boolean_query,
    )

    return {
        "ok": True,
        **build_techrxiv_boolean_query(
            exact_phrases=list(arguments.get("exact_phrases") or []),
            any_terms=list(arguments.get("any_terms") or []),
            wildcard_tokens=list(arguments.get("wildcard_tokens") or []),
            authors=list(arguments.get("authors") or []),
            exclude_terms=list(arguments.get("exclude_terms") or []),
            bare_doi=str(arguments.get("bare_doi") or ""),
        ),
    }


def dispatch_v68_best_execution_venue(arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch `gse_route_best_execution_venue_v68` against BK-604."""
    from intelligence.kernels.sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine import (
        bk604_cftc_exchange_best_execution_and_uc_governed_kpis,
    )

    return {
        "ok": True,
        **bk604_cftc_exchange_best_execution_and_uc_governed_kpis(
            fair_win_prob=float(arguments.get("fair_win_prob", 0.56)),
            sportsbook_american_odds=int(arguments.get("sportsbook_american_odds", -110)),
            kalshi_yes_price_cents=arguments.get("kalshi_yes_price_cents"),
            novig_american_odds=arguments.get("novig_american_odds"),
            prophetx_american_odds=arguments.get("prophetx_american_odds"),
            is_live_in_game=bool(arguments.get("is_live_in_game", False)),
        ),
    }


def dispatch_v69_magnet_and_short_rest(arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch `gse_compute_magnet_gravity_and_short_rest_rotation_v69` combining BK-605 and BK-606."""
    from intelligence.kernels.sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine import (
        bk605_magnet_player_offball_gravity_and_spillover,
        bk606_short_rest_rotation_and_sequential_kickoff_gate,
    )

    dists = list(
        arguments.get("defender_distances_yards")
        or [[1.5, 2.2, 6.4], [4.7, 6.1, 7.5], [5.1, 6.7, 8.2]]
    )
    shares = arguments.get("base_target_shares")
    tier = str(arguments.get("validation_tier") or "convergent_verified")
    rest_d = float(arguments.get("rest_days", 4.0))
    sport_s = str(arguments.get("sport") or "NFL")
    return {
        "ok": True,
        "bk605_magnet_gravity": bk605_magnet_player_offball_gravity_and_spillover(
            dists, base_target_shares=shares, validation_tier=tier
        ),
        "bk606_short_rest_rotation": bk606_short_rest_rotation_and_sequential_kickoff_gate(
            rest_days=rest_d,
            sport=sport_s,
            claimed_rest_only_game_edge=float(arguments.get("claimed_rest_only_game_edge", 0.0)),
            unpriced_injury_or_qb_catalyst=bool(arguments.get("unpriced_injury_or_qb_catalyst", False)),
        ),
    }


def dispatch_v69_kalkhoven_decoy_rmst(arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch `gse_audit_kalkhoven_bounded_telemetry_decoy_rmst_v69` against BK-610."""
    from intelligence.kernels.sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine import (
        bk610_kalkhoven_bounded_telemetry_decoy_and_stsg_rmst,
    )

    return {
        "ok": True,
        **bk610_kalkhoven_bounded_telemetry_decoy_and_stsg_rmst(
            declared_active=bool(arguments.get("declared_active", True)),
            practice_participation_codes=list(arguments.get("practice_participation_codes") or ["LP", "LP", "FP"]),
            weekly_contact_loads=list(arguments.get("weekly_contact_loads") or [420.0, 460.0, 445.0, 610.0]),
            within_person_soreness_scores=list(arguments.get("within_person_soreness_scores") or [3.0, 3.2, 3.1, 5.4]),
            prior_speed_drop_pct=float(arguments.get("prior_speed_drop_pct", 0.0)),
        ),
    }


SOVEREIGN_KERNEL_CATALOG: tuple[KernelSurfaceSpec, ...] = (
    KernelSurfaceSpec(
        surface_id="v62_tan_ids",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V62",
        bk_range="BK-557..BK-562",
        declared_bk_ids=_bk_seq("BK-", 557, 562),
        kernel_count=6,
        module_path="intelligence.kernels.sovereign_v62_tan_ids_second_opinion_and_drift_firewall",
        showcase_callable="run_v62_tan_ids_second_opinion_and_drift_showcase",
        proof_artifacts=(),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v62_tan_ids_second_opinion_and_drift",
                module_path="intelligence.kernels.sovereign_v62_tan_ids_second_opinion_and_drift_firewall",
                callable_name="run_v62_tan_ids_second_opinion_and_drift_showcase",
                description="Evaluate Sovereign V62 TAN IDS, monotone recalibration, second-opinion gate & PSI drift.",
                default_args={"seed": 20261125},
                arg_mode="seed_only",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v63_frontier_dag",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V63",
        bk_range="BK-563..BK-570",
        declared_bk_ids=_bk_seq("BK-", 563, 570),
        kernel_count=8,
        module_path="intelligence.kernels.sovereign_v63_frontier_calibration_preference_and_dag",
        showcase_callable="run_v63_frontier_calibration_preference_and_dag_showcase",
        proof_artifacts=(),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v63_frontier_calibration_preference_and_dag",
                module_path="intelligence.kernels.sovereign_v63_frontier_calibration_preference_and_dag",
                callable_name="run_v63_frontier_calibration_preference_and_dag_showcase",
                description="Evaluate Sovereign V63 decision DAG, Crupi shrinkage, EVPI planner & Kalman HFA.",
                default_args={"seed": 20261125},
                arg_mode="seed_only",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v63_openjev2_gpm",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V64",
        bk_range="BK-571..BK-583",
        declared_bk_ids=_bk_seq("BK-", 571, 583),
        kernel_count=13,
        module_path="intelligence.kernels.sovereign_v63_openjev2_gpm_firth_glicko2_imm_cascade_survival",
        showcase_callable="run_v63_openjev2_gpm_firth_glicko2_imm_cascade_showcase",
        proof_artifacts=(),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v63_openjev2_gpm_firth_glicko2_imm_cascade",
                module_path="intelligence.kernels.sovereign_v63_openjev2_gpm_firth_glicko2_imm_cascade_survival",
                callable_name="run_v63_openjev2_gpm_firth_glicko2_imm_cascade_showcase",
                description="Evaluate OpenJEV 2.0 GPM, Firth BT, Glicko-2, IMM+NIS & causal Shapley suite.",
                default_args={"seed": 20261126},
                arg_mode="seed_only",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v64_survival_murphy",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V65",
        bk_range="BK-571..BK-578",
        declared_bk_ids=_bk_seq("BK-", 571, 578),
        kernel_count=8,
        module_path="intelligence.kernels.sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast",
        showcase_callable="run_v64_survival_murphy_dc_bt_ukf_showcase",
        proof_artifacts=(),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v64_survival_murphy_dc_bt_ukf",
                module_path="intelligence.kernels.sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast",
                callable_name="run_v64_survival_murphy_dc_bt_ukf_showcase",
                description="Evaluate V65 Murphy Brier decomposition, Dixon-Coles TD grid & UKF-IMM filter.",
                default_args={"seed": 20261125},
                arg_mode="seed_only",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v66_venn_abers",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V66",
        bk_range="BK-579..BK-586",
        declared_bk_ids=_bk_seq("BK-", 579, 586),
        kernel_count=8,
        module_path="intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming",
        showcase_callable="run_v66_venn_abers_beta_fwl_smoothece_showcase",
        proof_artifacts=("data/calibration/sovereign_v66_walkforward_oos_calibration_2026.json",),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v66_venn_abers_beta_fwl_smoothece",
                module_path="intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming",
                callable_name="run_v66_venn_abers_beta_fwl_smoothece_showcase",
                description="Evaluate V66 Cross-Venn-Abers, Beta calibration, FWL block-ridge & SmoothECE.",
                default_args={"seed": 20261126},
                arg_mode="seed_only",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v66_props",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V66_PROPS",
        bk_range="BK-579P..BK-586P",
        declared_bk_ids=_bk_seq("BK-", 579, 586, "P"),
        kernel_count=8,
        module_path="intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine",
        showcase_callable="run_v66_props_engine_showcase",
        proof_artifacts=("data/calibration/sovereign_v66_props_walkforward_oos_calibration_2026.json",),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v66_props_calibrator",
                module_path="intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine",
                callable_name="run_v66_props_engine_showcase",
                description="Evaluate V66-Props 4-Block FWL ridge, Venn-Abers & dynamic bivariate prop engine.",
                default_args={"seed": 20261126},
                arg_mode="seed_only",
            ),
            CatalogToolSpec(
                tool_name="gse_calibrate_prop_candidate_v66",
                module_path="intelligence.sovereign_kernel_catalog",
                callable_name="dispatch_v66_prop_candidate",
                description="Calibrate a single prop candidate with Venn-Abers + Beta + anti-regression gate.",
                default_args={"query_raw_over_prob": 0.58, "market_implied_breakeven": 0.5238},
                arg_mode="dict_passthrough",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v67_frontier",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V67_FRONTIER",
        bk_range="BK-587..BK-592",
        declared_bk_ids=_bk_seq("BK-", 587, 592),
        kernel_count=6,
        module_path="intelligence.kernels.sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet",
        showcase_callable="run_v67_frontier_kernel_showcase",
        proof_artifacts=(),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v67_hodgerank_bl_shin_tweedie_sgp_eprocess",
                module_path="intelligence.kernels.sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet",
                callable_name="run_v67_frontier_kernel_showcase",
                description="Evaluate V67 HodgeRank, Black-Litterman, Shin, Tweedie, SGP copula & GROW e-process.",
                default_args={"seed": 20261126},
                arg_mode="seed_only",
            ),
            CatalogToolSpec(
                tool_name="gse_v67_shin_devig_and_sgp_bounds",
                module_path="intelligence.sovereign_kernel_catalog",
                callable_name="dispatch_v67_shin_and_sgp_bounds",
                description="Compute BK-589 Shin de-vig & BK-591 Frechet-Hoeffding Clayton SGP bounds.",
                default_args={"decimal_odds": [1.50, 2.70], "leg_probs": [0.60, 0.55], "lower_tail_dep": 0.15},
                arg_mode="dict_passthrough",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v67_trap_radar",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V67",
        bk_range="BK-587..BK-592",
        declared_bk_ids=_bk_seq("BK-", 587, 592),
        kernel_count=6,
        module_path="intelligence.kernels.sovereign_v67_flame_regin_yara_trap_radar_engine",
        showcase_callable="run_v67_flame_regin_trap_radar_showcase",
        proof_artifacts=(
            "docs/data-sources/research/2026-11-26/sovereign_v67_26url_disambiguation_and_quarantine_2026_11_26.json",
        ),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v67_flame_regin_trap_radar",
                module_path="intelligence.kernels.sovereign_v67_flame_regin_yara_trap_radar_engine",
                callable_name="run_v67_flame_regin_trap_radar_showcase",
                description="Evaluate V67 FLAME Cholesky, FLA Gated Delta-Rule, YARA Trap Radar & Regin TreeNav.",
                default_args={"seed": 20261126},
                arg_mode="seed_only",
            ),
            CatalogToolSpec(
                tool_name="gse_scan_candidate_trap_radar_v67",
                module_path="intelligence.sovereign_kernel_catalog",
                callable_name="dispatch_v67_trap_radar_candidate",
                description="Run BK-589 YARA-AST bookmaker trap radar over a candidate dict.",
                default_args={},
                arg_mode="dict_passthrough",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v68_verification_csp_travel",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V68",
        bk_range="BK-593..BK-598",
        declared_bk_ids=_bk_seq("BK-", 593, 598),
        kernel_count=6,
        module_path="intelligence.kernels.sovereign_v68_verification_csp_yates_siegert_travel",
        showcase_callable="run_v68_verification_csp_travel_showcase",
        proof_artifacts=(
            "docs/arxiv-program/research/2026-11-26/FORECAST-VERIFICATION-CSP-SPORTRX1087-AND-ARMSTRONG-SYNTHESIS-2026-11-26.md",
        ),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v68_verification_csp_travel",
                module_path="intelligence.kernels.sovereign_v68_verification_csp_yates_siegert_travel",
                callable_name="run_v68_verification_csp_travel_showcase",
                description="Evaluate V68 Siegert, Yates/Spiegelhalter, Merkle-Flores, Manokhin CSP, SportRxiv.1087 & Wilks/Armstrong.",
                default_args={"seed": 20261126},
                arg_mode="seed_only",
            ),
            CatalogToolSpec(
                tool_name="gse_v68_yates_siegert_csp_audit",
                module_path="intelligence.sovereign_kernel_catalog",
                callable_name="dispatch_v68_yates_siegert_csp_audit",
                description="Run BK-593 Siegert, BK-594 Yates/Spiegelhalter & BK-596 CSP on caller series.",
                default_args={},
                arg_mode="dict_passthrough",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v68_techrxiv15_slpo_exchange",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V68",
        bk_range="BK-599..BK-604",
        declared_bk_ids=_bk_seq("BK-", 599, 604),
        kernel_count=6,
        module_path="intelligence.kernels.sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine",
        showcase_callable="evaluate_sovereign_v68_smoke_suite",
        proof_artifacts=(
            "docs/arxiv-program/research/2026-11-26/WAVE3_MULTI_PLATFORM_CORPUS_INDEX_2026_11_26.json",
            "docs/engine/research/2026-11-26/SOVEREIGN-V68-TECHRXIV15-OPENREVIEW8-STAGE5-GREEN-AND-EXCHANGE-ROUTER-2026-11-26.md",
        ),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v68_techrxiv15_slpo_marl_synergy_exchange",
                module_path="intelligence.kernels.sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine",
                callable_name="evaluate_sovereign_v68_smoke_suite",
                description="Evaluate V68 Pinsker Vig Floor, SLPO Calibrator, COMA MARL, NMF Synergy, Purged OOF & CFTC Exchange Router (BK-599..BK-604).",
                default_args={"seed": 20261126},
                arg_mode="seed_only",
            ),
            CatalogToolSpec(
                tool_name="gse_build_techrxiv_boolean_query_v68",
                module_path="intelligence.sovereign_kernel_catalog",
                callable_name="dispatch_v68_techrxiv_boolean_query",
                description="Build compliant IEEE/TechRxiv exact-phrase, wildcard, bare-DOI & Boolean query with PDA-NFL collision guard.",
                default_args={"any_terms": ["NFL", "calibration"]},
                arg_mode="dict_passthrough",
            ),
            CatalogToolSpec(
                tool_name="gse_route_best_execution_venue_v68",
                module_path="intelligence.sovereign_kernel_catalog",
                callable_name="dispatch_v68_best_execution_venue",
                description="Route best execution across Sportsbook, Kalshi, Novig ($0 pregame), and ProphetX via BK-604.",
                default_args={"fair_win_prob": 0.56, "sportsbook_american_odds": -110, "novig_american_odds": -102},
                arg_mode="dict_passthrough",
            ),
        ),
    ),
    KernelSurfaceSpec(
        surface_id="v69_sportrxiv17_gravity_rotation_decoy",
        engine_tag="GSE_SOVEREIGN_MASTER_ENGINE_V69",
        bk_range="BK-605..BK-612",
        declared_bk_ids=_bk_seq("BK-", 605, 612),
        kernel_count=8,
        module_path="intelligence.kernels.sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine",
        showcase_callable="evaluate_sovereign_v69_sportrxiv17_suite",
        proof_artifacts=(
            "docs/arxiv-program/research/2026-11-26/SPORTRXIV_17_TARGET_PREPRINTS_RESOLVED_2026_11_26.json",
            "docs/engine/research/2026-11-26/SOVEREIGN-V69-SPORTRXIV17-MAGNET-GRAVITY-ROTATION-CONFORMAL-AND-DECOY-RMST-2026-11-26.md",
        ),
        tools=(
            CatalogToolSpec(
                tool_name="gse_evaluate_v69_sportrxiv17_gravity_rotation_conformal_decoy",
                module_path="intelligence.kernels.sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine",
                callable_name="evaluate_sovereign_v69_sportrxiv17_suite",
                description="Evaluate Sovereign V69 SportRxiv-17 Magnet Gravity, Short-Rest Rotation, Mondrian Conformal Translation, Wellock Continuity Gate, MCIM Burst & Decoy RMST (BK-605..BK-610).",
                default_args={"seed": 20261126},
                arg_mode="seed_only",
            ),
            CatalogToolSpec(
                tool_name="gse_compute_magnet_gravity_and_short_rest_rotation_v69",
                module_path="intelligence.sovereign_kernel_catalog",
                callable_name="dispatch_v69_magnet_and_short_rest",
                description="Compute BK-605 LOO compactness off-ball gravity spillover & BK-606 short-rest 29.2% rotation surge.",
                default_args={"rest_days": 4.0, "sport": "NFL"},
                arg_mode="dict_passthrough",
            ),
            CatalogToolSpec(
                tool_name="gse_audit_kalkhoven_bounded_telemetry_decoy_rmst_v69",
                module_path="intelligence.sovereign_kernel_catalog",
                callable_name="dispatch_v69_kalkhoven_decoy_rmst",
                description="Audit BK-610 non-clinical structural tissue capacity vs active status & 4-quarter RMST snap retention.",
                default_args={"declared_active": True},
                arg_mode="dict_passthrough",
            ),
        ),
    ),
)


_TOOL_INDEX: dict[str, CatalogToolSpec] = {
    t.tool_name: t
    for surface in SOVEREIGN_KERNEL_CATALOG
    for t in surface.tools
}


def list_catalog_surfaces() -> list[dict[str, Any]]:
    """Return serializable surface summaries across the catalog."""
    return [
        {
            "surface_id": s.surface_id,
            "engine_tag": s.engine_tag,
            "bk_range": s.bk_range,
            "declared_bk_ids": list(s.declared_bk_ids),
            "kernel_count": s.kernel_count,
            "module_path": s.module_path,
            "showcase_callable": s.showcase_callable,
            "tool_names": [t.tool_name for t in s.tools],
        }
        for s in SOVEREIGN_KERNEL_CATALOG
    ]


def list_catalog_mcp_tools() -> list[dict[str, Any]]:
    """Return MCP-compatible tool descriptors for all cataloged sovereign tools."""
    return [
        {
            "name": t.tool_name,
            "description": t.description,
            "module_path": t.module_path,
            "callable_name": t.callable_name,
        }
        for surface in SOVEREIGN_KERNEL_CATALOG
        for t in surface.tools
    ]


def dispatch_catalog_tool(tool_name: str, arguments: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Import and invoke a cataloged tool deterministically; raise KeyError if unknown."""
    spec = _TOOL_INDEX.get(tool_name)
    if spec is None:
        raise KeyError(f"Unknown catalog tool: {tool_name}")
    mod = importlib.import_module(spec.module_path)
    fn = getattr(mod, spec.callable_name)
    args = dict(arguments or {})
    if spec.arg_mode == "seed_only":
        seed = int(args.get("seed", spec.default_args.get("seed", 20261126)))
        out = fn(seed=seed)
        return {"ok": True, **out} if isinstance(out, Mapping) and "ok" not in out else dict(out)
    out = fn(args)
    return {"ok": True, **out} if isinstance(out, Mapping) and "ok" not in out else dict(out)


def detect_bk_id_collisions() -> dict[str, list[str]]:
    """Return mapping of declared BK IDs that appear on > 1 parallel surface."""
    owners: dict[str, list[str]] = {}
    for surface in SOVEREIGN_KERNEL_CATALOG:
        for bk in surface.declared_bk_ids:
            owners.setdefault(bk, []).append(surface.surface_id)
    return {bk: surfs for bk, surfs in owners.items() if len(surfs) > 1}


def build_catalog_readiness_snapshot(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Build declarative readiness inventory replacing manual multi-method boilerplate."""
    root = Path(repo_root)
    surfaces_status: dict[str, dict[str, Any]] = {}
    total_artifacts = 0
    present_artifacts = 0
    for surface in SOVEREIGN_KERNEL_CATALOG:
        rel_mod_py = Path(*surface.module_path.split(".")).with_suffix(".py")
        mod_exists = (root / rel_mod_py).is_file()
        proof_map = {p: (root / p).is_file() for p in surface.proof_artifacts}
        total_artifacts += len(proof_map)
        present_artifacts += sum(1 for ok in proof_map.values() if ok)
        surfaces_status[surface.surface_id] = {
            "engine_tag": surface.engine_tag,
            "bk_range": surface.bk_range,
            "kernel_count": surface.kernel_count,
            "module_present": mod_exists,
            "proof_artifacts": proof_map,
            "tool_count": len(surface.tools),
        }
    return {
        "schema": "gse_sovereign_kernel_catalog_readiness_v1",
        "surface_count": len(SOVEREIGN_KERNEL_CATALOG),
        "tool_count": len(_TOOL_INDEX),
        "proof_artifacts_present": present_artifacts,
        "proof_artifacts_total": total_artifacts,
        "bk_id_collisions": detect_bk_id_collisions(),
        "surfaces": surfaces_status,
    }


def verify_catalog_integrity(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Verify unique IDs, tool uniqueness, importability of modules & callables, and proof files."""
    seen_surfaces: set[str] = set()
    dup_surfaces: list[str] = []
    seen_tools: set[str] = set()
    dup_tools: list[str] = []
    missing_modules: list[str] = []
    missing_callables: list[str] = []

    for surface in SOVEREIGN_KERNEL_CATALOG:
        if surface.surface_id in seen_surfaces:
            dup_surfaces.append(surface.surface_id)
        seen_surfaces.add(surface.surface_id)

        try:
            s_mod = importlib.import_module(surface.module_path)
            if not callable(getattr(s_mod, surface.showcase_callable, None)):
                missing_callables.append(f"{surface.module_path}.{surface.showcase_callable}")
        except Exception:
            missing_modules.append(surface.module_path)

        for tool in surface.tools:
            if tool.tool_name in seen_tools:
                dup_tools.append(tool.tool_name)
            seen_tools.add(tool.tool_name)
            try:
                t_mod = importlib.import_module(tool.module_path)
                if not callable(getattr(t_mod, tool.callable_name, None)):
                    missing_callables.append(f"{tool.module_path}.{tool.callable_name}")
            except Exception:
                if tool.module_path not in missing_modules:
                    missing_modules.append(tool.module_path)

    collisions = detect_bk_id_collisions()
    ok = not (dup_surfaces or dup_tools or missing_modules or missing_callables)
    return {
        "ok": ok,
        "surface_count": len(SOVEREIGN_KERNEL_CATALOG),
        "tool_count": len(seen_tools),
        "duplicate_surfaces": dup_surfaces,
        "duplicate_tools": dup_tools,
        "missing_modules": missing_modules,
        "missing_callables": missing_callables,
        "bk_id_collisions": collisions,
        "catalog_readiness": build_catalog_readiness_snapshot(repo_root=repo_root),
    }
