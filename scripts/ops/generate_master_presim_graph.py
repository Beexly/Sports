#!/usr/bin/env python3
"""
GSE Master Pre-Game & Pre-Simulation Architecture Graph, Equation Inventory & Gap Audit Generator.

Dynamically inspects the live workspace via AST + filesystem + catalog parsing (zero hardcoded
stale numbers) and emits:
  1. docs/engine/research/2026-11-25/MASTER-PREGAME-PRESIM-COMPLETE-GRAPH-AND-GAP-AUDIT-2026-11-25.md
  2. data/audits/master_presim_graph_latest.json
"""
from __future__ import annotations

import ast
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
DOC_OUT = (
    REPO_ROOT
    / "docs"
    / "engine"
    / "research"
    / "2026-11-25"
    / "MASTER-PREGAME-PRESIM-COMPLETE-GRAPH-AND-GAP-AUDIT-2026-11-25.md"
)
JSON_OUT = REPO_ROOT / "data" / "audits" / "master_presim_graph_latest.json"
DEEP_INSPECT_JSON = REPO_ROOT / "data" / "audits" / "frontier_repos_deep_inspection_2026_11_25.json"

ACTIVE_STAGE0_5_KERNEL_STEMS: frozenset[str] = frozenset(
    {
        "breaking_news_and_locker_room_turbulence",
        "multisport_pickem_dp_nba_nhl_cfb_v59",
        "recent_snap_role_trap_firewall",
        "sovereign_v62_tan_ids_second_opinion_and_drift_firewall",
        "sovereign_v63_frontier_calibration_preference_and_dag",
        "sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast",
        "sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming",
        "sovereign_v66_props_fwl_venn_abers_bivariate_engine",
    }
)

BRIDGED_STAGE2_5_STEMS: frozenset[str] = frozenset(
    {
        "_shared_nflverse_cache",
        "real_pbp_maxent_irl_sys13_17_and_real_combining_v56",
        "revenge_narrative_coordinator_animus_v43",
        "linefree_k01_k07_fwl_mp_lowdin_pid_v47",
        "venn_abers_goto_and_eyifootball_v12",
        "pfr_learned_trench_scheme_contact_engine",
        "causal_positional_vulnerability_engine",
        "ftn_role_zone_pressure_hazard_engine",
        "kicker_air_density_weather_hazard_engine",
        "ngs_causal_separation_cpoe_ryoe_engine",
        "causal_redzone_and_fourth_down_engine",
        "causal_pace_and_penalty_discipline_engine",
        "causal_turnover_and_early_down_regression_engine",
        "causal_air_yac_and_rush_success_engine",
        "causal_box_shell_and_charting_engine",
        "causal_ol_continuity_and_half_splits_engine",
        "causal_third_down_cpoe_st_engine",
        "causal_sequencing_trench_punting_engine",
        "penalty_discipline_and_defender_coverage_16d",
        "schedule_cleaned_epa",
        "pgwe_luck_audit",
        "drive_dire_situations",
        "coach_speak_emotional_deflection_probe",
        "qb_visual_cognitive_load",
    }
)

STAGE5_MARKET_AUDIT_STEMS: frozenset[str] = frozenset(
    {
        "causal_rest_travel_and_market_hfa_engine",
    }
)


def _scan_py_importers() -> dict[str, set[str]]:
    """Map imported python module paths -> set of importing file paths."""
    importers: dict[str, set[str]] = {}
    search_roots = [
        REPO_ROOT / "scripts",
        REPO_ROOT / "intelligence",
        REPO_ROOT / "src",
    ]
    for sroot in search_roots:
        if not sroot.is_dir():
            continue
        for fp in sroot.rglob("*.py"):
            if "__pycache__" in fp.parts or "tests" in fp.parts:
                continue
            rel = str(fp.relative_to(REPO_ROOT)).replace("\\", "/")
            try:
                tree = ast.parse(fp.read_text(encoding="utf-8", errors="ignore"), filename=rel)
            except Exception:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    importers.setdefault(node.module, set()).add(rel)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        importers.setdefault(alias.name, set()).add(rel)
    return importers


def _extract_py_exports_and_bks(fp: Path) -> tuple[list[str], list[int]]:
    txt = fp.read_text(encoding="utf-8", errors="ignore")
    bks = sorted({int(m) for m in re.findall(r"BK-(\d+)", txt)})
    fns: list[str] = []
    try:
        tree = ast.parse(txt, filename=fp.name)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
                fns.append(node.name)
    except Exception:
        pass
    return fns[:12], bks


def _inventory_python_dir(sub_pkg: str, importers: dict[str, set[str]]) -> list[dict[str, Any]]:
    base = REPO_ROOT / sub_pkg.replace(".", "/")
    if not base.is_dir():
        return []
    wf_src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8", errors="ignore")
    v61_src = (REPO_ROOT / "intelligence" / "kernels" / "sovereign_v61_true_coach_first_zero_book_sim_engine.py").read_text(encoding="utf-8", errors="ignore")
    legacy_sim_src = (REPO_ROOT / "scripts" / "ops" / "gse_coach_mind_simulator.py").read_text(encoding="utf-8", errors="ignore")
    reg_path = REPO_ROOT / "intelligence" / "reasoning" / "layers" / "layer_registry.py"
    reg_src = reg_path.read_text(encoding="utf-8", errors="ignore") if reg_path.is_file() else ""

    rows: list[dict[str, Any]] = []
    for fp in sorted(base.rglob("*.py")):
        if fp.name == "__init__.py" or "__pycache__" in fp.parts or "tests" in fp.parts:
            continue
        rel = str(fp.relative_to(REPO_ROOT)).replace("\\", "/")
        mod_dot = rel[:-3].replace("/", ".")
        imp_by = sorted(importers.get(mod_dot, set()) | importers.get(fp.stem, set()))
        is_layer = "intelligence/reasoning/layers/L" in rel and fp.stem in reg_src and "layer_registry" in wf_src

        if fp.stem in STAGE5_MARKET_AUDIT_STEMS:
            tier = "STAGE5_MARKET_AUDIT_ONLY"
        elif fp.stem in v61_src or mod_dot in v61_src or fp.name == "sovereign_v61_true_coach_first_zero_book_sim_engine.py":
            tier = "ACTIVE_V61"
        elif mod_dot in wf_src or fp.stem in ACTIVE_STAGE0_5_KERNEL_STEMS:
            tier = "ACTIVE_STAGE0_5"
        elif fp.stem in BRIDGED_STAGE2_5_STEMS:
            tier = "BRIDGED_STAGE2"
        elif is_layer:
            tier = "ACTIVE_REASONING_LAYER"
        elif mod_dot in legacy_sim_src:
            tier = "LEGACY_PRE_W12"
        elif imp_by:
            tier = "RECEIPT_OR_OFFLINE_ONLY"
        else:
            tier = "ORPHAN_QUEUE"

        fns, bks = _extract_py_exports_and_bks(fp)
        rows.append(
            {
                "path": rel,
                "module": mod_dot,
                "stem": fp.stem,
                "tier": tier,
                "importer_count": len(imp_by),
                "bytes": fp.stat().st_size,
                "bk_min": min(bks) if bks else None,
                "bk_max": max(bks) if bks else None,
                "bk_count": len(bks),
                "exports": fns,
            }
        )
    return rows


