"""Audit tests for 2026-11-23 AM analytics/IG sweep verification, innovation kernels, and fail-closed rights."""

from __future__ import annotations

import json
import re
from pathlib import Path

WT_ROOT = Path(__file__).resolve().parents[2]
OVERLAY_PATH = WT_ROOT / "data" / "engine" / "week12_situational_and_luck_overlay_2026_11_23.json"
TRAINER_FEED_PATH = (
    WT_ROOT / "brain" / "feeds" / "2026-11-23" / "trainer_feed_am_sweep_verified_2026_11_23.jsonl"
)
DOSSIER_PATH = (
    WT_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-23"
    / "muse-motif-nov23-am-sweeps-and-linger-jsonify-audit.md"
)
REGISTRY_PATH = WT_ROOT / "apps" / "web" / "lib" / "scraping" / "source-rights-registry.ts"
ROUTER_PATH = WT_ROOT / "apps" / "web" / "lib" / "data-sources" / "source-router.ts"


def test_nov23_am_overlay_tables_and_pbp_cross_verification() -> None:
    assert OVERLAY_PATH.exists()
    overlay = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))
    assert "nov23_am_analytics_verified" in overlay
    am = overlay["nov23_am_analytics_verified"]

    # All CSV tables under docs/research/2026-11-23/full-tables/ parsed
    assert am["tables_parsed_count"] >= 17
    parsed = am["parsed_tables_summary"]
    assert len(parsed["sfdata9ers_qb_epa_allowed_32_teams"]) == 32
    assert parsed["sfdata9ers_qb_epa_allowed_32_teams"][0]["def"] == "MIN"
    assert parsed["sfdata9ers_qb_epa_allowed_32_teams"][0]["ovr"] == -0.14
    assert len(parsed["sfdata9ers_early_window_16_qbs"]) == 16
    assert parsed["sfdata9ers_early_window_16_qbs"][0]["qb"] == "Dak Prescott"
    assert len(parsed["gridironinfo_w11_penalty_yards"]) == 24
    assert len(parsed["gridironinfo_w11_points_per_drive"]) == 24
    assert len(parsed["pff_passers_vs_vikings"]) == 9
    assert parsed["pff_passers_vs_vikings"][0] == {"rank": 1, "qb": "Brock Purdy", "passer_rating": 146.0}
    assert len(parsed["pff_route_separation_rates"]) == 5
    assert parsed["pff_route_separation_rates"][0] == {
        "rank": 1,
        "wr": "Chris Godwin",
        "route_separation_rate_pct": 96.4,
    }
    assert len(parsed["cmain7_survivor_grid"]) == 4

    # PBP cross-verification checks
    xv = am["pbp_cross_verification"]
    assert xv["all_24_penalty_yards_exact_match"] is True
    assert xv["min_sf_csv_sf_epa_play_sign_typo_detected"]["csv_value"] == -0.33
    assert xv["min_sf_csv_sf_epa_play_sign_typo_detected"]["pbp_verified_value"] > 0.30


def test_nov23_am_innovation_kernels_and_matchup_context() -> None:
    overlay = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))
    am = overlay["nov23_am_analytics_verified"]
    kernels = am["innovation_kernels"]

    # 1. vikings_blitz_pressure_gap
    vik = kernels["vikings_blitz_pressure_gap"]
    assert vik["ftn_w1_7_min_blitz_rate_pct"] > 65.0
    assert vik["ftn_blitz_rate_gap_pp"] > 35.0
    assert vik["pbp_w1_10_min_qb_epa_per_db_allowed"] < -0.10
    assert vik["pbp_w11_vs_sf_min_qb_epa_per_db_allowed"] > 0.50

    # 2. purdy_splits_and_flores_answer
    purdy = kernels["purdy_splits_and_flores_answer"]
    assert purdy["pff_claimed_passer_rating_vs_min"] == 146.0
    assert purdy["pbp_verified_passer_rating_vs_min"] == 146.0
    assert purdy["flores_answer_adot_delta"] < -1.5
    assert len(purdy["historical_sf_vs_flores_csv"]) == 3

    # 3. cam_ward_ttt_delta
    ward = kernels["cam_ward_ttt_delta"]
    assert ward["ttt_delta_w6_10_vs_w1_5_sec"] < -0.30
    assert ward["pbp_w11_full_game"]["sacks"] == 5

    # 4. chris_godwin_separation_96_4
    godwin = kernels["chris_godwin_separation_96_4"]
    assert godwin["pff_route_separation_rate_pct"] == 96.4
    assert len(godwin["ngs_2026_qualified_weeks"]) >= 3
    assert godwin["ngs_2026_mean_separation_yds"] > godwin["ngs_2025_mean_separation_yds"]

    # CIN-WAS MNF matchup card & Thanksgiving historical scoring context
    cin_was = am["cin_was_mnf_matchup_card"]
    assert len(cin_was["rows"]) == 14
    assert cin_was["pbp_cross_check"]["CIN"]["off_pass_yards_per_game"] == 310.6
    assert cin_was["pbp_cross_check"]["WAS"]["def_pass_yards_allowed_per_game"] == 260.1

    tg = am["thanksgiving_historical_scoring_context"]
    assert tg["games_count"] == 10
    assert tg["zero_point_ties"] == 5
    assert tg["max_combined_points_in_top10"] == 3

    # Justin Herbert concussion protocol: reported monitor flag, NOT a confirmed-active claim
    herbert = am["justin_herbert_concussion_protocol"]
    assert herbert["status"] == "reported_monitor"
    assert herbert["status_basis"] == "reported_unconfirmed_by_primary_team_injury_report"
    assert "active" not in herbert
    assert "return_date_target" not in herbert
    assert len(herbert["sources"]) == 2
    assert any("The Athletic" in s for s in herbert["sources"])
    assert any("not independently verified" in s for s in herbert["sources"])
    assert herbert["week12_game_id"] == "2026_12_NE_LAC"
    assert overlay["week12_game_flags"]["2026_12_NE_LAC"]["flag"] == "JUSTIN_HERBERT_CONCUSSION_PROTOCOL_MONITOR"


