"""Unit tests for clean-room GSE Platform Phase P1/P2 engines."""

from __future__ import annotations

import importlib
import math
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from gse_platform_p0 import (  # noqa: E402
    ALLOWED_DFS_RULE_TYPES,
    DfsRuleSpec,
    ProspectCard,
    RosterPlayer,
    canonical_rule_params_hash,
    compute_prop_quantiles,
    evaluate_draft_trade,
    pick_trade_value,
    rank_draft_board,
    score_prospect_for_pick,
    validate_lineup_rules,
)


def _sample_classic_roster(*, with_opposing_dst: bool = False) -> list[RosterPlayer]:
    last_slot = (
        RosterPlayer("p9", "BUF DST", "DST", "BUF", "KC", "KC_BUF", 2900, 7.2)
        if with_opposing_dst
        else RosterPlayer("p9", "MIA DST", "DST", "MIA", "NYJ", "MIA_NYJ", 2900, 7.2)
    )
    return [
        RosterPlayer("p1", "Patrick Mahomes", "QB", "KC", "BUF", "KC_BUF", 7600, 22.4),
        RosterPlayer("p2", "Xavier Worthy", "WR", "KC", "BUF", "KC_BUF", 6100, 14.5),
        RosterPlayer("p3", "Travis Kelce", "TE", "KC", "BUF", "KC_BUF", 5800, 13.8),
        RosterPlayer("p4", "Khalil Shakir", "WR", "BUF", "KC", "KC_BUF", 5900, 13.2),
        RosterPlayer("p5", "James Cook", "RB", "BUF", "KC", "KC_BUF", 6700, 16.4),
        RosterPlayer("p6", "Saquon Barkley", "RB", "PHI", "DAL", "PHI_DAL", 7900, 21.0),
        RosterPlayer("p7", "CeeDee Lamb", "WR", "DAL", "PHI", "PHI_DAL", 4200, 17.5),
        RosterPlayer("p8", "Jake Ferguson", "TE", "DAL", "PHI", "PHI_DAL", 2800, 9.5),
        last_slot,
    ]


def test_prop_quantiles_empirical_fallback_and_conditional_vine() -> None:
    tight = compute_prop_quantiles([70.0, 71.0, 72.0, 72.5, 73.0, 74.0])
    assert tight.method == "empirical_linear"
    assert tight.confidence_band == "TIGHT"
    assert (
        tight.floor_q10
        <= tight.q40
        <= tight.median_q50
        <= tight.q60
        <= tight.ceiling_q90
    )
    assert tight.core_spread == round(tight.q60 - tight.q40, 4)

    wide = compute_prop_quantiles([10.0, 25.0, 50.0, 85.0, 140.0])
    assert wide.confidence_band == "WIDE"

    # Below min_vine_samples explicitly exercises the empirical_linear fallback
    below_threshold = compute_prop_quantiles(
        [10.0, 20.0, 30.0, 40.0, 50.0],
        covariates=[1.0, 2.0, 3.0, 4.0, 5.0],
        target_covariate=3.0,
        min_vine_samples=12,
    )
    assert below_threshold.method == "empirical_linear"

    covariates = [40.0 + i * 1.2 for i in range(16)]
    samples = [52.0 + i * 2.5 + (i % 3) * 0.5 for i in range(16)]
    cond_low = compute_prop_quantiles(
        samples,
        covariates=covariates,
        target_covariate=41.0,
        min_vine_samples=12,
    )
    cond_high = compute_prop_quantiles(
        samples,
        covariates=covariates,
        target_covariate=57.0,
        min_vine_samples=12,
    )
    assert cond_low.floor_q10 <= cond_low.median_q50 <= cond_low.ceiling_q90
    assert cond_high.median_q50 >= cond_low.median_q50

    with pytest.raises(ValueError, match="non-empty"):
        compute_prop_quantiles([])
    with pytest.raises(ValueError, match="finite"):
        compute_prop_quantiles([10.0, math.nan])
    with pytest.raises(ValueError, match="both be set"):
        compute_prop_quantiles([10.0, 20.0], covariates=[1.0, 2.0])
    with pytest.raises(ValueError, match="min_vine_samples"):
        compute_prop_quantiles([10.0, 20.0], min_vine_samples="12")  # type: ignore[arg-type]


