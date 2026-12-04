"""Tests for isolated vision/stress_sim Cosmos 3 weather/occlusion harness."""

from __future__ import annotations

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "vision" / "stress_sim"))
import cosmos3_weather_occlusion_runner as c3  # noqa: E402


def test_cosmos3_isolation_and_public_export_firewall(tmp_path: pathlib.Path) -> None:
    assert c3.ALLOW_PUBLIC_BROADCAST is False
    assert c3.REAL_FOOTAGE_DOCTRINE_ISOLATED is True

    sc = c3.CosmosStressScenario(scenario_id="lambeau_snow_35", weather="snow", severity=0.7, occlusion_rate=0.25)
    for bad in (tmp_path / "apps" / "web" / "public", tmp_path / "galaxysportshq_feed"):
        with pytest.raises(c3.RealFootageFirewallError):
            c3.run_synthetic_occlusion_stress(sc, out_dir=bad)

    ok_dir = tmp_path / "vision" / "stress_sim" / "out"
    res = c3.run_synthetic_occlusion_stress(sc, out_dir=ok_dir, n_frames=40)
    assert res["allow_public_broadcast"] is False
    assert (ok_dir / "lambeau_snow_35_stress_report.json").exists()
