#!/usr/bin/env python3
"""Stage 1 (Discover): Deterministic multi-root SKILL.md indexer.

Scans default roots (~/.hermes/skills, ~/.gemini/config/skills, ~/.agents/skills,
./.agents/skills, ./skills) plus any paths passed via --roots or SKILL_LIBRARIAN_ROOTS, parses
SKILL.md YAML frontmatter using Python 3.11+ stdlib only, computes SHA-256
hashes, and emits deterministic skills-index.json with duplicate precedence
reporting and malformed frontmatter resilience.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _common import (  # noqa: E402
    FrontmatterError,
    parse_skill_frontmatter,
    sha256_file,
    split_env_roots,
    to_posix_str,
    utc_now_floored,
    write_json_lf,
)


def default_skill_roots(workspace_root: Path) -> list[Path]:
    """Return canonical default skill roots ordered from workspace-local to global."""
    home = Path.home()
    return [
        workspace_root / "skills",
        workspace_root / ".agents" / "skills",
        home / ".gemini" / "config" / "skills",
        home / ".gemini" / "skills",
        home / ".agents" / "skills",
        home / ".hermes" / "skills",
    ]


def _list_bundled_files(folder: Path) -> list[str]:
    if not folder.is_dir():
        return []
    rel_files: list[str] = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or p.suffix in (".pyc", ".pyo"):
            continue
        rel_files.append(to_posix_str(p.relative_to(folder.parent)))
    rel_files.sort()
    return rel_files


def _discover_skill_dirs_in_root(root_path: Path) -> list[Path]:
    if not root_path.exists() or not root_path.is_dir():
        return []
    # Support both a root containing skill subdirectories AND a direct skill folder
    if (root_path / "SKILL.md").is_file():
        return [root_path]
    candidates: list[Path] = []
    try:
        children = sorted(root_path.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return []
    for child in children:
        try:
            if child.is_dir() and (child / "SKILL.md").is_file():
                candidates.append(child)
        except OSError:
            continue
    return candidates


def build_skills_index(
    *,
    workspace_root: Path | None = None,
    extra_roots: list[str | Path] | None = None,
    env_roots_raw: str | None = None,
    include_defaults: bool = True,
) -> dict[str, Any]:
    """Scan configured skill roots and return a deterministic skills-index dict."""
    ws = (workspace_root or Path.cwd()).resolve()
    ordered_raw_roots: list[Path] = []

    if extra_roots:
        for r in extra_roots:
            for part in (split_env_roots(r) if isinstance(r, str) else [str(r)]):
                p = Path(part).expanduser()
                if not p.is_absolute():
                    p = ws / p
                ordered_raw_roots.append(p)

    env_val = env_roots_raw if env_roots_raw is not None else os.environ.get("SKILL_LIBRARIAN_ROOTS", "")
    for part in split_env_roots(env_val):
        p = Path(part).expanduser()
        if not p.is_absolute():
            p = ws / p
        ordered_raw_roots.append(p)

    if include_defaults:
        ordered_raw_roots.extend(default_skill_roots(ws))

    # Deduplicate exact same root string/path while keeping junctions to shared targets reportable
    deduped_roots: list[Path] = []
    seen_root_keys: set[str] = set()
    for root in ordered_raw_roots:
        norm_key = os.path.normcase(os.path.abspath(str(root)))
        if norm_key not in seen_root_keys:
            seen_root_keys.add(norm_key)
            deduped_roots.append(root)

    skills_by_name: dict[str, dict[str, Any]] = {}
    duplicates: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for rank, root_path in enumerate(deduped_roots):
        root_str = to_posix_str(root_path)
        for skill_dir in _discover_skill_dirs_in_root(root_path):
            skill_md = skill_dir / "SKILL.md"
            skill_md_str = to_posix_str(skill_md)
            try:
                raw_text = skill_md.read_text(encoding="utf-8")
                fm = parse_skill_frontmatter(raw_text)
                digest = sha256_file(skill_md)
            except (OSError, UnicodeDecodeError, FrontmatterError) as exc:
                errors.append({"path": skill_md_str, "error": str(exc)})
                continue

            name = str(fm["name"])
            if name in skills_by_name:
                winner = skills_by_name[name]
                duplicates.append(
                    {
                        "name": name,
                        "kept_path": winner["skill_md_path"],
                        "shadowed_path": skill_md_str,
                        "kept_root_rank": winner["precedence_rank"],
                        "shadowed_root_rank": rank,
                    }
                )
                continue

            skills_by_name[name] = {
                "name": name,
                "description": str(fm["description"]),
                "compatibility": str(fm.get("compatibility", "")),
                "metadata": dict(fm.get("metadata") or {}),
                "skill_dir": to_posix_str(skill_dir),
                "skill_md_path": skill_md_str,
                "sha256": digest,
                "scripts": _list_bundled_files(skill_dir / "scripts"),
                "references": _list_bundled_files(skill_dir / "references"),
                "source_root": root_str,
                "precedence_rank": rank,
            }

    iso_now, _ = utc_now_floored()
    sorted_skills = [skills_by_name[k] for k in sorted(skills_by_name.keys())]

    return {
        "schema_version": 1,
        "generated_at": iso_now,
        "configured_roots": [to_posix_str(r) for r in deduped_roots],
        "skills": sorted_skills,
        "duplicates": duplicates,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Index installed Agent Skills across configured roots into skills-index.json."
    )
    parser.add_argument(
        "--roots",
        nargs="*",
        default=[],
        help="Additional skill roots (highest precedence, in order given).",
    )
    parser.add_argument(
        "--no-default-roots",
        action="store_true",
        help="Scan only --roots and SKILL_LIBRARIAN_ROOTS without default roots.",
    )
    parser.add_argument(
        "--workspace-root",
        default=".",
        help="Workspace root directory (default: current directory).",
    )
    parser.add_argument(
        "--output",
        default=".skill-librarian/skills-index.json",
        help="Output path for skills-index.json.",
    )
    parser.add_argument(
        "--stdout",
        action="store_true",
        help="Also print generated JSON to stdout.",
    )
    args = parser.parse_args(argv)

    ws = Path(args.workspace_root).resolve()
    out_path = Path(args.output)
    if not out_path.is_absolute():
        out_path = ws / out_path

    index_payload = build_skills_index(
        workspace_root=ws,
        extra_roots=args.roots,
        include_defaults=not args.no_default_roots,
    )
    write_json_lf(out_path, index_payload)
    if args.stdout:
        import json

        print(json.dumps(index_payload, indent=2))
    else:
        print(
            f"Indexed {len(index_payload['skills'])} skill(s) -> {to_posix_str(out_path)} "
            f"(duplicates={len(index_payload['duplicates'])}, errors={len(index_payload['errors'])})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