def test_external_verdicts_and_jsonify_fail_closed() -> None:
    overlay = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))
    verdicts = overlay["nov23_am_analytics_verified"]["external_source_verdicts"]

    assert verdicts["jsonify-nfl-2026"]["verdict"] == "permission_required"
    assert verdicts["jsonify-nfl-2026"]["cleared"] is False
    assert verdicts["simplexai-labs/linger"]["verdict"] == "NOASSERTION_RESEARCH_ONLY"
    assert verdicts["simplexai-labs/linger"]["policy_status"] == "RESEARCH_ONLY_BLOCKED_WITHOUT_OSI_LICENSE"
    assert verdicts["simplexai-labs/linger"]["ig_nvidia_jensen_huang_claims"] == "QUARANTINED_UNVERIFIED"
    assert verdicts["simplexai-labs/linger"]["quarantined_claims_count"] == 5
    assert verdicts["FTNData_protected"]["verdict"] == "UNRETRIEVED_GAP"

    reg_text = REGISTRY_PATH.read_text(encoding="utf-8")
    m_reg = re.search(r'source_id:\s*"jsonify-nfl-2026".*?notes:', reg_text, flags=re.DOTALL)
    assert m_reg is not None, "jsonify-nfl-2026 entry missing from source-rights-registry.ts"
    block = m_reg.group(0)
    assert 'status: "permission_required"' in block
    assert 'source_url: "https://jsonify.com"' in block
    for flag in [
        "automation_allowed",
        "public_logged_off_allowed",
        "commercial_display_allowed",
        "storage_allowed",
        "derived_analytics_allowed",
        "model_training_allowed",
        "attribution_required",
    ]:
        assert f"{flag}: false" in block

    router_text = ROUTER_PATH.read_text(encoding="utf-8")
    m_rtr = re.search(r'id:\s*"jsonify-nfl-2026".*?\}', router_text, flags=re.DOTALL)
    assert m_rtr is not None, "jsonify-nfl-2026 entry missing from source-router.ts"
    assert "cleared: false" in m_rtr.group(0)


def test_trainer_feed_jsonl_and_pure_ascii_dossier() -> None:
    assert TRAINER_FEED_PATH.exists()
    lines = [ln for ln in TRAINER_FEED_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 4
    for ln in lines:
        obj = json.loads(ln)
        assert {"source", "category", "path", "text"}.issubset(obj.keys())

    assert DOSSIER_PATH.exists()
    dossier_text = DOSSIER_PATH.read_text(encoding="utf-8")
    non_ascii = [(idx, ch, ord(ch)) for idx, ch in enumerate(dossier_text) if ord(ch) > 127]
    assert non_ascii == [], f"Dossier contains non-ASCII characters: {non_ascii[:10]}"

def test_herbert_provenance_wording_and_lf_line_endings() -> None:
    dossier_text = DOSSIER_PATH.read_text(encoding="utf-8")
    assert "Confirmed `active" not in dossier_text
    assert "Concussion Protocol Confirmation" not in dossier_text
    assert "reported, unconfirmed by a primary source" in dossier_text

    feed_text = TRAINER_FEED_PATH.read_text(encoding="utf-8")
    assert "reported_monitor" in feed_text
    assert '"active": true' not in feed_text

    for path in (OVERLAY_PATH, TRAINER_FEED_PATH):
        assert b"\r\n" not in path.read_bytes(), f"{path.name} must use LF line endings"
