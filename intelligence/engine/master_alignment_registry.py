"""
Master Cross-Stack Alignment Registry for Galaxy Sports Edge.

Unifies and cryptographically inventories all 6 core dimensions into a single
7-bit ASCII, zero-local-path, SHA-256-signed manifest:
  1. Equations & Books (`thousand_equation_matrix_2026.json`, `BK-*` Sovereign Kernels)
  2. Python & TypeScript Engine/Storefront Surfaces (`intelligence/`, `scripts/`, `apps/web/`, `packages/`)
  3. All 12 Systems, Clouds & Platforms (Local Windows, Research Box, Neon PostgreSQL 17, Vercel, GitHub,
     Whop+Stripe, TypeSafe JEV, Sentry+PostHog, LanceDB/DuckDB/SQLite/Feeds, Python Engine, TS Monorepo+iOS, MCP+Skills)
  4. Permanent Lessons Firewall (`lessons_learned_permanent_ledger.jsonl`, Rules 1..92+)
  5. Pre-Game Consistency Gate (10 invariants) & Pre-Kick CLV Attribution
  6. Repo Skills & MCP Tool Surface (`>= 136` tools)
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import inspect
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parents[2]


def _read_json_safe(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def build_master_cross_stack_alignment_manifest(
    repo_root: Path = REPO_ROOT,
    *,
    write_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Assemble and optionally write the signed cross-stack alignment manifest."""
    eq_doc = _read_json_safe(repo_root / "data" / "engine" / "thousand_equation_matrix_2026.json")
    dag_doc = _read_json_safe(repo_root / "data" / "engine" / "pregame_presim_master_dag_manifest_2026_11_26.json")
    books_doc = _read_json_safe(repo_root / "data" / "engine" / "wave_l_books_pdfs_extraction_manifest_2026_11_23.json")

    lessons_p = repo_root / "data" / "engine" / "lessons_learned_permanent_ledger.jsonl"
    lesson_count = 0
    max_rule = 0
    if lessons_p.is_file():
        for ln in lessons_p.read_text(encoding="utf-8").splitlines():
            s = ln.strip()
            if not s:
                continue
            try:
                obj = json.loads(s)
            except Exception:
                continue
            lesson_count += 1
            rn = int(obj.get("rule_number") or 0)
            if rn > max_rule:
                max_rule = rn

    from intelligence.engine.canonical_unified_engine import get_canonical_unified_spine_status
    from intelligence.equations.full_21419_equation_accountability_engine import (
        get_full_21419_accountability_summary,
    )
    from intelligence.equations.orthogonal_equation_pruner import get_orthogonal_spine_summary
    from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
    from intelligence.storage.neon_intel_schema_contract import (
        HERMES_LIVE_NEON_INTEL_TABLES,
        HERMES_PLUS_PR1310_HYGIENE_BLOCKERS,
        NEON_INTEL_ROLLUP_TABLES,
        NJ_DGE107_REVENUE_BENCHMARK,
        PINNACLE_GUEST_BENCHMARK,
        SURFACE_ACCESS_POLICY,
        UNDERDOG_PICKEM_RESEARCH_FEED,
    )
    from scripts.ops.run_pregame_consistency_gate import inv_11_live_spine_callgraph_reachability

    ortho_summary = get_orthogonal_spine_summary(repo_root)
    dedup = ortho_summary.get("dedup_audit") or {}
    full_eq_summary = get_full_21419_accountability_summary(repo_root)
    mod_ledger = _read_json_safe(repo_root / "data" / "engine" / "master_1102_module_accountability_ledger_2026.json")
    canonical_status = get_canonical_unified_spine_status(repo_root)
    hurdle_oos = _read_json_safe(repo_root / "data" / "calibration" / "hurdle_props_oos_backtest_2022_2026.json")
    live_spine_check = inv_11_live_spine_callgraph_reachability(repo_root)

    sig = inspect.signature(GSEIntelligenceMCPServer.list_tools)
    kw = {k: True for k in sig.parameters if k.startswith("include_")}
    mcp_tools = GSEIntelligenceMCPServer().list_tools(**kw)

    claude_skills = sorted(p.name for p in (repo_root / ".claude" / "skills").iterdir() if p.is_dir()) if (repo_root / ".claude" / "skills").is_dir() else []
    agents_skills = sorted(p.name for p in (repo_root / ".agents" / "skills").iterdir() if p.is_dir()) if (repo_root / ".agents" / "skills").is_dir() else []

    py_intel = len(list((repo_root / "intelligence").rglob("*.py"))) if (repo_root / "intelligence").is_dir() else 0
    py_scripts = len(list((repo_root / "scripts").rglob("*.py"))) if (repo_root / "scripts").is_dir() else 0
    py_tests = len(list((repo_root / "tests").rglob("*.py"))) if (repo_root / "tests").is_dir() else 0
    ts_web = len(list((repo_root / "apps" / "web").rglob("*.ts*"))) if (repo_root / "apps" / "web").is_dir() else 0
    ts_pkgs = len(list((repo_root / "packages").rglob("*.ts*"))) if (repo_root / "packages").is_dir() else 0
    gh_wf = len(list((repo_root / ".github" / "workflows").glob("*.yml"))) if (repo_root / ".github" / "workflows").is_dir() else 0

    systems_12: List[Dict[str, str]] = [
        {"id": "01_local_windows_cadence", "role": "Primary execution, vectorized 10k-world sims, Windows Task Scheduler T-85m/T-15m gates, Windows mind trainer", "key_artifact": "scripts/ops/register_gameday_cadence_tasks.ps1"},
        {"id": "02_remote_research_box", "role": "High-rate Pinnacle/Kalshi/Action Network tape polling, offline calibration grids, psycopg pg_load", "key_artifact": "intelligence/markets/nb2_prop_pricing_and_steam_detector.py"},
        {"id": "03_neon_postgres_17", "role": "Production OLTP Prisma 5.22 (`public`) isolated strictly from research mirrors (`intel` schema)", "key_artifact": "intelligence/storage/neon_intel_schema_contract.py"},
        {"id": "04_vercel_iad1_and_16_crons", "role": "Live storefront, paywall redaction, checkout/unlock routes, settlement alert crons", "key_artifact": "apps/web/vercel.json"},
        {"id": "05_github_repos_and_bus", "role": "Beexly/Sports CI/code, Beexly/gse-public-nfl-feed mirror, Beexly/agent-bus coordination", "key_artifact": ".github/workflows/gse-connected-5stage-gameday-orchestrator.yml"},
        {"id": "06_whop_and_stripe_commerce", "role": "Two-door packages, SHARP20 conversion, Stripe checkout + Whop VIP/Discord onboarding", "key_artifact": "apps/web/app/api/email-capture/route.ts"},
        {"id": "07_typesafe_jev_snap_brain", "role": "Live snap-by-snap transition probabilities & Sunday situational tilt synthesis (`~typesafe/jev-latest`)", "key_artifact": "scripts/ops/build_week12_sunday_sniper_card.py"},
        {"id": "08_sentry_and_posthog_telemetry", "role": "0.1 production span sampling (grant preservation) & package CTA funnel conversion tracking", "key_artifact": "apps/web/components/analytics/tracked-checkout-link.tsx"},
        {"id": "09_local_knowledge_and_feeds", "role": "LanceDB hybrid RAG, DuckDB/Parquet PBP, SQLite tape, trainer_feed.jsonl (`brain/feeds/`)", "key_artifact": "brain/feeds/append_day_feed.py"},
        {"id": "10_python_sovereign_engine", "role": "Stage 0-5 connected spine, Hurdle Gamma/Lognormal, Student-t SGP copula, 10-invariant Pre-Game Gate", "key_artifact": "scripts/ops/run_pregame_consistency_gate.py"},
        {"id": "11_ts_monorepo_and_expo_ios", "role": "Web app + packages/prediction-engine (288-bit Cognitive Router, 80 rules) + apps/mobile iOS mirror", "key_artifact": "packages/mcp-equations-server/src/mcp-cognitive-router.ts"},
        {"id": "12_mcp_server_and_skills", "role": "136-tool GSE JSON-RPC MCP server + repo `.claude/skills` and `.agents/skills` contracts", "key_artifact": "intelligence/mcp/gse_intelligence_mcp_server.py"},
    ]

    primitives_alignment: List[Dict[str, Any]] = [
        {
            "primitive": "hurdle_gamma_lognormal_yardage",
            "module": "intelligence/markets/hurdle_yardage_and_sgp_copula.py",
            "rules": [81, 87],
            "bk_kernels": ["BK-035", "BK-072", "BK-140", "BK-213"],
        },
        {
            "primitive": "student_t_sgp_copula_and_tax",
            "module": "intelligence/markets/hurdle_yardage_and_sgp_copula.py",
            "rules": [80, 88],
            "bk_kernels": ["BK-038", "BK-054", "BK-114", "BK-145"],
        },
        {
            "primitive": "venue_regime_steam_and_kalshi_fee",
            "module": "intelligence/markets/nb2_prop_pricing_and_steam_detector.py",
            "rules": [82, 91],
            "bk_kernels": ["BK-051", "BK-073", "BK-189"],
        },
        {
            "primitive": "action_network_double_rlm_splits",
            "module": "intelligence/markets/nb2_prop_pricing_and_steam_detector.py",
            "rules": [83, 84],
            "bk_kernels": ["BK-066", "BK-100"],
        },
        {
            "primitive": "hierarchical_dome_shrinkage_and_1qb1",
            "module": "scripts/ops/build_week12_sunday_sniper_card.py",
            "rules": [89],
            "bk_kernels": ["BK-079", "BK-541", "BK-605"],
        },
        {
            "primitive": "ten_invariant_pregame_gate_and_clv",
            "module": "scripts/ops/run_pregame_consistency_gate.py",
            "rules": [85, 90],
            "bk_kernels": ["BK-044", "BK-096", "BK-255"],
        },
        {
            "primitive": "neon_intel_schema_isolation_and_rate_policy",
            "module": "intelligence/storage/neon_intel_schema_contract.py",
            "rules": [86, 92, 97, 98],
            "bk_kernels": ["BK-069"],
        },
        {
            "primitive": "cross_venue_ladder_join_and_push_mass",
            "module": "intelligence/markets/cross_venue_ladder_join.py",
            "rules": [84, 95],
            "bk_kernels": ["BK-057", "BK-093"],
        },
        {
            "primitive": "orthogonal_271_equation_oos_pruner",
            "module": "intelligence/equations/orthogonal_equation_pruner.py",
            "rules": [93, 94],
            "bk_kernels": ["BK-044", "BK-079", "BK-100"],
        },
    ]

    manifest: Dict[str, Any] = {
        "schema": "gse.master_cross_stack_alignment_manifest.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "equations_and_books_alignment": {
            "registered_total_matrix_equations": int(eq_doc.get("total_equations") or 0),
            "citable_verified_count": int(eq_doc.get("citable_verified_count") or 0),
            "computed_count": int(eq_doc.get("computed_count") or 0),
            "registry_jsonl_rows": int(dedup.get("registry_jsonl_rows") or 0),
            "full_21419_equations_accounted": int(full_eq_summary.get("total_registry_equations_accounted") or 0),
            "deduplicated_ast_shapes_registry_jsonl": int(dedup.get("registry_unique_ast_shapes") or 0),
            "deduplicated_ast_shapes_catalog_12304": int(dedup.get("catalog_12304_unique_ast_shapes") or 0),
            "domain_a_shapes_ftn_ngs_evaluated": int(full_eq_summary.get("domain_a_shapes_evaluated") or 0),
            "oos_promoted_orthogonal_mechanisms": int(ortho_summary.get("promoted_count") or 0),
            "oos_quarantined_mechanisms": int(ortho_summary.get("quarantined_count") or 0),
            "hurdle_oos_multi_season_legs": int(hurdle_oos.get("oos_legs_evaluated") or 0),
            "hurdle_oos_brier_delta": (hurdle_oos.get("overall") or {}).get("brier_delta"),
            "live_selling_entrypoint_spine_wired": bool(live_spine_check.get("passed")),
            "active_sovereign_kernels": int((dag_doc.get("counts") or {}).get("active_sovereign_kernels") or 0),
            "pdfs_extracted": int(books_doc.get("pdfs_extracted") or 0),
            "lancedb_total_docs": int(books_doc.get("lancedb_total_docs") or 0),
            "aligned_primitives": primitives_alignment,
        },
        "full_1102_module_accountability_and_3engine_spine": {
            "total_intelligence_modules": int(mod_ledger.get("total_intelligence_modules") or 0),
            "accounted_modules": int(mod_ledger.get("accounted_modules") or 0),
            "unclassified_modules": int(mod_ledger.get("unclassified_modules") or 0),
            "syntax_errors_count": int(mod_ledger.get("syntax_errors_count") or 0),
            "reachability_counts": mod_ledger.get("reachability_counts") or {},
            "lane_counts": mod_ledger.get("lane_counts") or {},
            "canonical_unified_spine_status": canonical_status,
        },
        "hermes_intel_plus_pr1310_alignment": {
            "branch": "intel/2026-11-27-plus",
            "pr_number": 1310,
            "neon_intel_live_tables": HERMES_LIVE_NEON_INTEL_TABLES,
            "leadlag_gap_resolved_by": "intelligence/markets/cross_venue_ladder_join.py",
            "props_holdout_gap_resolved_by": "scripts/ops/backtest_hurdle_props_oos_2022_2026.py",
            "underdog_research_feed": UNDERDOG_PICKEM_RESEARCH_FEED,
            "pinnacle_guest_benchmark": PINNACLE_GUEST_BENCHMARK,
            "nj_dge107_revenue_benchmark": NJ_DGE107_REVENUE_BENCHMARK,
            "pr1310_blocking_hygiene_alerts": list(HERMES_PLUS_PR1310_HYGIENE_BLOCKERS),
        },
        "python_and_ts_surface_alignment": {
            "python_intelligence_files": py_intel,
            "python_scripts_files": py_scripts,
            "python_test_files": py_tests,
            "ts_web_files": ts_web,
            "ts_package_files": ts_pkgs,
            "github_workflows": gh_wf,
        },
        "systems_clouds_and_platforms_12": systems_12,
        "neon_intel_isolation": {
            "rollup_tables": list(NEON_INTEL_ROLLUP_TABLES),
            "surface_access_policy": SURFACE_ACCESS_POLICY,
        },
        "rules_firewall_alignment": {
            "lesson_count": lesson_count,
            "max_rule_number": max_rule,
        },
        "skills_and_mcp_alignment": {
            "mcp_tools_count": len(mcp_tools),
            "claude_skills_count": len(claude_skills),
            "agents_skills_count": len(agents_skills),
            "claude_skills": claude_skills,
        },
    }

    canon = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    manifest["manifest_sha256"] = hashlib.sha256(canon).hexdigest()

    if write_path is not None:
        write_path.parent.mkdir(parents=True, exist_ok=True)
        write_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="ascii")

    return manifest
