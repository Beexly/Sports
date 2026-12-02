#!/usr/bin/env python3
"""
tests/test_nba_connected_workflow_and_stage5.py

Comprehensive tests for NBA Connected 6-Stage Game Workflow, Stage-5 Pinnacle 487
Sniper Gate, Fail-Closed TIER_B Gate, Free-First Settlement Grader, and Live Slate Execution.

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.nba_live_feeds import (  # noqa: E402
    fetch_espn_game_summary,
    fetch_espn_scoreboard,
    normalize_nba_team,
)
from intelligence.nba.nba_stage0_roster_and_lineup_gate import (  # noqa: E402
    assert_zero_nba_roster_contamination,
    build_and_write_stage0_truth,
)
from intelligence.nba.props.nba_conserved_360_board_builder import (  # noqa: E402
    MAX_OFFICIAL_CONVICTION,
    assert_public_basketball_copy,
)
from scripts.ops.nba_connected_game_workflow import (  # noqa: E402
    DATA_ENGINE_NBA_DIR,
    DOCS_RESEARCH_DIR,
    BRAIN_FEEDS_DIR,
    LATEST_SUMMARY_PATH,
    TIER_B_READINESS_LABEL,
    _load_causal_player_game_logs,
    _price_game_stage5_against_pinnacle,
    _rebalance_conserved_pace_fga,
    compute_one_fifth_kelly,
    evaluate_stage5_offer,
    run_nba_connected_game_workflow,
    select_slate_paper_plays,
)
from scripts.ops.settle_nba_slate_free_first import (  # noqa: E402
    extract_espn_boxscore_metrics,
    grade_paper_pick,
    settle_nba_slate_free_first,
)

WORKFLOW_SCRIPT = REPO_ROOT / "scripts" / "ops" / "nba_connected_game_workflow.py"
SETTLE_SCRIPT = REPO_ROOT / "scripts" / "ops" / "settle_nba_slate_free_first.py"
TEST_SCRIPT = Path(__file__).resolve()


def test_pure_7bit_ascii_and_relative_roots() -> None:
    for path in (WORKFLOW_SCRIPT, SETTLE_SCRIPT, TEST_SCRIPT):
        assert path.is_file(), f"Missing script/test file: {path}"
        raw = path.read_bytes()
        non_ascii = [(idx, b) for idx, b in enumerate(raw) if b >= 128]
        assert not non_ascii, f"Non-ASCII bytes in {path}: {non_ascii[:5]}"
        text = path.read_text(encoding="ascii")
        assert "Path(__file__).resolve()" in text
        forbidden_abs = "/home/" + "antigravity"
        assert forbidden_abs not in text
        forbidden_win = "C:" + "\\\\"
        assert forbidden_win not in text
        assert "write_mind" not in text or path == TEST_SCRIPT


def test_stage5_edge_quarantine_and_zero_synthetic_fallback() -> None:
    # Missing two-sided odds must PASS_NO_TWO_SIDED_MARKET_PRICE (zero synthetic -110/-110)
    unpriced = evaluate_stage5_offer(
        game_id="g1",
        matchup="DEN@PHI",
        kickoff_utc="2026-12-03T00:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=8.0,
        side_a_label="PHI +8.0",
        side_b_label="DEN -8.0",
        p_sim_a=0.58,
        p_sim_b=0.42,
        p_analytic_a=0.57,
        p_analytic_b=0.43,
        price_a=None,
        price_b=-108,
    )
    assert unpriced["decision"] == "PASS_NO_TWO_SIDED_MARKET_PRICE"
    assert unpriced["two_sided_verified"] is False
    assert unpriced["publishAllowed"] is False

    # > 12.0% claimed edge must auto-quarantine PASS_MODEL_DIVERGENCE_AUDIT
    div = evaluate_stage5_offer(
        game_id="g1",
        matchup="DEN@PHI",
        kickoff_utc="2026-12-03T00:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=8.0,
        side_a_label="PHI +8.0",
        side_b_label="DEN -8.0",
        p_sim_a=0.66,
        p_sim_b=0.34,
        p_analytic_a=0.64,
        p_analytic_b=0.36,
        price_a=-105,
        price_b=-105,
        n_worlds=10000,
        home_games_played=20,
        away_games_played=20,
    )
    assert div["edge"] > 0.120
    assert div["decision"] == "PASS_MODEL_DIVERGENCE_AUDIT"
    assert div["recommended_units"] == 0.0
    assert div["publishAllowed"] is False

    # Heavy juice <= -250 rejected -> PASS_HEAVY_JUICE_FIREWALL
    hj = evaluate_stage5_offer(
        game_id="g1",
        matchup="BKN@OKC",
        kickoff_utc="2026-12-03T01:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_MONEYLINE",
        period="FULL",
        line=None,
        side_a_label="OKC ML",
        side_b_label="BKN ML",
        p_sim_a=0.80,
        p_sim_b=0.20,
        p_analytic_a=0.79,
        p_analytic_b=0.21,
        price_a=-290,
        price_b=235,
    )
    assert hj["decision"] == "PASS_HEAVY_JUICE_FIREWALL"
    assert hj["publishAllowed"] is False


def test_stage5_credible_interval_gate_and_integer_conviction() -> None:
    # +4.0% edge where p_low_90 < market_breakeven + 0.015 must FAIL credible interval gate -> PASS
    weak_ci = evaluate_stage5_offer(
        game_id="g2",
        matchup="MEM@DET",
        kickoff_utc="2026-12-03T00:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_TOTAL",
        period="FULL",
        line=215.0,
        side_a_label="OVER 215.0",
        side_b_label="UNDER 215.0",
        p_sim_a=0.540,
        p_sim_b=0.460,
        p_analytic_a=0.535,
        p_analytic_b=0.465,
        price_a=-105,
        price_b=-105,
        n_worlds=10000,
        home_games_played=20,
        away_games_played=20,
    )
    assert 0.035 <= weak_ci["edge"] <= 0.120
    assert weak_ci["p_low_90"] < weak_ci["market_breakeven"] + 0.015
    assert weak_ci["decision"] == "PASS"

    # Strong +8.0% edge in eligible band clearing p_low_90 >= market_breakeven + 0.015
    strong = evaluate_stage5_offer(
        game_id="g2",
        matchup="MEM@DET",
        kickoff_utc="2026-12-03T00:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_TOTAL",
        period="FULL",
        line=215.0,
        side_a_label="OVER 215.0",
        side_b_label="UNDER 215.0",
        p_sim_a=0.585,
        p_sim_b=0.415,
        p_analytic_a=0.580,
        p_analytic_b=0.420,
        price_a=-105,
        price_b=-105,
        n_worlds=10000,
        home_games_played=22,
        away_games_played=22,
    )
    assert strong["decision"] == "PAPER_PLAY"
    assert strong["p_low_90"] >= strong["market_breakeven"] + 0.015
    assert 1 <= strong["conviction_score"] <= MAX_OFFICIAL_CONVICTION
    assert re.fullmatch(r"\d{1,2}/100", strong["conviction"])
    assert "%" not in strong["conviction"]
    assert strong["publishAllowed"] is False
    assert strong["paper_ledger_only"] is True


def test_dotan_model_combo_cold_start_and_one_fifth_kelly() -> None:
    # Cold-start < 8 games played triggers PASS_DOTAN_COLD_START_8G
    cold = evaluate_stage5_offer(
        game_id="g3",
        matchup="ORL@DAL",
        kickoff_utc="2026-12-03T01:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=-1.0,
        side_a_label="DAL -1.0",
        side_b_label="ORL +1.0",
        p_sim_a=0.59,
        p_sim_b=0.41,
        p_analytic_a=0.58,
        p_analytic_b=0.42,
        price_a=-104,
        price_b=-106,
        home_games_played=6,
        away_games_played=20,
    )
    assert cold["dotan_cold_start_passed"] is False
    assert cold["decision"] == "PASS_DOTAN_COLD_START_8G"

    # Model Combo disagreement: p_sim > fair, but p_analytic < fair -> PASS_DOTAN_MODEL_COMBO_DISAGREEMENT
    disagree = evaluate_stage5_offer(
        game_id="g3",
        matchup="ORL@DAL",
        kickoff_utc="2026-12-03T01:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=-1.0,
        side_a_label="DAL -1.0",
        side_b_label="ORL +1.0",
        p_sim_a=0.59,
        p_sim_b=0.41,
        p_analytic_a=0.48,
        p_analytic_b=0.52,
        price_a=-104,
        price_b=-106,
        home_games_played=20,
        away_games_played=20,
    )
    assert disagree["dotan_model_combo_passed"] is False
    assert disagree["decision"] == "PASS_DOTAN_MODEL_COMBO_DISAGREEMENT"

    # Verify exact 1/5 fractional Kelly math: p=0.58 at -105 (b = 100/105)
    k = compute_one_fifth_kelly(0.58, -105)
    b = 100.0 / 105.0
    expected_full = (0.58 * b - 0.42) / b
    assert k["fractional_kelly_multiplier"] == pytest.approx(0.20, abs=1e-9)
    assert k["full_kelly_fraction"] == pytest.approx(expected_full, abs=1e-5)
    assert k["kelly_one_fifth_fraction"] == pytest.approx(0.20 * expected_full, abs=1e-5)


def test_volume_caps_merkle_commitment_and_fail_closed_tier_b_gate() -> None:
    def _mk_cand(gid: str, matchup: str, mkt: str, p_sim: float, tip: str) -> dict:
        return evaluate_stage5_offer(
            game_id=gid,
            matchup=matchup,
            kickoff_utc=tip,
            market_group="GAME_LINE",
            market_name=mkt,
            period="FULL",
            line=-2.5,
            side_a_label=f"{matchup.split('@')[1]} -2.5",
            side_b_label=f"{matchup.split('@')[0]} +2.5",
            p_sim_a=p_sim,
            p_sim_b=1.0 - p_sim,
            p_analytic_a=p_sim - 0.005,
            p_analytic_b=1.0 - (p_sim - 0.005),
            price_a=-105,
            price_b=-105,
            n_worlds=10000,
            home_games_played=21,
            away_games_played=21,
        )

    cands = [
        _mk_cand("g1", "MEM@DET", "FULL_SPREAD", 0.595, "2026-12-03T00:00:00Z"),
        _mk_cand("g1", "MEM@DET", "FULL_TOTAL", 0.590, "2026-12-03T00:00:00Z"),  # same game -> capped!
        _mk_cand("g2", "DEN@PHI", "FULL_SPREAD", 0.588, "2026-12-03T00:00:00Z"),
        _mk_cand("g3", "ORL@DAL", "FULL_SPREAD", 0.586, "2026-12-03T01:00:00Z"),
        _mk_cand("g4", "NYK@MIL", "FULL_SPREAD", 0.584, "2026-12-03T01:00:00Z"),  # 4th game -> capped!
    ]
    assert all(c["decision"] == "PAPER_PLAY" for c in cands)

    # Even with historical_oos_passed=True and n=149 (< 150), MUST remain TIER_B fail-closed
    sel = select_slate_paper_plays(
        cands,
        slate_date="2026-12-02",
        frozen_at_utc="2026-12-02T23:00:00Z",
        historical_oos_passed=True,
        live_pinnacle_487_paper_n=149,
        live_pinnacle_487_sample_passed=True,
    )
    assert sel["readiness_tier"] == TIER_B_READINESS_LABEL
    assert sel["publish_official_picks_allowed"] is False
    assert sel["paper_ledger_only"] is True
    assert sel["volume_caps"]["selected_count"] == 3
    assert sel["volume_caps"]["volume_capped_count"] == 2
    selected_games = [p["gameId"] for p in sel["selected_paper_plays"]]
    assert len(selected_games) == len(set(selected_games)) == 3
    assert all(p["publishAllowed"] is False for p in sel["selected_paper_plays"])
    assert sel["merkle_commitment"]["slateKey"] == "nba_sniper_card_2026-12-02"
    assert sel["merkle_commitment"]["committed_count"] == 3
    assert len(sel["merkle_commitment"]["merkle_root"]) == 64

    # Even with n=150 and sample passed, if historical_oos_passed=False -> still TIER_B
    sel_no_oos = select_slate_paper_plays(
        cands,
        slate_date="2026-12-02",
        frozen_at_utc="2026-12-02T23:00:00Z",
        historical_oos_passed=False,
        live_pinnacle_487_paper_n=150,
        live_pinnacle_487_sample_passed=True,
    )
    assert sel_no_oos["readiness_tier"] == TIER_B_READINESS_LABEL
    assert sel_no_oos["publish_official_picks_allowed"] is False

    # Auto-resolved from data/calibration/multisport_walkforward_heads_2026.json (n_oos >= 5000):
    # historical_oos_passed is True, yet publish_official_picks_allowed stays False until live_pinnacle_487_paper_n >= 150
    sel_auto = select_slate_paper_plays(
        cands,
        slate_date="2026-12-02",
        frozen_at_utc="2026-12-02T23:00:00Z",
    )
    assert sel_auto["tier_b_gate_status"]["historical_oos_passed"] is True
    assert sel_auto["tier_b_gate_status"]["live_pinnacle_487_sample_passed"] is False
    assert sel_auto["readiness_tier"] == TIER_B_READINESS_LABEL
    assert sel_auto["publish_official_picks_allowed"] is False

    # Pre-tipoff Merkle guard: frozen_at_utc >= kickoff_utc must raise ValueError
    with pytest.raises(ValueError, match="Pre-kickoff violation"):
        select_slate_paper_plays(
            cands,
            slate_date="2026-12-02",
            frozen_at_utc="2026-12-03T00:05:00Z",
        )


def test_free_first_settlement_grader_and_residuals(tmp_path: Path) -> None:
    # Real cached ESPN 20261201 game IND@CLE (401910068: IND 124 @ CLE 107)
    sb_20261201 = fetch_espn_scoreboard("20261201", use_cache=True)
    ev_401910068 = next(
        ev for ev in sb_20261201["events"] if str(ev.get("event_id")) == "401910068"
    )
    sum_401910068 = fetch_espn_game_summary("401910068", use_cache=True)
    box = extract_espn_boxscore_metrics(ev_401910068, sum_401910068)
    assert box["home_pts"] == 107.0
    assert box["away_pts"] == 124.0
    assert box["realized_pace"] is not None and 85.0 <= box["realized_pace"] <= 115.0
    assert box["players"]["pascal siakam"]["PTS"] == 38.0
    assert box["players"]["jarrett allen"]["REB"] == 12.0

    mock_sb = {"events": [ev_401910068]}
    mock_summaries = {"401910068": sum_401910068}
    mock_dossier = {
        "matchup": "IND@CLE",
        "stage2_simulation": {
            "expected_home_pts": 112.0,
            "expected_away_pts": 114.0,
            "expected_total": 226.0,
            "expected_margin": -2.0,
            "expected_pace": 99.0,
            "player_summary": {
                "home": [{"player": "Jarrett Allen", "pts_mean": 14.0, "reb_mean": 10.5, "ast_mean": 2.0}],
                "away": [{"player": "Pascal Siakam", "pts_mean": 22.0, "reb_mean": 6.5, "ast_mean": 4.0}],
            },
        },
    }
    mock_picks = [
        {
            "pickId": "p_spread",
            "gameId": "401910068",
            "matchup": "IND@CLE",
            "market_group": "GAME_LINE",
            "market": "FULL_SPREAD",
            "selection": "IND +2.5",
            "line": 2.5,
            "american_odds": -105,
            "recommended_units": 1.0,
            "pinnacle_487_priced": True,
        },
        {
            "pickId": "p_total",
            "gameId": "401910068",
            "matchup": "IND@CLE",
            "market_group": "GAME_LINE",
            "market": "FULL_TOTAL",
            "selection": "OVER 230.5",
            "line": 230.5,
            "american_odds": -108,
            "recommended_units": 1.0,
            "pinnacle_487_priced": True,
        },
        {
            "pickId": "p_prop",
            "gameId": "401910068",
            "matchup": "IND@CLE",
            "market_group": "PLAYER_PROP",
            "market": "Pascal Siakam PTS",
            "player_name": "Pascal Siakam",
            "prop_family": "PTS",
            "selection": "Pascal Siakam PTS OVER 24.5",
            "line": 24.5,
            "american_odds": -110,
            "recommended_units": 1.0,
            "pinnacle_487_priced": True,
        },
    ]

    settled = settle_nba_slate_free_first(
        slate_date="2026-12-01",
        scoreboard_data=mock_sb,
        summaries_by_event=mock_summaries,
        paper_ledger_entries=mock_picks,
        dossiers=[mock_dossier],
        feeds_root_dir=tmp_path,
        write_feed=True,
    )
    assert settled["path"] == "free"
    assert settled["oddsApiRequired"] is False
    assert settled["paidSupplement"] is None
    assert settled["settled_games_count"] == 1
    assert settled["paper_ledger_record"]["wins"] == 3
    assert settled["paper_ledger_record"]["losses"] == 0
    assert settled["paper_ledger_record"]["net_units"] > 2.5

    feed_file = tmp_path / "2026-12-01" / "nba_settlement_residuals.jsonl"
    assert feed_file.is_file()
    raw_bytes = feed_file.read_bytes()
    assert all(b < 128 for b in raw_bytes)
    rec = json.loads(feed_file.read_text(encoding="ascii").strip())
    assert rec["residuals"]["points_total_err"] == pytest.approx(231.0 - 226.0, abs=1e-6)
    assert rec["residuals"]["margin_err"] == pytest.approx(-17.0 - (-2.0), abs=1e-6)
    assert rec["residuals"]["pace_err"] is not None
    assert len(rec["residuals"]["player_residuals"]) == 2

    # Pending game must stay PENDING
    pending_res = grade_paper_pick(mock_picks[0], {"status_state": "pre", "event_id": "401910076"})
    assert pending_res["status"] == "PENDING"


def test_live_slate_artifacts_and_sha256_chain() -> None:
    assert LATEST_SUMMARY_PATH.is_file(), f"Missing live summary: {LATEST_SUMMARY_PATH}"
    raw_summary = LATEST_SUMMARY_PATH.read_bytes()
    assert all(b < 128 for b in raw_summary)
    summary = json.loads(raw_summary.decode("ascii"))

    slate_date = summary["slate_date"]
    assert summary["oddsApiRequired"] is False
    assert summary["games_completed_count"] == summary["games_total_count"]
    assert summary["games_completed_count"] >= 1

    gate = summary["stage5_slate_selection"]
    assert gate["readiness_tier"] == TIER_B_READINESS_LABEL
    assert gate["publish_official_picks_allowed"] is False
    assert gate["paper_ledger_only"] is True
    assert gate["tier_b_gate_status"]["historical_oos_passed"] is True
    assert gate["tier_b_gate_status"]["live_pinnacle_487_sample_passed"] is False
    assert gate["volume_caps"]["max_plays_per_game"] == 1
    assert gate["volume_caps"]["max_plays_per_slate"] == 3
    assert gate["volume_caps"]["selected_count"] <= 3
    assert gate["merkle_commitment"]["slateKey"] == f"nba_sniper_card_{slate_date}"
    assert len(gate["merkle_commitment"]["merkle_root"]) == 64

    for play in gate["selected_paper_plays"]:
        assert play["publishAllowed"] is False
        assert play["paper_ledger_only"] is True
        assert play["pinnacle_487_priced"] is True
        assert 0.035 <= play["edge"] <= 0.120
        assert play["p_low_90"] >= play["market_breakeven"] + 0.015
        assert 1 <= play["conviction_score"] <= 78
        assert re.fullmatch(r"\d{1,2}/100", play["conviction"])
        assert play["fractional_kelly_multiplier"] == pytest.approx(0.20, abs=1e-9)

    # Verify every per-game dossier SHA-256 cryptographic lineage chain & Filipe conservation
    for g_entry in summary["games"]:
        d_path = REPO_ROOT / g_entry["dossier_rel_path"]
        assert d_path.is_file(), f"Missing per-game dossier: {d_path}"
        assert all(b < 128 for b in d_path.read_bytes())
        d = json.loads(d_path.read_text(encoding="ascii"))

        s0 = d["stage0_roster_gate"]
        s1 = d["stage1_26_layer_context"]
        s2 = d["stage2_simulation"]
        s34 = d["stage3_4_conserved_board"]
        s5 = d["stage5_pinnacle_487"]
        chain = d["cryptographic_receipt_chain"]

        assert d["l26_stripped"] is True
        assert s2["l26_stripped"] is True
        assert d["readiness_tier"] == TIER_B_READINESS_LABEL
        assert d["publish_official_picks_allowed"] is False
        assert s5["readiness_tier"] == TIER_B_READINESS_LABEL
        assert s5["publish_official_picks_allowed"] is False

        for k in (
            "stage0_receipt_sha256",
            "stage1_receipt_sha256",
            "stage2_receipt_sha256",
            "stage3_4_receipt_sha256",
            "stage5_receipt_sha256",
        ):
            assert re.fullmatch(r"[0-9a-f]{64}", chain[k])

        assert len(s0["scratched_players"]) > 0
        assert s1["parent_stage0_receipt_sha256"] == s0["stage0_receipt_sha256"] == chain["stage0_receipt_sha256"]
        assert s2["parent_stage1_receipt_sha256"] == s1["stage1_receipt_sha256"] == chain["stage1_receipt_sha256"]
        assert s34["parent_stage2_receipt_sha256"] == s2["stage2_receipt_sha256"] == chain["stage2_receipt_sha256"]
        assert s5["parent_stage3_4_receipt_sha256"] == s34["stage3_4_receipt_sha256"] == chain["stage3_4_receipt_sha256"]
        assert s5["stage5_receipt_sha256"] == chain["stage5_receipt_sha256"]

        fa = s34["filipe_conservation_audit"]
        assert fa["passed"] is True
        assert fa["overall_max_abs_err"] < 1e-6
        assert fa["fga_norm_band"] == [78.0, 98.0]
        for sk in ("home", "away"):
            mean_fga = float(fa["sides"][sk]["mean_team_fga"])
            assert 78.0 <= mean_fga <= 98.0, f"{g_entry['matchup']} {sk} mean_team_fga={mean_fga}"
        assert len(s34["period_derivatives"]) == 7
        assert s34["prop_families_count"] == 20
        assert s34["sgp_research_matrix_status"]["sgp_publish_enabled"] is False
        assert s34["sgp_research_matrix_status"]["publishAllowed"] is False

    # Verify non-tautological p_analytic != p_model & se_ana > 0 across slate player props
    prop_evals = []
    for g_entry in summary["games"]:
        d = json.loads((REPO_ROOT / g_entry["dossier_rel_path"]).read_text(encoding="ascii"))
        for ev in d["stage5_pinnacle_487"].get("evaluations") or []:
            if ev.get("market_group") == "PLAYER_PROP":
                prop_evals.append(ev)
    assert len(prop_evals) > 0
    non_taut = [e for e in prop_evals if e["p_analytic"] != e["p_model"] and e.get("se_ana", 0.0) > 0.0]
    assert len(non_taut) >= int(0.95 * len(prop_evals)), (
        f"Expected non-tautological p_analytic != p_model across props, got {len(non_taut)}/{len(prop_evals)}"
    )

    # Verify Stage-0 team attribution and hashes match persisted stage0_truth_latest.json & dated file identically
    stage0_latest_path = REPO_ROOT / "data" / "nba" / "stage0_truth_latest.json"
    stage0_dated_path = REPO_ROOT / "data" / "nba" / f"stage0_truth_{slate_date}.json"
    assert stage0_latest_path.is_file(), f"Missing persisted Stage-0 latest: {stage0_latest_path}"
    assert stage0_dated_path.is_file(), f"Missing persisted Stage-0 dated: {stage0_dated_path}"
    raw_st0_latest = stage0_latest_path.read_bytes()
    raw_st0_dated = stage0_dated_path.read_bytes()
    assert all(b < 128 for b in raw_st0_latest)
    assert all(b < 128 for b in raw_st0_dated)
    st0 = json.loads(raw_st0_latest.decode("ascii"))
    st0_dated = json.loads(raw_st0_dated.decode("ascii"))

    assert st0["slate_date"] == slate_date
    assert st0["stage0_receipt_sha256"] == st0_dated["stage0_receipt_sha256"] == summary["stage0_receipt_sha256"]
    lac_allow = set(st0.get("team_allowlists", {}).get("LAC", []))
    assert "brandon ingram" not in lac_allow
    assert "yanic konan niederhauser" not in lac_allow

    excl_recs = list(st0.get("scratched_player_records") or []) + list(
        st0.get("doubtful_player_records") or []
    ) + list(st0.get("book_pulled_stars") or [])
    for g_entry in summary["games"]:
        d = json.loads((REPO_ROOT / g_entry["dossier_rel_path"]).read_text(encoding="ascii"))
        assert d["stage0_roster_gate"]["stage0_receipt_sha256"] == st0["stage0_receipt_sha256"]
        assert d["cryptographic_receipt_chain"]["stage0_receipt_sha256"] == st0["stage0_receipt_sha256"]
        away_t = d["away_team"]
        home_t = d["home_team"]
        exp_away = sorted({str(r.get("name") or "") for r in excl_recs if normalize_nba_team(r.get("team")) == away_t and r.get("name")})
        exp_home = sorted({str(r.get("name") or "") for r in excl_recs if normalize_nba_team(r.get("team")) == home_t and r.get("name")})
        assert d["stage0_roster_gate"]["away_excluded_players"] == exp_away
        assert d["stage0_roster_gate"]["home_excluded_players"] == exp_home
        away_allow = set(st0.get("team_allowlists", {}).get(away_t, []))
        home_allow = set(st0.get("team_allowlists", {}).get(home_t, []))
        for nm in exp_away:
            assert nm.lower() not in away_allow
        for nm in exp_home:
            assert nm.lower() not in home_allow

    # Verify Markdown dossier & trainer feed
    md_path = DOCS_RESEARCH_DIR / slate_date / "NBA-SLATE-DOSSIER.md"
    assert md_path.is_file(), f"Missing Markdown dossier: {md_path}"
    md_bytes = md_path.read_bytes()
    assert all(b < 128 for b in md_bytes)
    md_text = md_bytes.decode("ascii")
    assert "Source: Official NBA 15-min Injury Report PDF & ESPN Injuries (2026-27 active rosters)" in md_text
    assert_public_basketball_copy(md_text, field_name="NBA-SLATE-DOSSIER.md")
    assert_zero_nba_roster_contamination(md_text, st0, context_label="NBA-SLATE-DOSSIER.md", enforce_allowlist=False)

    feed_path = BRAIN_FEEDS_DIR / slate_date / "nba_connected_lessons.jsonl"
    assert feed_path.is_file(), f"Missing trainer feed: {feed_path}"
    assert all(b < 128 for b in feed_path.read_bytes())
    feed_lines = [json.loads(ln) for ln in feed_path.read_text(encoding="ascii").splitlines() if ln.strip()]
    assert len(feed_lines) == summary["games_completed_count"] + 1


def test_non_tautological_analytic_prop_pricing_and_no_fga_fallback() -> None:
    import numpy as np

    wf_src = WORKFLOW_SCRIPT.read_text(encoding="ascii")
    assert "NbaConservationError" not in wf_src
    assert "(70.0, 98.0)" not in wf_src

    # Verify conserved pace-matched FGA scaling keeps sum(player_fga) == TeamFGA & lands in [78.0, 98.0]
    n_w = 16
    sim_mock = {
        "expected_pace": 99.0,
        "team_world_arrays": {
            "home_fga": np.full(n_w, 74.0, dtype=np.float64),
            "away_fga": np.full(n_w, 84.0, dtype=np.float64),
        },
        "player_world_arrays": {
            "home": {
                "Player A": {"fga": np.full(n_w, 40.0), "min": np.full(n_w, 120.0)},
                "Player B": {"fga": np.full(n_w, 34.0), "min": np.full(n_w, 120.0)},
            },
            "away": {
                "Player C": {"fga": np.full(n_w, 44.0), "min": np.full(n_w, 120.0)},
                "Player D": {"fga": np.full(n_w, 40.0), "min": np.full(n_w, 120.0)},
            },
        },
    }
    pkt_mock = {
        "layers": {
            "L02_nba_pace_and_four_factors_prior": {
                "signals": {
                    "expected_game_pace": 99.0,
                    "home_opp_efg_pct": 0.545,
                    "away_opp_efg_pct": 0.515,
                    "home_tov_pct": 0.130,
                    "away_tov_pct": 0.150,
                }
            },
            "L03_nba_net_rating_and_lrapm": {
                "signals": {"home_drtg_adj": 110.0, "away_drtg_adj": 116.0}
            },
            "L17_nba_player_vs_scheme_shot_zones": {
                "signals": {
                    "home_5zone_shot_diet": {"shot_quality_avg": 1.095},
                    "away_5zone_shot_diet": {"shot_quality_avg": 1.055},
                }
            },
        }
    }
    adj = _rebalance_conserved_pace_fga(sim_mock, pkt_mock)
    assert adj["home"]["scaled"] is True
    assert adj["away"]["scaled"] is False
    new_home_sum = sim_mock["player_world_arrays"]["home"]["Player A"]["fga"] + sim_mock["player_world_arrays"]["home"]["Player B"]["fga"]
    assert np.max(np.abs(new_home_sum - sim_mock["team_world_arrays"]["home_fga"])) < 1e-9
    assert 78.0 <= float(np.mean(sim_mock["team_world_arrays"]["home_fga"])) <= 98.0

    # Verify independent causal NBA-02 prop survival produces p_analytic != p_model and se_ana > 0
    baselines = _load_causal_player_game_logs("2026-12-02")
    assert "tyrese maxey" in baselines and baselines["tyrese maxey"]["games_n"] >= 10
    rng = np.random.default_rng(7)
    pts_sim = rng.poisson(27.5, size=2000).astype(np.float64)
    sim_prop = {
        "n_worlds": 2000,
        "expected_pace": 99.0,
        "team_world_arrays": {
            "home_pts": np.full(2000, 114.0),
            "away_pts": np.full(2000, 110.0),
        },
        "period_world_arrays": {
            "Q1": {"home_pts": np.full(2000, 28.0), "away_pts": np.full(2000, 27.0)},
            "Q2": {"home_pts": np.full(2000, 29.0), "away_pts": np.full(2000, 28.0)},
        },
        "player_world_arrays": {
            "home": {
                "Tyrese Maxey": {
                    "min": np.full(2000, 36.5),
                    "pts": pts_sim,
                    "reb": rng.poisson(4.0, size=2000).astype(np.float64),
                    "ast": rng.poisson(6.5, size=2000).astype(np.float64),
                    "fg3m": rng.poisson(3.0, size=2000).astype(np.float64),
                }
            },
            "away": {},
        },
    }
    pinn_mock = {
        "source": "pinnacle_arcadia_487_mock",
        "markets": [],
        "player_props": [
            {
                "category": "Player Props",
                "description": "Tyrese Maxey Total Points",
                "side_a": "over",
                "side_b": "under",
                "points_a": 24.5,
                "price_a": -108,
                "price_b": -108,
                "cutoff_at": "2026-12-03T00:00:00Z",
            }
        ],
    }
    res = _price_game_stage5_against_pinnacle(
        game_id="g_test",
        away_team="DEN",
        home_team="PHI",
        kickoff_utc="2026-12-03T00:00:00Z",
        packet=pkt_mock,
        sim_result=sim_prop,
        board={},
        pinnacle_data=pinn_mock,
        home_gp=20,
        away_gp=20,
        player_baselines=baselines,
    )
    assert res["priced_offers_count"] == 1
    ev = res["evaluations"][0]
    assert ev["p_analytic"] != ev["p_model"]
    assert ev["se_ana"] > 0.0
    assert ev["analytic_meta"]["analytic_source"] == "causal_player_box_nb_survival"
    assert ev["analytic_meta"]["pace_ratio"] != 1.0
    assert ev["analytic_meta"]["matchup_ratio"] != 1.0
    assert ev["analytic_meta"]["minutes_ratio"] != 1.0


def test_run_nba_connected_game_workflow_multi_game_fixture_and_stage0_persistence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import scripts.ops.nba_connected_game_workflow as wf_mod

    scoreboard_fix = {
        "events": [
            {
                "event_id": "401999001",
                "away_team": "DEN",
                "home_team": "PHI",
                "date": "2026-12-03T00:00:00Z",
                "status_state": "pre",
            },
            {
                "event_id": "401999002",
                "away_team": "MEM",
                "home_team": "DET",
                "date": "2026-12-03T00:30:00Z",
                "status_state": "pre",
            },
        ]
    }
    official_fix = {
        "ok": True,
        "players": [
            {"name": "Joel Embiid", "team": "PHI", "status": "OUT", "reason": "Left Knee"},
            {"name": "Ja Morant", "team": "MEM", "status": "OUT", "reason": "Right Hip"},
        ],
    }
    pinnacle_fix = {
        "source": "pinnacle_arcadia_487_fixture",
        "fetched_at_utc": "2026-12-02T22:00:00Z",
        "markets": [
            {
                "away_team": "DEN",
                "home_team": "PHI",
                "period": 0,
                "market_type": "spread",
                "side_a": "home",
                "side_b": "away",
                "points_a": 4.5,
                "points_b": -4.5,
                "price_a": -106,
                "price_b": -104,
                "is_alternate": False,
                "cutoff_at": "2026-12-03T00:00:00Z",
            },
            {
                "away_team": "DEN",
                "home_team": "PHI",
                "period": 0,
                "market_type": "total",
                "side_a": "over",
                "side_b": "under",
                "points_a": 222.5,
                "points_b": 222.5,
                "price_a": -105,
                "price_b": -105,
                "is_alternate": False,
                "cutoff_at": "2026-12-03T00:00:00Z",
            },
            {
                "away_team": "DEN",
                "home_team": "PHI",
                "period": 0,
                "market_type": "moneyline",
                "side_a": "home",
                "side_b": "away",
                "points_a": None,
                "points_b": None,
                "price_a": 160,
                "price_b": -185,
                "is_alternate": False,
                "cutoff_at": "2026-12-03T00:00:00Z",
            },
            {
                "away_team": "MEM",
                "home_team": "DET",
                "period": 0,
                "market_type": "spread",
                "side_a": "home",
                "side_b": "away",
                "points_a": -3.5,
                "points_b": 3.5,
                "price_a": -105,
                "price_b": -105,
                "is_alternate": False,
                "cutoff_at": "2026-12-03T00:30:00Z",
            },
            {
                "away_team": "MEM",
                "home_team": "DET",
                "period": 0,
                "market_type": "total",
                "side_a": "over",
                "side_b": "under",
                "points_a": 226.5,
                "points_b": 226.5,
                "price_a": -106,
                "price_b": -104,
                "is_alternate": False,
                "cutoff_at": "2026-12-03T00:30:00Z",
            },
        ],
        "player_props": [
            {
                "category": "Player Props",
                "description": "Tyrese Maxey Total Points",
                "side_a": "over",
                "side_b": "under",
                "points_a": 24.5,
                "price_a": -108,
                "price_b": -108,
                "cutoff_at": "2026-12-03T00:00:00Z",
            }
        ],
    }

    stage0_calls: list[dict[str, object]] = []

    def _fake_stage0_builder(**kwargs: object) -> dict[str, object]:
        stage0_calls.append(
            {
                "slate_date": kwargs.get("slate_date"),
                "write_files": kwargs.get("write_files"),
                "output_dir": kwargs.get("output_dir"),
            }
        )
        return build_and_write_stage0_truth(
            slate_date=str(kwargs["slate_date"]),
            use_cache=True,
            offline=True,
            official_injury_report=official_fix,
            espn_scoreboard=scoreboard_fix,
            espn_injuries=[],
            espn_summaries={},
            prizepicks_lines=[],
            underdog_lines=[],
            output_dir=kwargs.get("output_dir"),
            write_files=bool(kwargs.get("write_files")),
        )

    monkeypatch.setattr(wf_mod, "build_and_write_stage0_truth", _fake_stage0_builder)

    eng_dir = tmp_path / "engine"
    doc_dir = tmp_path / "docs"
    feed_dir = tmp_path / "feeds"
    st0_dir = tmp_path / "stage0"

    # 1) write_outputs=False -> Stage-0 write_files=False and zero disk outputs
    res_dry = run_nba_connected_game_workflow(
        slate_date="2026-12-02",
        as_of_utc="2026-12-02T22:00:00Z",
        n_worlds=200,
        seed=20261202,
        use_cache=True,
        scoreboard_data=scoreboard_fix,
        stage0_truth=None,
        pinnacle_data=pinnacle_fix,
        n_bootstrap=40,
        bca_max_rows=40,
        write_outputs=False,
        engine_out_dir=eng_dir,
        docs_root_dir=doc_dir,
        feeds_root_dir=feed_dir,
        stage0_out_dir=st0_dir,
    )
    assert len(stage0_calls) == 1
    assert stage0_calls[0]["write_files"] is False
    assert not eng_dir.exists()
    assert not doc_dir.exists()
    assert not feed_dir.exists()
    assert not st0_dir.exists()

    sm_dry = res_dry["summary"]
    assert sm_dry["games_total_count"] == 2
    assert sm_dry["games_completed_count"] == 2
    assert sm_dry["oddsApiRequired"] is False
    assert sm_dry["readiness_tier"] == TIER_B_READINESS_LABEL
    assert sm_dry["publish_official_picks_allowed"] is False
    assert sm_dry["paper_ledger_only"] is True
    assert len(res_dry["dossiers"]) == 2
    for gd in res_dry["dossiers"]:
        assert gd["l26_stripped"] is True
        assert gd["stage3_4_conserved_board"]["filipe_conservation_audit"]["passed"] is True
        assert gd["stage3_4_conserved_board"]["filipe_conservation_audit"]["overall_max_abs_err"] < 1e-6
        assert gd["stage5_pinnacle_487"]["priced_offers_count"] >= 2
        assert gd["cryptographic_receipt_chain"]["stage0_receipt_sha256"] == sm_dry["stage0_receipt_sha256"]
        if gd["matchup"] == "DEN@PHI":
            assert gd["stage0_roster_gate"]["home_excluded_players"] == ["Joel Embiid"]
        elif gd["matchup"] == "MEM@DET":
            assert gd["stage0_roster_gate"]["away_excluded_players"] == ["Ja Morant"]

    # 2) write_outputs=True -> Stage-0 write_files=True and all persisted files synchronize Stage-0 SHA
    res_write = run_nba_connected_game_workflow(
        slate_date="2026-12-02",
        as_of_utc="2026-12-02T22:00:00Z",
        n_worlds=200,
        seed=20261202,
        use_cache=True,
        scoreboard_data=scoreboard_fix,
        stage0_truth=None,
        pinnacle_data=pinnacle_fix,
        n_bootstrap=40,
        bca_max_rows=40,
        write_outputs=True,
        engine_out_dir=eng_dir,
        docs_root_dir=doc_dir,
        feeds_root_dir=feed_dir,
        stage0_out_dir=st0_dir,
    )
    assert len(stage0_calls) == 2
    assert stage0_calls[1]["write_files"] is True
    assert stage0_calls[1]["output_dir"] == st0_dir

    st0_lat_file = st0_dir / "stage0_truth_latest.json"
    st0_dat_file = st0_dir / "stage0_truth_2026-12-02.json"
    sm_file = eng_dir / "nba_connected_workflow_latest_summary.json"
    md_file = doc_dir / "2026-12-02" / "NBA-SLATE-DOSSIER.md"
    feed_file = feed_dir / "2026-12-02" / "nba_connected_lessons.jsonl"
    for req_file in (st0_lat_file, st0_dat_file, sm_file, md_file, feed_file):
        assert req_file.is_file(), f"Missing output file: {req_file}"
        assert all(b < 128 for b in req_file.read_bytes())

    st0_lat_json = json.loads(st0_lat_file.read_text(encoding="ascii"))
    st0_dat_json = json.loads(st0_dat_file.read_text(encoding="ascii"))
    sm_json = json.loads(sm_file.read_text(encoding="ascii"))
    expected_sha = st0_lat_json["stage0_receipt_sha256"]
    assert st0_dat_json["stage0_receipt_sha256"] == expected_sha
    assert sm_json["stage0_receipt_sha256"] == expected_sha
    assert res_write["summary"]["stage0_receipt_sha256"] == expected_sha
    for g_entry in sm_json["games"]:
        d_file = eng_dir / Path(g_entry["dossier_rel_path"]).name
        assert d_file.is_file()
        d_json = json.loads(d_file.read_text(encoding="ascii"))
        assert d_json["stage0_roster_gate"]["stage0_receipt_sha256"] == expected_sha
        assert d_json["cryptographic_receipt_chain"]["stage0_receipt_sha256"] == expected_sha

