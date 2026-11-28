#!/usr/bin/env python3
"""Sanitized importer for `origin/intel/2026-11-27-plus` (`PR #1310`).

Copies pure code, offline unit tests, fixtures, small CSV/JSONL exports, and
research/patent docs onto `main` without ever copying cookie jars, SQLite rollback
journals/WAL locks, or oversized SQLite database binaries.
"""
from __future__ import annotations

import argparse
from pathlib import Path, PurePosixPath
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_SUBDIR = "intel/2026-11-27-plus"
MAX_ALLOWED_BLOB_BYTES = 524_288

BANNED_FILENAMES = frozenset({
    "ud_cookies.txt",
    "cookies.txt",
    "cookies.json",
})
PRESERVED_LOCAL_PATHS = frozenset({
    "engines/leadlag.py",
})
BANNED_SUFFIXES = (
    "_cookies.txt",
    ".db",
    ".db-journal",
    ".db-wal",
    ".db-shm",
    ".pyc",
)
ALLOWED_TEXT_EXTENSIONS = frozenset({
    ".py",
    ".md",
    ".txt",
    ".csv",
    ".json",
    ".jsonl",
    ".yml",
    ".yaml",
})


def is_allowed_intel_blob(rel_path: str, size_bytes: int) -> bool:
    """Return True iff `rel_path` (under `intel/2026-11-27-plus`) is clean and non-binary."""
    norm = str(rel_path or "").strip().replace("\\", "/")
    if not norm or ".." in norm.split("/"):
        return False
    lower = norm.lower()
    name = PurePosixPath(lower).name
    if name in BANNED_FILENAMES:
        return False
    if any(lower.endswith(sfx) for sfx in BANNED_SUFFIXES):
        return False
    if int(size_bytes) > MAX_ALLOWED_BLOB_BYTES:
        return False
    ext = PurePosixPath(lower).suffix
    return ext in ALLOWED_TEXT_EXTENSIONS


def resolve_sanitized_target_path(repo_root: Path, rel_path: str) -> Path:
    """Map an allowed path inside `intel/2026-11-27-plus` onto its `main` destination."""
    norm = str(rel_path or "").strip().replace("\\", "/").lstrip("/")
    p = PurePosixPath(norm)
    lower = norm.lower()
    if lower.endswith(".md") or p.parts[:2] == ("docs", "patents"):
        docs_sub = norm[5:] if norm.startswith("docs/") else norm
        return repo_root / "docs" / "data-sources" / "research" / "2026-11-27" / "intel-plus" / docs_sub
    return repo_root / "intelligence" / "intel_plus_2026_11_27" / norm


def _list_git_blobs(repo_root: Path, git_ref: str) -> List[Tuple[str, int]]:
    tree_spec = f"{git_ref}:{SOURCE_SUBDIR}"
    proc = subprocess.run(
        ["git", "ls-tree", "-r", "-l", tree_spec],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=True,
    )
    entries: List[Tuple[str, int]] = []
    for line in proc.stdout.splitlines():
        if not line.strip() or "\t" not in line:
            continue
        meta, rel = line.split("\t", 1)
        parts = meta.split()
        if len(parts) < 4 or parts[1] != "blob":
            continue
        size_val = int(parts[3]) if parts[3].isdigit() else MAX_ALLOWED_BLOB_BYTES + 1
        entries.append((rel.strip(), size_val))
    return entries


def import_sanitized_tree(
    repo_root: Path = REPO_ROOT,
    git_ref: str = "origin/intel/2026-11-27-plus",
    *,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Selectively extract clean files from `origin/intel/2026-11-27-plus` onto the workspace."""
    entries = _list_git_blobs(repo_root, git_ref)
    imported: List[str] = []
    skipped: List[Dict[str, Any]] = []

    for rel, size_val in entries:
        norm_rel = str(rel or "").strip().replace("\\", "/")
        if norm_rel in PRESERVED_LOCAL_PATHS and (resolve_sanitized_target_path(repo_root, norm_rel)).exists():
            skipped.append({"path": rel, "size_bytes": size_val, "reason": "PRESERVED_LOCAL_BUGFIX"})
            continue
        if not is_allowed_intel_blob(rel, size_val):
            skipped.append({"path": rel, "size_bytes": size_val, "reason": "RULE_097_OR_BINARY_EXCLUSION"})
            continue
        dest = resolve_sanitized_target_path(repo_root, rel)
        blob_proc = subprocess.run(
            ["git", "show", f"{git_ref}:{SOURCE_SUBDIR}/{rel}"],
            cwd=str(repo_root),
            capture_output=True,
            check=True,
        )
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(blob_proc.stdout)
        imported.append(dest.relative_to(repo_root).as_posix())

    # Ensure package init markers exist so Python/AST scanners index every module cleanly.
    if not dry_run:
        pkg_root = repo_root / "intelligence" / "intel_plus_2026_11_27"
        for d in (pkg_root, pkg_root / "engines", pkg_root / "engines" / "tests"):
            d.mkdir(parents=True, exist_ok=True)
            init_f = d / "__init__.py"
            if not init_f.exists():
                init_f.write_text('"""Sanitized import from origin/intel/2026-11-27-plus."""\n', encoding="utf-8")

    return {
        "git_ref": git_ref,
        "total_blobs_scanned": len(entries),
        "imported_count": len(imported),
        "skipped_count": len(skipped),
        "skipped": skipped,
        "dry_run": dry_run,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Import sanitized intel/2026-11-27-plus artifacts onto main.")
    ap.add_argument("--git-ref", default="origin/intel/2026-11-27-plus")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    summary = import_sanitized_tree(REPO_ROOT, args.git_ref, dry_run=bool(args.dry_run))
    print(
        f"Imported {summary['imported_count']} clean files, "
        f"skipped {summary['skipped_count']} blocked/binary files from {summary['git_ref']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
