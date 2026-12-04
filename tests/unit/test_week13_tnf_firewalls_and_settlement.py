"""Unit tests for Week 13 TNF (KC 17 @ LAR 10) post-game settlement, mind feed, and firewalls."""
from __future__ import annotations

import json
from pathlib import Path

from intelligence.kernels.recent_snap_role_trap_firewall import audit_prop_candidate_traps
from intelligence.kernels.solo_tackle_and_short_week_firewalls import (
    classify_tackle_market,
    evaluate_solo_vs_combined_tackle_firewall,
    evaluate_target_vs_adot_decoy_guardrail,
    evaluate_tnf_short_week_under_bias_guardrail,
    grade_tackle_prop_settlement,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DOSSIER_PATH = REPO_ROOT / "docs/predictions/research/2026-12-03/week13-tnf-kc-la-postgame-settlement-and-lessons-2026-12-03.md"
FEED_PATH = REPO_ROOT / "brain/feeds/2026-12-03/week13_tnf_kc_la_postgame_lessons_2026_12_03.jsonl"


def test_solo_vs_combined_tackle_settlement_nate_landman_and_alohi_gilman() -> None:
    assert classify_tackle_market("Solo Tackles") == "solo_tackles"
    assert classify_tackle_market("Tackles + Assists") == "combined_tackles_assists"
    assert classify_tackle_market("Tackles") == "unknown"

    # Nate Landman: 2 solo, 3 assists -> 5 total
    solo_under = grade_tackle_prop_settlement(
        market_label="Solo Tackles",
        line=2.5,
        side="UNDER",
        actual_solo=2,
        actual_assists=3,
    )
    assert solo_under["actual_value"] == 2
    assert solo_under["grade"] == "WIN"

    solo_over = grade_tackle_prop_settlement(
        market_label="Solo Tackles",
        line=2.5,
        side="OVER",
        actual_solo=2,
        actual_assists=3,
    )
    assert solo_over["grade"] == "LOSS"

    combined_over = grade_tackle_prop_settlement(
        market_label="Tackles + Assists",
        line=2.5,
        side="OVER",
        actual_solo=2,
        actual_assists=3,
    )
    assert combined_over["actual_value"] == 5
    assert combined_over["grade"] == "WIN"

    # Alohi Gilman: 0 solo, 2 assists -> 2 total
    gilman_solo = grade_tackle_prop_settlement(
        market_label="Defensive Solo Tackles",
        line=1.5,
        side="UNDER",
        actual_solo=0,
        actual_assists=2,
    )
    assert gilman_solo["actual_value"] == 0
    assert gilman_solo["grade"] == "WIN"


def test_solo_tackle_firewall_fails_closed_on_mismatch_or_ambiguous_market() -> None:
    # Pricing Solo Tackles using combined T+A mean must fail closed
    mismatched = evaluate_solo_vs_combined_tackle_firewall(
        market_label="Solo Tackles",
        projection_stat_type="combined_tackles_assists",
        projected_mean=4.8,
        line=2.5,
        side="OVER",
    )
    assert mismatched["passed"] is False
    assert mismatched["action"] == "BLOCK_PASS"
    assert mismatched["reason"] == "SOLO_MARKET_PRICED_WITH_COMBINED_MEAN"

    # Ambiguous generic "Tackles" label must fail closed
    ambiguous = evaluate_solo_vs_combined_tackle_firewall(
        market_label="Tackles",
        projection_stat_type="solo_tackles",
        projected_mean=2.1,
        line=2.5,
        side="UNDER",
    )
    assert ambiguous["passed"] is False
    assert ambiguous["reason"] == "AMBIGUOUS_TACKLE_MARKET_DEFINITION"

    # Missing projection stat type must fail closed
    missing_type = evaluate_solo_vs_combined_tackle_firewall(
        market_label="Solo Tackles",
        projection_stat_type=None,
        projected_mean=2.1,
        line=2.5,
        side="UNDER",
    )
    assert missing_type["passed"] is False
    assert missing_type["reason"] == "UNSPECIFIED_PROJECTION_STAT_TYPE"

    # Matched Solo Tackles + solo_tackles mean passes
    matched = evaluate_solo_vs_combined_tackle_firewall(
        market_label="Solo Tackles",
        projection_stat_type="solo_tackles",
        projected_mean=1.9,
        line=2.5,
        side="UNDER",
    )
    assert matched["passed"] is True
    assert matched["action"] == "ALLOW"


def test_tnf_short_week_low_total_under_bias_guardrail() -> None:
    # Un-catalyzed OVERs blocked in TNF rock-fight environment
    for pos, stat, extra in [
        ("QB", "pass_yds", {}),
        ("TE", "rec_yds", {}),
        ("K", "fgm", {}),
        ("RB", "rush_att", {"is_backup_rb": True, "lead_rb_early_down_snap_share": 0.78}),
    ]:
        res = evaluate_tnf_short_week_under_bias_guardrail(
            is_tnf_or_short_week=True,
            market_total=42.5,
            stat_key=stat,
            side="OVER",
            position=pos,
            opp_pressure_rate=0.38,
            neutral_pace_slow=True,
            **extra,
        )
        assert res["passed"] is False
        assert res["trap_code"] == "TRAP_TNF_SHORT_WEEK_LOW_TOTAL_OVER"

    # Aligned UNDER passes with regime alignment flag
    under_res = evaluate_tnf_short_week_under_bias_guardrail(
        is_tnf_or_short_week=True,
        market_total=42.5,
        stat_key="pass_yds",
        side="UNDER",
        position="QB",
        opp_pressure_rate=0.38,
        neutral_pace_slow=True,
    )
    assert under_res["passed"] is True
    assert under_res["aligned_with_regime"] is True


def test_target_vs_adot_decoy_guardrail_kelce_case() -> None:
    # Travis Kelce: 7 targets, 3 catches, 14 yds, lng 8 under bracket coverage
    kelce_trap = evaluate_target_vs_adot_decoy_guardrail(
        position="TE",
        stat_key="rec_yds",
        side="OVER",
        targets=7,
        adot=4.2,
        recent_yds_per_target=2.0,
        recent_long=8,
        bracket_coverage=True,
    )
    assert kelce_trap["passed"] is False
    assert kelce_trap["trap_code"] == "TRAP_TARGET_VS_ADOT_DECOY"

    # Healthy downfield profile passes
    downfield = evaluate_target_vs_adot_decoy_guardrail(
        position="WR",
        stat_key="rec_yds",
        side="OVER",
        targets=8,
        adot=12.4,
        recent_yds_per_target=9.2,
        recent_long=34,
        bracket_coverage=False,
    )
    assert downfield["passed"] is True


def test_audit_prop_candidate_traps_integrates_new_firewalls() -> None:
    res_tackle = audit_prop_candidate_traps(
        candidate={
            "position": "LB",
            "market": "Solo Tackles",
            "projection_stat_type": "combined_tackles_assists",
            "projected_mean": 5.0,
            "lean": "OVER",
            "line": 2.5,
            "confidence_score": "64/100",
        },
        recent_logs=[],
        latest_snap_pct=0.85,
    )
    assert res_tackle["passed"] is False
    assert "TRAP_SOLO_VS_COMBINED_MISMATCH" in res_tackle["traps"]

    res_adot = audit_prop_candidate_traps(
        candidate={
            "position": "TE",
            "stat_key": "rec_yds",
            "lean": "OVER",
            "line": 47.5,
            "confidence_score": "66/100",
            "targets": 7,
            "adot": 4.0,
            "recent_yds_per_target": 2.0,
            "recent_long": 8,
            "bracket_coverage": True,
        },
        recent_logs=[{"receiving_yards": 14.0}, {"receiving_yards": 19.0}],
        latest_snap_pct=0.76,
    )
    assert res_adot["passed"] is False
    assert "TRAP_TARGET_VS_ADOT_DECOY" in res_adot["traps"]


def test_week13_tnf_dossier_and_mind_feed_pure_ascii_lf_and_valid() -> None:
    assert DOSSIER_PATH.is_file(), f"Missing {DOSSIER_PATH}"
    assert FEED_PATH.is_file(), f"Missing {FEED_PATH}"

    for path in (DOSSIER_PATH, FEED_PATH):
        raw = path.read_bytes()
        assert b"\r" not in raw, f"CR found in {path}"
        assert all(b < 128 for b in raw), f"Non-ASCII byte found in {path}"

    lines = [ln for ln in FEED_PATH.read_text(encoding="ascii").splitlines() if ln.strip()]
    assert len(lines) == 6
    for ln in lines:
        obj = json.loads(ln)
        for key in ("id", "game", "category", "lesson", "evidence", "rule"):
            assert key in obj and obj[key]
