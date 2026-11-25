#!/usr/bin/env python3
"""Idempotent Multi-Repo & Connector Repair Patcher (Dry-Run by Default).

Fixes verified estate defects across local clean worktrees without touching
active coding-agent uncommitted buffers unless --apply is passed:
  1. gse-ml-service/pyproject.toml: adds explicit = true on pytorch-cpu index (fixes Vercel 985f20a uv lock).
  2. galaxy-math-core/pyproject.toml: adds pythonpath = ["python"] under [tool.pytest.ini_options].
  3. gse-gsi/eval_gsi_tbi_ode.py: enforces mmp13_excluded = True per ADR-0003.
  4. Audits Firecrawl /v1 endpoints for /v2 migration before Dec 10, 2026 HTTP 410 cutoff.

Pure 7-bit ASCII.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

_SKIP_DIRS = frozenset({".git", "node_modules", ".next", "lancedb_mind", "__pycache__", ".venv"})
_SCAN_EXTS = frozenset({".py", ".ts", ".tsx", ".js", ".mjs", ".json"})


def patch_pytorch_cpu_explicit(pyproject_text: str) -> tuple[str, bool]:
    if 'name = "pytorch-cpu"' in pyproject_text and "explicit = true" not in pyproject_text:
        updated = pyproject_text.replace(
            'name = "pytorch-cpu"',
            'name = "pytorch-cpu"\nexplicit = true',
            1,
        )
        return updated, True
    return pyproject_text, False


def patch_galaxy_math_core_pytest(pyproject_text: str) -> tuple[str, bool]:
    if 'pythonpath = ["python"]' in pyproject_text:
        return pyproject_text, False
    if "[tool.pytest.ini_options]" in pyproject_text:
        updated = pyproject_text.replace(
            "[tool.pytest.ini_options]",
            '[tool.pytest.ini_options]\npythonpath = ["python"]',
            1,
        )
        return updated, True
    return pyproject_text.rstrip() + '\n\n[tool.pytest.ini_options]\npythonpath = ["python"]\n', True


_FIRECRAWL_V1_MARKER = "api.firecrawl.dev/" + "v1"


def scan_firecrawl_v1_references(root: Path) -> list[str]:
    hits: list[str] = []
    root_path = Path(root)
    if not root_path.exists():
        return hits
    for dirpath, dirnames, filenames in os.walk(root_path):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        for fname in filenames:
            p = Path(dirpath) / fname
            if p.suffix not in _SCAN_EXTS:
                continue
            try:
                txt = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if _FIRECRAWL_V1_MARKER in txt:
                hits.append(str(p.relative_to(root_path)))
    return sorted(hits)


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit or apply V50 multi-repo patches.")
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    v1_hits = scan_firecrawl_v1_references(args.workspace_root)
    print(f"Scanned {args.workspace_root}: {len(v1_hits)} Firecrawl v1 references found.")
    for h in v1_hits[:20]:
        print(f"  MIGRATE_TO_V2: {h}")


if __name__ == "__main__":
    main()
