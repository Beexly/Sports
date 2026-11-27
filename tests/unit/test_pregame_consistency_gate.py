"""Unit tests for the 10-invariant Pre-Game Consistency Gate, Rules 87-90, and CLV settlement."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from intelligence.engine.unified_stack_orchestrator import evaluate_unified_stack_play
from intelligence.markets import HurdleYardageSpec, SgpLegSpec, evaluate_sgp_student_t_copula, price_hurdle_yardage_prop
from scripts.ops.run_post_window_settlement_and_autopsy import grade_sealed_sniper_card_and_clv
from scripts.ops.run_pregame_consistency_gate import (
    inv_04_regime_drift_and_intercept_clustering,
    inv_05_prop_conservation_1qb_per_team,
    inv_08_paywall_and_bundle_zero_leak,
    inv_09_prekick_clv_snapshot_capture,
)


def test_inv04_detects_dome_intercept_clustering() -> None:
    clustered_card = {
        "sniper_card": [
            {"matchup": f"T{i}@H{i}", "environment": "indoor_dome", "p_mean": 0.5961 + i * 0.001}
            for i in range(5)
        ]
    }
    res_bad = inv_04_regime_drift_and_intercept_clustering(clustered_card)
    assert res_bad["passed"] is False
    assert res_bad["details"]["clustered"] is True
    assert any("REGIME_DRIFT_INTERCEPT_CLUSTER_DETECTED" in a for a in res_bad["advisories"])

    diverse_card = {
        "sniper_card": [
            {"matchup": "A@B", "environment": "outdoor", "p_mean": 0.585},
            {"matchup": "C@D", "environment": "indoor_dome", "p_mean": 0.595},
            {"matchup": "E@F", "environment": "outdoor", "p_mean": 0.620},
        ]
    }
    res_ok = inv_04_regime_drift_and_intercept_clustering(diverse_card)
    assert res_ok["passed"] is True


def test_inv05_detects_duplicate_qb1_conservation_and_passes_deduped() -> None:
    dup_card = {
        "player_prop_projections": [
            {"matchup": "BAL@HOU", "team": "BAL", "player": "Tyler Huntley", "position": "QB", "market": "pass_yds", "q25": 137.7, "q50": 213.9, "q75": 264.8},
            {"matchup": "BAL@HOU", "team": "BAL", "player": "Jacoby Brissett", "position": "QB", "market": "pass_yds", "q25": 160.8, "q50": 229.5, "q75": 319.0},
        ]
    }
    bad = inv_05_prop_conservation_1qb_per_team(dup_card)
    assert bad["passed"] is False
    assert "BAL@HOU:BAL" in bad["details"]["duplicate_qb1_teams"]

    clean_card = {
        "player_prop_projections": [
            dup_card["player_prop_projections"][0],
            {"matchup": "BAL@HOU", "team": "BAL", "player": "Tyler Huntley", "position": "QB", "market": "pass_comp", "q25": 13.5, "q50": 18.3, "q75": 24.0},
        ]
    }
    ok = inv_05_prop_conservation_1qb_per_team(clean_card)
    assert ok["passed"] is True


def test_inv08_detects_live_selection_leak_in_public_card(tmp_path: Path) -> None:
    (tmp_path / "data" / "published").mkdir(parents=True)
    (tmp_path / "apps" / "web").mkdir(parents=True)
    (tmp_path / "apps" / "web" / "next.config.mjs").write_text(
        'export default { experimental: { outputFileTracingIncludes: { "/packages/**": ["w12_card.json", "w12_merkle.json"] } } };\n',
        encoding="utf-8",
    )
    (tmp_path / "data" / "published" / "active_member_delivery_manifest.json").write_text(
        json.dumps({"calibrated_card_relpath": "data/engine/w12_card.json", "merkle_commitment_relpath": "data/engine/w12_merkle.json"}),
        encoding="utf-8",
    )
    (tmp_path / "data" / "published" / "active_sniper_card.json").write_text(
        json.dumps({"plays": [{"id": "p1", "note": "NE -2.5"}]}),
        encoding="utf-8",
    )
    card_doc = {"sniper_card": [{"pickId": "p1", "selection": "NE -2.5"}]}
    manifest_doc = {"calibrated_card_relpath": "data/engine/w12_card.json", "merkle_commitment_relpath": "data/engine/w12_merkle.json"}

    bad = inv_08_paywall_and_bundle_zero_leak(tmp_path, manifest_doc, card_doc)
    assert bad["passed"] is False
    assert any("NE -2.5" in x for x in bad["details"]["leaked"])

    # Clean card passes
    (tmp_path / "data" / "published" / "active_sniper_card.json").write_text(
        json.dumps({"plays": [{"id": "p1", "market": "SPREAD"}]}),
        encoding="utf-8",
    )
    ok = inv_08_paywall_and_bundle_zero_leak(tmp_path, manifest_doc, card_doc)
    assert ok["passed"] is True


def test_rules_87_to_90_in_unified_stack() -> None:
    hurdle = price_hurdle_yardage_prop(
        HurdleYardageSpec("Cyrus Allen Type", "CAR", "rec_yds", 0.72, 18.0, 0.85, avg_yards_per_touch=12.5),
        line=11.5,
        over_american=105,
        under_american=-135,
        lean="UNDER",
    )
    sgp = evaluate_sgp_student_t_copula(
        [SgpLegSpec("qb", "CIN", "pass_yds", "OVER", 0.20), SgpLegSpec("wr", "CIN", "rec_yds", "OVER", 0.20)],
        [[1.0, 0.72], [0.72, 1.0]],
        book_american_odds=300.0,
    )
    res_vetoed = evaluate_unified_stack_play(
        game_id="2026_12_T1_T2",
        matchup="T1@T2",
        market="SPREAD",
        selection="T1 -2.5",
        candidate_side="AWAY",
        p_situational_raw=0.58,
        p_sit_low_90=0.56,
        p_sit_high_90=0.61,
        environment="indoor_dome",
        hurdle_prop_result=hurdle,
        sgp_copula_result=sgp,
        env_base_rate=0.575,
        inactives_age_minutes=45.0,
        enforce_t90_freshness=True,
    )
    vetoes = set(res_vetoed["layer4_lessons_firewall"]["vetoes"])
    assert "RULE_087_LOW_FLOOR_RIGHT_TAIL_UNDER_TRAP" in vetoes
    assert "RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT" in vetoes
    assert "RULE_089_VENUE_INTERCEPT_WITHOUT_MATCHUP_EDGE" in vetoes
    assert "RULE_090_T90_STALE_OR_MISSING_INACTIVE_CHECK" in vetoes
    assert res_vetoed["approved"] is False

    # Fresh T-90 + real feature lift clears Rule 89 & Rule 90
    res_clean = evaluate_unified_stack_play(
        game_id="2026_12_T1_T2",
        matchup="T1@T2",
        market="SPREAD",
        selection="T1 -2.5",
        candidate_side="AWAY",
        p_situational_raw=0.60,
        p_sit_low_90=0.565,
        p_sit_high_90=0.635,
        environment="outdoor",
        env_base_rate=0.50,
        inactives_age_minutes=8.0,
        enforce_t90_freshness=True,
    )
    assert res_clean["approved"] is True
    assert res_clean["layer4_lessons_firewall"]["vetoes"] == []


def test_inv09_clv_snapshots_and_post_window_settlement_grading(tmp_path: Path) -> None:
    (tmp_path / "data" / "published").mkdir(parents=True)
    (tmp_path / "data" / "engine").mkdir(parents=True)
    (tmp_path / "data" / "audits").mkdir(parents=True)

    card_doc = {
        "sniper_card": [
            {
                "pickId": "w12_sun_ne_lac",
                "gameId": "2026_12_NE_LAC",
                "matchup": "NE@LAC",
                "market": "SPREAD",
                "selection": "NE -2.5",
                "line": -2.5,
                "american_odds": -110.0,
                "p_mean": 0.60,
                "units": "0.5u",
            }
        ]
    }
    (tmp_path / "data" / "engine" / "card.json").write_text(json.dumps(card_doc), encoding="utf-8")
    (tmp_path / "data" / "published" / "active_member_delivery_manifest.json").write_text(
        json.dumps({"calibrated_card_relpath": "data/engine/card.json"}),
        encoding="utf-8",
    )

    t1 = datetime(2026, 11, 27, 21, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 11, 29, 20, 50, tzinfo=timezone.utc)
    inv_09_prekick_clv_snapshot_capture(
        tmp_path, 2026, 12, "pre_slate", card_doc,
        {"NE@LAC": {"spread_away_american": -110.0, "spread_home_american": -110.0, "ml_home": 117.0, "ml_away": -139.0}},
        True, now_utc=t1,
    )
    # Duplicate pre_slate call does not append duplicate row
    dup_res = inv_09_prekick_clv_snapshot_capture(
        tmp_path, 2026, 12, "pre_slate", card_doc,
        {"NE@LAC": {"spread_away_american": -110.0, "spread_home_american": -110.0}},
        True, now_utc=t1,
    )
    assert dup_res["details"]["rows_written"] == 0

    inv_09_prekick_clv_snapshot_capture(
        tmp_path, 2026, 12, "t15m_close", card_doc,
        {"NE@LAC": {"spread_away_american": -125.0, "spread_home_american": 105.0, "ml_home": 130.0, "ml_away": -155.0}},
        True, now_utc=t2,
    )

    settled = grade_sealed_sniper_card_and_clv(
        tmp_path,
        2026,
        12,
        [{"matchup": "NE@LAC", "away_team": "NE", "home_team": "LAC", "away_score": 24, "home_score": 17, "is_completed": True}],
    )
    assert settled["available"] is True
    assert settled["record"] == "1-0-0"
    assert settled["net_units"] > 0.4
    assert settled["mean_realized_clv"] is not None and settled["mean_realized_clv"] > 0.0
