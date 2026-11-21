from __future__ import annotations

import pathlib
import sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

from acquire_repo_mutex import acquire_lease
from reap_zombie_crons import CronYieldRecord, find_zombie_crons
from sanitize_30tb_collision_kinematics import sanitize_collision_batch
from stamp_2cfr200_effort_ledger import audit_effort_csv


def test_effort_ledger_2cfr200_and_nsf_cap(tmp_path: pathlib.Path) -> None:
    p = tmp_path / "effort.csv"
    p.write_text(
        "week_ending,cost_center,hours\n"
        "2026-11-21,CC-GSN-COMM,1.0\n"
        "2026-11-21,CC-GSN-IRAD,12.0\n"
        "2026-11-21,CC-GSN-FED-DOE,20.0\n"
        "2026-11-21,CC-GSI-PROBONO,12.0\n",
        encoding="utf-8",
    )
    res = audit_effort_csv(p, active_nsf_sbir=True)
    assert res.total_hours == 45.0
    assert res.outside_hours == 13.0
    assert res.nsf_51pct_compliant is True
    assert len(res.sha256_digest) == 64

    p_bad = tmp_path / "effort_bad.csv"
    p_bad.write_text(
        "week_ending,cost_center,hours\n"
        "2026-11-21,CC-GSI-GRANT,22.0\n"
        "2026-11-21,CC-GSN-FED-NSF,20.0\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="51%"):
        audit_effort_csv(p_bad, active_nsf_sbir=True)


def test_sanitize_30tb_kinematics_k_anonymity_and_clean_room() -> None:
    base = {
        "internal_track_id": "trk_1",
        "frame_rate_hz": 59.94,
        "homography_cov_m2": [0.01, 0.0, 0.01],
        "shell_archetype": "PADDED_COMPLIANT",
        "impact_sector": "FRONTAL",
        "mandibular_vector_flag": True,
        "closing_speed_mps": 7.5,
        "impact_obliquity_rad": 0.5,
        "pla_peak_g": 62.0,
        "prv_xyz_rad_s": [14.0, -9.0, 6.0],
        "pra_peak_rad_s2": 3900.0,
        "prior_hit_dt_sec": 35.0,
        "sulcal_strain_mps95": 0.18,
        "bric_score": 0.68,
    }
    rows = [dict(base, internal_track_id=f"trk_{i}") for i in range(16)]
    out, digest = sanitize_collision_batch(rows, k_anonymity=15, rng_seed=42)
    assert len(out) == 16
    assert len(digest) == 64
    assert all("team" not in r and "game_id" not in r for r in out)

    bad = [dict(base, ngs_tracking=True)]
    with pytest.raises(ValueError, match="prohibited source"):
        sanitize_collision_batch(bad, k_anonymity=1)


def test_repo_mutex_and_zombie_cron_reaper(tmp_path: pathlib.Path) -> None:
    lf = tmp_path / "mutex.json"
    l1 = acquire_lease(lf, "Beexly/Sports", "seat-antigravity", ttl_seconds=1800, now_epoch=100.0)
    assert l1.fence_token == 1
    with pytest.raises(RuntimeError, match="locked"):
        acquire_lease(lf, "Beexly/Sports", "seat-hermes", ttl_seconds=1800, now_epoch=500.0)
    l2 = acquire_lease(lf, "Beexly/Sports", "seat-hermes", ttl_seconds=1800, now_epoch=2000.0)
    assert l2.fence_token == 2

    zombies = find_zombie_crons([
        CronYieldRecord("kit-dm-watcher", 14.0, 0, 0, True),
        CronYieldRecord("beat2-morning-solve", 30.0, 30, 120, True),
    ])
    assert zombies == ["kit-dm-watcher"]
