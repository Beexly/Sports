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
    odds: int = -110,
    raw_confidence: float | None = 68.0,
    raw_model_prob: float | None = 0.65,
    market_fair_prob: float | None = 0.50,
    raw_edge: float | None = 0.15,
    is_pass: bool = False,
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
        selection="KC -2.5",
        odds=odds,
        raw_confidence=raw_confidence,
        raw_model_prob=raw_model_prob,
        market_fair_prob=market_fair_prob,
        raw_edge=raw_edge,
        original_staked_units=1.0,
        is_original_official_staked=not is_pass,
        is_pass_or_superseded=is_pass,
        is_wire_first_hold=False,
        participation_pass=participation_pass,
        player_gp=None,
        outcome=outcome,
        original_unit_pnl=unit_pnl,
        source_file="tests/unit/test_current_engine_objective_replay.py",
    )


def test_evaluate_play_refuses_outcome_fields_directly() -> None:
    """Anti-leakage invariant: inference raises immediately if outcome or pnl keys are passed."""
    cal = {"prior_market_counts": {}, "prior_band_counts": {}}
    clean_view = _strip = mod._strip_outcome_fields(_make_pick(key="k1", week=8))
    assert "outcome" not in _strip
    assert "original_unit_pnl" not in _strip
    res = mod.evaluate_play_under_current_process(clean_view, cal)
    assert res["would_pick"] is True

    with pytest.raises(ValueError, match="never receive realized outcome"):
        mod.evaluate_play_under_current_process({**clean_view, "outcome": "LOSS"}, cal)

    with pytest.raises(ValueError, match="never receive realized outcome"):
        mod.evaluate_play_under_current_process({**clean_view, "original_unit_pnl": -1.0}, cal)


def test_chronological_evaluation_is_strictly_outcome_invariant_for_eval_and_future_weeks() -> None:
    """Flipping outcomes in eval week W and future weeks > W changes zero decisions in week W."""
    base_prior = [
        _make_pick(key=f"w6_{i}", week=6, outcome=("WIN" if i % 2 == 0 else "LOSS"))
        for i in range(12)
    ]
    eval_w8 = [
        _make_pick(key="w8_1", week=8, raw_model_prob=0.64, market_fair_prob=0.50, outcome="WIN"),
        _make_pick(key="w8_2", week=8, market_family="receptions", raw_model_prob=0.63, market_fair_prob=0.50, outcome="LOSS"),
        _make_pick(key="w8_3", week=8, market_family="spread", raw_model_prob=0.51, market_fair_prob=0.50, outcome="WIN"),
    ]
    future_w10 = [
        _make_pick(key=f"w10_{i}", week=10, outcome="LOSS", unit_pnl=-1.0) for i in range(10)
    ]

    def _run_for_w8(records: list[mod.CanonicalPick]) -> list[dict[str, object]]:
        prior = [r for r in records if r.week < 8 and not r.is_pass_or_superseded]
        cal = mod.fit_causal_calibrator_for_week(prior)
        return [
            mod.evaluate_play_under_current_process(mod._strip_outcome_fields(r), cal)
            for r in records
            if r.week == 8
        ]

    res_original = _run_for_w8(base_prior + eval_w8 + future_w10)

    flipped_eval_and_future = [
        _make_pick(
            key=r.pick_key,
            week=r.week,
            market_family=r.market_family,
            raw_model_prob=r.raw_model_prob,
            market_fair_prob=r.market_fair_prob,
            outcome=("LOSS" if r.outcome == "WIN" else "WIN"),
            unit_pnl=-r.original_unit_pnl,
        )
        for r in (eval_w8 + future_w10)
    ]
    res_flipped = _run_for_w8(base_prior + flipped_eval_and_future)

    assert res_original == res_flipped


def test_pre_kickoff_gates_market_resolution_and_deduplication() -> None:
    """Enforce PASS exclusion, quarantined markets, implied odds bounds, and key deduplication."""
    cal = {"prior_market_counts": {}, "prior_band_counts": {}}

    # Stage-5 PASS rejected even with strong edge
    p_pass = _make_pick(key="p_pass", week=9, is_pass=True)
    d_pass = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(p_pass), cal)
    assert d_pass["would_pick"] is False
    assert d_pass["reject_reason"] == "stage5_pass_or_superseded"

    # Quarantined market rejected cleanly
    for q_mkt in ("period_1q", "parlay", "sgp", "pass_rush_yds", "idp_def", "long_play"):
        pq = _make_pick(key=f"q_{q_mkt}", week=9, market_family=q_mkt)
        dq = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(pq), cal)
        assert dq["would_pick"] is False
        assert str(dq["reject_reason"]).startswith("quarantined_market:")

    # Participation failure rejected cleanly
    p_part = _make_pick(key="p_part", week=9, participation_pass=False)
    d_part = mod.evaluate_play_under_current_process(mod._strip_outcome_fields(p_part), cal)
    assert d_part["would_pick"] is False
    assert d_part["reject_reason"] == "failed_participation_route_snap_gate"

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

    # Explicit market resolution never routes kicking/ints/longest into 'total'
    assert mod._resolve_market_family("fg_made", "UNDER 1.5") == "kicking"
    assert mod._resolve_market_family("ints", "UNDER 0.5") == "pass_ints"
    assert mod._resolve_market_family("longest_rush", "UNDER 13.5") == "long_play"
    assert mod._resolve_market_family("long_comp", "UNDER 39.5") == "long_play"

    # Canonical deduplication unifies stripped vs annotated selections on same matchup & line
    k_a = mod.build_canonical_key("NFL", 11, "ARI@KC", "spread", "full_game", "ARI +16.5", "GAME")
    k_b = mod.build_canonical_key("NFL", 11, "ARI@KC", "spread", "full_game", "ARI +16.5 (-110)", "GAME")
    assert k_a == k_b


def test_committed_showcase_artifacts_byte_parity_separation_and_hygiene() -> None:
    """Assert byte-identical ASCII showcase artifacts, strict Track-1 separation, and clean copy."""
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

    rc = payload["replay_comparison"]
    after_all = rc["after_current_process_all"]
    tiers = rc["by_calibrated_tier"]
    assert sum(int(t["total"]) for t in tiers) == int(after_all["total"])
    assert (
        int(rc["after_current_process_core_games"]["total"])
        + int(rc["after_current_process_props"]["total"])
        == int(after_all["total"])
    )