def test_prop_quantiles_controlled_conditional_vine_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    class FakeBicop:
        def hinv1(self, grid: Any) -> list[float]:
            captured["grid"] = grid
            return [0.15, 0.42, 0.55, 0.68, 0.92]

    class FakePV:
        class Bicop:
            @staticmethod
            def from_data(u_matrix: Any) -> FakeBicop:
                captured["u_matrix_shape"] = (len(u_matrix), len(u_matrix[0]))
                return FakeBicop()

    class FakeNP:
        float64 = float

        @staticmethod
        def column_stack(cols: list[list[float]]) -> list[list[float]]:
            return [[cols[0][i], cols[1][i]] for i in range(len(cols[0]))]

        @staticmethod
        def asfortranarray(arr: Any, dtype: Any = None) -> Any:
            return arr

    real_import = importlib.import_module

    def fake_import(name: str) -> Any:
        if name == "numpy":
            return FakeNP
        if name == "pyvinecopulib":
            return FakePV
        return real_import(name)

    monkeypatch.setattr(importlib, "import_module", fake_import)
    samples = [50.0 + i * 3.0 for i in range(14)]
    cov = [20.0 + i * 1.5 for i in range(14)]
    res = compute_prop_quantiles(
        samples,
        covariates=cov,
        target_covariate=28.0,
        min_vine_samples=12,
    )
    assert res.method == "vine_copula_conditional"
    assert captured["u_matrix_shape"] == (14, 2)
    assert [row[1] for row in captured["grid"]] == [0.10, 0.40, 0.50, 0.60, 0.90]
    assert res.floor_q10 < res.median_q50 < res.ceiling_q90


def test_dfs_rule_dsl_validation_and_deterministic_hashing() -> None:
    assert len(ALLOWED_DFS_RULE_TYPES) == 7
    rules = [
        DfsRuleSpec("qb-stack", {"min_receivers": 2, "positions": ["WR", "TE"]}),
        DfsRuleSpec("game-stack", {"min_players": 4, "game_id": "KC_BUF"}),
        DfsRuleSpec("bring-back", {"min_opponent_players": 1}),
        DfsRuleSpec("avoid-defense-vs-qb", {}),
        DfsRuleSpec("max-exposure", {"max_pct": 0.45}),
        DfsRuleSpec("min-exposure", {"min_pct": 0.05, "player_id": "p1"}),
    ]
    nested = DfsRuleSpec("qb-stack", {"nested": {"version": 1}})
    with pytest.raises(TypeError):
        nested.params["nested"]["version"] = 2

    # Set parameters normalize deterministically to sorted tuples and hash stably
    set_rule = DfsRuleSpec("qb-stack", {"min_receivers": 1, "positions": {"WR", "TE"}})
    list_rule = DfsRuleSpec("qb-stack", {"min_receivers": 1, "positions": ["TE", "WR"]})
    assert canonical_rule_params_hash([set_rule]) == canonical_rule_params_hash([list_rule])
    assert validate_lineup_rules(_sample_classic_roster(), [set_rule]).is_valid is True

    h1 = canonical_rule_params_hash(rules)
    h2 = canonical_rule_params_hash(rules)
    assert h1 == h2
    assert len(h1) == 64

    roster = _sample_classic_roster()
    exposures = {p.player_id: 0.25 for p in roster}
    ok = validate_lineup_rules(roster, rules, salary_cap=50000, exposure_map=exposures)
    assert ok.is_valid is True
    assert ok.total_salary == 49900
    assert ok.violations == ()

    with pytest.raises(ValueError, match="positions"):
        validate_lineup_rules(roster, [DfsRuleSpec("qb-stack", {"positions": "WR"})])
    with pytest.raises(ValueError, match="min_players"):
        validate_lineup_rules(roster, [DfsRuleSpec("game-stack", {"min_players": -1})])
    with pytest.raises(ValueError, match="salary_cap"):
        validate_lineup_rules(roster, rules, salary_cap=math.nan)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="bool"):
        validate_lineup_rules(
            roster,
            [DfsRuleSpec("captain-sync", {"exact_one_captain": "false"})],
        )

    bad_dst_roster = _sample_classic_roster(with_opposing_dst=True)
    bad_exp = dict(exposures)
    bad_exp["p1"] = 0.01
    bad_exp["p6"] = 0.60
    bad = validate_lineup_rules(
        bad_dst_roster,
        rules,
        salary_cap=49000,
        exposure_map=bad_exp,
    )
    assert bad.is_valid is False
    joined = "\n".join(bad.violations)
    assert "avoid-defense-vs-qb" in joined
    assert "max-exposure" in joined
    assert "min-exposure" in joined
    assert "exceeds cap" in joined

    showdown_roster = [
        RosterPlayer("s1", "Josh Allen", "QB", "BUF", "KC", "KC_BUF", 16200, 24.5, True),
        RosterPlayer("s2", "Khalil Shakir", "WR", "BUF", "KC", "KC_BUF", 8800, 13.4, False),
        RosterPlayer("s3", "Dalton Kincaid", "TE", "BUF", "KC", "KC_BUF", 6400, 10.1, False),
        RosterPlayer("s4", "Patrick Mahomes", "QB", "KC", "BUF", "KC_BUF", 10400, 21.0, False),
        RosterPlayer("s5", "Xavier Worthy", "WR", "KC", "BUF", "KC_BUF", 5600, 12.0, False),
        RosterPlayer("s6", "Harrison Butker", "K", "KC", "BUF", "KC_BUF", 2400, 8.2, False),
    ]
    cap_ok = validate_lineup_rules(
        showdown_roster,
        [DfsRuleSpec("captain-sync", {"exact_one_captain": True, "require_qb_pair": True})],
        salary_cap=50000,
        required_roster_size=6,
    )
    assert cap_ok.is_valid is True

    # Independent require_qb_pair check fires even if require_teammate_pass_catcher is False
    wr_cap_no_qb = [
        RosterPlayer("s1", "Khalil Shakir", "WR", "BUF", "KC", "KC_BUF", 16200, 24.5, True),
        RosterPlayer("s2", "James Cook", "RB", "BUF", "KC", "KC_BUF", 8800, 13.4, False),
        RosterPlayer("s3", "Dalton Kincaid", "TE", "BUF", "KC", "KC_BUF", 6400, 10.1, False),
        RosterPlayer("s4", "Patrick Mahomes", "QB", "KC", "BUF", "KC_BUF", 10400, 21.0, False),
        RosterPlayer("s5", "Xavier Worthy", "WR", "KC", "BUF", "KC_BUF", 5600, 12.0, False),
        RosterPlayer("s6", "Harrison Butker", "K", "KC", "BUF", "KC_BUF", 2400, 8.2, False),
    ]
    cap_missing_qb = validate_lineup_rules(
        wr_cap_no_qb,
        [
            DfsRuleSpec(
                "captain-sync",
                {
                    "exact_one_captain": True,
                    "require_teammate_pass_catcher": False,
                    "require_qb_pair": True,
                },
            )
        ],
        salary_cap=50000,
        required_roster_size=6,
    )
    assert cap_missing_qb.is_valid is False
    assert "needs same QB" in cap_missing_qb.violations[0]


