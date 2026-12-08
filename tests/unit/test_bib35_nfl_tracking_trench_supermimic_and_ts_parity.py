"""Unit tests for Bib35 closure wave: Stream 16C kernels, causal symmetry, NFKD provenance, and TS parity."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from intelligence.coaching.spatial_ghosts_and_step_turn_evaluator import (
    PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS,
    evaluate_causal_16c_spatial_ghosts_step_turn_matchup,
    nguyen_yurko_inverse_scaled_arcsine_step,
    nguyen_yurko_scaled_arcsine_step_transform,
    pipping_gamon_multinomial_trench_disruption,
    szekely_combine_decay_rookie_prior,
)
from scripts.ops.gse_coach_mind_simulator import (
    compute_pre_projection_universal_and_deep_non_stationary_priors,
)
from scripts.ops.verify_and_wire_all_layers_before_sim import (
    verify_layer_4_equations_and_operators,
    verify_layer_6_corpus_streams_15l_15m_and_data_freshness,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_scaled_arcsine_step_transform_monotonic_and_invertible() -> None:
    vals = [0.0, 0.08, 0.25, 0.55, 0.9, 1.15]
    trans = [float(nguyen_yurko_scaled_arcsine_step_transform(v)) for v in vals]
    for a, b in zip(trans, trans[1:]):
        assert b > a
    for v, t in zip(vals, trans):
        back = float(nguyen_yurko_inverse_scaled_arcsine_step(t))
        assert abs(back - v) < 1e-9


def test_pipping_gamon_multinomial_disruption_weights_and_monotonicity() -> None:
    assert PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS == {
        "loss": 0.0,
        "win_only": 0.009,
        "pressure": 0.103,
        "sack": 1.0,
    }
    weak = pipping_gamon_multinomial_trench_disruption(rusher_strength=-0.6, blocker_strengths=[0.5], help_indicator=0.0)
    strong = pipping_gamon_multinomial_trench_disruption(rusher_strength=1.1, blocker_strengths=[-0.4], help_indicator=0.0)
    helped = pipping_gamon_multinomial_trench_disruption(rusher_strength=1.1, blocker_strengths=[-0.4, 0.1], help_indicator=1.0)

    for res in (weak, strong, helped):
        p_sum = sum(res["outcome_probs"].values())
        assert abs(p_sum - 1.0) < 1e-5
    assert strong["early_win_prob"] > weak["early_win_prob"]
    assert strong["expected_disruption_q"] > weak["expected_disruption_q"]
    assert helped["early_win_prob"] < strong["early_win_prob"]


def test_szekely_combine_decay_zeroes_at_four_games() -> None:
    for g in range(4):
        out = szekely_combine_decay_rookie_prior(combine_score_z=1.5, nfl_games_played=g, nfl_snaps_played=g * 20)
        assert out["combine_weight"] > 0.0
        assert out["combine_prior_active"] is True
    for g in (4, 6, 17):
        out = szekely_combine_decay_rookie_prior(combine_score_z=1.5, nfl_games_played=g, nfl_snaps_played=g * 25)
        assert out["combine_weight"] == 0.0
        assert out["combine_contribution_z"] == 0.0
        assert out["combine_prior_active"] is False


def test_stream_16c_fail_closed_swap_symmetry_and_causal_compendium_gate() -> None:
    with pytest.raises(ValueError):
        evaluate_causal_16c_spatial_ghosts_step_turn_matchup("UNKNOWN_TEAM", "HOU")

    w9 = evaluate_causal_16c_spatial_ghosts_step_turn_matchup("IND", "HOU", {"target_week": 9})
    assert w9["compendium_week11_context"]["causal_eligible"] is False

    ab = evaluate_causal_16c_spatial_ghosts_step_turn_matchup("IND", "HOU", {"target_week": 11, "wind_mph": 6.5, "is_indoor": False})
    ba = evaluate_causal_16c_spatial_ghosts_step_turn_matchup("HOU", "IND", {"target_week": 11, "wind_mph": 6.5, "is_indoor": False})
    assert ab["compendium_week11_context"]["causal_eligible"] is True
    assert ab["stream_16c_away_null_hold_edge"] == 0.0
    assert ab["stream_16c_home_null_hold_edge"] == 0.0

    for suffix in ("spatial_step_turn_edge", "trench_bt_edge", "shac_izof_edge", "null_hold_edge"):
        assert math.isclose(ab[f"stream_16c_away_{suffix}"], ba[f"stream_16c_home_{suffix}"], abs_tol=1e-9)
        assert math.isclose(ab[f"stream_16c_home_{suffix}"], ba[f"stream_16c_away_{suffix}"], abs_tol=1e-9)
    assert math.isclose(
        ab["stream_16c_net_spatial_trench_shac_diff"] + ba["stream_16c_net_spatial_trench_shac_diff"],
        0.0,
        abs_tol=1e-9,
    )


def test_simulator_and_presim_layers_wire_stream_16c() -> None:
    sim = compute_pre_projection_universal_and_deep_non_stationary_priors(
        "IND",
        "HOU",
        {"wind_mph": 6.5, "is_indoor": False},
    )
    assert "stream_16c_spatial_ghosts_step_turn_and_shac" in sim
    assert sim["stream_16c_spatial_ghosts_step_turn_and_shac"]["schema"] == "stream_16c_spatial_matchup_v1"

    l4 = verify_layer_4_equations_and_operators()
    assert l4["nfl_tracking_trench_supermimic_combine_verified"] is True

    l6 = verify_layer_6_corpus_streams_15l_15m_and_data_freshness()
    assert l6["spatial_ghosts_step_turn_16c_live"] is True
    assert l6["ind_hou_conditioner_keys_verified"] >= 160


def test_bib35_receipt_feed_and_license_pure_ascii_nfkd_provenance() -> None:
    license_path = REPO_ROOT / ".licenses" / "literature_search_arxiv_LICENSE.txt"
    assert license_path.is_file()

    rec_path = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-12-08" / "bib35_arxiv_compendium_verified_receipt.json"
    feed_path = REPO_ROOT / "brain" / "feeds" / "2026-12-08" / "bib35_arxiv_and_compendium_2026_12_08.jsonl"

    rec_bytes = rec_path.read_bytes()
    feed_bytes = feed_path.read_bytes()
    assert all(b <= 127 for b in rec_bytes)
    assert all(b <= 127 for b in feed_bytes)

    receipt = json.loads(rec_bytes.decode("utf-8"))
    assert receipt["total_entries"] == 35
    assert receipt["retracted_count"] == 0
    assert len(receipt["entries"]) == 35

    feed_rows = [json.loads(line) for line in feed_bytes.decode("utf-8").splitlines() if line.strip()]
    assert len(feed_rows) == 35

    all_rec_authors = " | ".join(a for e in receipt["entries"] for a in e.get("authors", []))
    all_feed_authors = " | ".join(a for row in feed_rows for a in row.get("authors", []))
    expected_restored = [
        "Velez Jimenez",
        "Matej Uhrin",
        "Ondrej Hubacek",
        "Jil Klunder",
        "Timo Lohr",
        "Luis Meireles",
        "Joao Mendes-Moreira",
        "Jonathan Pipping-Gamon",
    ]
    for name in expected_restored:
        assert name in all_rec_authors, f"Missing restored author {name} in receipt"
        assert name in all_feed_authors, f"Missing restored author {name} in feed"
