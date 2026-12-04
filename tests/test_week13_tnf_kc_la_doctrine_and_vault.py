#!/usr/bin/env python3
"""Doctrine & Member Vault verification tests for Week 13 TNF (KC @ LA)."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOSSIER_PATH = REPO_ROOT / "data" / "engine" / "tnf_kc_la_w13_5stage_jev_360_2026_12_03.json"
VAULT_JSON_PATH = REPO_ROOT / "reports" / "member-vault" / "week13" / "tnf_kc_la_member_vault_2026_12_03.json"
VAULT_MD_PATH = REPO_ROOT / "reports" / "member-vault" / "week13" / "tnf_kc_la_member_vault_2026_12_03.md"
HEALTH_PATH = REPO_ROOT / "data" / "engine" / "week13_kc_la_wednesday_injuries_2026_12_03.json"
SCRIPT_PATH = REPO_ROOT / "scripts" / "ops" / "run_week13_tnf_kc_la_5stage_jev.py"


def test_script_removes_all_four_shortcuts() -> None:
    src = SCRIPT_PATH.read_text(encoding="utf-8")
    assert "rng.normal" not in src
    assert "rng.poisson" not in src
    assert "simulate_matchup_pbp" in src
    assert "return_vectors=True" in src
    assert "sinkhorn_reallocate_weights" in src
    assert "fetch_slate_event_board" in src
    assert '["pressure_disruption"]["noul"]' in src
    assert '"target_carrier"' in src


def test_health_purges_off_roster_noise() -> None:
    assert HEALTH_PATH.is_file()
    health = json.loads(HEALTH_PATH.read_text(encoding="utf-8"))
    prac_str = json.dumps(health.get("practice_report_overlay_roster_verified") or {})
    assert "Myles Garrett" not in prac_str
    assert health["confirmed_qb1"]["KC"] == "Patrick Mahomes"
    assert health["confirmed_qb1"]["LA"] == "Matthew Stafford"


def test_dossier_stage2_to_stage5_integrity() -> None:
    assert DOSSIER_PATH.is_file()
    doc = json.loads(DOSSIER_PATH.read_text(encoding="utf-8"))

    # Stage 2 overlay ran before simulation across all 6 families
    s2 = doc["stage2_situational_overlay"]
    assert set(s2["six_families"].keys()) == {
        "pressure",
        "weather",
        "restFatigue",
        "coveragePersonnel",
        "qbSkillScript",
        "marketMicrostructure",
    }
    assert s2["six_families"]["marketMicrostructure"] == 0.0
    assert abs(float(s2["cognitive_router"]["clamped_log_odds_delta"])) <= 0.35

    # Stage 3A: real non-constant noul + target_carrier + non-empty JEV state tensor
    spine = doc["jev_full_game_spine"]
    assert spine["jev_snaps"] >= 80
    assert spine["noul_stats"]["std"] > 0.0
    assert spine["jev_state_tensor"]["total_snaps_ingested"] == spine["jev_snaps"]
    sample_jev = spine["snap_by_snap_log"][0]["jev_decisions"]
    assert "target_carrier" in sample_jev
    assert 0.0 <= float(sample_jev["pressure_disruption_noul"]) <= 1.0

    # Stage 3B: real 10k Sinkhorn PBP simulation
    mc = doc["monte_carlo_10k"]
    assert mc["n_worlds"] == 10000
    assert mc["jev_state_tensor_active"] is True
    assert mc["sinkhorn_reallocation"]["LA_mass_moved"] > 0.0

    # Stage 5: books-last two-sided de-vig on paired game lines + honest PASS_ONLY on unpriced props
    s5 = doc["stage5_books_last"]
    assert s5["distinct_market_types_count"] >= 70
    assert len(s5["main_game_evaluations"]) == 6
    assert all("shin_z" in row for row in s5["main_game_evaluations"])
    assert s5["one_sided_or_unpriced_pass_count"] >= 1


def test_member_vault_held_and_brand_clean() -> None:
    assert VAULT_JSON_PATH.is_file()
    assert VAULT_MD_PATH.is_file()
    vault = json.loads(VAULT_JSON_PATH.read_text(encoding="utf-8"))
    assert isinstance(vault["receipts_held"], bool)
    assert vault["social_post_count"] == 0
    assert vault["public_leak_check"] == "PASS"

    combined = (VAULT_JSON_PATH.read_text(encoding="utf-8") + "\n" + VAULT_MD_PATH.read_text(encoding="utf-8")).upper()
    for banned in ("GRIND PACE", "GROUND & CLOCK CONTROL", "22,750,000", "ROMANO CQR"):
        assert banned not in combined
