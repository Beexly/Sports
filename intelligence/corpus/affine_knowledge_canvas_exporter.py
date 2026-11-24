"""AFFiNE BlockSuite Canvas + Knowledge-Graph Exporter (toeverything/AFFiNE).

Exports GSE's learned 10-season 8-family causal root-cause graph and equation lineage into a
portable pure-ASCII local-first AFFiNE Edgeless Canvas JSON + Markdown vault note without
any AGPL/BSL code coupling inside the GSE prediction runtime.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WEIGHTS_PATH = REPO_ROOT / "data" / "engine" / "learned_10season_factor_weights_2026.json"
DEFAULT_EVAL_PATH = REPO_ROOT / "data" / "eval" / "wave_l_10season_root_cause_and_weighting_benchmark_2026_11_23.json"
DEFAULT_CANVAS_MD = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "affine_gse_intelligence_canvas_2026_11_23.md"


def build_affine_edgeless_canvas(
    weights_path: Path = DEFAULT_WEIGHTS_PATH,
    eval_path: Path = DEFAULT_EVAL_PATH,
) -> dict[str, Any]:
    """Assemble AFFiNE BlockSuite-compatible edgeless surface nodes and causal edges."""
    wt = json.loads(weights_path.read_text(encoding="utf-8")) if weights_path.is_file() else {}
    ev = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.is_file() else {}
    solo = wt.get("family_solo_ablation") or {}
    lofo = wt.get("leave_one_family_out_ablation") or {}
    families = wt.get("intelligence_families") or {}

    nodes: list[dict[str, Any]] = [
        {
            "id": "gse_root_node",
            "type": "affine:shape",
            "xywh": [500, 40, 320, 110],
            "title": "GSE 10-Season Root-Cause Engine",
            "summary": {
                "spread_ats": (ev.get("game_walkforward_2018_2026") or {}).get("spread_ats", {}).get("overall", {}),
                "props_11_markets": (ev.get("player_props_8season_2018_2026_11markets") or {}).get("continuous_7_markets_2026_oos", {}).get("pooled", {}),
            },
        }
    ]
    edges: list[dict[str, Any]] = []

    for idx, (fam_name, feats) in enumerate(families.items()):
        nid = f"fam_{fam_name}"
        col_x = 60 + (idx % 4) * 320
        row_y = 220 + (idx // 4) * 200
        nodes.append({
            "id": nid,
            "type": "affine:note",
            "xywh": [col_x, row_y, 280, 150],
            "title": fam_name,
            "feature_count": len(feats),
            "solo_brier": (solo.get(fam_name) or {}).get("brier"),
            "lofo_marginal_brier": (lofo.get(fam_name) or {}).get("marginal_brier_contribution"),
        })
        edges.append({
            "id": f"edge_{nid}_to_root",
            "type": "affine:connector",
            "source": nid,
            "target": "gse_root_node",
            "label": f"LOFO={((lofo.get(fam_name) or {}).get('marginal_brier_contribution'))}",
        })

    return {
        "schema": "gse.affine_blocksuite_canvas.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "surface": {"nodes": nodes, "edges": edges},
    }


def export_affine_canvas(
    out_md_path: Path = DEFAULT_CANVAS_MD,
    weights_path: Path = DEFAULT_WEIGHTS_PATH,
    eval_path: Path = DEFAULT_EVAL_PATH,
) -> dict[str, Any]:
    """Write portable AFFiNE-compatible Markdown + BlockSuite JSON block artifact."""
    canvas = build_affine_edgeless_canvas(weights_path=weights_path, eval_path=eval_path)
    out_md_path.parent.mkdir(parents=True, exist_ok=True)
    nodes = canvas["surface"]["nodes"]
    edges = canvas["surface"]["edges"]
    lines = [
        "# GSE x AFFiNE Knowledge Canvas (Wave L 10-Season Root-Cause Graph)",
        "",
        f"- **Generated UTC:** `{canvas['generated_at_utc']}`",
        f"- **Canvas Nodes:** `{len(nodes)}` | **Causal Connector Edges:** `{len(edges)}`",
        "",
        "```json",
        json.dumps(canvas, indent=2, ensure_ascii=True),
        "```",
    ]
    out_md_path.write_text("\n".join(lines) + "\n", encoding="ascii", errors="replace")
    return {"ok": True, "nodes": len(nodes), "edges": len(edges), "out_path": str(out_md_path)}
