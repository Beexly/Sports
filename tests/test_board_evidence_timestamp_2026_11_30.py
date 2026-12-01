"""The publishing compiler must judge the BOARD's age, not the clock.

`autonomous_pregame_board.build_board` used to call

    evaluate_board_fitness({"generated_at_utc": _now().isoformat(), ...})

so the board looked zero seconds old on every run and BOARD_STALE could never fire on
the one path that actually publishes. These tests pin the evidence timestamp to the
data that was really collected, and pin the kicker families to a named status instead
of the silent "unmapped"/n=0 bucket.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.architecture_fitness import evaluate_board_fitness  # noqa: E402
from scripts.ops import autonomous_pregame_board as apb  # noqa: E402


def _iso(hours_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------- evidence timestamp

def test_board_fetch_time_wins_over_everything():
    bundle = {
        "generated_at_utc": _iso(9.0),
        "stage0_roster_and_board_allowlist": {
            "generated_at_utc": _iso(8.0),
            "board": {"fetched_at_utc": _iso(0.5)},
        },
    }
    ts, src = apb._resolve_board_evidence_timestamp(bundle)
    assert src == "stage0.board.fetched_at_utc"
    assert ts == _iso(0.5)


def test_stage0_timestamp_used_when_board_carries_none():
    bundle = {"generated_at_utc": _iso(9.0), "stage0_roster_and_board_allowlist": {"generated_at_utc": _iso(3.0)}}
    ts, src = apb._resolve_board_evidence_timestamp(bundle)
    assert src == "stage0.generated_at_utc"
    assert ts == _iso(3.0)


def test_bundle_timestamp_is_the_last_resort():
    ts, src = apb._resolve_board_evidence_timestamp({"generated_at_utc": _iso(1.0)})
    assert src == "bundle.generated_at_utc"


def test_missing_evidence_returns_none_and_fails_closed():
    ts, src = apb._resolve_board_evidence_timestamp({})
    assert ts is None and src == "none"
    verdict = evaluate_board_fitness({"generated_at_utc": ts, "core_prop_evaluations": []})
    assert verdict["passed"] is False
    assert "BOARD_TIMESTAMP_MISSING" in verdict["reasons"]


def test_stale_evidence_is_now_observable():
    """The whole point: a 3h-old board must fail, and did not before this fix."""
    ts, _ = apb._resolve_board_evidence_timestamp(
        {"stage0_roster_and_board_allowlist": {"board": {"fetched_at_utc": _iso(3.0)}}}
    )
    prop = {"publishAllowed": True, "has_two_sided_price": True, "win_prob_on_lean": 0.6}
    verdict = evaluate_board_fitness({"generated_at_utc": ts, "core_prop_evaluations": [prop]})
    assert verdict["passed"] is False
    assert "BOARD_STALE" in verdict["reasons"]


def test_compiler_no_longer_stamps_the_clock():
    src = (REPO_ROOT / "scripts" / "ops" / "autonomous_pregame_board.py").read_text(encoding="utf-8")
    assert 'evaluate_board_fitness({"generated_at_utc": _now().isoformat()' not in src
    assert "_resolve_board_evidence_timestamp(bundle)" in src


# ------------------------------------------------------------- kicker families

def test_kicker_markets_resolve_to_real_head_families():
    """Kickers must map to the exact keys the heads file exports, not "unmapped"."""
    src = (REPO_ROOT / "scripts" / "ops" / "autonomous_pregame_board.py").read_text(encoding="utf-8")
    for market, family in (
        ("Total Field Goals Made (incl. overtime)", "fg_made"),
        ("Total Extra Points Made (incl. overtime)", "xp_made"),
        ("Total Kicking Points (incl. overtime)", "kicking_points"),
    ):
        assert f'"{market}": "{family}"' in src, market


def test_kicker_families_have_real_walkforward_heads():
    """Kickers were n=0 forever; they now carry real OOS counts and beat the 0.25 baseline."""
    from scripts.calibration.corpus_derived_prop_gates import family_prior

    heads_path = REPO_ROOT / "data" / "calibration" / "prop_family_calibration_heads_2026.json"
    if not heads_path.is_file():
        pytest.skip("calibration heads not present in this checkout")
    for fam in ("fg_made", "xp_made", "kicking_points"):
        rec = family_prior(fam)
        assert rec["n"] >= 190, (fam, rec)
        assert rec["skill"] is not None and rec["skill"] > 0, (fam, rec)
        assert rec["brier"] < rec["baseline"], (fam, rec)


def test_heads_file_keeps_the_eighteen_incumbent_families():
    """The kicker regeneration must be additive: the 18 incumbents stay."""
    heads_path = REPO_ROOT / "data" / "calibration" / "prop_family_calibration_heads_2026.json"
    if not heads_path.is_file():
        pytest.skip("calibration heads not present in this checkout")
    heads = json.loads(heads_path.read_text(encoding="utf-8"))["families"]
    for fam in ("passing_yards", "pass_completions", "rushing_yards", "carries",
                "receiving_yards", "receptions", "passing_tds", "solo_tackles",
                "tackles_plus_assists", "sacks", "anytime_td"):
        assert fam in heads, fam
    assert len(heads) == 21


def test_head_status_field_present_on_corpus_verdict():
    src = (REPO_ROOT / "scripts" / "ops" / "autonomous_pregame_board.py").read_text(encoding="utf-8")
    assert '"head_status": "oos_head" if _n > 0 else "no_oos_head"' in src


# ------------------------------------------------------- week9 drift provenance

def test_week9_drift_doc_records_the_exact_commits():
    doc = REPO_ROOT / "docs" / "engine" / "WEEK9_DOSSIER_DRIFT_2026_11_30.md"
    assert doc.is_file(), "drift provenance doc missing"
    text = doc.read_text(encoding="utf-8")
    for needle in ("5394dc2a6", "eefe63e72", "51.4", "86.4", "47.4", "83.9"):
        assert needle in text, needle


def test_discrete_quarter_flag_is_evidence_derived():
    """It used to be bool(is_cf_s5): a self-attesting flag that claimed discrete
    quarter scoring whenever Coach-First mode was on."""
    src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    assert '"discrete_quarter_scoring": bool(is_cf_s5)' not in src
    assert '"quarters_and_halves_team_projections"' in src
