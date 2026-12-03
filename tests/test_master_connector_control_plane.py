"""Tests for unified Master Connector Control Plane, Env Loader, Cloud Bus & Week-Agnostic Slate Compiler."""
from __future__ import annotations

import pytest
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.compile_sovereign_sealed_slate import (  # noqa: E402
    discover_week_dossiers,
    resolve_latest_dossier_week,
)
from scripts.ops.gse_cloud_artifact_bus import publish_artifact_to_cloud  # noqa: E402
from scripts.ops.gse_env_loader import _parse_env_file_into_environ, mask_presence  # noqa: E402
from scripts.ops.gse_master_connector_orchestrator import run_doctor  # noqa: E402


def test_env_loader_respects_existing_environ_without_overwriting(tmp_path: Path, monkeypatch) -> None:
    env_file = tmp_path / ".env.local"
    env_file.write_text('TEST_EXISTING="from_file"\nTEST_NEW="hydrated_value"\n', encoding="utf-8")
    monkeypatch.setenv("TEST_EXISTING", "already_set")
    monkeypatch.delenv("TEST_NEW", raising=False)

    added = _parse_env_file_into_environ(env_file)
    assert added == 1
    assert os.environ["TEST_EXISTING"] == "already_set"
    assert os.environ["TEST_NEW"] == "hydrated_value"
    presence = mask_presence(["TEST_EXISTING", "TEST_NEW", "TEST_MISSING_XYZ"])
    assert presence == {"TEST_EXISTING": True, "TEST_NEW": True, "TEST_MISSING_XYZ": False}
    monkeypatch.delenv("TEST_NEW", raising=False)


def test_cloud_artifact_bus_hashes_cleanly_offline(tmp_path: Path) -> None:
    sample = tmp_path / "sample.json"
    sample.write_text('{"ok":true}\n', encoding="utf-8")
    receipt = publish_artifact_to_cloud(sample, "sample.json", allow_upload=False)
    assert receipt["ok"] is True
    assert receipt["gcs_uploaded"] is False
    assert receipt["bytes"] == len(sample.read_bytes())
    assert len(receipt["sha256"]) == 64


def test_week_agnostic_dossier_discovery_finds_week12_slate() -> None:
    wk = resolve_latest_dossier_week(REPO_ROOT)
    assert wk >= 12
    entries = discover_week_dossiers(12, repo_root=REPO_ROOT)
    matchups = {e["matchup"] for e in entries}
    assert {"GB @ LAR", "CHI @ DET", "PHI @ DAL", "KC @ BUF", "DEN @ PIT"}.issubset(matchups)
    assert all(e["gates_1_to_5_pass"] for e in entries)


# Motif Group A (2026-12-03): checks local DATABASE_URL env and jevkit host install
@pytest.mark.host_only
def test_master_connector_doctor_offline_is_secret_free() -> None:
    report = run_doctor(REPO_ROOT, offline=True)
    assert report["schema"] == "gse.master_connector_control_plane.v1"
    assert report["wiring_integrity_guard"]["ok"] is True
    assert report["env_presence"]["DATABASE_URL"] is True
    assert report["local_runtime"]["jevkit_client_present"] is True
    assert "windows_soc_gate_hook_diagnosis" in report["local_runtime"]
