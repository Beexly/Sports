"""Unit tests for the Thanksgiving Continuous 3-Game Simulation Marathon runner."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from scripts.ops.run_thanksgiving_continuous_sim_marathon import (
    DEFAULT_THANKSGIVING_GAMES,
    StreamingMatchupAccumulator,
    extract_bundle_game_metrics,
    parse_games_arg,
    run_marathon,
)


def _fake_bundle(away: str, home: str, *, n_sims: int, seed_offset: int) -> dict[str, Any]:
    drift = ((seed_offset // 1000) - 2) * 0.1
    return {
        "matchup": f"{away} @ {home}",
        "week": 12,
        "n_sims": n_sims,
        "seed_offset": seed_offset,
        "master_bundle_sha256": f"{away.lower()}{home.lower()}" + "0" * 58,
        "stage2_jev_spine_and_10k_simulation": {
            "branch_a_tuten_out_primary": {
                "n_sims": n_sims,
                "total_snaps_simulated": n_sims * 175,
                "home_win_prob": 0.55 + drift * 0.01,
                "away_win_prob": 0.45 - drift * 0.01,
                "home_margin_bal_minus_jax": {"mean": 2.4 + drift},
                "total_points": {"mean": 49.5 + drift},
            }
        },
        "stage5_360_conjunction_gate": {
            "max_prop_win_prob": 0.6125,
            "coach_first_books_last_and_anchor_parlays": {
                "game_line_comparison": {
                    "book_home_spread": 2.5,
                    "book_total": 49.0,
                    "gse_fair_home_spread": 2.4 + drift,
                    "gse_fair_total": 49.5 + drift,
                },
                "ranked_prop_comparisons": [
                    {
                        "athlete": f"{away} QB1",
                        "team": away,
                        "market": "Total Passing Yards (incl. overtime)",
                        "lean": "OVER",
                        "line": 244.5,
                        "american_odds": -110,
                        "win_prob": 0.6125,
                        "edge_vs_devig": 0.0887,
                        "antigrift_passed": True,
                        "sniper_stage5_eligible": True,
                    },
                    {
                        "athlete": f"{home} RB2",
                        "team": home,
                        "market": "Total Rushing Yards (incl. overtime)",
                        "lean": "OVER",
                        "line": 25.5,
                        "american_odds": -110,
                        "win_prob": 0.51,
                        "edge_vs_devig": -0.0138,
                        "antigrift_passed": False,
                        "sniper_stage5_eligible": False,
                    },
                ],
            },
        },
    }


def test_parse_games_arg_valid_and_invalid() -> None:
    assert parse_games_arg(None) == list(DEFAULT_THANKSGIVING_GAMES)
    assert parse_games_arg("chi@det, phi@dal, kc@buf") == [
        ("CHI", "DET"),
        ("PHI", "DAL"),
        ("KC", "BUF"),
    ]
    with pytest.raises(ValueError):
        parse_games_arg("CHIDET")


def test_streaming_accumulator_combines_rounds_accurately() -> None:
    acc = StreamingMatchupAccumulator("CHI @ DET")
    m1 = extract_bundle_game_metrics(_fake_bundle("CHI", "DET", n_sims=10000, seed_offset=1000))
    m2 = extract_bundle_game_metrics(_fake_bundle("CHI", "DET", n_sims=10000, seed_offset=2000))
    acc.update(m1)
    acc.update(m2)
    s = acc.summary()
    assert s["rounds_completed"] == 2
    assert s["total_worlds_accumulated"] == 20000
    assert s["total_snaps_accumulated"] == 3500000
    assert abs(s["mean_projected_total_points"] - 49.45) < 1e-6
    assert s["mc_standard_error_win_prob"] < 0.004
    assert m1["stage5_eligible_props_count"] == 1


def test_run_marathon_multi_round_atomic_output(tmp_path: Path) -> None:
    out_file = tmp_path / "thanksgiving_marathon.json"
    calls: list[tuple[str, str, int, int, bool]] = []

    def _runner(*, away: str, home: str, week: int, n_sims: int, seed_offset: int, persist_outputs: bool) -> dict[str, Any]:
        calls.append((away, home, week, seed_offset, persist_outputs))
        return _fake_bundle(away, home, n_sims=n_sims, seed_offset=seed_offset)

    res = run_marathon(
        games=DEFAULT_THANKSGIVING_GAMES,
        week=12,
        n_sims_per_round=10000,
        max_rounds=3,
        interval_sec=0.0,
        persist_first_and_last=True,
        out_path=out_file,
        runner_fn=_runner,
    )
    assert res["rounds_completed"] == 3
    assert res["total_worlds_all_games"] == 90000
    assert res["total_snaps_all_games"] == 90000 * 175
    assert len(calls) == 9
    assert calls[0][4] is True
    assert calls[3][4] is False

    on_disk = json.loads(out_file.read_text(encoding="ascii"))
    assert on_disk["schema"] == "gse_thanksgiving_continuous_sim_marathon_v1"
    assert set(on_disk["games_convergence_summary"].keys()) == {"CHI @ DET", "PHI @ DAL", "KC @ BUF"}
