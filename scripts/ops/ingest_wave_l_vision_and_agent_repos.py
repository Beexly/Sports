#!/usr/bin/env python3
"""Wave L 8-Repo Computer-Vision, Workspace Canvas, Stitch UI & Browser/HAR Intelligence Catalog."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN_SINGLE_WRITER = (REPO_ROOT / "brain" / "mind.jsonl").resolve()

OUT_CATALOG = REPO_ROOT / "data" / "engine" / "wave_l_8_repo_vision_agent_catalog_2026_11_23.json"
OUT_SHARD = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_l_8_repos_vision_agent_browser.jsonl"

_ASCII_SUBS = (("\u2014", "--"), ("\u2013", "-"), ("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'))


def _clean_ascii(val: Any) -> str:
    txt = str(val if val is not None else "")
    for a, b in _ASCII_SUBS:
        txt = txt.replace(a, b)
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"(?:[A-Za-z]:)?[/\\]+Users[/\\]+[^\s\"'`]+", "<redacted_path>", txt, flags=re.I).strip()


WAVE_L_REPOS: list[dict[str, Any]] = [
    {
        "slug": "roboflow/supervision",
        "url": "https://github.com/roboflow/supervision",
        "domain": "cv_sports_tracking",
        "stars": 51708,
        "language": "Python",
        "license": "MIT",
        "status": "WIRED_EXECUTABLE",
        "gse_role": "ByteTrack multi-object player tracking and Detections anchors in intelligence/vision/roboflow_sports_supervision_pipeline.py.",
    },
    {
        "slug": "roboflow/sports",
        "url": "https://github.com/roboflow/sports",
        "domain": "cv_sports_tracking",
        "stars": 5514,
        "language": "Python",
        "license": "MIT",
        "status": "WIRED_EXECUTABLE",
        "gse_role": "NFLViewTransformer broadcast homography, JerseyTeamClusterer, and 2D Voronoi pitch control wired directly into spatial_tracking_graph_physics.py.",
    },
    {
        "slug": "toeverything/AFFiNE",
        "url": "https://github.com/toeverything/AFFiNE",
        "domain": "workspace_knowledge_canvas",
        "stars": 77451,
        "language": "TypeScript",
        "license": "MIT_WITH_ENTERPRISE_EXCLUSION",
        "status": "WIRED_EXPORTER",
        "gse_role": "Portable BlockSuite edgeless canvas & Markdown knowledge exporter in intelligence/corpus/affine_knowledge_canvas_exporter.py.",
    },
    {
        "slug": "milind-soni/OpenMausBot",
        "url": "https://github.com/milind-soni/OpenMausBot",
        "domain": "agentic_sandbox_ops",
        "stars": 27220,
        "language": "TypeScript",
        "license": "Apache-2.0",
        "status": "INGESTED_SANDBOX_REFERENCE",
        "gse_role": "Isolated sandbox VM agent task pattern mapped as zero-local-privilege verification architecture in GSE ops.",
    },
    {
        "slug": "google-labs-code/stitch-skills",
        "url": "https://github.com/google-labs-code/stitch-skills",
        "domain": "stitch_ui_skills",
        "stars": 12346,
        "language": "TypeScript",
        "license": "Apache-2.0",
        "status": "INGESTED_DESIGN_SYSTEM",
        "gse_role": "Official Agent Skills spec for Google Stitch UI tokens & multi-screen apps/web storefront polish.",
    },
    {
        "slug": "vercel-labs/agent-browser",
        "url": "https://github.com/vercel-labs/agent-browser",
        "domain": "agent_browser_qa",
        "stars": 53640,
        "language": "Rust",
        "license": "Apache-2.0",
        "status": "INGESTED_QA_TOOLING",
        "gse_role": "Rust agent-browser CLI workflow for verified public-route visual regression & Stripe/Whop funnel QA.",
    },
    {
        "slug": "davideast/stitch-mcp",
        "url": "https://github.com/davideast/stitch-mcp",
        "domain": "stitch_ui_mcp",
        "stars": 984,
        "language": "TypeScript",
        "license": "Apache-2.0",
        "status": "CROSSLINKED_WAVE_H",
        "gse_role": "Cross-linked Stitch MCP CLI bridging Google Stitch screens to apps/web components.",
    },
    {
        "slug": "kalil0321/reverse-api-engineer",
        "url": "https://github.com/kalil0321/reverse-api-engineer",
        "domain": "har_api_contract_extraction",
        "stars": 4247,
        "language": "Python",
        "license": "MIT",
        "status": "WIRED_EXECUTABLE",
        "gse_role": "Fail-closed credential-stripping HAR -> typed API schema extractor in intelligence/ingest/har_api_contract_extractor.py.",
    },
]


def write_wave_l_8_repo_artifacts() -> dict[str, Any]:
    if OUT_SHARD.resolve() == FORBIDDEN_SINGLE_WRITER:
        raise ValueError("Refusing to write directly to single-writer brain/mind.jsonl")
    OUT_CATALOG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SHARD.parent.mkdir(parents=True, exist_ok=True)

    clean = [{k: (_clean_ascii(v) if isinstance(v, str) else v) for k, v in r.items()} for r in WAVE_L_REPOS]
    payload: dict[str, Any] = {
        "schema": "gse.wave_l_8_repo_catalog.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "unique_repo_count": len(clean),
        "repositories": clean,
    }
    payload["catalog_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    OUT_CATALOG.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")

    with OUT_SHARD.open("w", encoding="ascii", errors="replace") as fh:
        for r in clean:
            fh.write(json.dumps({"record_type": "wave_l_repo_intelligence", **r}, ensure_ascii=True) + "\n")

    return {"ok": True, "unique_repo_count": len(clean), "catalog_rel": "data/engine/wave_l_8_repo_vision_agent_catalog_2026_11_23.json"}


def main() -> int:
    print(json.dumps(write_wave_l_8_repo_artifacts(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
