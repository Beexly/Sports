"""Tests for 360-degree ecosystem/credits auditor, 15z zero-warning fix, and Stage-2 probes."""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import pytest

from intelligence.coaching.causal_ol_continuity_and_half_splits_engine import (
    evaluate_causal_15z_ol_half_matchup,
)
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    assert_zero_bookmaker_contamination_pre_stage5,
)
from scripts.ops.gse_connected_game_workflow import (
    _collect_coach_safe_legacy_causal_and_kernel_priors,
)
from scripts.ops.gse_ecosystem_connectors_and_credits_auditor import (
    BRAIN_FEED_OUT,
    MASTER_JSON_OUT,
    MASTER_MD_OUT,
    assert_zero_secrets_in_text,
    run_audit,
    scan_mcp_and_hooks,
    validate_financing_rules,
)


def test_auditor_program_counts_rules_deadlines_and_zero_secrets(tmp_path: Path) -> None:
    res = run_audit(as_of="2026-11-25", skip_live_cli=True, write=False)
    funds = res["startup_funds"]
    assert funds["total_programs"] >= 128

    rules = funds["founder_financing_rules_validation"]
    assert rules["all_rules_respected"] is True
    assert rules["violations"] == []

    # Verify rule validator fails closed on simulated violations
    bad_loan = validate_financing_rules([{"id": "prog-115", "name": "Kiva", "bucket": "SUBMITTED"}])
    assert bad_loan["all_rules_respected"] is False
    bad_equity = validate_financing_rules([{"id": "prog-038", "name": "Techstars", "bucket": "SUBMITTED"}])
    assert bad_equity["all_rules_respected"] is False
    bad_clock = validate_financing_rules([{"id": "prog-061", "name": "Amplitude", "bucket": "APPROVED_LIVE"}])
    assert bad_clock["all_rules_respected"] is False

    queue_by_date = {(row["date"], row["program"]): row for row in funds["urgent_actions_queue"]}
    assert queue_by_date[("2026-11-26", "Scaleway Startup Program")]["days_until"] == 1
    assert queue_by_date[("2026-11-27", "Pinecone Standard Trial ($300)")]["days_until"] == 2
    assert queue_by_date[("2026-11-30", "Fish Audio s2.1-pro-free TTS")]["days_until"] == 5
    assert queue_by_date[("2026-12-05", "NVIDIA Inception DLI Course Codes (14 remaining)")]["days_until"] == 10
    assert queue_by_date[("2026-12-14", "Google Skills Pro Subscription Cancel Guard")]["days_until"] == 19

    # Secret scanner catches synthetic leaks (constructed dynamically to satisfy static secret-scan)
    fake_stripe = "sk_" + "live_" + ("0" * 24)
    fake_pg = "post" + "gresql://dummy_" + "user:dummy_" + "pass@db.example.com/neondb"
    with pytest.raises(ValueError, match="SECRET_LEAK_DETECTED"):
        assert_zero_secrets_in_text(f"leaked {fake_stripe}")
    with pytest.raises(ValueError, match="SECRET_LEAK_DETECTED"):
        assert_zero_secrets_in_text(fake_pg)

    # Canonical generated files exist and contain zero leaked secrets
    assert MASTER_JSON_OUT.is_file()
    assert MASTER_MD_OUT.is_file()
    assert BRAIN_FEED_OUT.is_file()
    for p in (MASTER_JSON_OUT, MASTER_MD_OUT, BRAIN_FEED_OUT):
        assert_zero_secrets_in_text(p.read_text(encoding="ascii"))

    # Portable hook blocker detection test
    fake_plugins = tmp_path / "plugins"
    soc_dir = fake_plugins / "soc"
    soc_dir.mkdir(parents=True)
    (soc_dir / "hooks.json").write_text('{"soc-gate":{"PreToolUse":[{"command":"_in=$(cat)"}]}}', encoding="utf-8")
    hook_res = scan_mcp_and_hooks(mcp_schema_root=tmp_path / "none", plugins_root=fake_plugins)
    assert len(hook_res["hook_blockers"]) == 1
    assert hook_res["hook_blockers"][0]["blocker_id"] == "CRITICAL_WINDOWS_MCP_HOOK_BLOCKER"


def test_causal_15z_ol_continuity_emits_zero_pandas_warnings() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        res = evaluate_causal_15z_ol_half_matchup("KC", "BUF", 12)
    bad = [
        w for w in caught
        if "Pandas4Warning" in type(w.category).__name__ or "FutureWarning" in type(w.category).__name__
    ]
    assert bad == [], f"Unexpected pandas warnings: {[str(w.message) for w in bad]}"
    assert isinstance(res.get("stream_15z_net_ol_half_diff"), float)


def test_stage2_coach_speak_and_qb_cognitive_load_probes() -> None:
    env = {"is_indoor": True, "temp_f": 70.0, "wind_mph": 0.0}
    neutral_turb = {"away": {"off_epa_delta": 0.0, "headlines": []}, "home": {"off_epa_delta": 0.0, "headlines": []}}
    b_neutral = _collect_coach_safe_legacy_causal_and_kernel_priors("GB", "LA", 12, env, neutral_turb)
    assert "coach_speak_emotional_deflection_probe" in b_neutral["modules_invoked"]
    assert "qb_visual_cognitive_load" in b_neutral["modules_invoked"]
    assert b_neutral["v64_stage2"]["coach_speak_deflection"]["bounded_epa_shift"] == 0.0

    # Diagnostic cognitive telemetry must never carry direct win-prob weight
    qb_diag = b_neutral["v64_stage2"]["qb_visual_cognitive_load_diagnostic"]
    assert qb_diag["mode"] == "DIAGNOSTIC_RESEARCH_TELEMETRY_ONLY"
    assert qb_diag["weight_on_win_prob"] == 0.0
    assert "assumptions" in qb_diag["away_qb"] and "assumptions" in qb_diag["home_qb"]

    # Directional shift & strict swap antisymmetry
    turb_a = {
        "away": {"off_epa_delta": 0.0, "headlines": ["Look at the film, execute better, all three phases."]},
        "home": {"off_epa_delta": 0.0, "headlines": ["Completely on me, bad call on my play-calling."]},
    }
    turb_swap = {"away": turb_a["home"], "home": turb_a["away"]}
    b1 = _collect_coach_safe_legacy_causal_and_kernel_priors("GB", "LA", 12, env, turb_a)
    b2 = _collect_coach_safe_legacy_causal_and_kernel_priors("LA", "GB", 12, env, turb_swap)

    cs1 = b1["v64_stage2"]["coach_speak_deflection"]
    cs2 = b2["v64_stage2"]["coach_speak_deflection"]
    assert cs1["bounded_epa_shift"] > 0.0
    assert abs(cs1["home_minus_away_logit_delta"] + cs2["home_minus_away_logit_delta"]) < 1e-9
    assert abs(cs1["bounded_epa_shift"] + cs2["bounded_epa_shift"]) < 1e-9

    cog1 = b1["v64_stage2"]["qb_visual_cognitive_load_diagnostic"]["home_cognitive_advantage_delta"]
    cog2 = b2["v64_stage2"]["qb_visual_cognitive_load_diagnostic"]["home_cognitive_advantage_delta"]
    assert abs(cog1 + cog2) < 1e-5
    assert abs(float(b1["net_home_epa_delta"]) + float(b2["net_home_epa_delta"])) < 2e-4

    assert_zero_bookmaker_contamination_pre_stage5(b1)
    assert_zero_bookmaker_contamination_pre_stage5(b2)
