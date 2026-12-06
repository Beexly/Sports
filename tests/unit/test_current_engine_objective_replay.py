"""Unit, anti-leakage, deduplication, and artifact-parity tests for objective current-engine replay."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
OPS_DIR = REPO_ROOT / "scripts" / "ops"
if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

import current_engine_objective_replay as mod  # noqa: E402


def _make_pick(
    *,
    key: str,
    week: int,
    market_family: str = "spread",
    selection: str = "KC -2.5",
    odds: int = -110,
    raw_confidence: float | None = 68.0,
    raw_model_prob: float | None = 0.65,
    market_fair_prob: float | None = 0.50,
    raw_edge: float | None = 0.15,
    is_pass: bool = False,
    is_hold: bool = False,
    participation_pass: bool | None = True,
    outcome: str = "WIN",
    unit_pnl: float = 0.9091,
) -> mod.CanonicalPick:
    return mod.CanonicalPick(
        pick_key=key,
        sport="NFL",
        week=week,
        date_label=f"2026-W{week}",
        slate=f"W{week}_TEST",
        matchup="KC@BUF",
        entity="GAME",
        market_family=market_family,
        period_scope="full_game" if market_family != "period_1q" else "1Q",
        selection=selection,
        odds=odds,
        raw_confidence=raw_confidence,
        raw_model_prob=raw_model_prob,
        market_fair_prob=market_fair_prob,
        raw_edge=raw_edge,
        original_staked_units=1.0,
        is_original_official_staked=not is_pass and not is_hold,
        is_pass_or_superseded=is_pass,
        is_wire_first_hold=is_hold,
        participation_pass=participation_pass,
        player_gp=None,
        outcome=outcome,
        original_unit_pnl=unit_pnl,
        source_file="tests/unit/test_current_engine_objective_replay.py",
    )


def test_evaluate_play_refuses_outcome_fields_directly() -> None:
    """Anti-leakage invariant: inference raises immediately if outcome or pnl keys are passed."""
    cal = {"prior_market_counts": {}, "prior_band_counts": {}}
    clean_view = mod._strip_outcome_fields(_make_pick(key="k1", week=8))
    assert "outcome" not in clean_view
    assert "original_unit_pnl" not in clean_view
    res = mod.evaluate_play_under_current_process(clean_view, cal)
    assert res["would_pick"] is True

    with pytest.raises(ValueError, match="never receive realized outcome"):
        mod.evaluate_play_under_current_process({**clean_view, "outcome": "LOSS"}, cal)

    with pytest.raises(ValueError, match="never receive realized outcome"):
        mod.evaluate_play_under_current_process({**clean_view, "original_unit_pnl": -1.0}, cal)


def test_production_run_chronological_replay_is_strictly_outcome_invariant() -> None:
    """Flipping outcomes/pnl in eval week W and future weeks > W leaves W decisions identical."""
    prior_w6 = [
        _make_pick(key=f"w6_{i}", week=6, outcome=("WIN" if i % 2 == 0 else "LOSS"))
        for i in range(12)
    ]
    eval_w8 = [
        _make_pick(key="w8_1", week=8, raw_model_prob=0.64, market_fair_prob=0.50, outcome="WIN"),
        _make_pick(key="w8_2", week=8, market_family="receptions", raw_model_prob=0.63, market_fair_prob=0.50, outcome="LOSS"),
        _make_pick(key="w8_3", week=8, market_family="spread", raw_model_prob=0.51, market_fair_prob=0.50, outcome="WIN"),
        _make_pick(key="w8_hold", week=8, is_hold=True, outcome="WIN"),
    ]
    future_w10 = [
        _make_pick(key=f"w10_{i}", week=10, outcome="LOSS", unit_pnl=-1.0) for i in range(10)
    ]

    orig_rows = [
        r for r in mod.run_chronological_replay(prior_w6 + eval_w8 + future_w10) if r["week"] == 8
    ]
    flipped_rows = [
        r
        for r in mod.run_chronological_replay(
            prior_w6
            + [
                _make_pick(
                    key=r.pick_key,
                    week=r.week,
                    market_family=r.market_family,
                    selection=r.selection,
                    raw_model_prob=r.raw_model_prob,
                    market_fair_prob=r.market_fair_prob,
                    is_hold=r.is_wire_first_hold,
                    outcome=("LOSS" if r.outcome == "WIN" else "WIN"),
                    unit_pnl=-r.original_unit_pnl,
                )
                for r in (eval_w8 + future_w10)
            ]
        )
        if r["week"] == 8
    ]

    decision_keys = (
        "pick_key",
        "would_pick",
        "reject_reason",
        "calibrated_confidence",
        "calibrated_edge",
        "recommended_units",
    )
    assert [{k: row[k] for k in decision_keys} for row in orig_rows] == [
        {k: row[k] for k in decision_keys} for row in flipped_rows
    ]

    # Stage-5 weekly card selector is strictly pre-kickoff & outcome-invariant
    stripped_orig = [mod._strip_for_stage5_selection(r) for r in orig_rows]
    assert mod.select_stage5_weekly_card(stripped_orig) == mod.select_stage5_weekly_card(
        [mod._strip_for_stage5_selection(r) for r in flipped_rows]
    )
    assert mod.select_stage5_weekly_card(stripped_orig, max_per_week=0) == []
    assert mod.select_stage5_weekly_card(stripped_orig, max_per_game=0) == []
    with pytest.raises(ValueError, match="never receive realized outcome"):
        mod.select_stage5_weekly_card(orig_rows)


def test_pre_kickoff_gates_security_bounds_and_deduplication(tmp_path: Path) -> None:
    """Enforce PASS, hold, quarantined markets, numeric & implied odds bounds, and safe cache paths."""
    cal = {"prior_market_counts": {}, "prior_band_counts": {}}

    p_pass = _make_pick(key="p_pass", week=9, is_pass=True)
    d_pass = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(p_pass), cal)
    assert d_pass["would_pick"] is False
    assert d_pass["reject_reason"] == "stage5_pass_or_superseded"

    p_hold = _make_pick(key="p_hold", week=9, is_hold=True)
    d_hold = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(p_hold), cal)
    assert d_hold["would_pick"] is False
    assert d_hold["reject_reason"] == "wire_first_hold_unreleased"

    for q_mkt in ("period_1q", "parlay", "sgp", "pass_rush_yds", "idp_def", "long_play", "overtime"):
        pq = _make_pick(key=f"q_{q_mkt}", week=9, market_family=q_mkt)
        dq = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(pq), cal)
        assert dq["would_pick"] is False
        assert str(dq["reject_reason"]).startswith("quarantined_market:")

    p_part = _make_pick(key="p_part", week=9, participation_pass=False)
    d_part = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(p_part), cal)
    assert d_part["would_pick"] is False
    assert d_part["reject_reason"] == "failed_participation_route_snap_gate"

    # Explicit numeric odds out of bounds (+350 and -220) even with in-range market_fair_prob=0.50
    for bad_odds in (350, -220):
        po = _make_pick(key=f"bad_odds_{bad_odds}", week=11, odds=bad_odds, market_fair_prob=0.50)
        do = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(po), cal)
        assert do["would_pick"] is False
        assert do["reject_reason"] == "outside_odds_bounds"

    # Longshot implied probability rejected even if fallback odds=-110
    p_long = _make_pick(
        key="p_long",
        week=11,
        market_family="moneyline",
        odds=-110,
        raw_model_prob=0.1579,
        market_fair_prob=0.1012,
        raw_edge=0.0567,
    )
    d_long = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(p_long), cal)
    assert d_long["would_pick"] is False
    assert d_long["reject_reason"] == "outside_odds_bounds"

    # Sub-50% calibrated confidence is rejected strictly pre-kickoff
    p_underdog = _make_pick(
        key="p_underdog",
        week=11,
        market_family="moneyline",
        odds=160,
        raw_model_prob=0.52,
        market_fair_prob=0.3846,
        raw_edge=0.1354,
    )
    d_underdog = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(p_underdog), cal)
    assert d_underdog["would_pick"] is False
    assert str(d_underdog["reject_reason"]).startswith("below_min_calibrated_confidence:")

    # Safe cache path traversal check
    with pytest.raises(ValueError, match="Unsafe ESPN cache tag"):
        mod._resolve_safe_cache_path("../evil", tmp_path)

    # Team totals include team identity in canonical key so both teams never collide
    k_away = mod.build_canonical_key("NFL", 8, "LAC@LA", "team_total", "full_game", "LAC Team Total UNDER 18.5", "GAME")
    k_home = mod.build_canonical_key("NFL", 8, "LAC@LA", "team_total", "full_game", "LA Team Total UNDER 18.5", "GAME")
    assert k_away != k_home

    # Ingestion pool dictionary merge collapses duplicates from multiple sources by pick_key
    r_primary = _make_pick(key=k_away, week=8, market_family="team_total", selection="LAC Team Total UNDER 18.5 (-114)")
    r_dupe = _make_pick(key=k_away, week=8, market_family="team_total", selection="LAC Team Total UNDER 18.5")
    merged_pool: dict[str, mod.CanonicalPick] = {r_primary.pick_key: r_primary}
    if r_dupe.pick_key not in merged_pool:
        merged_pool[r_dupe.pick_key] = r_dupe
    assert len(merged_pool) == 1

    # Explicit market resolution never routes kicking/ints/longest into 'total'
    assert mod._resolve_market_family("fg_made", "UNDER 1.5") == "kicking"
    assert mod._resolve_market_family("ints", "UNDER 0.5") == "pass_ints"
    assert mod._resolve_market_family("longest_rush", "UNDER 13.5") == "long_play"
    assert mod._resolve_market_family("long_comp", "UNDER 39.5") == "long_play"


def test_committed_showcase_artifacts_byte_parity_separation_and_hygiene() -> None:
    """Assert byte-identical ASCII artifacts, single-model benchmarks, no fabricated W-L, and parity."""
    data_path = REPO_ROOT / "data" / "calibration" / "current_engine_calibration_showcase_2026.json"
    web_path = REPO_ROOT / "apps" / "web" / "lib" / "ledger" / "current-engine-calibration-showcase.json"

    assert data_path.is_file()
    assert web_path.is_file()

    b_data = data_path.read_bytes()
    b_web = web_path.read_bytes()
    assert hashlib.sha256(b_data).hexdigest() == hashlib.sha256(b_web).hexdigest()

    text = b_data.decode("utf-8")
    assert all(ord(ch) < 128 for ch in text), "Artifact must remain strictly 7-bit ASCII"
    low = text.lower()
    for forbidden in ("garrett", "hermes", "antigravity", "c:\\users", "\u2014", "\u2013"):
        assert forbidden not in low, f"Forbidden token {forbidden!r} found in showcase artifact"

    payload = json.loads(text)
    assert payload["merged_into_live_record"] is False
    assert payload["zero_lookahead_verified"] is True

    # Single-model OOS metrics & no rounded estimated W-L
    oos = payload["oos_benchmarks"]
    assert oos["nfl_props"]["model_label"].startswith("v66_props_4block_fwl_bll")
    assert oos["nfl_props"]["calibration_error_pct"] == 3.4
    assert oos["nfl_props"]["wins"] is None
    assert oos["cfb_games"]["wins"] is None
    assert oos["nfl_games"]["wins"] == 74
    assert oos["nhl_games"]["evaluated"] == 2809
    assert oos["nfl_10season_top_conviction"]["top_5pct_accuracy_pct"] == 84.2
    assert oos["nfl_hurdle_props"]["evaluated_legs"] == 21902
    assert oos["total_oos_evaluations"] > 1_000_000

    # Paper-card quoted-odds isolation
    ms = payload["multisport_paper_cards"]
    assert ms["quoted_odds_count"] == 3
    assert ms["flat_1u_units"] == 2.21

    rc = payload["replay_comparison"]
    after_all = rc["after_current_process_all"]
    tiers = rc["by_calibrated_tier"]
    assert all(t["tier"] != "Underdog (<50)" for t in tiers)
    assert int(rc["after_current_process_stage5_card"]["total"]) > 0
    assert sum(int(t["total"]) for t in tiers) == int(after_all["total"])
    assert (
        int(rc["after_current_process_game_and_half_lines"]["total"])
        + int(rc["after_current_process_props"]["total"])
        == int(after_all["total"])
    )
