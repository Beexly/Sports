#!/usr/bin/env python3
"""
scripts/guardrails/wiring-integrity-guard.py

Zero-Orphan End-to-End Wiring Integrity Guardrail (2026-11-25).
Prevents disconnected modules, uncalled firewalls, nested function placement bugs,
or broken Whop entitlement/checkout mappings from ever reaching git commits or prod.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _check_python_wiring(errors: list[str]) -> None:
    wf_path = REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py"
    wf_src = wf_path.read_text(encoding="utf-8")
    for token in (
        "audit_prop_candidate_traps",
        "recent_snap_role_trap_firewall",
        "run_all_5_gates",
        "gse_v50_5gate_continuous_verifier",
        "GSESovereignMasterEngine",
        "_build_sovereign_execution_receipt",
    ):
        if token not in wf_src:
            errors.append(f"workflow missing wiring token: {token}")

    s0_path = REPO_ROOT / "scripts" / "ops" / "build_live_stage0_truth.py"
    s0_src = s0_path.read_text(encoding="utf-8")
    s0_tree = ast.parse(s0_src, filename=str(s0_path))
    s0_fn = next(
        (n for n in s0_tree.body if isinstance(n, ast.FunctionDef) and n.name == "build_live_stage0_truth"),
        None,
    )
    if s0_fn is None:
        errors.append("build_live_stage0_truth function missing")
    else:
        called = {
            (node.func.id if isinstance(node.func, ast.Name) else node.func.attr)
            for node in ast.walk(s0_fn)
            if isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute))
        }
        for req in ("guard_questionable_active_returners", "detect_book_pulled_stars"):
            if req not in called:
                errors.append(f"build_live_stage0_truth does not call {req}")

    b360_path = REPO_ROOT / "scripts" / "ops" / "build_game_boards_360.py"
    b360_src = b360_path.read_text(encoding="utf-8")
    b360_tree = ast.parse(b360_src, filename=str(b360_path))
    top_fns = {n.name: n for n in b360_tree.body if isinstance(n, ast.FunctionDef)}
    if "extract_live_period_and_team_markets" not in top_fns:
        errors.append("extract_live_period_and_team_markets must be top-level in build_game_boards_360.py")
    hyd = top_fns.get("hydrate_game_360_board")
    if hyd is None:
        errors.append("hydrate_game_360_board missing from build_game_boards_360.py")
    elif not any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(hyd)):
        errors.append("hydrate_game_360_board lacks non-None Return statement")


def _check_web_whop_and_stage5_wiring(errors: list[str]) -> None:
    two_door_src = (REPO_ROOT / "apps" / "web" / "lib" / "packages" / "two-door-offers.ts").read_text(encoding="utf-8")
    ent_src = (REPO_ROOT / "apps" / "web" / "lib" / "integrations" / "whop-v1-entitlements.ts").read_text(encoding="utf-8")
    whop_v1_src = (REPO_ROOT / "apps" / "web" / "app" / "api" / "webhooks" / "whop" / "route.ts").read_text(encoding="utf-8")
    whop_v2_src = (REPO_ROOT / "apps" / "web" / "app" / "api" / "v2" / "webhooks" / "whop" / "route.ts").read_text(encoding="utf-8")
    ledger_src = (REPO_ROOT / "apps" / "web" / "lib" / "packages" / "purchase-ledger.ts").read_text(encoding="utf-8")
    s5_src = (REPO_ROOT / "apps" / "web" / "lib" / "packages" / "stage5-gate.ts").read_text(encoding="utf-8")
    checkout_src = (REPO_ROOT / "apps" / "web" / "app" / "api" / "packages" / "checkout" / "route.ts").read_text(encoding="utf-8")

    for plan_id in re.findall(r"plan_[A-Za-z0-9]+", two_door_src):
        if plan_id not in ent_src:
            errors.append(f"Whop plan '{plan_id}' in two-door-offers.ts missing from WHOP_PLAN_ID_TO_PACK_SLUG")

    if "open-field-pass" not in checkout_src or "plan_vrJX4trKVp9Qs" not in checkout_src:
        errors.append("checkout/route.ts missing open-field-pass -> plan_vrJX4trKVp9Qs alias")

    if 'action === "REVOKE"' not in whop_v1_src or "revokePurchaseLedgerAccess" not in whop_v1_src:
        errors.append("api/webhooks/whop/route.ts must handle REVOKE and revokePurchaseLedgerAccess")

    if "resolveWhopSubscriptionTier" not in whop_v2_src or "free-proof-room" not in whop_v2_src:
        errors.append("api/v2/webhooks/whop/route.ts must enforce resolveWhopSubscriptionTier and block free-proof-room")

    if "where: {\n            kind: \"one_time_pack\",\n            ...(userId" in ledger_src:
        errors.append("purchase-ledger.ts checkPurchaseLedgerAccess must not restrict DB query to NextAuth userId")

    if "isValidExecutionReceipt" not in s5_src:
        errors.append("stage5-gate.ts missing fail-closed isValidExecutionReceipt")

    delivery_srv_path = REPO_ROOT / "apps" / "web" / "lib" / "packages" / "member-sniper-card-server.ts"
    if not delivery_srv_path.is_file():
        errors.append("missing apps/web/lib/packages/member-sniper-card-server.ts")
    else:
        delivery_srv_src = delivery_srv_path.read_text(encoding="utf-8")
        if "buildMemberSlateAccessPayload" not in delivery_srv_src:
            errors.append("member-sniper-card-server.ts must route unlocked payloads through buildMemberSlateAccessPayload")

    for consumer_rel in (
        "apps/web/app/packages/[slug]/page.tsx",
        "apps/web/app/picks/page.tsx",
        "apps/web/app/api/packages/unlock/route.ts",
    ):
        c_src = (REPO_ROOT / consumer_rel).read_text(encoding="utf-8")
        if "loadVerifiedMemberSniperCard" not in c_src:
            errors.append(f"{consumer_rel} must wire loadVerifiedMemberSniperCard")

    if "pkg.forSale === false" not in checkout_src:
        errors.append("api/packages/checkout/route.ts must reject pkg.forSale === false")

    reconcile_route_src = (
        REPO_ROOT / "apps" / "web" / "app" / "api" / "cron" / "reconcile-entitlements" / "route.ts"
    ).read_text(encoding="utf-8")
    if "reconcileWhopEntitlements" not in reconcile_route_src:
        errors.append("reconcile-entitlements/route.ts must wire reconcileWhopEntitlements")

    master_orch_src = (REPO_ROOT / "scripts" / "ops" / "gse_master_connector_orchestrator.py").read_text(
        encoding="utf-8"
    )
    if "load_gse_env" not in master_orch_src:
        errors.append("gse_master_connector_orchestrator.py must wire gse_env_loader.load_gse_env")

    doctor_src = (REPO_ROOT / "scripts" / "ops" / "platform_health_and_hook_doctor.py").read_text(encoding="utf-8")
    if "load_gse_env" not in doctor_src:
        errors.append("platform_health_and_hook_doctor.py must wire gse_env_loader.load_gse_env")

    for bus_consumer in ("gse_ev_pickem_scanner.py", "gse_live_context_autosync.py"):
        src_txt = (REPO_ROOT / "scripts" / "ops" / bus_consumer).read_text(encoding="utf-8")
        if "publish_artifact_to_cloud" not in src_txt:
            errors.append(f"{bus_consumer} must wire gse_cloud_artifact_bus.publish_artifact_to_cloud")

    wf_src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    for req_tok in (
        "evaluate_matchup_breaking_news_and_turbulence",
        "STAGE5_TURBULENCE_CIRCUIT_BREAKER",
        'env_cfg.get("home_qb_tier") in {"QB2_BACKUP", "EMERGENCY_QB3_UDFA"}',
        "def_epa_delta",
        "def_sack_rate_mult_delta",
        "STAGE5_RADAR_PLAYER_UNAVAILABLE",
        "compute_team_schedule_context",
    ):
        if req_tok not in wf_src:
            errors.append(f"gse_connected_game_workflow.py missing turbulence/symmetry guard: {req_tok}")

    # 37-Signal Universal Radar Zero-Orphan Parity Assertions
    py_radar_path = REPO_ROOT / "intelligence" / "kernels" / "breaking_news_and_locker_room_turbulence.py"
    py_radar_src = py_radar_path.read_text(encoding="utf-8")
    ns_py: dict[str, object] = {}
    exec(compile("import ast\n", str(py_radar_path), "exec"), ns_py)
    py_tree = ast.parse(py_radar_src, filename=str(py_radar_path))
    py_catalog_keys: list[str] = []
    for node in py_tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "SIGNAL_CATALOG":
            if isinstance(node.value, ast.Dict):
                for k_node in node.value.keys:
                    if isinstance(k_node, ast.Constant) and isinstance(k_node.value, str):
                        py_catalog_keys.append(k_node.value)
    if len(py_catalog_keys) < 37:
        errors.append(f"breaking_news_and_locker_room_turbulence.py SIGNAL_CATALOG count {len(py_catalog_keys)} < 37")

    s0_full_src = (REPO_ROOT / "scripts" / "ops" / "build_live_stage0_truth.py").read_text(encoding="utf-8")
    if "merge_breaking_news_roster_shocks" not in s0_full_src:
        errors.append("build_live_stage0_truth.py must wire merge_breaking_news_roster_shocks")

    jev_spine_src = (REPO_ROOT / "scripts" / "ops" / "run_jev_full_game_spine.py").read_text(encoding="utf-8")
    if "live_situational_disruption_radar" not in jev_spine_src:
        errors.append("run_jev_full_game_spine.py must inject live_situational_disruption_radar")

    ts_agg_src = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "master-situational-reasoning-aggregator.ts"
    ).read_text(encoding="utf-8")
    if "evaluateMatchupLiveSituationalDisruption" not in ts_agg_src:
        errors.append("master-situational-reasoning-aggregator.ts must import/call evaluateMatchupLiveSituationalDisruption")

    ts_radar_src = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "live-breaking-news-situational-radar.ts"
    ).read_text(encoding="utf-8")
    for sig_id in py_catalog_keys:
        if f"{sig_id}:" not in ts_radar_src:
            errors.append(f"live-breaking-news-situational-radar.ts missing signal parity for '{sig_id}'")

    # Sovereign V63 + 288-Bit Router + Harvester Zero-Orphan Assertions
    v63_py_path = (
        REPO_ROOT / "intelligence" / "kernels" / "sovereign_v63_frontier_calibration_preference_and_dag.py"
    )
    if not v63_py_path.is_file():
        errors.append("missing sovereign_v63_frontier_calibration_preference_and_dag.py")
    v63_ts_path = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v63-frontier-calibration-dag.ts"
    )
    if not v63_ts_path.is_file():
        errors.append("missing sovereign-v63-frontier-calibration-dag.ts")
    if "evaluateSovereignV63FrontierCalibrationAndDag" not in ts_agg_src:
        errors.append("master-situational-reasoning-aggregator.ts must wire evaluateSovereignV63FrontierCalibrationAndDag")
    if "bk563_execute_fail_closed_decision_dag_and_cascade" not in wf_src:
        errors.append("gse_connected_game_workflow.py must wire Sovereign V63 BK-563 DAG")
    unified_eng_src = (REPO_ROOT / "intelligence" / "gse_unified_sovereign_engine.py").read_text(encoding="utf-8")
    if "system_readiness_snapshot_v63" not in unified_eng_src:
        errors.append("gse_unified_sovereign_engine.py missing system_readiness_snapshot_v63")
    mcp_srv_src = (REPO_ROOT / "intelligence" / "mcp" / "gse_intelligence_mcp_server.py").read_text(encoding="utf-8")
    if "gse_evaluate_v63_frontier_calibration_preference_and_dag" not in mcp_srv_src:
        errors.append("gse_intelligence_mcp_server.py missing gse_evaluate_v63_frontier_calibration_preference_and_dag")
    router_ts_src = (REPO_ROOT / "packages" / "mcp-equations-server" / "src" / "mcp-cognitive-router.ts").read_text(encoding="utf-8")
    if "SIGNAL_FAMILIES = 288" not in router_ts_src:
        errors.append("mcp-cognitive-router.ts SIGNAL_FAMILIES must equal 288 so matrix indices 279..287 are not dropped")

    # Sovereign V64 + Stream 15P + Casual Bridge Zero-Orphan Assertions
    v64_py_path = (
        REPO_ROOT / "intelligence" / "kernels" / "sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast.py"
    )
    if not v64_py_path.is_file():
        errors.append("missing sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast.py")
    v64_ts_path = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v64-survival-murphy-dc-bt-ukf.ts"
    )
    if not v64_ts_path.is_file():
        errors.append("missing sovereign-v64-survival-murphy-dc-bt-ukf.ts")
    if "evaluateSovereignV64SurvivalMurphyDcBtUkf" not in ts_agg_src:
        errors.append("master-situational-reasoning-aggregator.ts must wire evaluateSovereignV64SurvivalMurphyDcBtUkf (Stream 15P)")
    if "_collect_coach_safe_legacy_causal_and_kernel_priors" not in wf_src:
        errors.append("gse_connected_game_workflow.py must wire Sovereign V64 & causal bridge")
    if "system_readiness_snapshot_v65" not in unified_eng_src:
        errors.append("gse_unified_sovereign_engine.py missing system_readiness_snapshot_v65")
    if "gse_evaluate_v64_survival_murphy_dc_bt_ukf" not in mcp_srv_src:
        errors.append("gse_intelligence_mcp_server.py missing gse_evaluate_v64_survival_murphy_dc_bt_ukf")


def _check_v63_harvester_and_presim_dag_wiring(errors: list[str]) -> None:
    wf_src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    for req_tok in (
        "sovereign_v63_openjev2_gpm_firth_glicko2_imm_cascade_survival",
        "stage1_prior_coupling",
        "w11_w12_live",
    ):
        if req_tok not in wf_src:
            errors.append(f"gse_connected_game_workflow.py missing V63/live-parquet token: {req_tok}")

    orch_src = (REPO_ROOT / "scripts" / "ops" / "gse_master_connector_orchestrator.py").read_text(encoding="utf-8")
    if "gse_omni_research_harvester.py" not in orch_src:
        errors.append("gse_master_connector_orchestrator.py must wire gse_omni_research_harvester.py")

    eng_src = (REPO_ROOT / "intelligence" / "gse_unified_sovereign_engine.py").read_text(encoding="utf-8")
    if "system_readiness_snapshot_v63" not in eng_src:
        errors.append("gse_unified_sovereign_engine.py missing system_readiness_snapshot_v63")

    ts_idx_src = (REPO_ROOT / "packages" / "prediction-engine" / "src" / "index.ts").read_text(encoding="utf-8")
    if "sovereign-v63-openjev2-gpm-cascade-survival.js" not in ts_idx_src:
        errors.append("packages/prediction-engine/src/index.ts missing sovereign-v63 export")

    dag_manifest = REPO_ROOT / "data" / "engine" / "pregame_presim_master_dag_manifest_2026_11_26.json"
    if not dag_manifest.is_file():
        errors.append("pregame_presim_master_dag_manifest_2026_11_26.json missing from data/engine/")

    v66_py_path = (
        REPO_ROOT / "intelligence" / "kernels" / "sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming.py"
    )
    if not v66_py_path.is_file():
        errors.append("missing sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming.py")
    v66_ts_path = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v66-venn-abers-beta-fwl-snaptiming.ts"
    )
    if not v66_ts_path.is_file():
        errors.append("missing sovereign-v66-venn-abers-beta-fwl-snaptiming.ts")
    if "system_readiness_snapshot_v66" not in eng_src:
        errors.append("gse_unified_sovereign_engine.py missing system_readiness_snapshot_v66")
    if "sovereign-v66-venn-abers-beta-fwl-snaptiming.js" not in ts_idx_src:
        errors.append("packages/prediction-engine/src/index.ts missing sovereign-v66 export")
    mcp_src = (REPO_ROOT / "intelligence" / "mcp" / "gse_intelligence_mcp_server.py").read_text(encoding="utf-8")
    if "gse_evaluate_v66_venn_abers_beta_fwl_smoothece" not in mcp_src:
        errors.append("gse_intelligence_mcp_server.py missing gse_evaluate_v66_venn_abers_beta_fwl_smoothece")
    ts_agg_src = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "master-situational-reasoning-aggregator.ts"
    ).read_text(encoding="utf-8")
    if "evaluateSovereignV66VennAbersBetaFwlBundle" not in ts_agg_src:
        errors.append("master-situational-reasoning-aggregator.ts must wire evaluateSovereignV66VennAbersBetaFwlBundle")

    v66p_py_path = (
        REPO_ROOT / "intelligence" / "kernels" / "sovereign_v66_props_fwl_venn_abers_bivariate_engine.py"
    )
    if not v66p_py_path.is_file():
        errors.append("missing sovereign_v66_props_fwl_venn_abers_bivariate_engine.py")
    v66p_ts_path = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v66-props-calibrator.ts"
    )
    if not v66p_ts_path.is_file():
        errors.append("missing sovereign-v66-props-calibrator.ts")
    if "system_readiness_snapshot_v66_props" not in eng_src:
        errors.append("gse_unified_sovereign_engine.py missing system_readiness_snapshot_v66_props")
    if "sovereign-v66-props-calibrator.js" not in ts_idx_src:
        errors.append("packages/prediction-engine/src/index.ts missing sovereign-v66-props export")
    if "gse_evaluate_v66_props_calibrator" not in mcp_src:
        errors.append("gse_intelligence_mcp_server.py missing gse_evaluate_v66_props_calibrator")
    if "evaluateSovereignV66PropsBundle" not in ts_agg_src:
        errors.append("master-situational-reasoning-aggregator.ts must wire evaluateSovereignV66PropsBundle")

    v67_py_path = (
        REPO_ROOT / "intelligence" / "kernels" / "sovereign_v67_flame_regin_yara_trap_radar_engine.py"
    )
    if not v67_py_path.is_file():
        errors.append("missing sovereign_v67_flame_regin_yara_trap_radar_engine.py")
    v67_ts_path = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v67-flame-regin-trap-radar.ts"
    )
    if not v67_ts_path.is_file():
        errors.append("missing sovereign-v67-flame-regin-trap-radar.ts")
    if "system_readiness_snapshot_v67" not in eng_src:
        errors.append("gse_unified_sovereign_engine.py missing system_readiness_snapshot_v67")
    if "sovereign-v67-flame-regin-trap-radar.js" not in ts_idx_src:
        errors.append("packages/prediction-engine/src/index.ts missing sovereign-v67 export")
    if "gse_evaluate_v67_flame_regin_trap_radar" not in mcp_src:
        errors.append("gse_intelligence_mcp_server.py missing gse_evaluate_v67_flame_regin_trap_radar")
    if "evaluateSovereignV67Bundle" not in ts_agg_src:
        errors.append("master-situational-reasoning-aggregator.ts must wire evaluateSovereignV67Bundle")

    v68_py_path = (
        REPO_ROOT / "intelligence" / "kernels" / "sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine.py"
    )
    if not v68_py_path.is_file():
        errors.append("missing sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine.py")
    v68_ts_path = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v68-slpo-marl-exchange-router.ts"
    )
    if not v68_ts_path.is_file():
        errors.append("missing sovereign-v68-slpo-marl-exchange-router.ts")
    if "system_readiness_snapshot_v68" not in eng_src:
        errors.append("gse_unified_sovereign_engine.py missing system_readiness_snapshot_v68")
    if "sovereign-v68-slpo-marl-exchange-router.js" not in ts_idx_src:
        errors.append("packages/prediction-engine/src/index.ts missing sovereign-v68 export")
    if "gse_evaluate_v68_techrxiv15_slpo_marl_synergy_exchange" not in mcp_src:
        errors.append("gse_intelligence_mcp_server.py missing gse_evaluate_v68_techrxiv15_slpo_marl_synergy_exchange")
    if "evaluateSovereignV68Bundle" not in ts_agg_src:
        errors.append("master-situational-reasoning-aggregator.ts must wire evaluateSovereignV68Bundle")
    v69_py = REPO_ROOT / "intelligence" / "kernels" / "sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine.py"
    v69_ts = REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v69-sportrxiv17-gravity-rotation-decoy.ts"
    if not v69_py.is_file():
        errors.append("missing sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine.py")
    if not v69_ts.is_file():
        errors.append("missing sovereign-v69-sportrxiv17-gravity-rotation-decoy.ts")
    if "system_readiness_snapshot_v69" not in eng_src:
        errors.append("gse_unified_sovereign_engine.py missing system_readiness_snapshot_v69")
    if "sovereign-v69-sportrxiv17-gravity-rotation-decoy.js" not in ts_idx_src:
        errors.append("packages/prediction-engine/src/index.ts missing sovereign-v69 export")
    if "gse_evaluate_v69_sportrxiv17_gravity_rotation_conformal_decoy" not in mcp_src:
        errors.append("gse_intelligence_mcp_server.py missing gse_evaluate_v69_sportrxiv17_gravity_rotation_conformal_decoy")
    if "evaluateSovereignV69Bundle" not in ts_agg_src:
        errors.append("master-situational-reasoning-aggregator.ts must wire evaluateSovereignV69Bundle")


def _check_fail_closed_card_cadence_and_manifest_consistency(errors: list[str]) -> None:
    import json as _json

    s0_src = (REPO_ROOT / "scripts" / "ops" / "build_live_stage0_truth.py").read_text(encoding="utf-8")
    for tok in ("fetch_espn_live_game_injuries", "questionable_players"):
        if tok not in s0_src:
            errors.append(f"build_live_stage0_truth.py missing live injury token: {tok}")

    al_src = (REPO_ROOT / "scripts" / "ops" / "enforce_stage0_roster_and_board_allowlist.py").read_text(encoding="utf-8")
    if "questionable_players" not in al_src:
        errors.append("enforce_stage0_roster_and_board_allowlist.py missing questionable_players propagation")

    wf_src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    for tok in ("top_15_antigrift_enforced", "v65_oos_calibrated_home_win_prob"):
        if tok not in wf_src:
            errors.append(f"gse_connected_game_workflow.py missing fail-closed token: {tok}")

    for req_script in (
        "scripts/ops/compile_official_confidence_card.py",
        "scripts/ops/run_gameday_cadence_pipeline.py",
        "scripts/ops/audit_structure_and_consistency.py",
    ):
        if not (REPO_ROOT / req_script).is_file():
            errors.append(f"missing required automation script: {req_script}")

    cdg_src = (REPO_ROOT / "scripts" / "guardrails" / "connected-workflow-dossier-guard.py").read_text(encoding="utf-8")
    for tok in ("gse_official_tracked_confidence_card_v2", "compiler_card_sha256"):
        if tok not in cdg_src:
            errors.append(f"connected-workflow-dossier-guard.py missing v2 enforcement token: {tok}")

    dag_manifest = REPO_ROOT / "data" / "engine" / "pregame_presim_master_dag_manifest_2026_11_26.json"
    if dag_manifest.is_file():
        import hashlib as _hashlib

        man = _json.loads(dag_manifest.read_text(encoding="ascii"))
        man_sha = str(man.get("manifest_sha256") or "")
        canon = _json.dumps({k: v for k, v in man.items() if k != "manifest_sha256"}, sort_keys=True, separators=(",", ":")).encode("ascii")
        if _hashlib.sha256(canon).hexdigest() != man_sha:
            errors.append("pregame_presim_master_dag_manifest_2026_11_26.json manifest_sha256 mismatch")
        nonzero_sigs = sum(
            1
            for s in (man.get("live_37_breaking_news_signals") or [])
            if abs(float(s.get("off_epa_delta", 0.0))) > 0.0 or abs(float(s.get("def_epa_delta", 0.0))) > 0.0
        )
        if nonzero_sigs < 30:
            errors.append(f"pregame_presim_master_dag_manifest live_37_breaking_news_signals nonzero={nonzero_sigs} (< 30)")


def verify_repo_wiring_integrity() -> None:
    errors: list[str] = []
    _check_python_wiring(errors)
    _check_web_whop_and_presim_bundle(errors)
    if errors:
        raise RuntimeError("WIRING_INTEGRITY_FAIL: " + " | ".join(errors))


def _check_web_whop_and_presim_bundle(errors: list[str]) -> None:
    _check_web_whop_and_stage5_wiring(errors)
    _check_v63_harvester_and_presim_dag_wiring(errors)
    _check_fail_closed_card_cadence_and_manifest_consistency(errors)


def main() -> int:
    try:
        verify_repo_wiring_integrity()
    except Exception as exc:
        print(f"  FAIL  wiring-integrity-guard -- {exc}", file=sys.stderr)
        return 1
    print("  PASS  wiring-integrity-guard -- zero orphaned engine/Stage0/Whop/Stage5 wiring verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