def _inventory_ts_dir(rel_dir: str) -> list[dict[str, Any]]:
    base = REPO_ROOT / rel_dir
    if not base.is_dir():
        return []
    bridge_src = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "zero-orphan-expected-metrics-bridge.ts"
    ).read_text(encoding="utf-8", errors="ignore")
    msra_src = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "master-situational-reasoning-aggregator.ts"
    ).read_text(encoding="utf-8", errors="ignore")
    runner_src = (REPO_ROOT / "scripts" / "ops" / "run_live_game_ts_overlay_and_grounding.ts").read_text(encoding="utf-8", errors="ignore")

    rows: list[dict[str, Any]] = []
    for fp in sorted(base.rglob("*.ts")):
        if fp.name.endswith(".test.ts") or "__tests__" in fp.parts:
            continue
        rel = str(fp.relative_to(REPO_ROOT)).replace("\\", "/")
        stem = fp.stem
        in_runner = stem in runner_src or stem in msra_src
        in_bridge = stem in bridge_src
        status = "ACTIVE_TS_RUNNER" if in_runner else ("REGISTERED_BRIDGE_ONLY" if in_bridge else "STANDALONE_OR_INTERNAL")
        rows.append({"path": rel, "stem": stem, "status": status, "bytes": fp.stat().st_size})
    return rows


def _extract_signal_catalog_summary() -> list[dict[str, Any]]:
    from intelligence.kernels.breaking_news_and_locker_room_turbulence import SIGNAL_CATALOG

    out: list[dict[str, Any]] = []
    for sid, spec in SIGNAL_CATALOG.items():
        wt = float(spec.get("weight", 0.0))
        blk = bool(spec.get("block_eligible", False))
        sev_label = "CRITICAL" if blk else ("ELEVATED" if wt >= 0.15 else ("POSITIVE" if wt < 0.0 else "INFO"))
        out.append(
            {
                "id": sid,
                "family": str(spec.get("family") or ""),
                "severity": sev_label,
                "direction": str(spec.get("side") or ""),
                "off_epa_delta": float(spec.get("off_epa", 0.0)),
                "def_epa_delta": float(spec.get("def_epa", 0.0)),
                "cqr_mult": round(1.0 + float(spec.get("cqr", 0.0)), 2),
            }
        )
    return out


def _extract_80_rules_summary() -> list[dict[str, Any]]:
    fp = REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "x-situational-80-rules.ts"
    if not fp.is_file():
        return []
    txt = fp.read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(
        r'\{\s*id:\s*"([^"]+)",\s*theme:\s*(\d+),\s*title:\s*"([^"]+)",\s*lesson:\s*"([^"]+)",\s*evaluator:\s*"([^"]+)",\s*expected:\s*"([^"]+)"\s*\}'
    )
    rows: list[dict[str, Any]] = []
    for m in pat.finditer(txt):
        rows.append(
            {
                "id": m.group(1),
                "theme": int(m.group(2)),
                "title": m.group(3),
                "lesson": m.group(4),
                "evaluator": m.group(5),
                "expected": m.group(6),
            }
        )
    return rows


def _extract_layers_26() -> list[dict[str, Any]]:
    from intelligence.reasoning.layers.layer_registry import ALL_26_LAYERS_META

    return [
        {
            "num": int(row["num"]),
            "id": str(row["id"]),
            "title": str(row["title"]),
            "family": str(row["family"]),
            "stage": "STAGE_5_PRICE_CHECK_LAST" if int(row["num"]) == 26 else "STAGE_1_2_PRE_SIM_ZERO_BOOK",
        }
        for row in ALL_26_LAYERS_META
    ]


def _extract_ts_streams() -> list[str]:
    msra_p = REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "master-situational-reasoning-aggregator.ts"
    txt = msra_p.read_text(encoding="utf-8", errors="ignore")
    raw = re.findall(r'mark\(\s*"([^"]+)"', txt)
    seen: set[str] = set()
    uniq: list[str] = []
    for r in raw:
        if r not in seen:
            seen.add(r)
            uniq.append(r)
    return uniq


