"""End-to-end: the board compiler must not ship a play from a stale dossier.

This runs the real `build_board` against the committed CAR@TB Week 12 dossier, which was
generated 2026-11-29T19:25Z and carries a cleared `CAR +3.0` from that run. Before the
fitness fixes the compiler (a) stamped its own clock as the board timestamp, so the board
always looked fresh, and (b) only disarmed props on a failed verdict, so the cleared game
line shipped anyway.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops import autonomous_pregame_board as apb  # noqa: E402

DOSSIER = REPO_ROOT / "data" / "engine" / "connected_workflow_dossier_car_tb_week12.json"


REL = "data/engine/connected_workflow_dossier_car_tb_week12.json"


def _dossier() -> dict:
    """Read the pinned stale CAR@TB Week 12 dossier (2026-11-29T19:25Z) from git history
    so regenerating the live pregame dossier does not break this regression test."""
    for rev in ("7cdbe29bb", "HEAD"):
        proc = subprocess.run(["git", "show", f"{rev}:{REL}"], cwd=REPO_ROOT, capture_output=True, text=True)
        if proc.returncode == 0 and proc.stdout:
            return json.loads(proc.stdout)
    if DOSSIER.is_file():
        return json.loads(DOSSIER.read_text(encoding="utf-8"))
    pytest.skip("CAR@TB Week 12 dossier not present in this checkout")


@pytest.fixture(scope="module")
def board() -> dict:
    bundle = _dossier()
    return apb.build_board(
        {"away": "CAR", "home": "TB", "kickoff_utc": bundle.get("kickoff_utc"), "week": bundle.get("week")},
        bundle,
    )


def test_fitness_uses_the_real_evidence_timestamp(board):
    fit = board["publication_fitness"]
    assert fit["passed"] is False
    assert "BOARD_STALE" in fit["reasons"], fit["reasons"]
    assert fit["evidence_timestamp_source"] == "bundle.generated_at_utc"
    assert fit["metrics"]["age_hours"] > 2.0


def test_cleared_game_line_is_disarmed(board):
    cleared = board.get("cleared_game_lines") or []
    assert cleared, "expected the dossier's CAR +3.0 to be present on the board"
    for item in cleared:
        assert item["final_publish"] is False, item
        assert item["bet_permitted"] is False, item
        assert item["fitness_disarm"].startswith("BOARD_FITNESS_FAILED:"), item


def test_no_prop_survives_the_gate(board):
    assert (board.get("core_props_final") or []) == []
    assert all(p["final_publish"] is False for p in (board.get("core_props") or []))


def test_top_level_flag_conjoins_fitness(board):
    assert board["stage5_publish_allowed"] is False
    # The underlying run still reports True; the board reports what it will publish.
    assert board["stage5_publish_allowed_as_generated"] is True


def test_every_cleared_line_lacks_calibration_skill():
    """CAR +3.0 published while its own calibrator had negative skill (Brier 0.2767 vs
    baseline 0.2483). The skill gate now blocks that; this pins the underlying data."""
    if not DOSSIER.is_file():
        pytest.skip("dossier not present")
    doc = _dossier()
    lines = doc["stage5_360_conjunction_gate"]["game_line_evaluations"]
    assert lines
    for g in lines:
        cal = g["stage4_calibration"]
        assert cal["skill_gate_passed"] is False, g["selection"]
        assert cal["brier"] > cal["brier_baseline"], g["selection"]
        assert cal["raw_prob"] == cal["calibrated_prob"], "calibration is a no-op here"


def test_skill_gate_is_in_the_publish_condition():
    src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    assert "_skill_ok = bool(cal_eval.get(\"skill_gate_passed\", False))" in src
    assert "is_jax_bal or over_div_cap or not _skill_ok" in src
