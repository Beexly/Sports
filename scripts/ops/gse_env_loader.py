#!/usr/bin/env python3
"""
Unified Worktree-Aware Secret & Environment Hydrator (Secret-Free Telemetry).

Resolves environment keys across:
  1. Already-present process environment (`os.environ`)
  2. Active repo/worktree `.env.local` and `.env`
  3. Common git main checkout `.env.local` & `.env` (via `git rev-parse --git-common-dir`)
  4. Hermes global runtime `~/.hermes/.env`

NEVER overwrites existing non-empty env vars and NEVER prints or returns secret values.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]


def _resolve_common_main_checkout(repo_root: Path) -> Path | None:
    """Resolve the shared main git checkout directory when running inside a worktree."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=str(repo_root),
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=4,
        ).strip()
        if out:
            common_dir = Path(out)
            if common_dir.name == ".git":
                return common_dir.parent
            return common_dir.parent
    except Exception:
        pass
    default_main = Path(r"C:\Users\Garrett\Sports")
    if default_main.is_dir() and default_main.resolve() != repo_root.resolve():
        return default_main
    return None


def _parse_env_file_into_environ(env_path: Path) -> int:
    """Load KEY=VALUE pairs into os.environ without overwriting existing non-empty vars."""
    if not env_path.is_file():
        return 0
    added = 0
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        clean_key = key.strip()
        if not clean_key or not (clean_key[0].isalpha() or clean_key[0] == "_"):
            continue
        if os.environ.get(clean_key, "").strip():
            continue
        clean_val = val.strip()
        if len(clean_val) >= 2 and clean_val[0] == clean_val[-1] and clean_val[0] in ("'", '"'):
            clean_val = clean_val[1:-1]
        os.environ[clean_key] = clean_val
        added += 1
    return added


def load_gse_env(repo_root: Path | None = None) -> dict[str, Any]:
    """Hydrate missing env vars across worktree, shared main repo, and Hermes env files."""
    root = (repo_root or REPO_ROOT).resolve()
    candidates: list[Path] = [
        root / ".env.local",
        root / ".env",
        root / "apps" / "web" / ".env.local",
    ]
    main_checkout = _resolve_common_main_checkout(root)
    if main_checkout is not None and main_checkout.resolve() != root:
        candidates.extend(
            [
                main_checkout / ".env.local",
                main_checkout / ".env",
                main_checkout / "apps" / "web" / ".env.local",
            ]
        )
    candidates.append(Path.home() / ".hermes" / ".env")

    seen: set[Path] = set()
    sources_loaded: list[str] = []
    keys_hydrated = 0
    for cand in candidates:
        resolved = cand.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        n = _parse_env_file_into_environ(resolved)
        if resolved.is_file():
            sources_loaded.append(str(resolved))
            keys_hydrated += n

    return {
        "schema": "gse.env_hydration_summary.v1",
        "repo_root": str(root),
        "main_checkout": str(main_checkout) if main_checkout else None,
        "sources_loaded": sources_loaded,
        "keys_hydrated_count": keys_hydrated,
        "total_env_keys": len(os.environ),
    }


def mask_presence(keys: Sequence[str]) -> dict[str, bool]:
    """Return secret-free KEY -> bool availability map."""
    return {k: bool(os.environ.get(k, "").strip()) for k in keys}
