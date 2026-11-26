"""Tests for declarative Sovereign Kernel & MCP Catalog (`intelligence/sovereign_kernel_catalog.py`)."""
from __future__ import annotations

import pytest

from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.sovereign_kernel_catalog import (
    SOVEREIGN_KERNEL_CATALOG,
    build_catalog_readiness_snapshot,
    detect_bk_id_collisions,
    dispatch_catalog_tool,
    list_catalog_mcp_tools,
    list_catalog_surfaces,
    verify_catalog_integrity,
)


def test_catalog_integrity_and_surface_inventory() -> None:
    report = verify_catalog_integrity()
    assert report["ok"] is True, report
    assert report["duplicate_surfaces"] == []
    assert report["duplicate_tools"] == []
    assert report["missing_modules"] == []
    assert report["missing_callables"] == []
    assert report["surface_count"] == len(SOVEREIGN_KERNEL_CATALOG) >= 8

    surfaces = list_catalog_surfaces()
    surface_ids = {s["surface_id"] for s in surfaces}
    assert {"v62_tan_ids", "v63_frontier_dag", "v66_venn_abers", "v66_props", "v67_frontier", "v67_trap_radar"}.issubset(
        surface_ids
    )

    snap = build_catalog_readiness_snapshot()
    assert snap["proof_artifacts_present"] == snap["proof_artifacts_total"]
    assert all(info["module_present"] is True for info in snap["surfaces"].values())


def test_detect_bk_id_collisions_surfaces_v67_parallel_surfaces() -> None:
    collisions = detect_bk_id_collisions()
    for bk in ("BK-587", "BK-588", "BK-589", "BK-590", "BK-591", "BK-592"):
        assert bk in collisions
        assert "v67_frontier" in collisions[bk]
        assert "v67_trap_radar" in collisions[bk]


def test_catalog_dispatch_and_mcp_server_tool_parity() -> None:
    out_bounds = dispatch_catalog_tool(
        "gse_v67_shin_devig_and_sgp_bounds",
        {"decimal_odds": [1.5, 2.7], "leg_probs": [0.6, 0.55], "lower_tail_dep": 0.15},
    )
    assert out_bounds["ok"] is True
    assert out_bounds["shin"]["kernel_id"] == "BK-589"
    assert out_bounds["sgp"]["kernel_id"] == "BK-591"

    out_v67 = dispatch_catalog_tool("gse_evaluate_v67_hodgerank_bl_shin_tweedie_sgp_eprocess", {"seed": 20261126})
    assert out_v67["ok"] is True
    assert out_v67["bk587_hodgerank"]["kernel_id"] == "BK-587"

    out_trap = dispatch_catalog_tool("gse_evaluate_v67_flame_regin_trap_radar", {"seed": 20261126})
    assert out_trap["ok"] is True

    out_v66 = dispatch_catalog_tool("gse_evaluate_v66_venn_abers_beta_fwl_smoothece", {"seed": 20261126})
    assert out_v66["ok"] is True

    out_v68 = dispatch_catalog_tool("gse_evaluate_v68_verification_csp_travel", {"seed": 20261126})
    assert out_v68["ok"] is True
    assert out_v68["kernels"] == ["BK-593", "BK-594", "BK-595", "BK-596", "BK-597", "BK-598"]

    out_v68_slpo = dispatch_catalog_tool("gse_evaluate_v68_techrxiv15_slpo_marl_synergy_exchange", {"seed": 20261126})
    assert out_v68_slpo["ok"] is True
    assert out_v68_slpo["kernels_verified"] == ["BK-599", "BK-600", "BK-601", "BK-602", "BK-603", "BK-604"]

    out_v69 = dispatch_catalog_tool("gse_evaluate_v69_sportrxiv17_gravity_rotation_conformal_decoy", {"seed": 20261126})
    assert out_v69["ok"] is True
    assert out_v69["kernels_verified"] == ["BK-605", "BK-606", "BK-607", "BK-608", "BK-609", "BK-610", "BK-611", "BK-612"]

    with pytest.raises(KeyError, match="Unknown catalog tool"):
        dispatch_catalog_tool("non_existent_tool_xyz")

    mcp_names = {
        t["name"]
        for t in GSEIntelligenceMCPServer().list_tools(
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
        )
    }
    catalog_names = {t["name"] for t in list_catalog_mcp_tools()}
    missing = sorted(catalog_names - mcp_names)
    assert missing == [], f"Catalog tools missing from MCP server: {missing}"
