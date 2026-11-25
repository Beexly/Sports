"""Golden-file parity tests for compute_nfl4th_decision_wp.

Tier 1 (structural) runs with no external data and verifies the three bugs
found in review are permanently fixed: no punt_wp hard floor inside opp 35,
accurate FG curve past 55 yards (~0.55 at 57 yards), and accurate FG curve
at 45 yards (~0.76-0.79).
Tier 2 (parity) compares against data/eval/nfl4th_golden_2024.json, produced
by scripts/ops/make_nfl4th_golden.R from the real nflverse/nfl4th package.
"""
from __future__ import annotations

import json
from pathlib import Path
import pytest

from intelligence.features.bdb_trench_combine_physics import (
    compute_nfl4th_decision_wp,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
GOLDEN = REPO_ROOT / "data" / "eval" / "nfl4th_golden_2024.json"

# Field -> absolute tolerance. fg_make_prob and go_conv_prob are physical
# probabilities and should track nfl4th tightly; the WP compositions carry
# model-structure differences and get a wider band.
PARITY_TOLERANCE = {
    "fg_make_prob": 0.010,
    "go_conv_prob": 0.030,
    "first_down_prob": 0.030,
    "go_wp": 0.030,
    "fg_wp": 0.030,
    "punt_wp": 0.030,
    "go_boost": 0.040,
}


def _call(
    yardline_100: float,
    ydstogo: float,
    score_diff: float,
    seconds_remaining: float,
    posteam_spread: float,
    total_line: float,
    is_dome: bool,
    posteam_timeouts: int = 3,
    defteam_timeouts: int = 3,
    is_home: bool | None = None,
    receive_2h_ko: bool | None = None,
):
    return compute_nfl4th_decision_wp(
        yardline_100=yardline_100,
        ydstogo=ydstogo,
        score_diff=score_diff,
        seconds_remaining=seconds_remaining,
        posteam_spread=posteam_spread,
        total_line=total_line,
        is_dome=is_dome,
        posteam_timeouts=posteam_timeouts,
        defteam_timeouts=defteam_timeouts,
        is_home=is_home,
        receive_2h_ko=receive_2h_ko,
    )


# ---------------------------------------------------------------- tier 1


def test_punt_wp_has_no_hard_floor_inside_opp_35() -> None:
    """Punting from the opponent 33 is bad, but it is not a zero-probability win."""
    out = _call(33.0, 5.0, 0.0, 900.0, 0.0, 44.5, False)
    assert out["punt_wp"] > 0.0, "punt_wp floored at 0.0 biases optimal_decision"


def test_fg_make_prob_matches_docstring_at_57_yards() -> None:
    out = _call(40.0, 5.0, 0.0, 900.0, 0.0, 44.5, False)  # 40 + 17 = 57 yd kick
    assert 0.45 <= out["fg_make_prob"] <= 0.62


def test_fg_make_prob_at_45_yards() -> None:
    out = _call(28.0, 5.0, 0.0, 900.0, 0.0, 44.5, False)  # 28 + 17 = 45 yd kick
    assert 0.74 <= out["fg_make_prob"] <= 0.81


def test_fg_make_prob_is_monotone_decreasing() -> None:
    probs = [
        _call(float(yl), 5.0, 0.0, 900.0, 0.0, 44.5, False)["fg_make_prob"]
        for yl in range(5, 52, 3)
    ]
    assert all(a >= b - 1e-9 for a, b in zip(probs, probs[1:]))


def test_decisions_are_mutually_consistent() -> None:
    out = _call(35.0, 2.0, -3.0, 300.0, 2.5, 47.0, False)
    assert out["optimal_decision"] in {"go", "fg", "punt"}
    best = max(out["go_wp"], out["fg_wp"], out["punt_wp"])
    assert (
        abs(
            best - out["go_wp"]
            if out["optimal_decision"] == "go"
            else best - out["fg_wp"]
            if out["optimal_decision"] == "fg"
            else best - out["punt_wp"]
        )
        < 1e-12
    )


# ---------------------------------------------------------------- tier 2


@pytest.fixture(scope="module")
def golden():
    if not GOLDEN.is_file():
        pytest.skip(
            "Run scripts/ops/make_nfl4th_golden.R to generate "
            "data/eval/nfl4th_golden_2024.json"
        )
    with GOLDEN.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def test_golden_payload_is_well_formed(golden) -> None:
    assert golden["meta"]["n_plays"] >= 100
    assert len(golden["plays"]) == golden["meta"]["n_plays"]
    first = golden["plays"][0]
    assert {"inputs", "outputs"} <= set(first)


def test_parity_against_nfl4th(golden) -> None:
    failures: list[str] = []
    checked = 0
    for i, play in enumerate(golden["plays"]):
        inp, ref = play["inputs"], play["outputs"]
        got = _call(
            inp["yardline_100"],
            inp["ydstogo"],
            inp["score_diff"],
            inp["seconds_remaining"],
            inp["posteam_spread"],
            inp["total_line"],
            inp["is_dome"],
            int(inp.get("posteam_timeouts_remaining", 3)),
            int(inp.get("defteam_timeouts_remaining", 3)),
            inp.get("is_home"),
            inp.get("receive_2h_ko"),
        )
        for field, tol in PARITY_TOLERANCE.items():
            if field not in ref or ref[field] is None:
                continue
            checked += 1
            delta = abs(float(got[field]) - float(ref[field]))
            if delta > tol:
                failures.append(
                    f"play {i} {field}: got {got[field]:.4f} "
                    f"ref {float(ref[field]):.4f} delta {delta:.4f} > {tol}"
                )
    assert checked > 0, "golden file contains none of the expected fields"
    assert not failures, (
        f"{len(failures)} parity mismatches out of {checked} checks:\n"
        + "\n".join(failures[:20])
    )