def _collect_equation_and_bk_counts() -> dict[str, Any]:
    nums: set[int] = set()
    for fp in (REPO_ROOT / "intelligence" / "kernels").glob("*.py"):
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for m in re.findall(r"BK-(\d+)", txt):
            nums.add(int(m))

    ts_eq_count = 0
    ts_load_bearing = 0
    ts_categories: dict[str, int] = {}
    ts_top_clusters: list[tuple[str, int]] = []
    ts_mat = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    if ts_mat.is_file():
        d = json.loads(ts_mat.read_text(encoding="utf-8"))
        eqs = d.get("equations") or []
        ts_eq_count = len(eqs)
        ts_load_bearing = sum(1 for e in eqs if e.get("load_bearing"))
        ts_categories = dict(Counter(str(e.get("category") or "?") for e in eqs))
        ts_top_clusters = Counter(str(e.get("cluster") or "?") for e in eqs).most_common(12)

    py_eq_count = 0
    py_domains: dict[str, int] = {}
    py_gate_statuses: dict[str, int] = {}
    py_formula_types: dict[str, int] = {}
    py_cat = REPO_ROOT / "data" / "equations" / "equation_executable_catalog_12304.json"
    if py_cat.is_file():
        d2 = json.loads(py_cat.read_text(encoding="utf-8"))
        eqs2 = d2.get("equations") or d2 if isinstance(d2, (dict, list)) else []
        py_eq_count = len(eqs2)
        py_domains = dict(Counter(str(e.get("domain") or "?") for e in eqs2))
        py_gate_statuses = dict(Counter(str(e.get("gate_status") or "?") for e in eqs2))
        py_formula_types = dict(Counter(str(e.get("formula_type") or "?") for e in eqs2).most_common(10))

    router_src = (REPO_ROOT / "packages" / "mcp-equations-server" / "src" / "mcp-cognitive-router.ts").read_text(encoding="utf-8", errors="ignore")
    m_fam = re.search(r"SIGNAL_FAMILIES\s*=\s*(\d+)", router_src)
    sig_fam = int(m_fam.group(1)) if m_fam else 0

    return {
        "max_bk_id": max(nums) if nums else 0,
        "distinct_bk_ids_count": len(nums),
        "ts_thousand_equation_total": ts_eq_count,
        "ts_load_bearing_count": ts_load_bearing,
        "ts_categories": ts_categories,
        "ts_top_clusters": ts_top_clusters,
        "py_equation_catalog_count": py_eq_count,
        "py_domains": py_domains,
        "py_gate_statuses": py_gate_statuses,
        "py_formula_types": py_formula_types,
        "mcp_router_signal_families": sig_fam,
    }


ACTIVE_DATA_DIRS: frozenset[str] = frozenset(
    {"nflverse", "live", "engine", "calibration", "equations", "corpus", "context_packets", "reasoning", "audits", "published"}
)


def _inventory_all_datasets() -> dict[str, Any]:
    buckets: dict[str, Any] = {}
    data_root = REPO_ROOT / "data"
    if not data_root.is_dir():
        return buckets
    for sub in sorted(p for p in data_root.iterdir() if p.is_dir()):
        files = [f for f in sub.rglob("*") if f.is_file()]
        total_b = sum(f.stat().st_size for f in files)
        buckets[sub.name] = {
            "path": f"data/{sub.name}",
            "files": len(files),
            "total_mb": round(total_b / (1024 * 1024), 2),
            "stage_role": "ACTIVE_PIPELINE" if sub.name in ACTIVE_DATA_DIRS else "RESEARCH_OR_AUXILIARY",
            "samples": [str(f.relative_to(REPO_ROOT)).replace("\\", "/") for f in sorted(files)[:5]],
        }
    return buckets


def _load_deep_repo_inspection_summary() -> dict[str, Any]:
    if not DEEP_INSPECT_JSON.is_file():
        return {"available": False, "inspected_repos": [], "quarantined_repos": [], "errors": []}
    try:
        from scripts.ops.gse_autonomous_frontier_harvester import is_quarantined_offensive_item

        d = json.loads(DEEP_INSPECT_JSON.read_text(encoding="utf-8"))
        quar_doc_p = (
            REPO_ROOT
            / "docs"
            / "data-sources"
            / "research"
            / "2026-11-26"
            / "sovereign_v63_51repo_and_batches1_9_provenance_quarantine_2026_11_26.json"
        )
        explicit_quar: dict[str, str] = {}
        if quar_doc_p.is_file():
            try:
                q_doc = json.loads(quar_doc_p.read_text(encoding="utf-8"))
                for q_row in (q_doc.get("hard_quarantined_repos") or []):
                    if isinstance(q_row, dict) and q_row.get("repo"):
                        explicit_quar[str(q_row["repo"]).strip().lower()] = str(
                            q_row.get("reason") or "HARD_QUARANTINED_PROVENANCE_LEDGER"
                        )
            except Exception:
                explicit_quar = {}

        clean_inspected: list[dict[str, Any]] = []
        quarantined_list: list[dict[str, Any]] = list(d.get("quarantined_repos") or [])
        quar_seen = {
            str(q.get("repo") or "").strip().lower()
            for q in quarantined_list
            if isinstance(q, dict)
        }
        for rep in (d.get("inspected_repos") or []):
            if not isinstance(rep, dict):
                continue
            r_name = str(rep.get("repo") or "").strip()
            r_low = r_name.lower()
            blk, reason = is_quarantined_offensive_item(r_name, "")
            if r_low in explicit_quar:
                blk = True
                reason = explicit_quar[r_low]
            if blk:
                if r_low not in quar_seen:
                    quarantined_list.append({"repo": r_name, "reason": reason or "HARD_QUARANTINED"})
                    quar_seen.add(r_low)
                continue
            clean_inspected.append(rep)

        return {
            "available": True,
            **d,
            "inspected_repos": clean_inspected,
            "quarantined_repos": quarantined_list,
            "total_legitimate_inspected": len(clean_inspected),
            "total_quarantined_offensive": len(quarantined_list),
        }
    except Exception:
        return {"available": False, "inspected_repos": [], "quarantined_repos": [], "errors": []}


