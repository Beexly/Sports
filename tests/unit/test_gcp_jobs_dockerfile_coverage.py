#!/usr/bin/env python3
"""Regression guard ensuring Cloud Run gse-jobs Docker image and gcloudignore cover all runtime imports."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE_PATH = REPO_ROOT / "infra" / "gcp" / "Dockerfile.gse-jobs"
GCLOUDIGNORE_PATH = REPO_ROOT / "infra" / "gcp" / ".gcloudignore.gse-jobs"

REQUIRED_JOB_ENTRYPOINTS = (
    "scripts.ops.gse_ev_pickem_scanner",
    "scripts.ops.capture_nba_pinnacle_closing_and_settle",
    "scripts.ops.run_nfl_nba_hands_off_automation",
    "scripts.ops.publish_nfl_slate_to_neon",
    "scripts.ops.publish_founder_command_brief_to_neon",
    "scripts.ops.sync_nba_live_cup_and_boxscores",
    "scripts.data.export_nba_player_l10_logs",
    "scripts.ops.publish_nba_slate_to_neon",
    "scripts.ops.nba_connected_game_workflow",
    "intelligence.nba.nba_stage0_roster_and_lineup_gate",
    "intelligence.nba.dfs.nba_dk_classic_and_showdown_optimizer",
)

REQUIRED_DATA_FILES = (
    "data/calibration/multisport_walkforward_heads_2026.json",
    "data/engine/x_api_nfl_nba_situational_intel_2026_12_04.json",
    "schemas/v1/layer_output.schema.json",
    "schemas/v1/context_packet.schema.json",
)


def _collect_isolated_loaded_dirs() -> list[str]:
    probe = f"""
import importlib, json, pathlib, sys
root = pathlib.Path({str(REPO_ROOT)!r}).resolve()
sys.path.insert(0, str(root))
for mod_name in {list(REQUIRED_JOB_ENTRYPOINTS)!r}:
    importlib.import_module(mod_name)
dirs = set()
for mod in list(sys.modules.values()):
    mod_file = getattr(mod, "__file__", None)
    if not mod or not mod_file:
        continue
    try:
        rel = pathlib.Path(mod_file).resolve().relative_to(root).as_posix()
    except ValueError:
        continue
    if not rel.startswith(("intelligence/", "scripts/")):
        continue
    parts = rel.split("/")
    if rel.startswith("intelligence/sheaf_integrity/core/"):
        dirs.add("intelligence/sheaf_integrity/core")
    elif rel == "intelligence/sheaf_integrity/__init__.py":
        dirs.add("intelligence/sheaf_integrity/__init__.py")
    elif len(parts) == 2 and parts[1].endswith(".py"):
        dirs.add(parts[0])
    elif len(parts) >= 3:
        dirs.add("/".join(parts[:2]))
print(json.dumps(sorted(dirs)))
"""
    proc = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout.strip())


def _dockerfile_covers_target(dockerfile_text: str, target: str) -> bool:
    if target == "scripts":
        return "COPY scripts/__init__.py " in dockerfile_text or "COPY scripts/ " in dockerfile_text
    if target == "intelligence":
        return "COPY intelligence/__init__.py " in dockerfile_text or "COPY intelligence/*.py " in dockerfile_text
    if target.endswith(".py"):
        return f"COPY {target} " in dockerfile_text
    return f"COPY {target}/ " in dockerfile_text or f"COPY {target}/*.py " in dockerfile_text


def _gcloudignore_allows_target(gcloudignore_text: str, target: str) -> bool:
    if target == "intelligence":
        return "!intelligence/" in gcloudignore_text and "!intelligence/*.py" in gcloudignore_text
    if target == "scripts":
        return "!scripts/" in gcloudignore_text and "!scripts/__init__.py" in gcloudignore_text
    if target.endswith(".py"):
        return f"!{target}" in gcloudignore_text
    return f"!{target}/" in gcloudignore_text and f"!{target}/**" in gcloudignore_text


def test_nba_and_gcp_job_entrypoints_import_cleanly() -> None:
    required_dirs = _collect_isolated_loaded_dirs()
    assert "intelligence/sheaf_integrity/core" in required_dirs
    assert "intelligence/nba" in required_dirs


def test_dockerfile_and_gcloudignore_include_all_loaded_local_subpackages() -> None:
    required_dirs = _collect_isolated_loaded_dirs()
    dockerfile_text = DOCKERFILE_PATH.read_text(encoding="utf-8")
    gcloudignore_text = GCLOUDIGNORE_PATH.read_text(encoding="utf-8")

    missing_docker = sorted(d for d in required_dirs if not _dockerfile_covers_target(dockerfile_text, d))
    missing_ignore = sorted(d for d in required_dirs if not _gcloudignore_allows_target(gcloudignore_text, d))

    assert not missing_docker, f"Missing COPY directives in {DOCKERFILE_PATH.name}: {missing_docker}"
    assert not missing_ignore, f"Missing allowlist entries in {GCLOUDIGNORE_PATH.name}: {missing_ignore}"
    assert "libgomp1" in dockerfile_text, f"{DOCKERFILE_PATH.name} must install libgomp1 for lightgbm/OpenMP"


@pytest.mark.parametrize("rel_file", REQUIRED_DATA_FILES)
def test_dockerfile_and_gcloudignore_include_required_runtime_data(rel_file: str) -> None:
    assert (REPO_ROOT / rel_file).is_file(), f"Required runtime file missing from repo: {rel_file}"
    dockerfile_text = DOCKERFILE_PATH.read_text(encoding="utf-8")
    gcloudignore_text = GCLOUDIGNORE_PATH.read_text(encoding="utf-8")
    parent_dir = f"{Path(rel_file).parent.as_posix()}/"
    parent_glob = f"{Path(rel_file).parent.as_posix()}/*.json"
    assert rel_file in dockerfile_text or parent_glob in dockerfile_text or f"COPY {parent_dir} " in dockerfile_text, (
        f"{rel_file} not covered in {DOCKERFILE_PATH.name}"
    )
    assert f"!{rel_file}" in gcloudignore_text or f"!{parent_glob}" in gcloudignore_text or f"!{parent_dir}**" in gcloudignore_text, (
        f"{rel_file} not allowlisted in {GCLOUDIGNORE_PATH.name}"
    )
