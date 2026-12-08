from __future__ import annotations

from pathlib import Path
from scripts.ops.gse_sniper_card import (
    SniperCandidate,
    build_sniper_card,
    evaluate_sniper_candidate,
    evaluate_weekly_regress_kill_switch,
)


def test_sniper5_quarantines_stale_rosters_outlier_edges_and_failed_ci_without_banning_markets(tmp_path: Path):
    # Accuracy/calibration gate allows every market when fresh, edge-positive, and CI-backed
    accuracy_approved_cases = [
        SniperCandidate("g1", "DAL@KC", "1Q Spread", "KC -1.5", -110, 0.59, 0.545, 0.635, 0.50),
        SniperCandidate("g4", "DAL@KC", "Passing Yards", "Patrick Mahomes Over 275.5", -110, 0.60, 0.55, 0.65, 0.50),
        SniperCandidate("g5", "DAL@KC", "FG Made", "Evan McPherson Under 2.5", +105, 0.57, 0.52, 0.62, 0.48),
        SniperCandidate("g6", "DAL@KC", "Total Points", "UNDER 49.5", -110, 0.59, 0.55, 0.63, 0.50, catalyzed_under=False),
    ]
    for cand in accuracy_approved_cases:
        res = evaluate_sniper_candidate(cand)
        assert res["approved"] is True, f"Expected accuracy-gated approval for {cand}, got {res}"

    quarantined_cases = [
        # Juiced -240 ML fails breakeven lower-90 CI buffer (70.59% + 1.5% = 72.09% needed vs 0.69 low_90)
        SniperCandidate("g3", "DAL@KC", "Moneyline", "KC ML", -240, 0.74, 0.69, 0.79, 0.68),
        # Suspicious >12% claimed edge spike trap
        SniperCandidate("g7", "DAL@KC", "Spread", "KC -3.5", -110, 0.68, 0.61, 0.74, 0.50),
        # Fails DropConnect lower-bound 90% CI gate (mean=0.55 but low_90=0.49 < 0.5388)
        SniperCandidate("g8", "DAL@KC", "Spread", "KC -3.5", -110, 0.55, 0.49, 0.61, 0.50),
        # Stale roster feed
        SniperCandidate("g9", "DAL@KC", "Spread", "KC -3.5", -110, 0.59, 0.55, 0.63, 0.50, roster_fresh_verified=False),
    ]
    for cand in quarantined_cases:
        res = evaluate_sniper_candidate(cand)
        assert res["approved"] is False, f"Expected quarantine for {cand}"

    good = SniperCandidate("g10", "DET@GB", "Spread", "DET -2.5", -110, 0.59, 0.55, 0.63, 0.50)
    assert evaluate_sniper_candidate(good)["approved"] is True

    # Walk-forward unverified locks card into PASS_WALKFORWARD_PENDING with zero leaked plays
    out = tmp_path / "active_sniper_card.json"
    locked = build_sniper_card(
        candidates=[good],
        walkforward_verified=False,
        walkforward_summary={"record": "0-0-0"},
        output_path=out,
    )
    assert locked["status"] == "PASS_WALKFORWARD_PENDING"
    assert locked["unlocked"] is False
    assert locked["plays"] == []

    # Walk-forward verified caps at max_weekly_plays=8 and 1/game
    many = [
        SniperCandidate(f"game_{i//2}", "A@B", "Spread", f"Team {i}", -110, 0.59, 0.54 + 0.002 * i, 0.63, 0.50)
        for i in range(20)
    ]
    active = build_sniper_card(
        candidates=many,
        walkforward_verified=True,
        walkforward_summary={"record": "22-14-0", "roi": 0.14},
        output_path=out,
    )
    assert active["status"] == "ACTIVE"
    assert active["unlocked"] is True
    assert len(active["plays"]) == 8
    assert len({p["game_id"] for p in active["plays"]}) == 8

    # Weekly regress kill-switch shuts down Sniper 5 if rolling_units <= -5.0u or 30d CLV < 0
    assert evaluate_weekly_regress_kill_switch(-5.0, 0.01)["triggered"] is True
    assert evaluate_weekly_regress_kill_switch(2.0, -0.005)["triggered"] is True
    killed = build_sniper_card(
        candidates=[good],
        walkforward_verified=True,
        walkforward_summary={"record": "22-14-0"},
        rolling_units=-5.5,
        clv_30d=0.01,
        output_path=out,
    )
    assert killed["status"] == "PASS_KILL_SWITCH_ACTIVE"
    assert killed["unlocked"] is False
    assert killed["plays"] == []


def test_sniper5_quarantines_pinnacle_over_4pct_unless_multi_signal_rush_stress_tested():
    # Dec 7 MNF failure specimen: SEA Team Total Under 30.5 passed the 12% cap (+10.1% edge)
    # without multi-signal confirmation or rush-scheme stress test -> must quarantine at >4%.
    sea_tt_trap = SniperCandidate(
        "2026_13_DAL_SEA",
        "DAL@SEA",
        "Team Total",
        "SEA Team Total Under 30.5",
        -125,
        0.618,
        0.575,
        0.661,
        0.517,
        sharp_market_source="pinnacle",
        independent_confirmed_signals=1,
        rush_scheme_stress_tested=False,
    )
    res_trap = evaluate_sniper_candidate(sea_tt_trap)
    assert res_trap["approved"] is False
    assert any(r.startswith("QUARANTINE_PINNACLE_DRIFT:") for r in res_trap["reasons"])

    # Clean Pinnacle play <=4% edge approves normally
    clean_pinny = SniperCandidate(
        "2026_14_BUF_LA",
        "BUF@LA",
        "Spread",
        "LA +4.5",
        -108,
        0.555,
        0.540,
        0.590,
        0.520,
        sharp_market_source="pinnacle",
    )
    assert evaluate_sniper_candidate(clean_pinny)["approved"] is True

    # >4% edge vs Pinnacle ONLY passes when backed by >=2 independent signals AND rush-scheme stress test
    confirmed_pinny = SniperCandidate(
        "2026_14_GB_DET",
        "GB@DET",
        "Team Total",
        "DET Team Total Over 24.5",
        -108,
        0.575,
        0.545,
        0.610,
        0.520,
        sharp_market_source="pinnacle",
        independent_confirmed_signals=2,
        rush_scheme_stress_tested=True,
    )
    assert evaluate_sniper_candidate(confirmed_pinny)["approved"] is True