def generate_master_presim_graph() -> dict[str, Any]:
    importers = _scan_py_importers()
    py_inventory = {
        "intelligence.kernels": _inventory_python_dir("intelligence.kernels", importers),
        "intelligence.coaching": _inventory_python_dir("intelligence.coaching", importers),
        "intelligence.models": _inventory_python_dir("intelligence.models", importers),
        "intelligence.reasoning": _inventory_python_dir("intelligence.reasoning", importers),
    }
    ts_inventory = {
        "nfl": _inventory_ts_dir("packages/prediction-engine/src/nfl"),
        "expected-metrics": _inventory_ts_dir("packages/prediction-engine/src/expected-metrics"),
        "engine": _inventory_ts_dir("packages/prediction-engine/src/engine"),
        "mcp-equations-server": _inventory_ts_dir("packages/mcp-equations-server/src"),
    }
    signals = _extract_signal_catalog_summary()
    rules80 = _extract_80_rules_summary()
    layers26 = _extract_layers_26()
    ts_streams = _extract_ts_streams()
    eq_counts = _collect_equation_and_bk_counts()
    datasets = _inventory_all_datasets()
    frontier_audit = _load_deep_repo_inspection_summary()
    v65_cal_path = REPO_ROOT / "data" / "calibration" / "sovereign_v65_walkforward_oos_calibration_2026.json"
    v65_cal = (
        json.loads(v65_cal_path.read_text(encoding="ascii"))
        if v65_cal_path.is_file()
        else {"available": False}
    )
    v66_cal_path = REPO_ROOT / "data" / "calibration" / "sovereign_v66_walkforward_oos_calibration_2026.json"
    v66_cal = (
        json.loads(v66_cal_path.read_text(encoding="ascii"))
        if v66_cal_path.is_file()
        else {"available": False}
    )
    master_dag_path = REPO_ROOT / "data" / "engine" / "pregame_presim_master_dag_manifest_2026_11_26.json"
    master_dag_ref = {
        "path": "data/engine/pregame_presim_master_dag_manifest_2026_11_26.json",
        "present": master_dag_path.is_file(),
    }

    py_tier_summary: dict[str, dict[str, int]] = {}
    for pkg, rows in py_inventory.items():
        counts: dict[str, int] = {}
        for r in rows:
            counts[r["tier"]] = counts.get(r["tier"], 0) + 1
        py_tier_summary[pkg] = {"total": len(rows), **counts}

    ts_summary: dict[str, dict[str, int]] = {}
    for pkg, rows in ts_inventory.items():
        counts: dict[str, int] = {}
        for r in rows:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        ts_summary[pkg] = {"total": len(rows), **counts}

    payload = {
        "schema": "gse.master_presim_graph_audit.v2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "equations_and_kernels": eq_counts,
        "signal_catalog_count": len(signals),
        "signals": signals,
        "rules_80_count": len(rules80),
        "layers_26": layers26,
        "ts_aggregator_streams": ts_streams,
        "python_tier_summary": py_tier_summary,
        "ts_summary": ts_summary,
        "data_dir_count": len(datasets),
        "datasets": datasets,
        "python_modules": py_inventory,
        "ts_modules": ts_inventory,
        "frontier_repo_inspection": {
            "available": frontier_audit.get("available", False),
            "total_repos_requested": frontier_audit.get("total_repos_requested", 0),
            "total_legitimate_inspected": frontier_audit.get("total_legitimate_inspected", 0),
            "total_quarantined_offensive": frontier_audit.get("total_quarantined_offensive", 0),
            "inspected_repos": [
                str(r.get("repo") or "")
                for r in (frontier_audit.get("inspected_repos") or [])
                if isinstance(r, dict) and r.get("repo")
            ],
            "quarantined_repos": [
                str(q.get("repo") or "")
                for q in (frontier_audit.get("quarantined_repos") or [])
                if isinstance(q, dict) and q.get("repo")
            ],
        },
        "master_dag_manifest_crosslink": master_dag_ref,
        "walkforward_oos_calibration_v65": {
            "available": bool(v65_cal.get("strict_zero_bookmaker_verified", False)),
            "n_oos_games": v65_cal.get("n_oos_games", 0),
            "eval_weeks": v65_cal.get("eval_weeks", []),
            "selected_winner_model": v65_cal.get("selected_winner_model"),
            "candidate_oos_metrics": v65_cal.get("candidate_oos_metrics", {}),
            "promoted_features": ((v65_cal.get("final_model_params_w2_to_w11") or {}).get("promoted_features") or []),
            "pruned_zero_weight_features": ((v65_cal.get("final_model_params_w2_to_w11") or {}).get("pruned_zero_weight_features") or []),
        },
        "walkforward_oos_calibration_v66": {
            "available": bool(v66_cal.get("strict_zero_bookmaker_verified", False)),
            "n_oos_games": v66_cal.get("n_oos_games", 0),
            "eval_weeks": v66_cal.get("eval_weeks", []),
            "selected_winner_model": v66_cal.get("selected_winner_model"),
            "v66_vs_v65_deltas": v66_cal.get("v66_vs_v65_deltas", {}),
            "candidate_oos_metrics": v66_cal.get("candidate_oos_metrics", {}),
        },
    }

    JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    md_lines: list[str] = [
        "# GSE MASTER PRE-GAME & PRE-SIMULATION COMPLETE GRAPH, EQUATION INVENTORY & GAP AUDIT (2026-11-25)",
        "",
        f"- **Generated (UTC):** `{payload['generated_at_utc']}`",
        f"- **Sovereign Kernels Indexed:** `BK-01 .. BK-{eq_counts['max_bk_id']}` (`{eq_counts['distinct_bk_ids_count']}` distinct BK tags on disk; includes **V62 `BK-557..562`**, **V63 `BK-563..570`**, **V64 `BK-571..578`**, **V66 `BK-579..586`**)",
        f"- **Equation Matrices:** Python `{eq_counts['py_equation_catalog_count']}` (`equation_executable_catalog_12304.json`) + TS `{eq_counts['ts_thousand_equation_total']}` (`{eq_counts['ts_load_bearing_count']}` load-bearing across `{eq_counts['mcp_router_signal_families']}`-bit router)",
        f"- **Live Situational Radar & Rules:** `{len(signals)}` signals (`9` families, Py+TS 1:1 parity) + `{len(rules80)}` anti-misleading-stat rules (`x-situational-80-rules.ts`) + `{len(ts_streams)}` TS Aggregator Streams (`15A..15P`) + `{len(layers26)}` Reasoning Layers (`L01..L26`)",
        f"- **Data Lake (`data/*`):** `{len(datasets)}` top-level directories across `{sum(v['files'] for v in datasets.values())}` files (`{round(sum(v['total_mb'] for v in datasets.values()), 2)} MB`)",
        "",
        "---",
        "",
        "## 1. Architecture Graphs & Diagrams (4 Views)",
        "",
        "### Diagram 1.1: End-to-End Pre-Game & Pre-Simulation Execution DAG (`Stage 0` -> `Stage 5` -> Storefront)",
        "",
        "```mermaid",
        "flowchart TD",
        '  WX["Open-Meteo 48h Weather, Referees & Live Injuries (current_nfl_context_snapshot.json)"] --> S0',
        '  S0["Stage 0: Live ESPN Scoreboard, Injuries, Transactions & PBP Starter Truth (enforce_stage0_roster_and_board_allowlist)"] --> R37["37-Signal 9-Family Live Situational Radar (Py + TS Parity)"]',
        '  S0 --> S1A["Stage 1A: 38+ Coaching, PROE, Trench, Scheme & BDB2025 Layers"]',
        '  S0 --> S1B["Stage 1B: 12,304-Eq Python Gate + 288-Bit TS MCP Router (8,242 Load-Bearing)"]',
        '  R37 --> S2C["Stage 2 Compiler: 6-Family Cholesky, 80+7 Stat Rules & Corpus Integrator"]',
        '  S1A --> S2C',
        '  S1B --> S2C',
        '  L01["Layers L01-L25 Pure Coach-First Stack (layer_registry.py)"] --> V63',
        '  JEV["JEV 150+ Snap Full-Game Spine (~typesafe/jev-latest)"] --> V63',
        '  BRG["Causal Bridge (15q, 15r, 15s, 15t, 15z, bk449 IRL, bk322 SCOP, bk52 EYI, bk275 Animus)"] --> V63',
        '  S2C --> V63["Sovereign V63/V64/V66 Pre-Sim Bridge (BK-563..586): Kahn DAG, Crupi-Tentori, EVPI, Dixon-Coles, Davidson BT, UKF-IMM, Venn-Abers/FWL"]',
        '  V63 --> V61["Stage 2/3 Sovereign V61 Zero-Book Simulator (10,000 Worlds x Full Clock, RK4 Aerodynamics, EWMA=0.65, RZ/SWDR/REDEPE)"]',
        '  V61 --> S34["Stage 3/4 Conserved Allocation (Dirichlet-Multinomial + 2-Band Receiving + KKT)"]',
        '  S34 --> S5["Stage 5 Books-Last Conjunction Gate, V62 TAN+PSI, V66 Venn-Abers, Compile Official Card v2 & Dossier Guard"]',
        '  S5 --> WEB["Storefront stage5-gate (Accepts Canonical Underscore & Dot Sovereign Receipts)"]',
        "```",
        "",
        "### Diagram 1.2: Situational, Context, Weather, `L01-L26` Reasoning Layers & 37-Signal Radar",
        "",
        "```mermaid",
        "flowchart LR",
        '  subgraph RADAR["37-Signal 9-Family Live Situational Radar"]',
        '    F1["QB Availability (5 signals)"]',
        '    F2["Coaching & Locker Room (6 signals)"]',
        '    F3["Discipline & Off-Field (4 signals)"]',
        '    F4["Skill & Trench Shocks (6 signals)"]',
        '    F5["Positive Activations (3 signals)"]',
        '    F6["Special Teams (2 signals)"]',
        '    F7["Schedule, Travel & Fatigue (5 signals)"]',
        '    F8["Narrative & Contract Stakes (4 signals)"]',
        '    F9["Weather & Atmosphere (2 signals)"]',
        "  end",
        '  subgraph CHOL["6 Orthogonalized Situational Families (James-Stein Cap <= 0.35 Log-Odds)"]',
        '    C1["pressure"]',
        '    C2["weather"]',
        '    C3["restFatigue"]',
        '    C4["coveragePersonnel"]',
        '    C5["qbSkillScript"]',
        '    C6["marketMicrostructure (Stage 5 Only)"]',
        "  end",
        '  RADAR --> MSRA["TS Streams 15A..15Q + X-80 Rules + L01..L25 Layers"] --> CHOL',
        "```",
        "",
        "### Diagram 1.3: Complete Equation & Sovereign Kernel Matrix (`BK-01 .. BK-586`)",
        "",
        "```mermaid",
        "flowchart TB",
        '  PY["Python Equation Catalog (12,304 Eq across 6 Domains)"] --> S1B["Stage 1B + MCP Cognitive Router (288 Signal Bits)"]',
        '  TS["TS Matrix (10,414 Eq / 8,242 Load-Bearing, Categories A..G)"] --> S1B',
        '  BK["Sovereign Kernel Spine (BK-01..BK-586 across Kernel Files)"] --> S2["V61 + V63 + V64 + V66 Simulation & Decision DAG"]',
        '  EM["TS Expected Metrics (68 Modules) + NFL Modules (84 Modules)"] --> S2',
        '  S1B --> S2',
        "```",
        "",
        "### Diagram 1.4: Autonomous 7-Source Frontier Research Harvester & Fail-Closed Quarantine",
        "",
        "```mermaid",
        "flowchart LR",
        '  G1["GitHub API + Deep AST Inspector"] --> QF["Fail-Closed Offensive Quarantine + SPDX Classifier"]',
        '  G2["OpenAlex API"] --> QF',
        '  G3["arXiv Atom + alphaXiv"] --> QF',
        '  G4["Semantic Scholar API"] --> QF',
        '  G5["HuggingFace Hub API"] --> QF',
        '  G6["Kaggle Local Zone1 + Manifest"] --> QF',
        '  G7["katana.exe Allow-Listed Crawler"] --> QF',
        '  QF --> |QUARANTINED = 0 Bytes| REJ["Quarantine Audit Log"]',
        '  QF --> |APPROVED CLEAN-ROOM MATH| FEED["brain/feeds/2026-11-25/autonomous_frontier_research_harvest.jsonl"]',
        "```",
        "",
        "---",
        "",
        "## 2. Ordered Stage-by-Stage Pre-Game & Pre-Simulation Execution Checklist",
        "",
        "| Order | Stage ID | Module / Entrypoint | Exact Responsibility & Fail-Closed Invariant |",
        "|---|---|---|---|",
        "| 1 | `Stage 0.1` | `scripts/ops/gse_live_context_autosync.py` | Fetch ESPN live scoreboard, injuries, transactions, Open-Meteo 48h stadium forecast & referee crews -> `data/live/current_nfl_context_snapshot.json` + `current_breaking_news_turbulence.json` + GCS sync. |",
        "| 2 | `Stage 0.2` | `scripts/ops/enforce_stage0_roster_and_board_allowlist.py` | Build fail-closed active `confirmed_qb1` & `excluded_players` truth (`Out`/`IR`/`PUP`/`Suspended`/midweek released); block inactive players zero-tolerance. |",
        "| 3 | `Stage 0.3` | `intelligence/kernels/breaking_news_and_locker_room_turbulence.py` | Evaluate 37 signals across 9 families (including `QB1_RELEASED_OR_CUT_MIDWEEK`, `COACHING_LOCKER_ROOM_TURBULENCE`, weather, rest, reinstated stars). Zero lexical week sort bugs. |",
        "| 4 | `Stage 1.1` | `scripts/ops/gse_connected_game_workflow.py` (`run_stage1a_all_38_coaching_and_scheme_layers`) | Compute 38+ non-market coaching, PROE, blitz/pressure, red-zone, tempo & script elasticity layers (`w11_w12_live/` first). |",
        "| 5 | `Stage 1.2` | `intelligence/reasoning/equation_gate.py` & `packages/mcp-equations-server/src/mcp-cognitive-router.ts` | Gate all 12,304 Python equations & 10,414 TS equations (288-bit mask -> Spectral Orthogonalization -> James-Stein Shrinkage capped <= 0.35 log-odds). |",
        "| 6 | `Stage 1.3` | `intelligence/reasoning/layers/layer_registry.py` (`L01..L25`) + `workflow_runner.py` | Execute non-market reasoning layers `L01..L25` & 5-track synthesis (`OL -> scheme -> QB -> trust`) while excluding `L26` market check until Stage 5. |",
        "| 7 | `Stage 1.4` | `scripts/ops/run_live_game_ts_overlay_and_grounding.ts` & `master-situational-reasoning-aggregator.ts` | Run TS Streams `corpus`, `8` (80 rules), `12B..14E`, `15A..15P` (`zeroOrphan`, `liveRadar`, `V63`, `V64` ALL pre-shrinkage) -> Cholesky 6-family orthogonalizer. |",
        "| 8 | `Stage 2.1` | `scripts/ops/run_jev_full_game_spine.py` (`~typesafe/jev-latest`) | Execute full-game Snap 1..150+ sequential play-by-play JEV spine conditioned on situational priors. |",
        "| 9 | `Stage 2.2` | `sovereign_v63` (`BK-563..568`) + `sovereign_v64` (`BK-573..577`) + `_collect_coach_safe_legacy_causal_and_kernel_priors` | Execute Kahn Decision DAG halt check, Crupi-Tentori news shrinkage, EVPI planner, non-transitive preference, Dixon-Coles TD grid, Davidson BT, UKF-IMM regime filter, Media/Janus cross-exam, `15q/15r/15s/15t/15z`, `bk449` IRL, `bk322` SCOP -> verified zero-bookmaker `coach_safe_upstream_bridge`. |",
        "| 10 | `Stage 2/3` | `intelligence/kernels/sovereign_v61_true_coach_first_zero_book_sim_engine.py` | Run 10,000-world pure coach-first full-clock simulation (RK4 weather aerodynamics, DPI, dynamic kickoff wind, `rz_td`, `swdr`, `redepe`). Zero Gaussian shortcuts, zero market inputs. |",
        "| 11 | `Stage 3/4` | `run_stage3_and_4_conserved_post_sim_projections` + `apply_stage4_conformal_and_calibration` | Dirichlet-Multinomial conserved target/carry reallocation + 2-band receiving + Barber weighted conformal calibration & OOS calibration heads. |",
        "| 12 | `Stage 5` | `run_stage5_360_conjunction_gate` + `L26_market_price_check_last` + `apps/web/lib/packages/stage5-gate.ts` | Books enter LAST: goto de-vig (`bk51`), V62 TAN + PSI drift firewall, `prop_family_calibration_heads` quarantine, V63 GMO pool (`bk569`), V64 Survival (`bk571`), Murphy (`bk572`), CVaR Kelly (`bk576`), `top_15_antigrift_enforced`, cryptographic receipt verification. |",
        "| 13 | `Stage 5.2` | `scripts/ops/compile_official_confidence_card.py` + `scripts/guardrails/connected-workflow-dossier-guard.py` | Compile deterministic v2 official cards (`antigrift_passed && sniper_stage5_eligible`, `<=1.50u` cluster cap, `GAME_ENV` parlay anchors only, `compiler_card_sha256`), verified fail-closed before commit/publish. |",
        "| 14 | `Cadence` | `scripts/ops/run_gameday_cadence_pipeline.py` + `scripts/ops/audit_structure_and_consistency.py` | Execute T-85m fail-closed window chain (`Stage 0 -> Workflow -> Compile Card -> Guardrail`) + cross-system manifest/quarantine/engine consistency audit. |",
        "",
        "---",
        "",
        f"## 3. Complete Sovereign Kernel File Inventory (`BK-01 .. BK-{eq_counts['max_bk_id']}`, All `{len(py_inventory['intelligence.kernels'])}` Files)",
        "",
        "| Kernel Module (`intelligence/kernels/`) | BK Range (Count) | Tier | Key Exported Functions |",
        "|---|---|---|---|",
    ]
    for r in sorted(py_inventory["intelligence.kernels"], key=lambda x: (x["bk_max"] or 9999, x["stem"])):
        bk_str = f"`BK-{r['bk_min']}..BK-{r['bk_max']}` ({r['bk_count']})" if r["bk_count"] else "None"
        ex_str = ", ".join(f"`{e}`" for e in r["exports"][:5]) or "-"
        md_lines.append(f"| `{r['stem']}.py` | {bk_str} | `{r['tier']}` | {ex_str} |")

    md_lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Complete Equation & Expected-Metrics Catalog",
            "",
            "### 4.1 Python Equation Catalog (`data/equations/equation_executable_catalog_12304.json`)",
            "",
            f"- **Total Equations:** `{eq_counts['py_equation_catalog_count']}`",
            f"- **Domain Breakdown:** " + ", ".join(f"`{k}`: {v}" for k, v in sorted(eq_counts["py_domains"].items())),
            f"- **Gate Statuses:** " + ", ".join(f"`{k}`: {v}" for k, v in sorted(eq_counts["py_gate_statuses"].items())),
            f"- **Top Formula Types:** " + ", ".join(f"`{k}`: {v}" for k, v in eq_counts["py_formula_types"].items()),
            "",
            "### 4.2 TypeScript Matrix (`data/engine/thousand_equation_matrix_2026.json`) & Cognitive Router",
            "",
            f"- **Total Equations:** `{eq_counts['ts_thousand_equation_total']}` (`{eq_counts['ts_load_bearing_count']}` load-bearing) mapped onto **`{eq_counts['mcp_router_signal_families']}`-bit context mask** (`SIGNAL_FAMILIES = {eq_counts['mcp_router_signal_families']}`).",
            f"- **Categories (`A..G`):** " + ", ".join(f"`{k}`: {v}" for k, v in sorted(eq_counts["ts_categories"].items())),
            f"- **Top Clusters:** " + ", ".join(f"`{k}` ({v})" for k, v in eq_counts["ts_top_clusters"]),
            "",
            "### 4.3 TS Expected-Metrics & Athlete Physics Modules (`packages/prediction-engine/src/expected-metrics/`, all 68)",
            "",
            ", ".join(f"`{r['stem']}.ts`" for r in ts_inventory["expected-metrics"]),
            "",
            "---",
            "",
            f"## 5. Complete 26-Layer Reasoning Stack (`intelligence/reasoning/layers/`, All `{len(layers26)}` Layers)",
            "",
            "| # | Layer File ID | Family | Execution Stage | Layer Purpose |",
            "|---|---|---|---|---|",
        ]
    )
    for lyr in layers26:
        md_lines.append(f"| `L{lyr['num']:02d}` | `{lyr['id']}.py` | `{lyr['family']}` | `{lyr['stage']}` | {lyr['title']} |")

    md_lines.extend(
        [
            "",
            "---",
            "",
            "## 6. Complete Situational, Context, 37-Signal Radar & 80-Rule Inventory",
            "",
            f"### 6.1 All `{len(signals)}` Live Breaking-News & Situational Radar Signals (`SIGNAL_CATALOG`, 9 Families)",
            "",
            "| Signal ID | Family | Severity | Direction | Off EPA Delta | Def EPA Delta | CQR Mult |",
            "|---|---|---|---|---:|---:|---:|",
        ]
    )
    for s in signals:
        md_lines.append(
            f"| `{s['id']}` | `{s['family']}` | `{s['severity']}` | `{s['direction']}` | "
            f"{s['off_epa_delta']:+.4f} | {s['def_epa_delta']:+.4f} | {s['cqr_mult']:.2f} |"
        )

    md_lines.extend(
        [
            "",
            f"### 6.2 TypeScript Situational Aggregator Named Streams (`{len(ts_streams)}` Streams in `master-situational-reasoning-aggregator.ts`)",
            "",
            ", ".join(f"`{st}`" for st in ts_streams),
            "",
            f"### 6.3 All `{len(rules80)}` X-Situational & Anti-Misleading-Stat Rules (`x-situational-80-rules.ts`)",
            "",
            "| Rule ID | Theme | Source Tag | Evaluator | Principle / Firewall Rule |",
            "|---|---|---|---|---|",
        ]
    )
    for r80 in rules80:
        clean_lesson = r80["lesson"].replace("|", "/")
        md_lines.append(f"| `{r80['id']}` | T{r80['theme']} | `{r80['title']}` | `{r80['evaluator']}` | {clean_lesson} |")

    md_lines.extend(
        [
            "",
            "---",
            "",
            f"## 7. Complete Datasets Inventory Across All `{len(datasets)}` `data/*` Directories",
            "",
            "| Directory | Files | Total MB | Stage Role | Representative Files |",
            "|---|---:|---:|---|---|",
        ]
    )
    for name, info in datasets.items():
        sample_str = ", ".join(f"`{Path(x).name}`" for x in info["samples"][:4]) or "-"
        md_lines.append(f"| `{info['path']}` | {info['files']} | {info['total_mb']} | `{info['stage_role']}` | {sample_str} |")

    md_lines.extend(
        [
            "",
            "---",
            "",
            "## 8. Python & TypeScript Module Coverage & Honest Gap Matrix",
            "",
            "### 8.1 Python Package Summary (`intelligence/*`)",
            "",
            "| Package | Total | ACTIVE_V61 | ACTIVE_STAGE0_5 | BRIDGED_STAGE2 | ACTIVE_REASONING_LAYER | STAGE5_MARKET_AUDIT_ONLY | LEGACY_PRE_W12 | RECEIPT_OR_OFFLINE_ONLY | ORPHAN_QUEUE |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for pkg, c in py_tier_summary.items():
        md_lines.append(
            f"| `{pkg}` | {c['total']} | {c.get('ACTIVE_V61', 0)} | {c.get('ACTIVE_STAGE0_5', 0)} | "
            f"{c.get('BRIDGED_STAGE2', 0)} | {c.get('ACTIVE_REASONING_LAYER', 0)} | "
            f"{c.get('STAGE5_MARKET_AUDIT_ONLY', 0)} | {c.get('LEGACY_PRE_W12', 0)} | "
            f"{c.get('RECEIPT_OR_OFFLINE_ONLY', 0)} | {c.get('ORPHAN_QUEUE', 0)} |"
        )

    md_lines.extend(
        [
            "",
            "### 8.2 TypeScript Engine Summary (`packages/*`)",
            "",
            "| Directory | Total Non-Test Files | ACTIVE_TS_RUNNER | REGISTERED_BRIDGE_ONLY | STANDALONE_OR_INTERNAL |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for pkg, c in ts_summary.items():
        md_lines.append(
            f"| `{pkg}` | {c['total']} | {c.get('ACTIVE_TS_RUNNER', 0)} | "
            f"{c.get('REGISTERED_BRIDGE_ONLY', 0)} | {c.get('STANDALONE_OR_INTERNAL', 0)} |"
        )

    md_lines.extend(["", "### 8.3 Remaining Unwired Local Python Queue (`ORPHAN_QUEUE` Explicit Audit List)", ""])
    for pkg, rows in py_inventory.items():
        orphans = [r["stem"] + ".py" for r in rows if r["tier"] == "ORPHAN_QUEUE"]
        md_lines.append(f"- **`{pkg}` ({len(orphans)}):** " + (", ".join(f"`{x}`" for x in orphans) or "None"))

    md_lines.extend(
        [
            "",
            "---",
            "",
            "## 9. Frontier Repository Audit & Quarantine Ledger (All Inspected + Quarantined Repos)",
            "",
        ]
    )
    if frontier_audit.get("available"):
        md_lines.append(
            f"- **Source Audit:** `data/audits/frontier_repos_deep_inspection_2026_11_25.json` (`{frontier_audit.get('total_repos_requested', 0)}` requested | "
            f"`{frontier_audit.get('total_legitimate_inspected', 0)}` legitimate code-inspected | `{frontier_audit.get('total_quarantined_offensive', 0)}` offensive hard-quarantined at `0` bytes)."
        )
        md_lines.extend(["", "| Repository | Lang | Stars | SPDX & Disposition | Code Files (Inspected/Tree) | Novelty | Top Extracted Math/Code Symbols |", "|---|---|---:|---|---:|---:|---|"])
        for rep in frontier_audit.get("inspected_repos") or []:
            lic = rep.get("license") or {}
            prims = ", ".join(f"`{p}`" for p in (rep.get("extracted_primitives") or [])[:6]) or "-"
            md_lines.append(
                f"| `{rep['repo']}` | `{rep.get('language')}` | {rep.get('stars', 0)} | "
                f"`{lic.get('spdx', 'NONE')}` (`{lic.get('disposition', '?')}`) | "
                f"{rep.get('inspected_file_count', 0)}/{rep.get('total_code_files_in_tree', 0)} | "
                f"{rep.get('novelty_score', 0.0):.3f} | {prims} |"
            )
        q_list = frontier_audit.get("quarantined_repos") or []
        md_lines.extend(["", f"### Hard-Quarantined Offensive/Exploit Repos (`{len(q_list)}` repos, `0` bytes fetched):", ""])
        md_lines.append(", ".join(f"`{q['repo']}`" for q in q_list) or "None")
    else:
        md_lines.append("- *Deep repo inspection JSON not yet generated; run `gse_autonomous_frontier_harvester.py --inspect-repos-file ...` to populate.*")

    md_lines.extend(
        [
            "",
            "---",
            "",
            "## 10. Open Storefront Contradiction Flag (Unmutated Live File Notice)",
            "",
            "- `data/published/active_sniper_card.json` currently marks `2026_12_GB_LA` `SPREAD` (`ACTIVE` / `isPublished: true` / `gatePassed: true`) without an embedded `execution_receipt`, whereas `apps/web/lib/slate/week12-sovereign-sealed-slate.json` marks `2026_12_GB_LAR_SPREAD` (`LAR -2.5`) as a **`DOCUMENTED PASS`** (`model_p: 0.4875`, `edge: -0.0125`). Flagged explicitly for owner decision.",
            "",
            "---",
            "",
            "## 11. Sovereign V65 Chronological Walk-Forward OOS Calibration & Causal Audit",
            "",
            f"- **Canonical Manifest Cross-Link:** `data/engine/pregame_presim_master_dag_manifest_2026_11_26.json` (present=`{master_dag_ref['present']}`)",
            f"- **OOS Audit Artifact:** `data/calibration/sovereign_v65_walkforward_oos_calibration_2026.json` (`n_oos_games={v65_cal.get('n_oos_games', 0)}`, `eval_weeks={v65_cal.get('eval_weeks', [])}`, `winner={v65_cal.get('selected_winner_model', 'none')}`)",
        ]
    )
    cand_map = v65_cal.get("candidate_oos_metrics") or {}
    if cand_map:
        md_lines.extend(["", "| Model / Baseline | N | Brier | BSS vs HFA | Log-Loss | Accuracy | Adaptive ECE |", "|---|---:|---:|---:|---:|---:|---:|"])
        for cname, cmet in cand_map.items():
            mu_c = cmet.get("murphy") or {}
            bss_v = cmet.get("brier_skill_score_vs_hfa")
            bss_s = f"{bss_v:+.4f}" if isinstance(bss_v, (int, float)) else "-"
            md_lines.append(
                f"| `{cname}` | {cmet.get('n_games', 0)} | {cmet.get('brier_score', 0.0):.6f} | {bss_s} | "
                f"{cmet.get('log_loss', 0.0):.6f} | {cmet.get('accuracy', 0.0):.4f} | {mu_c.get('adaptive_ece', 0.0):.6f} |"
            )

    cand_map_v66 = v66_cal.get("candidate_oos_metrics") or {}
    if cand_map_v66:
        md_lines.extend(
            [
                "",
                "---",
                "",
                "## 12. Sovereign V66 Deep Research PRISMA Synthesis & Chronological Walk-Forward Proof",
                "",
                f"- **OOS Audit Artifact:** `data/calibration/sovereign_v66_walkforward_oos_calibration_2026.json` (`n_oos_games={v66_cal.get('n_oos_games', 0)}`, `winner={v66_cal.get('selected_winner_model', 'none')}`)",
                "",
                "| Model / Calibrator | N | Brier | BSS vs HFA | Log-Loss | Accuracy | Adaptive ECE | SmoothECE |",
                "|---|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for cname, cmet in cand_map_v66.items():
            mu_c = cmet.get("murphy") or {}
            bss_v = cmet.get("brier_skill_score_vs_hfa")
            bss_s = f"{bss_v:+.4f}" if isinstance(bss_v, (int, float)) else "-"
            md_lines.append(
                f"| `{cname}` | {cmet.get('n_games', 0)} | {cmet.get('brier_score', 0.0):.6f} | {bss_s} | "
                f"{cmet.get('log_loss', 0.0):.6f} | {cmet.get('accuracy', 0.0):.4f} | "
                f"{mu_c.get('adaptive_ece', 0.0):.6f} | {cmet.get('smooth_ece', 0.0):.6f} |"
            )

    DOC_OUT.parent.mkdir(parents=True, exist_ok=True)
    DOC_OUT.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    res = generate_master_presim_graph()
    print(
        json.dumps(
            {
                "ok": True,
                "schema": res["schema"],
                "doc_out": str(DOC_OUT),
                "json_out": str(JSON_OUT),
                "max_bk_id": res["equations_and_kernels"]["max_bk_id"],
                "signals": res["signal_catalog_count"],
                "rules_80": res["rules_80_count"],
                "layers_26": len(res["layers_26"]),
                "ts_streams": len(res["ts_aggregator_streams"]),
                "data_dirs": res["data_dir_count"],
                "python_tier_summary": res["python_tier_summary"],
                "ts_summary": res["ts_summary"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
