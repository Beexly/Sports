"""Cross-platform portability tests for scripts/ops/generate_gse_game_blueprint.py."""

from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

OPS_DIR = Path(__file__).resolve().parents[2] / "scripts" / "ops"
if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

import generate_gse_game_blueprint as gen  # noqa: E402


def test_blueprint_generator_has_no_hardcoded_user_paths() -> None:
    """Generator source must derive paths dynamically without user-specific Windows paths."""
    src = (OPS_DIR / "generate_gse_game_blueprint.py").read_text(encoding="utf-8")
    assert r"C:\Users\Garrett" not in src
    assert "antigravity-full-rollout-2026-12-01" not in src
    assert Path(__file__).resolve().parents[2] == gen.WT


def test_blueprint_fallback_stadiums_work_when_ml_service_missing(monkeypatch) -> None:
    """Module imports and computes dome/missing weather cleanly without gse-ml-service."""
    real_import = builtins.__import__

    def fake_import(name: str, globals=None, locals=None, fromlist=(), level: int = 0):
        if name == "app.weather.open_meteo_stadium_ensemble":
            raise ImportError("simulated missing gse-ml-service on Linux CI")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.setenv("GSE_ML_SERVICE_DIR", "/nonexistent/gse-ml-service")
    reloaded = importlib.reload(gen)
    try:
        assert len(reloaded.NFL_STADIUMS) >= 32
        assert reloaded.NFL_STADIUMS["DET"].is_dome is True
        assert reloaded.NFL_STADIUMS["BUF"].is_dome is False
        assert reloaded.NFL_STADIUMS["LA"].stadium == "SoFi Stadium"

        dome_weather = reloaded.fetch_hourly_weather("MIN", "2026-12-06", "16:25", "dome")
        assert dome_weather["is_dome"] is True
        assert dome_weather["status"] == "DOME_ZERO_WEATHER"

        no_coords = reloaded.fetch_hourly_weather("UNKNOWN", "2026-12-06", "13:00", "outdoors")
        assert no_coords["status"] == "NO_COORDS"
    finally:
        monkeypatch.undo()
        importlib.reload(gen)