def test_draft_recommender_ranking_and_reciprocal_trade_evaluation() -> None:
    needs = {"QB": 0.90, "WR": 0.70, "RB": 0.25}
    prospects = [
        ProspectCard(
            "c1",
            "Top QB",
            "QB",
            overall_rank=3,
            positional_rank=1,
            war_projection=2.4,
            qb_grade_adj=0.05,
        ),
        ProspectCard(
            "c2",
            "Elite WR",
            "WR",
            overall_rank=2,
            positional_rank=1,
            war_projection=1.9,
        ),
        ProspectCard(
            "c3",
            "Value RB",
            "RB",
            overall_rank=18,
            positional_rank=1,
            war_projection=1.2,
        ),
    ]
    rec_qb = score_prospect_for_pick(prospects[0], pick_number=5, team_needs={" qb ": 0.90})
    assert 0.50 <= rec_qb.board_value <= 1.40
    assert abs(rec_qb.need_value - 1.162) < 1e-4
    assert rec_qb.pos_value == 1.21
    assert rec_qb.qb_context_adj == 0.05

    # Lower positional_rank (3 vs 1) lowers positional scarcity adjustment & composite score
    qb3 = ProspectCard("c1b", "QB3", "QB", overall_rank=3, positional_rank=3, war_projection=2.4)
    assert score_prospect_for_pick(qb3, 5, needs).pos_value < 1.21

    board1 = rank_draft_board(prospects, pick_number=5, team_needs=needs, top_n=2)
    board2 = rank_draft_board(prospects, pick_number=5, team_needs=needs, top_n=2)
    assert board1 == board2
    assert len(board1) == 2
    assert board1[0].player_id == "c1"
    assert board1[0].composite_score >= board1[1].composite_score

    # Trade pick anchors and future discounting across all accepted years 0..5
    assert pick_trade_value(1, 0) == 3000.0
    assert pick_trade_value(1, 1) == 2400.0
    assert pick_trade_value(2, 2) == round(2600.0 * 0.65, 4)
    assert pick_trade_value(1, 3) > pick_trade_value(1, 4) > pick_trade_value(1, 5)

    ab = evaluate_draft_trade([1], [2, (10, 1)])
    ba = evaluate_draft_trade([2, (10, 1)], [1])
    assert ab.side_a_value == ba.side_b_value
    assert ab.side_b_value == ba.side_a_value
    assert ab.net_delta_for_a == -ba.net_delta_for_a
    assert ab.verdict == "FAVORS_SIDE_B"
    assert ba.verdict == "FAVORS_SIDE_A"

    with pytest.raises(ValueError, match="duplicate pick"):
        evaluate_draft_trade([1, 1], [2])
    with pytest.raises(ValueError, match="both sides"):
        evaluate_draft_trade([1, (5, 1)], [(5, 1), 3])
