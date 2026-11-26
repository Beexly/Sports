"""Stage-5 V66 Cross-Venn-Abers & SmoothECE gating suite for card compiler (Green phase).

Covers:
    - BK-579 Inductive & Cross-Venn-Abers epistemic interval width and p0 breakeven gate
    - BK-583 Reflected SmoothECE unit sizing and hard veto ceiling
    - Falsy-zero numeric preservation on exact 0.0 pickem lines and zero edges
    - Cryptographic compiler_card_sha256 coverage and team-volume OVER caps
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
import pytest

import scripts.ops.compile_official_confidence_card as card_compiler
from scripts.ops.gse_v50_5gate_continuous_verifier import CANONICAL_9_STAGE_DAG

REPO_ROOT = Path(__file__).resolve().parents[1]


def _require_symbol(name: str) -> Any:
    assert hasattr(card_compiler, name), (
        f"RED_PHASE_MISSING_API: expected '{name}' on "
        "scripts.ops.compile_official_confidence_card"
    )
    return getattr(card_compiler, name)


# ---------------------------------------------------------------------------
# Isolated deterministic calibration fixtures (pre-verified against BK-579/583)
# ---------------------------------------------------------------------------


@pytest.fixture
def well_calibrated_dense_dataset() -> dict[str, Any]:
    scores = [0.20 + 0.60 * (i / 199.0) for i in range(200)]
    labels: list[int] = []
    acc = 0.0
    for s in scores:
        acc += s
        if acc >= 1.0:
            labels.append(1)
            acc -= 1.0
        else:
            labels.append(0)
    return {
        "scores": scores,
        "labels": labels,
        "fold_ids_2": [i % 2 for i in range(200)],
        "expected_smooth_ece": 0.00511222,
    }


@pytest.fixture
def exact_boundary_width_dataset() -> dict[str, Any]:
    # 9 identical points at 0.65 (6 ones, 3 zeros) -> adding 0 vs 1 yields 6/10=0.60 vs 7/10=0.70 (width=0.10 exact)
    return {
        "scores": [0.30, 0.30, 0.30, 0.30] + [0.65] * 9,
        "labels": [0, 0, 0, 0] + [1, 1, 1, 1, 1, 1, 0, 0, 0],
        "query_prob": 0.65,
        "expected_width": 0.10,
    }


@pytest.fixture
def over_boundary_width_dataset() -> dict[str, Any]:
    # 8 identical points at 0.65 (5 ones, 3 zeros) -> 5/9=0.5556 vs 6/9=0.6667 (width=0.1111 > 0.10)
    return {
        "scores": [0.30, 0.30, 0.30, 0.30] + [0.65] * 8,
        "labels": [0, 0, 0, 0] + [1, 1, 1, 1, 1, 0, 0, 0],
        "query_prob": 0.65,
    }


@pytest.fixture
def moderate_smoothece_dataset() -> dict[str, Any]:
    scores = [0.25 + 0.50 * (i / 79.0) for i in range(80)]
    labels = [
        1
        if (i % 4 != 0 and scores[i] >= 0.55)
        or (i % 2 == 0 and 0.45 <= scores[i] < 0.55)
        or (i % 4 == 0 and scores[i] < 0.45)
        else 0
        for i in range(80)
    ]
    return {
        "scores": scores,
        "labels": labels,
        "expected_smooth_ece": 0.0485527,
    }


@pytest.fixture
def severe_miscalibration_dataset() -> dict[str, Any]:
    return {
        "scores": [0.78] * 30 + [0.72] * 30,
        "labels": [1, 0] * 30,
        "expected_smooth_ece": 0.25,
    }


def _make_synthetic_v66_dossier(
    ranked_comparisons: list[dict[str, Any]],
    *,
    v66_calibration_context: dict[str, Any] | None = None,
    master_sha: str = "a" * 64,
) -> dict[str, Any]:
    exec_receipt = {
        "schema": "gse_sovereign_execution_receipt_v1",
        "gates_1_to_5_pass": True,
        "dag_stages_count": len(CANONICAL_9_STAGE_DAG),
        "kernels_invoked_count": 584,
        "zero_bookmaker_pre_stage5_verified": True,
        "execution_receipt_sha256": "b" * 64,
    }
    stage5_payload: dict[str, Any] = {
        "parent_stage3_4_receipt_sha256": "5" * 64,
        "stage5_receipt_sha256": "6" * 64,
        "top_15_antigrift_enforced": True,
        "game_line_evaluations": [
            {"market": "Spread", "decision": "PASS", "publishAllowed": False, "confidence_score": "54/100"}
        ],
        "core_prop_evaluations": [],
        "top_15_ranked_prop_plays": [],
        "coach_first_books_last_and_anchor_parlays": {
            "ranked_prop_comparisons": ranked_comparisons,
            "ranked_two_leg_anchor_parlays": [],
        },
    }
    if v66_calibration_context is not None:
        stage5_payload["v66_calibration_context"] = v66_calibration_context

    return {
        "schema": "gse_connected_workflow_dossier_v2",
        "season": 2026,
        "week": 12,
        "matchup": "CHI @ DET",
        "kickoff_utc": "2026-11-26T17:30:00Z",
        "master_bundle_sha256": master_sha,
        "execution_receipt": exec_receipt,
        "stage0_roster_and_board_allowlist": {
            "season": 2026,
            "week": 12,
            "confirmed_qb1": {"CHI": "Caleb Williams", "DET": "Jared Goff"},
            "excluded_players_union": [],
            "questionable_players": [],
            "stage0_receipt_sha256": "1" * 64,
        },
        "stage1a_coaching_mind_and_schemes": {"stage1a_receipt_sha256": "2" * 64},
        "stage1b_5367_equations_pre_sim_review": {"stage1b_receipt_sha256": "3" * 64},
        "stage2_jev_spine_and_10k_simulation": {"stage2_receipt_sha256": "4" * 64},
        "stage3_4_conserved_post_sim_projections": {
            "injury_decoy_audit": {},
            "stage3_4_receipt_sha256": "5" * 64,
        },
        "stage5_360_conjunction_gate": stage5_payload,
    }


def _candidate_row(
    athlete: str,
    *,
    team: str = "DET",
    position: str = "WR",
    market: str = "Total Receiving Yards (incl. overtime)",
    stat_key: str = "rec_yds",
    line: float = 68.5,
    lean: str = "OVER",
    win_prob: float = 0.66,
    devig_market_prob: float = 0.52,
) -> dict[str, Any]:
    return {
        "athlete": athlete,
        "team": team,
        "position": position,
        "market": market,
        "stat_key": stat_key,
        "book_line": line,
        "lean": lean,
        "american_odds": -110,
        "win_prob": win_prob,
        "devig_market_prob": devig_market_prob,
        "edge_vs_devig": round(win_prob - devig_market_prob, 4),
        "antigrift_passed": True,
        "sniper_stage5_eligible": True,
    }


# ---------------------------------------------------------------------------
# 1. Contract Tests
# ---------------------------------------------------------------------------


def test_should_expose_v66_gate_constants_with_canonical_thresholds_when_module_loaded():
    # Arrange / Act
    max_width = _require_symbol("V66_MAX_EPISTEMIC_INTERVAL_WIDTH")
    haircut_start = _require_symbol("V66_SMOOTHECE_HAIRCUT_START")
    veto_ceiling = _require_symbol("V66_SMOOTHECE_VETO_CEILING")
    min_samples = _require_symbol("V66_MIN_CALIBRATION_SAMPLES")

    # Assert
    assert max_width == pytest.approx(0.10, abs=1e-9)
    assert haircut_start == pytest.approx(0.030, abs=1e-9)
    assert veto_ceiling == pytest.approx(0.080, abs=1e-9)
    assert haircut_start < veto_ceiling
    assert min_samples == 4


def test_should_return_required_schema_keys_when_evaluating_v66_venn_abers_gate(
    well_calibrated_dense_dataset: dict[str, Any],
):
    # Arrange
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")
    required_keys = {
        "passed",
        "veto_reason",
        "veto_reasons",
        "mode",
        "p0_lower",
        "p1_upper",
        "p_calibrated",
        "epistemic_interval_width",
        "calibrated_edge_vs_devig",
        "n_calibration",
    }

    # Act
    result = evaluate_gate(
        win_prob=0.66,
        devig_market_prob=0.52,
        cal_scores=well_calibrated_dense_dataset["scores"],
        cal_labels=well_calibrated_dense_dataset["labels"],
    )

    # Assert
    assert isinstance(result, dict)
    assert required_keys.issubset(result.keys())
    assert isinstance(result["passed"], bool)
    assert isinstance(result["veto_reasons"], list)
    assert result["n_calibration"] == 200


def test_should_return_required_schema_keys_when_applying_v66_smoothece_unit_sizing():
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")
    required_keys = {
        "vetoed",
        "reason",
        "base_units",
        "sized_units",
        "sizing_multiplier",
        "epistemic_interval_width",
        "smooth_ece",
    }

    # Act
    result = apply_sizing(base_units=0.55, epistemic_interval_width=0.04, smooth_ece=0.02)

    # Assert
    assert isinstance(result, dict)
    assert required_keys.issubset(result.keys())
    assert isinstance(result["vetoed"], bool)


def test_should_cover_v66_calibration_gate_summary_in_compiler_card_sha256_when_compiling_card(
    tmp_path: Path,
    well_calibrated_dense_dataset: dict[str, Any],
):
    # Arrange
    dossier = _make_synthetic_v66_dossier(
        [_candidate_row("Amon-Ra St. Brown", win_prob=0.66, devig_market_prob=0.52)],
        v66_calibration_context={
            "cal_scores": well_calibrated_dense_dataset["scores"],
            "cal_labels": well_calibrated_dense_dataset["labels"],
        },
    )
    d_path = tmp_path / "dossier_sha_contract.json"
    d_path.write_text(json.dumps(dossier), encoding="utf-8")

    # Act
    card = card_compiler.compile_official_card_from_dossier(d_path, dry_run=True)

    # Assert
    assert "v66_calibration_gate_summary" in card
    mutated = copy.deepcopy(card)
    mutated["v66_calibration_gate_summary"]["vetoed_epistemic_count"] = (
        mutated["v66_calibration_gate_summary"].get("vetoed_epistemic_count", 0) + 99
    )
    assert card_compiler.compute_compiler_card_sha256(mutated) != card["compiler_card_sha256"]


# ---------------------------------------------------------------------------
# 2. Unit Tests: BK-579 Epistemic Interval Gate
# ---------------------------------------------------------------------------


def test_should_pass_inductive_venn_abers_gate_when_epistemic_width_tight_and_p0_clears_devig(
    well_calibrated_dense_dataset: dict[str, Any],
):
    # Arrange
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")

    # Act
    result = evaluate_gate(
        win_prob=0.66,
        devig_market_prob=0.52,
        cal_scores=well_calibrated_dense_dataset["scores"],
        cal_labels=well_calibrated_dense_dataset["labels"],
    )

    # Assert
    assert result["passed"] is True
    assert result["veto_reason"] is None
    assert result["veto_reasons"] == []
    assert result["mode"] == "inductive_venn_abers_exact"
    assert result["epistemic_interval_width"] <= 0.10
    assert result["p0_lower"] > 0.52
    assert 0.0 < result["p0_lower"] <= result["p_calibrated"] <= result["p1_upper"] < 1.0


def test_should_use_cross_venn_abers_mode_and_pass_when_valid_fold_ids_supplied(
    well_calibrated_dense_dataset: dict[str, Any],
):
    # Arrange
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")

    # Act
    result = evaluate_gate(
        win_prob=0.66,
        devig_market_prob=0.52,
        cal_scores=well_calibrated_dense_dataset["scores"],
        cal_labels=well_calibrated_dense_dataset["labels"],
        fold_ids=well_calibrated_dense_dataset["fold_ids_2"],
    )

    # Assert
    assert result["mode"] == "cross_venn_abers_geometric"
    assert result["passed"] is True
    assert result["epistemic_interval_width"] <= 0.10
    assert result["p0_lower"] > 0.52


def test_should_veto_pick_when_epistemic_interval_width_exceeds_cap(
    over_boundary_width_dataset: dict[str, Any],
):
    # Arrange
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")

    # Act
    result = evaluate_gate(
        win_prob=over_boundary_width_dataset["query_prob"],
        devig_market_prob=0.50,
        cal_scores=over_boundary_width_dataset["scores"],
        cal_labels=over_boundary_width_dataset["labels"],
        max_epistemic_width=0.10,
    )

    # Assert
    assert result["epistemic_interval_width"] > 0.10
    assert result["passed"] is False
    assert "epistemic_width_exceeds_cap" in result["veto_reasons"]
    assert result["veto_reason"] == "epistemic_width_exceeds_cap"


def test_should_veto_pick_when_p0_lower_fails_to_clear_devig_breakeven(
    well_calibrated_dense_dataset: dict[str, Any],
):
    # Arrange: at win_prob=0.56, BK-579 produces p0_lower ~ 0.5238 < devig=0.54 (despite tight width ~ 0.0849)
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")

    # Act
    result = evaluate_gate(
        win_prob=0.56,
        devig_market_prob=0.54,
        cal_scores=well_calibrated_dense_dataset["scores"],
        cal_labels=well_calibrated_dense_dataset["labels"],
    )

    # Assert
    assert result["epistemic_interval_width"] <= 0.10
    assert result["p0_lower"] <= 0.54
    assert result["passed"] is False
    assert "p0_lower_below_devig_breakeven" in result["veto_reasons"]


def test_should_veto_pick_when_calibrated_edge_falls_below_floor_despite_tight_width(
    well_calibrated_dense_dataset: dict[str, Any],
):
    # Arrange: at win_prob=0.56 against devig=0.523, p0_lower ~ 0.5238 > 0.523,
    # width ~ 0.0849 <= 0.10, but p_calibrated (~0.5611) - 0.523 = ~0.0381 < 0.050
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")

    # Act
    result = evaluate_gate(
        win_prob=0.56,
        devig_market_prob=0.523,
        cal_scores=well_calibrated_dense_dataset["scores"],
        cal_labels=well_calibrated_dense_dataset["labels"],
        min_edge_vs_devig=0.050,
    )

    # Assert
    assert result["epistemic_interval_width"] <= 0.10
    assert result["p0_lower"] > 0.523
    assert result["calibrated_edge_vs_devig"] < 0.050
    assert result["passed"] is False
    assert "calibrated_edge_below_floor" in result["veto_reasons"]


def test_should_pass_at_exact_boundary_when_epistemic_interval_width_equals_cap(
    exact_boundary_width_dataset: dict[str, Any],
):
    # Arrange: width is 0.10 exact (6/10 vs 7/10); strictly > 0.10 vetoes, == 0.10 passes
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")

    # Act
    result = evaluate_gate(
        win_prob=exact_boundary_width_dataset["query_prob"],
        devig_market_prob=0.52,
        cal_scores=exact_boundary_width_dataset["scores"],
        cal_labels=exact_boundary_width_dataset["labels"],
        max_epistemic_width=0.10,
    )

    # Assert
    assert result["epistemic_interval_width"] == pytest.approx(0.10, abs=1e-7)
    assert result["passed"] is True
    assert result["veto_reason"] is None


# ---------------------------------------------------------------------------
# 3. Unit Tests: BK-583 SmoothECE Unit Sizing & Veto Ceiling
# ---------------------------------------------------------------------------


def test_should_preserve_full_unit_multiplier_when_width_zero_and_smoothece_below_haircut_start():
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")

    # Act
    result = apply_sizing(base_units=0.50, epistemic_interval_width=0.0, smooth_ece=0.015)

    # Assert
    assert result["vetoed"] is False
    assert result["reason"] is None
    assert result["sizing_multiplier"] == pytest.approx(1.0, abs=1e-9)
    assert result["sized_units"] == pytest.approx(0.50, abs=1e-9)


def test_should_shrink_units_smoothly_when_smoothece_lies_between_haircut_start_and_veto_ceiling():
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")

    # Act
    healthy = apply_sizing(base_units=0.60, epistemic_interval_width=0.04, smooth_ece=0.025)
    degraded = apply_sizing(base_units=0.60, epistemic_interval_width=0.04, smooth_ece=0.055)

    # Assert
    assert healthy["vetoed"] is False
    assert degraded["vetoed"] is False
    assert 0.0 < degraded["sizing_multiplier"] < healthy["sizing_multiplier"] <= 1.0
    assert degraded["sized_units"] < healthy["sized_units"]


def test_should_allow_sizing_at_exact_boundary_when_smoothece_equals_veto_ceiling():
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")

    # Act
    result = apply_sizing(base_units=0.60, epistemic_interval_width=0.02, smooth_ece=0.080)

    # Assert
    assert result["vetoed"] is False
    assert result["sized_units"] >= 0.25


def test_should_hard_veto_to_zero_units_when_smoothece_exceeds_veto_ceiling():
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")

    # Act
    result = apply_sizing(base_units=0.60, epistemic_interval_width=0.02, smooth_ece=0.081)

    # Assert
    assert result["vetoed"] is True
    assert result["reason"] == "smoothece_exceeds_veto_ceiling"
    assert result["sizing_multiplier"] == 0.0
    assert result["sized_units"] == 0.0


def test_should_hard_veto_to_zero_units_when_epistemic_width_exceeds_cap():
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")

    # Act
    result = apply_sizing(base_units=0.60, epistemic_interval_width=0.105, smooth_ece=0.015)

    # Assert
    assert result["vetoed"] is True
    assert result["reason"] == "epistemic_width_exceeds_cap"
    assert result["sizing_multiplier"] == 0.0
    assert result["sized_units"] == 0.0


def test_should_clamp_non_vetoed_sized_units_between_min_and_max_bounds_when_base_units_extreme():
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")

    # Act
    small = apply_sizing(base_units=0.10, epistemic_interval_width=0.0, smooth_ece=0.010)
    large = apply_sizing(base_units=1.50, epistemic_interval_width=0.0, smooth_ece=0.010)

    # Assert
    assert small["vetoed"] is False and small["sized_units"] == pytest.approx(0.25, abs=1e-9)
    assert large["vetoed"] is False and large["sized_units"] == pytest.approx(0.65, abs=1e-9)


# ---------------------------------------------------------------------------
# 4. Edge-Case & Fail-Closed Error-Handling Tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("bad_win_prob", "bad_devig_prob"),
    [
        (float("nan"), 0.50),
        (0.62, float("nan")),
        (float("inf"), 0.50),
        (0.62, float("-inf")),
        (0.0, 0.50),
        (1.0, 0.50),
        (-0.05, 0.50),
        (1.10, 0.50),
        (None, 0.50),
    ],
)
def test_should_raise_value_error_when_epistemic_gate_receives_invalid_probabilities(
    well_calibrated_dense_dataset: dict[str, Any],
    bad_win_prob: Any,
    bad_devig_prob: Any,
):
    # Arrange
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")

    # Act / Assert
    with pytest.raises(ValueError):
        evaluate_gate(
            win_prob=bad_win_prob,
            devig_market_prob=bad_devig_prob,
            cal_scores=well_calibrated_dense_dataset["scores"],
            cal_labels=well_calibrated_dense_dataset["labels"],
        )


@pytest.mark.parametrize(
    ("cal_scores", "cal_labels", "fold_ids"),
    [
        ([], [], None),
        ([0.4, 0.5, 0.6], [0, 1, 1], None),
        ([0.4, 0.5, 0.6, 0.7], [0, 1, 1], None),
        ([0.4, 0.5, 0.6, 0.7], [0, 1, 1, 0], [0, 1]),
        ([0.4, 0.5, 0.6, 0.7], [0, 1, 2, 0], None),
    ],
)
def test_should_raise_value_error_when_calibration_set_empty_short_or_mismatched(
    cal_scores: list[float],
    cal_labels: list[int],
    fold_ids: list[int] | None,
):
    # Arrange
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")

    # Act / Assert
    with pytest.raises(ValueError):
        evaluate_gate(
            win_prob=0.65,
            devig_market_prob=0.52,
            cal_scores=cal_scores,
            cal_labels=cal_labels,
            fold_ids=fold_ids,
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"base_units": -0.1, "epistemic_interval_width": 0.02, "smooth_ece": 0.02},
        {"base_units": 0.5, "epistemic_interval_width": -0.01, "smooth_ece": 0.02},
        {"base_units": 0.5, "epistemic_interval_width": 0.02, "smooth_ece": -0.01},
        {"base_units": 0.5, "epistemic_interval_width": 0.02, "smooth_ece": 1.05},
        {"base_units": 0.5, "epistemic_interval_width": 0.02, "smooth_ece": float("nan")},
        {"base_units": 0.5, "epistemic_interval_width": 0.02, "smooth_ece": 0.02, "min_units": 0.70, "max_units": 0.50},
    ],
)
def test_should_raise_value_error_when_smoothece_sizing_receives_invalid_numeric_inputs(
    kwargs: dict[str, Any],
):
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")

    # Act / Assert
    with pytest.raises(ValueError):
        apply_sizing(**kwargs)


def test_should_return_zero_units_without_veto_when_base_units_is_zero_and_calibration_healthy():
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")

    # Act
    result = apply_sizing(base_units=0.0, epistemic_interval_width=0.03, smooth_ece=0.01)

    # Assert
    assert result["vetoed"] is False
    assert result["sized_units"] == 0.0


# ---------------------------------------------------------------------------
# 5. Integration Tests: compile_official_card_from_dossier
# ---------------------------------------------------------------------------


def test_should_attach_v66_venn_abers_metadata_and_summary_when_compiling_well_calibrated_dossier(
    tmp_path: Path,
    well_calibrated_dense_dataset: dict[str, Any],
):
    # Arrange
    dossier = _make_synthetic_v66_dossier(
        [
            _candidate_row("Amon-Ra St. Brown", win_prob=0.66, devig_market_prob=0.52),
            _candidate_row(
                "DJ Moore",
                team="CHI",
                win_prob=0.66,
                devig_market_prob=0.52,
            ),
        ],
        v66_calibration_context={
            "cal_scores": well_calibrated_dense_dataset["scores"],
            "cal_labels": well_calibrated_dense_dataset["labels"],
            "fold_ids": well_calibrated_dense_dataset["fold_ids_2"],
        },
    )
    d_path = tmp_path / "dossier_v66_happy.json"
    d_path.write_text(json.dumps(dossier), encoding="utf-8")

    # Act
    card = card_compiler.compile_official_card_from_dossier(d_path, dry_run=True)

    # Assert
    summary = card.get("v66_calibration_gate_summary")
    assert isinstance(summary, dict)
    assert summary["enforced"] is True
    assert summary["mode"] == "cross_venn_abers_geometric"
    assert summary["smooth_ece_observed"] == pytest.approx(
        well_calibrated_dense_dataset["expected_smooth_ece"], abs=1e-4
    )
    assert summary["vetoed_epistemic_count"] == 0

    singles = card["official_tracked_single_confidence_picks"]
    assert len(singles) == 2
    for pick in singles:
        va = pick.get("v66_venn_abers")
        assert isinstance(va, dict)
        assert va["mode"] == "cross_venn_abers_geometric"
        assert va["epistemic_interval_width"] <= 0.10
        assert va["p0_lower"] > pick["devig_market_prob"]


def test_should_evict_wide_epistemic_candidates_and_record_rejection_reason_when_compiling_card(
    tmp_path: Path,
    over_boundary_width_dataset: dict[str, Any],
):
    # Arrange
    dossier = _make_synthetic_v66_dossier(
        [_candidate_row("Wide Interval WR", win_prob=0.65, devig_market_prob=0.50)],
        v66_calibration_context={
            "cal_scores": over_boundary_width_dataset["scores"],
            "cal_labels": over_boundary_width_dataset["labels"],
            "smooth_ece_override": 0.02,
        },
    )
    d_path = tmp_path / "dossier_v66_wide_veto.json"
    d_path.write_text(json.dumps(dossier), encoding="utf-8")

    # Act
    card = card_compiler.compile_official_card_from_dossier(d_path, dry_run=True)

    # Assert
    assert card["official_tracked_single_confidence_picks"] == []
    reasons = card["rejected_stage5_summary"]["rejected_counts_by_reason"]
    assert reasons.get("v66_epistemic_width_exceeds_cap", 0) == 1
    assert card["v66_calibration_gate_summary"]["vetoed_epistemic_count"] == 1


def test_should_evict_all_candidates_when_dossier_smoothece_exceeds_veto_ceiling(
    tmp_path: Path,
    well_calibrated_dense_dataset: dict[str, Any],
    severe_miscalibration_dataset: dict[str, Any],
):
    # Arrange: pass calibrated scores or severe dataset triggering smooth_ece > 0.080
    dossier = _make_synthetic_v66_dossier(
        [_candidate_row("Amon-Ra St. Brown", win_prob=0.66, devig_market_prob=0.52)],
        v66_calibration_context={
            "cal_scores": severe_miscalibration_dataset["scores"],
            "cal_labels": severe_miscalibration_dataset["labels"],
        },
    )
    d_path = tmp_path / "dossier_v66_smoothece_veto.json"
    d_path.write_text(json.dumps(dossier), encoding="utf-8")

    # Act
    card = card_compiler.compile_official_card_from_dossier(d_path, dry_run=True)

    # Assert
    assert card["official_tracked_single_confidence_picks"] == []
    summary = card["v66_calibration_gate_summary"]
    assert summary["smooth_ece_observed"] > 0.080
    assert summary["vetoed_smoothece_count"] >= 1
    reasons = card["rejected_stage5_summary"]["rejected_counts_by_reason"]
    assert (
        reasons.get("v66_smoothece_exceeds_veto_ceiling", 0) >= 1
        or reasons.get("v66_epistemic_width_exceeds_cap", 0) >= 1
    )


def test_should_reduce_pick_units_under_moderate_smoothece_and_enforce_team_volume_cap_after_haircut(
    tmp_path: Path,
    moderate_smoothece_dataset: dict[str, Any],
):
    # Arrange: 4 DET offensive-volume OVER picks at win_prob=0.64 (base_units=0.65 before SmoothECE haircut)
    # Moderate smooth_ece (~0.0486 > 0.030) must shrink each pick strictly below 0.65 AND preserve <= 1.50u DET cap
    ranked = [
        _candidate_row("Amon-Ra St. Brown", stat_key="rec_yds", win_prob=0.64, devig_market_prob=0.52),
        _candidate_row(
            "Jahmyr Gibbs",
            position="RB",
            market="Total Rushing Yards (incl. overtime)",
            stat_key="rush_yds",
            win_prob=0.64,
            devig_market_prob=0.52,
        ),
        _candidate_row("Sam LaPorta", position="TE", stat_key="rec_yds", win_prob=0.64, devig_market_prob=0.52),
        _candidate_row("David Montgomery", position="RB", stat_key="rush_yds", market="Total Rushing Yards (incl. overtime)", win_prob=0.64, devig_market_prob=0.52),
    ]
    dossier = _make_synthetic_v66_dossier(
        ranked,
        v66_calibration_context={
            "cal_scores": moderate_smoothece_dataset["scores"],
            "cal_labels": moderate_smoothece_dataset["labels"],
        },
    )
    d_path = tmp_path / "dossier_v66_moderate_smoothece.json"
    d_path.write_text(json.dumps(dossier), encoding="utf-8")

    # Act
    card = card_compiler.compile_official_card_from_dossier(d_path, dry_run=True)

    # Assert
    singles = card["official_tracked_single_confidence_picks"]
    assert len(singles) >= 1
    assert all(p["recommended_units"] < 0.65 for p in singles)
    assert all(p["v66_venn_abers"]["smoothece_sizing_mult"] < 1.0 for p in singles)
    det_over_units = sum(p["recommended_units"] for p in singles if p["team"] == "DET" and p["lean"] == "OVER")
    assert det_over_units <= 1.50 + 1e-6


def test_should_fail_closed_with_value_error_when_dossier_v66_context_has_fewer_than_four_samples(
    tmp_path: Path,
):
    # Arrange
    dossier = _make_synthetic_v66_dossier(
        [_candidate_row("Amon-Ra St. Brown", win_prob=0.66, devig_market_prob=0.52)],
        v66_calibration_context={
            "cal_scores": [0.40, 0.60],
            "cal_labels": [0, 1],
        },
    )
    d_path = tmp_path / "dossier_v66_short_cal.json"
    d_path.write_text(json.dumps(dossier), encoding="utf-8")

    # Act / Assert
    with pytest.raises(ValueError):
        card_compiler.compile_official_card_from_dossier(d_path, dry_run=True)


def test_should_fallback_to_v66_oos_artifact_smoothece_when_legacy_dossier_omits_v66_context(
    tmp_path: Path,
):
    # Arrange: legacy dossier omits v66_calibration_context -> should source OOS artifact smooth_ece (~0.03335)
    dossier = _make_synthetic_v66_dossier(
        [_candidate_row("Amon-Ra St. Brown", win_prob=0.61, devig_market_prob=0.50)],
        v66_calibration_context=None,
    )
    d_path = tmp_path / "dossier_legacy_no_ctx.json"
    d_path.write_text(json.dumps(dossier), encoding="utf-8")

    # Act
    card = card_compiler.compile_official_card_from_dossier(d_path, dry_run=True)

    # Assert
    summary = card.get("v66_calibration_gate_summary")
    assert isinstance(summary, dict)
    assert summary["enforced"] is True
    assert summary["smooth_ece_observed"] == pytest.approx(0.03335278, abs=1e-4)
    assert len(card["official_tracked_single_confidence_picks"]) == 1


# ---------------------------------------------------------------------------
# 6. Property-Based Tests (Hypothesis Mathematical Invariants)
# ---------------------------------------------------------------------------


@settings(max_examples=20, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    win_prob=st.floats(min_value=0.15, max_value=0.85, allow_nan=False, allow_infinity=False),
    devig_prob=st.floats(min_value=0.20, max_value=0.80, allow_nan=False, allow_infinity=False),
)
def test_should_satisfy_venn_abers_probability_ordering_invariant_when_given_arbitrary_valid_inputs(
    win_prob: float,
    devig_prob: float,
):
    # Arrange
    evaluate_gate = _require_symbol("evaluate_v66_venn_abers_epistemic_gate")
    cal_scores = [0.20 + 0.60 * (i / 19.0) for i in range(20)]
    cal_labels = [1 if s >= 0.5 else 0 for s in cal_scores]

    # Act
    res = evaluate_gate(
        win_prob=win_prob,
        devig_market_prob=devig_prob,
        cal_scores=cal_scores,
        cal_labels=cal_labels,
        max_epistemic_width=0.99,
    )

    # Assert
    assert 0.0 <= res["p0_lower"] <= res["p_calibrated"] <= res["p1_upper"] <= 1.0
    assert res["epistemic_interval_width"] == pytest.approx(
        res["p1_upper"] - res["p0_lower"], abs=1e-6
    )


@settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    base_units=st.floats(min_value=0.25, max_value=0.65, allow_nan=False, allow_infinity=False),
    w1=st.floats(min_value=0.0, max_value=0.095, allow_nan=False, allow_infinity=False),
    delta_w=st.floats(min_value=0.0, max_value=0.05, allow_nan=False, allow_infinity=False),
    ece1=st.floats(min_value=0.0, max_value=0.080, allow_nan=False, allow_infinity=False),
    delta_ece=st.floats(min_value=0.0, max_value=0.04, allow_nan=False, allow_infinity=False),
)
def test_should_enforce_monotonic_non_increasing_unit_sizing_when_smoothece_or_width_increases(
    base_units: float,
    w1: float,
    delta_w: float,
    ece1: float,
    delta_ece: float,
):
    # Arrange
    apply_sizing = _require_symbol("apply_v66_smoothece_unit_sizing")
    w2 = min(0.15, w1 + delta_w)
    ece2 = min(0.15, ece1 + delta_ece)

    # Act
    low_uncertainty = apply_sizing(base_units=base_units, epistemic_interval_width=w1, smooth_ece=ece1)
    higher_uncertainty = apply_sizing(base_units=base_units, epistemic_interval_width=w2, smooth_ece=ece2)

    # Assert
    assert 0.0 <= low_uncertainty["sized_units"] <= 0.65
    assert 0.0 <= higher_uncertainty["sized_units"] <= 0.65
    assert higher_uncertainty["sized_units"] <= low_uncertainty["sized_units"] + 1e-9
    assert higher_uncertainty["sizing_multiplier"] <= low_uncertainty["sizing_multiplier"] + 1e-9


def test_should_preserve_exact_zero_book_line_without_falsy_fallback(tmp_path: Path):
    row = _candidate_row(
        "Amon-Ra St. Brown",
        market="1st Quarter Winning Margin",
        stat_key="q1_margin",
        line=0.0,
        win_prob=0.62,
        devig_market_prob=0.50,
    )
    row["book_line"] = 0.0
    row["line"] = 9.5
    dossier = _make_synthetic_v66_dossier([row], v66_calibration_context=None)
    d_path = tmp_path / "dossier_zero_line.json"
    d_path.write_text(json.dumps(dossier), encoding="utf-8")

    card = card_compiler.compile_official_card_from_dossier(d_path, dry_run=True)
    singles = card["official_tracked_single_confidence_picks"]
    assert len(singles) == 1
    assert singles[0]["line"] == 0.0
