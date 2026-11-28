"""Tests for GitHub workflow Week 12+ alignment and python-tests pytest coverage."""
from __future__ import annotations

from pathlib import Path


def test_gameday_orchestrator_uses_week12_and_16_invariant_gate() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    yml_path = repo_root / ".github" / "workflows" / "gse-connected-5stage-gameday-orchestrator.yml"
    raw = yml_path.read_text(encoding="utf-8")
    assert "--approved-weeks 11" not in raw
    assert "16-Invariant Pre-Game Consistency Gate" in raw
    assert "run_pregame_consistency_gate.py" in raw
    assert "week11_unified_sealed_projections_2026_11_18.json" not in raw

    py_yml = (repo_root / ".github" / "workflows" / "python-tests.yml").read_text(encoding="utf-8")
    assert "test_sanitized_intel_plus_import.py" in py_yml
    assert "test_weather_total_intraday_splits_and_neon_sync.py" in py_yml
    assert "test_cross_venue_nfl32_and_trajectory_sgp.py" in py_yml
    assert "test_gse_surface_quality_and_seo_hub.py" in py_yml
    assert "test_continuous_multigrain_snap_play_game_loop.py" in py_yml
    assert "test_32team_multigrain_xsituational_leadlag_and_271shapes.py" in py_yml
