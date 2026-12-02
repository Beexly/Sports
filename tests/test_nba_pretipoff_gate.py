#!/usr/bin/env python3
"""
tests/test_nba_pretipoff_gate.py

Unit and adversarial tests for `scripts/ops/run_nba_pretipoff_consistency_gate.py` (w4-s03):
  - Pure 7-bit ASCII and relative Path(__file__) compliance
  - Valid end-to-end NBA connected workflow fixture (PASS, exit 0 under --strict)
  - Adversarial OUT / DOUBTFUL / BOOK_PULLED_LIKELY_OUT contamination leak
  - T-30m confirmed starting-5 enforcement (fail when missing, pass when 5 valid)
  - Adversarial 85% confidence badge, > 78/100 conviction, and banned jargon
  - Adversarial broken SHA-256 lineage chain (Stage 0 -> Stage 1 -> Stage 2 -> Stage 3/4 -> Stage 5)
  - Adversarial -110/-110 synthetic price, > 12% edge unquarantined, > 1/game, > 3/slate, SGP enabled
  - Adversarial > 1e-6 Filipe Table 5.21 conservation error and 103 FGA defect
  - Adversarial pre-Stage-5 bookmaker contamination (L26 leak / missing seal)
  - Adversarial TIER_B fail-closed breach (publish_official_picks_allowed=True)
  - Missing required artifacts under --strict (exit 1)

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Dict

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.run_nba_pretipoff_consistency_gate import (  # noqa: E402
    audit_nba_connected_artifacts,
    main as gate_main,
)

GATE_SCRIPT_PATH = REPO_ROOT / "scripts" / "ops" / "run_nba_pretipoff_consistency_gate.py"
GATE_LATEST_PATH = REPO_ROOT / "data" / "engine" / "nba" / "nba_pretipoff_gate_latest.json"
TEST_PATH = Path(__file__).resolve()


def _sha256_str(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _build_valid_fixture_tree(root: Path, *, minutes_to_tipoff: float = 120.0, include_confirmed_starters: bool = False) -> None:
    (root / "data" / "nba").mkdir(parents=True, exist_ok=True)
    (root / "data" / "engine" / "nba").mkdir(parents=True, exist_ok=True)
    (root / "data" / "calibration").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "predictions" / "research" / "2026-12-02").mkdir(parents=True, exist_ok=True)

    s0_hash = _sha256_str("stage0_den_phi")
    s1_hash = _sha256_str("stage1_den_phi")
    s2_hash = _sha256_str("stage2_den_phi")
    s34_hash = _sha256_str("stage34_den_phi")
    s5_hash = _sha256_str("stage5_den_phi")
    seal_hash = _sha256_str("zero_book_seal_den_phi")

    confirmed_by_game: Dict[str, Any] = {}
    if include_confirmed_starters:
        confirmed_by_game["401910077"] = {
            "teams": {
                "PHI": {
                    "starters": [
                        "Tyrese Maxey",
                        "VJ Edgecombe",
                        "Anfernee Simons",
                        "Adem Bona",
                        "Jabari Walker",
                    ]
                },
                "DEN": {
                    "starters": [
                        "Nikola Jokic",
                        "Jamal Murray",
                        "Cameron Johnson",
                        "Aaron Gordon",
                        "Christian Braun",
                    ]
                },
            }
        }

    stage0_truth = {
        "schema": "gse-nba-stage0-truth-v1",
        "slate_date": "2026-12-02",
        "generated_at_utc": "2026-12-02T20:00:00+00:00",
        "stage0_receipt_sha256": s0_hash,
        "scratched_players": ["joel embiid", "andre drummond"],
        "scratched_player_records": [
            {"name": "Joel Embiid", "normalized_name": "joel embiid", "team": "PHI", "canonical_status": "OUT"},
            {"name": "Andre Drummond", "normalized_name": "andre drummond", "team": "PHI", "canonical_status": "OUT"},
        ],
        "doubtful_players": ["jalen smith"],
        "doubtful_player_records": [
            {"name": "Jalen Smith", "normalized_name": "jalen smith", "team": "PHI", "canonical_status": "DOUBTFUL"},
        ],
        "book_pulled_stars": [
            {"name": "Paul George", "normalized_name": "paul george", "team": "PHI", "status": "BOOK_PULLED_LIKELY_OUT"}
        ],
        "book_pulled_star_names": ["paul george"],
        "team_allowlists": {
            "PHI": [
                "tyrese maxey",
                "vj edgecombe",
                "anfernee simons",
                "kentavious caldwell pope",
                "jabari walker",
                "adem bona",
            ],
            "DEN": [
                "nikola jokic",
                "jamal murray",
                "cameron johnson",
                "aaron gordon",
                "christian braun",
            ],
        },
        "confirmed_starters_by_game": confirmed_by_game,
        "games": [
            {
                "event_id": "401910077",
                "away_team": "DEN",
                "home_team": "PHI",
                "matchup": "DEN@PHI",
                "minutes_to_tipoff": minutes_to_tipoff,
                "state": "pre",
            }
        ],
    }
    (root / "data" / "nba" / "stage0_truth_latest.json").write_text(
        json.dumps(stage0_truth, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
    )

    sim_receipt = {
        "schema_version": "1.0.0",
        "game_id": "401910077",
        "matchup": "DEN@PHI",
        "l26_stripped": True,
        "zero_bookmaker_seal_sha256": seal_hash,
        "stage0_receipt_sha256": s0_hash,
        "stage1_receipt_sha256": s1_hash,
        "stage2_receipt_sha256": s2_hash,
        "conservation_max_abs_err": 0.0,
        "conservation_checks": {
            "home_min_err": 0.0,
            "away_min_err": 0.0,
            "home_fga_err": 0.0,
            "away_fga_err": 0.0,
            "home_pts_err": 0.0,
            "away_pts_err": 0.0,
            "home_pts_formula_err": 0.0,
            "away_pts_formula_err": 0.0,
            "home_reb_err": 0.0,
            "away_reb_err": 0.0,
            "home_ast_le_fgm_violations": 0,
            "away_ast_le_fgm_violations": 0,
            "home_3pm_le_fgm_violations": 0,
            "away_3pm_le_fgm_violations": 0,
        },
        "top_players_summary": {
            "home": [{"player": "Tyrese Maxey", "team": "PHI", "status": "ACTIVE"}],
            "away": [{"player": "Nikola Jokic", "team": "DEN", "status": "ACTIVE"}],
        },
    }
    (root / "data" / "nba" / "nba_sim_verification_receipt.json").write_text(
        json.dumps(sim_receipt, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
    )

    board_360 = {
        "schema_version": "1.0.0",
        "game_id": "401910077",
        "matchup": "DEN@PHI",
        "world_source": "simulate_nba_game_10k_worlds",
        "headline": "DEN at PHI full-game and period breakdown built from conserved team possessions.",
        "filipe_conservation_audit": {
            "passed": True,
            "overall_max_abs_err": 0.0,
            "filipe_103_fga_19_3_reb_defect_blocked": True,
            "sides": {
                "home": {
                    "team_abbr": "PHI",
                    "mean_team_fga": 81.5,
                    "max_abs_errors": {"min_sum_err": 0.0, "fga_sum_err": 0.0, "pts_sum_err": 0.0},
                },
                "away": {
                    "team_abbr": "DEN",
                    "mean_team_fga": 80.2,
                    "max_abs_errors": {"min_sum_err": 0.0, "fga_sum_err": 0.0, "pts_sum_err": 0.0},
                },
            },
        },
        "sgp_research_matrix": {
            "sgp_publish_enabled": False,
            "publishAllowed": False,
        },
        "governance_summary": {
            "sgp_publish_enabled": False,
            "conviction_format": "integer_XX_over_100_max_78",
        },
    }
    (root / "data" / "nba" / "nba_360_board_sample_receipt.json").write_text(
        json.dumps(board_360, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
    )

    heads_doc = {
        "schema": "gse_multisport_walkforward_heads_v2",
        "sports": {
            "NBA": {
                "strictly_causal": False,
                "eligible_for_play": False,
                "n_oos": 0,
                "walkforward_brier": 0.255,
                "market_baseline_brier": 0.25,
                "walkforward_accuracy": 0.0,
                "readiness": {
                    "sport": "NBA",
                    "readiness_tier": "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING",
                    "publish_official_picks_allowed": False,
                },
            }
        },
    }
    (root / "data" / "calibration" / "multisport_walkforward_heads_2026.json").write_text(
        json.dumps(heads_doc, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
    )

    # Real two-sided Pinnacle 487 prices: -108 / -102 -> Shin fair_prob_a ~= 0.514346
    dossier = {
        "schema": "gse.nba_workflow_dossier.v1",
        "slate_date": "2026-12-02",
        "game_id": "401910077",
        "matchup": "DEN@PHI",
        "minutes_to_tipoff": minutes_to_tipoff,
        "headline": "Denver at Philadelphia matchup overview built on verified team availability.",
        "readiness_tier": "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING",
        "publish_official_picks_allowed": False,
        "sgp_publish_enabled": False,
        "l26_stripped": True,
        "zero_bookmaker_seal_sha256": seal_hash,
        "pre_stage5_context": {
            "game_id": "401910077",
            "home_pace": 98.5,
            "away_pace": 97.9,
        },
        "starters": {
            "PHI": [
                "Tyrese Maxey",
                "VJ Edgecombe",
                "Anfernee Simons",
                "Adem Bona",
                "Jabari Walker",
            ],
            "DEN": [
                "Nikola Jokic",
                "Jamal Murray",
                "Cameron Johnson",
                "Aaron Gordon",
                "Christian Braun",
            ],
        },
        "stage0": {
            "stage0_receipt_sha256": s0_hash,
        },
        "stage1": {
            "parent_stage0_receipt_sha256": s0_hash,
            "stage1_receipt_sha256": s1_hash,
        },
        "stage2": {
            "parent_stage1_receipt_sha256": s1_hash,
            "stage2_receipt_sha256": s2_hash,
            "l26_stripped": True,
            "zero_bookmaker_seal_sha256": seal_hash,
            "conservation_max_abs_err": 0.0,
        },
        "stage3_4": {
            "parent_stage2_receipt_sha256": s2_hash,
            "stage3_4_receipt_sha256": s34_hash,
            "filipe_conservation_audit": {
                "passed": True,
                "overall_max_abs_err": 0.0,
                "filipe_103_fga_19_3_reb_defect_blocked": True,
                "sides": {
                    "home": {"team_abbr": "PHI", "mean_team_fga": 81.5, "max_abs_errors": {"min_sum_err": 0.0}},
                    "away": {"team_abbr": "DEN", "mean_team_fga": 80.2, "max_abs_errors": {"min_sum_err": 0.0}},
                },
            },
        },
        "stage5": {
            "parent_stage3_4_receipt_sha256": s34_hash,
            "stage5_receipt_sha256": s5_hash,
            "sgp_publish_enabled": False,
        },
        "official_plays": [],
        "paper_plays": [
            {
                "matchup": "DEN@PHI",
                "game_id": "401910077",
                "player_name": "Nikola Jokic",
                "team": "DEN",
                "prop_family": "REB",
                "selection": "Nikola Jokic OVER 12.5 REB",
                "odds_a": -108,
                "odds_b": -102,
                "marketFairProb": 0.514346,
                "p_model": 0.571,
                "edge": 0.056654,
                "decision": "PAPER_PLAY",
                "publishAllowed": False,
                "conviction_score": 68,
                "conviction_badge": "68/100",
                "price_source": "pinnacle_arcadia_487",
            }
        ],
        "quarantined_markets": [
            {
                "selection": "Jamal Murray OVER 28.5 PTS",
                "odds_a": -105,
                "odds_b": -115,
                "marketFairProb": 0.488656,
                "edge": 0.145,
                "decision": "PASS_MODEL_DIVERGENCE_AUDIT",
                "publishAllowed": False,
                "conviction_score": 50,
                "conviction_badge": "50/100",
            }
        ],
    }
    (root / "data" / "engine" / "nba" / "nba_workflow_dossier_den_phi_2026_12_02.json").write_text(
        json.dumps(dossier, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
    )

    summary = {
        "schema": "gse.nba_connected_workflow_summary.v1",
        "slate_date": "2026-12-02",
        "readiness_tier": "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING",
        "publish_official_picks_allowed": False,
        "sgp_publish_enabled": False,
        "official_plays": [],
        "paper_plays": dossier["paper_plays"],
        "stage0_receipt_sha256": s0_hash,
        "summary_receipt_sha256": _sha256_str("summary_2026_12_02"),
    }
    (root / "data" / "engine" / "nba" / "nba_connected_workflow_latest_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
    )

    md_text = "\n".join(
        [
            "# NBA Matchup Preview: DEN at PHI (2026-12-02)",
            "",
            "- Readiness Status: TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING (official picks paused; paper learning active).",
            "- Excluded Players (ruled out): Joel Embiid (OUT), Andre Drummond (OUT), Paul George (BOOK_PULLED_LIKELY_OUT).",
            "- Paper Learning Spotlight: Nikola Jokic OVER 12.5 REB (-108 vs -102 Pinnacle 487), Conviction: 68/100.",
            "",
        ]
    )
    (root / "docs" / "predictions" / "research" / "2026-12-02" / "NBA-DEN-AT-PHI-DOSSIER-2026-12-02.md").write_text(
        md_text, encoding="ascii"
    )


def test_pure_7bit_ascii_and_relative_paths() -> None:
    for p in (GATE_SCRIPT_PATH, TEST_PATH):
        assert p.is_file(), f"Missing file: {p}"
        raw = p.read_bytes()
        assert all(b < 128 for b in raw), f"Non-ASCII byte in {p}"

    src = GATE_SCRIPT_PATH.read_text(encoding="ascii")
    assert "Path(__file__).resolve().parents[2]" in src
    assert "/home/antigravity" not in src
    assert "C:\\" not in src


def test_valid_nba_connected_fixture_passes_strict(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path, minutes_to_tipoff=120.0, include_confirmed_starters=False)
    out_p = tmp_path / "data" / "engine" / "nba" / "nba_pretipoff_gate_latest.json"

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", out_path=out_p, strict=True)
    assert rep["passed"] is True, f"Unexpected violations: {rep['violations']}"
    assert rep["violations"] == []
    assert rep["audited_dossiers_count"] == 1
    assert isinstance(rep["timestamp_utc"], str) and rep["timestamp_utc"].endswith("Z")
    assert isinstance(rep["checks"], dict)
    assert out_p.is_file()

    rc = gate_main(["--strict", "--date", "2026-12-02", "--repo-root", str(tmp_path), "--out", str(out_p)])
    assert rc == 0


def test_adversarial_out_player_leak_fails(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    dossier_p = tmp_path / "data" / "engine" / "nba" / "nba_workflow_dossier_den_phi_2026_12_02.json"
    dossier = json.loads(dossier_p.read_text(encoding="ascii"))
    dossier["paper_plays"].append(
        {
            "matchup": "DEN@PHI",
            "game_id": "401910077",
            "player_name": "Joel Embiid",
            "team": "PHI",
            "status": "OUT",
            "prop_family": "PTS",
            "odds_a": -105,
            "odds_b": -115,
            "marketFairProb": 0.488656,
            "edge": 0.05,
            "decision": "PAPER_PLAY",
            "publishAllowed": False,
            "conviction_score": 65,
            "conviction_badge": "65/100",
        }
    )
    dossier_p.write_text(json.dumps(dossier, indent=2, ensure_ascii=True), encoding="ascii")

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep["passed"] is False
    assert rep["checks"]["roster_contamination"]["passed"] is False
    assert any("CONTAMINATION" in v for v in rep["violations"])


def test_adversarial_85pct_confidence_and_jargon_fail(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    dossier_p = tmp_path / "data" / "engine" / "nba" / "nba_workflow_dossier_den_phi_2026_12_02.json"
    dossier = json.loads(dossier_p.read_text(encoding="ascii"))
    dossier["paper_plays"][0]["conviction_badge"] = "85%"
    dossier["paper_plays"][0]["conviction_score"] = 85
    dossier_p.write_text(json.dumps(dossier, indent=2, ensure_ascii=True), encoding="ascii")

    md_p = tmp_path / "docs" / "predictions" / "research" / "2026-12-02" / "NBA-DEN-AT-PHI-DOSSIER-2026-12-02.md"
    md_p.write_text(md_p.read_text(encoding="ascii") + "\nConfidence: 85% via Sinkhorn transport.\n", encoding="ascii")

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep["passed"] is False
    assert rep["checks"]["conviction_and_copy_hygiene"]["passed"] is False
    assert any("PERCENT_CONFIDENCE" in v for v in rep["violations"])
    assert any("CONVICTION_EXCEEDS_78" in v for v in rep["violations"])
    assert any("BANNED_JARGON" in v for v in rep["violations"])


def test_adversarial_broken_sha256_chain_fails(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    dossier_p = tmp_path / "data" / "engine" / "nba" / "nba_workflow_dossier_den_phi_2026_12_02.json"
    dossier = json.loads(dossier_p.read_text(encoding="ascii"))
    dossier["stage3_4"]["parent_stage2_receipt_sha256"] = _sha256_str("tampered_stage2_hash")
    dossier_p.write_text(json.dumps(dossier, indent=2, ensure_ascii=True), encoding="ascii")

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep["passed"] is False
    assert rep["checks"]["sha256_lineage_chain"]["passed"] is False
    assert any("BROKEN_SHA256_LINEAGE" in v for v in rep["violations"])


def test_adversarial_synthetic_minus_110_and_pricing_caps_fail(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    dossier_p = tmp_path / "data" / "engine" / "nba" / "nba_workflow_dossier_den_phi_2026_12_02.json"
    dossier = json.loads(dossier_p.read_text(encoding="ascii"))
    dossier["paper_plays"][0]["odds_a"] = -110
    dossier["paper_plays"][0]["odds_b"] = -110
    dossier["paper_plays"][0]["marketFairProb"] = 0.5
    dossier["quarantined_markets"][0]["publishAllowed"] = True
    dossier["quarantined_markets"][0]["decision"] = "PLAY"
    dossier["sgp_publish_enabled"] = True
    dossier_p.write_text(json.dumps(dossier, indent=2, ensure_ascii=True), encoding="ascii")

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep["passed"] is False
    assert rep["checks"]["pinnacle_487_pricing_and_caps"]["passed"] is False
    assert any("SYNTHETIC_MINUS_110_FALLBACK" in v for v in rep["violations"])
    assert any("EDGE_OVER_12PCT_NOT_QUARANTINED" in v for v in rep["violations"])
    assert any("SGP_PUBLISH_NOT_DISABLED" in v for v in rep["violations"])


def test_adversarial_filipe_conservation_gt_1e6_fails(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    sim_p = tmp_path / "data" / "nba" / "nba_sim_verification_receipt.json"
    sim = json.loads(sim_p.read_text(encoding="ascii"))
    sim["conservation_max_abs_err"] = 0.0025
    sim["conservation_checks"]["home_min_err"] = 0.25
    sim_p.write_text(json.dumps(sim, indent=2, ensure_ascii=True), encoding="ascii")

    b360_p = tmp_path / "data" / "nba" / "nba_360_board_sample_receipt.json"
    b360 = json.loads(b360_p.read_text(encoding="ascii"))
    b360["filipe_conservation_audit"]["sides"]["home"]["mean_team_fga"] = 103.4
    b360_p.write_text(json.dumps(b360, indent=2, ensure_ascii=True), encoding="ascii")

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep["passed"] is False
    assert rep["checks"]["filipe_conservation"]["passed"] is False
    assert any("FILIPE_CONSERVATION_FAILED" in v for v in rep["violations"])


def test_t30m_starting5_enforcement(tmp_path: Path) -> None:
    # Within 30 minutes without confirmed starters -> must fail
    _build_valid_fixture_tree(tmp_path, minutes_to_tipoff=15.0, include_confirmed_starters=False)
    rep_missing = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep_missing["passed"] is False
    assert rep_missing["checks"]["t30m_starting5"]["passed"] is False
    assert any("T30M_STARTING5_GATE_FAIL" in v for v in rep_missing["violations"])

    # Within 30 minutes with 5 confirmed non-blocked starters -> must pass
    _build_valid_fixture_tree(tmp_path, minutes_to_tipoff=15.0, include_confirmed_starters=True)
    rep_ok = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep_ok["passed"] is True, f"Unexpected violations: {rep_ok['violations']}"
    assert rep_ok["checks"]["t30m_starting5"]["t30m_enforced_count"] == 1


def test_adversarial_pre_stage5_bookmaker_and_tier_b_fail(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    dossier_p = tmp_path / "data" / "engine" / "nba" / "nba_workflow_dossier_den_phi_2026_12_02.json"
    dossier = json.loads(dossier_p.read_text(encoding="ascii"))
    dossier["l26_stripped"] = False
    dossier["stage2"]["l26_stripped"] = False
    dossier["pre_stage5_context"]["pinnacle_spread"] = -4.5
    dossier["publish_official_picks_allowed"] = True
    dossier_p.write_text(json.dumps(dossier, indent=2, ensure_ascii=True), encoding="ascii")

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep["passed"] is False
    assert rep["checks"]["zero_bookmaker_pre_stage5"]["passed"] is False
    assert rep["checks"]["tier_b_fail_closed"]["passed"] is False
    assert any("BOOKMAKER_CONTAMINATION_ERROR" in v for v in rep["violations"])
    assert any("TIER_B_FAIL_CLOSED_VIOLATION" in v for v in rep["violations"])


def test_strict_cli_exits_nonzero_on_missing_artifacts(tmp_path: Path) -> None:
    out_p = tmp_path / "gate_out.json"
    rc = gate_main(["--strict", "--repo-root", str(tmp_path), "--out", str(out_p)])
    assert rc == 1
    assert out_p.is_file()
    doc = json.loads(out_p.read_text(encoding="ascii"))
    assert doc["passed"] is False
    assert doc["audited_dossiers_count"] == 0
    assert len(doc["violations"]) >= 1


def test_live_repo_artifacts_and_strict_gate(tmp_path: Path) -> None:
    # Write strictly to tmp_path so tests never overwrite live nba_pretipoff_gate_latest.json
    tmp_out = tmp_path / "gate.json"
    rep = audit_nba_connected_artifacts(
        REPO_ROOT,
        use_snapshot_as_of=True,
        out_path=tmp_out,
        write_output=True,
        strict=True,
    )
    assert tmp_out.is_file()
    assert rep["strict"] is True
    assert rep["passed"] is True, f"Live gate violations: {rep['violations']}"
    assert rep["violations"] == []
    assert rep["audited_dossiers_count"] >= 11
    assert rep["checks"]["filipe_conservation"]["passed"] is True
    assert rep["checks"]["zero_bookmaker_pre_stage5"]["passed"] is True
    assert rep["checks"]["roster_contamination"]["passed"] is True

    cli_out = tmp_path / "gate_cli.json"
    rc = gate_main(["--strict", "--as-of-snapshot", "--repo-root", str(REPO_ROOT), "--out", str(cli_out)])
    assert rc == 0
    cli_doc = json.loads(cli_out.read_text(encoding="ascii"))
    assert cli_doc["passed"] is True
    assert cli_doc["strict"] is True
    assert cli_doc["violations"] == []

    if GATE_LATEST_PATH.is_file():
        raw = GATE_LATEST_PATH.read_bytes()
        assert all(b < 128 for b in raw)


def test_adversarial_play_caps_per_game_and_slate_fail(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    summary_p = tmp_path / "data" / "engine" / "nba" / "nba_connected_workflow_latest_summary.json"
    summary = json.loads(summary_p.read_text(encoding="ascii"))
    summary["paper_plays"] = [
        {
            "matchup": "DEN@PHI",
            "game_id": "401910077",
            "player_name": "Nikola Jokic",
            "team": "DEN",
            "selection": "Nikola Jokic OVER 12.5 REB",
            "odds_a": -108,
            "odds_b": -102,
            "marketFairProb": 0.514346,
            "edge": 0.05,
            "decision": "PAPER_PLAY",
            "publishAllowed": False,
            "conviction_score": 68,
            "conviction_badge": "68/100",
        },
        {
            "matchup": "DEN@PHI",
            "game_id": "401910077",
            "player_name": "Tyrese Maxey",
            "team": "PHI",
            "selection": "Tyrese Maxey OVER 19.5 PTS",
            "odds_a": -105,
            "odds_b": -115,
            "marketFairProb": 0.488656,
            "edge": 0.05,
            "decision": "PAPER_PLAY",
            "publishAllowed": False,
            "conviction_score": 66,
            "conviction_badge": "66/100",
        },
        {
            "matchup": "CHA@BOS",
            "game_id": "401910078",
            "player_name": "Jayson Tatum",
            "team": "BOS",
            "selection": "Jayson Tatum OVER 26.5 PTS",
            "odds_a": -106,
            "odds_b": -114,
            "marketFairProb": 0.491,
            "edge": 0.05,
            "decision": "PAPER_PLAY",
            "publishAllowed": False,
            "conviction_score": 67,
            "conviction_badge": "67/100",
        },
        {
            "matchup": "ORL@DAL",
            "game_id": "401910079",
            "player_name": "Luka Doncic",
            "team": "DAL",
            "selection": "Luka Doncic OVER 29.5 PTS",
            "odds_a": -104,
            "odds_b": -116,
            "marketFairProb": 0.486,
            "edge": 0.05,
            "decision": "PAPER_PLAY",
            "publishAllowed": False,
            "conviction_score": 69,
            "conviction_badge": "69/100",
        },
    ]
    summary_p.write_text(json.dumps(summary, indent=2, ensure_ascii=True), encoding="ascii")

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep["passed"] is False
    assert any("MAX_1_PLAY_PER_GAME_EXCEEDED" in v for v in rep["violations"])
    assert any("MAX_3_PLAYS_PER_SLATE_EXCEEDED" in v for v in rep["violations"])


def test_adversarial_fga_below_78_and_h4b_stage_bookmaker_leak_fail(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    dossier_p = tmp_path / "data" / "engine" / "nba" / "nba_workflow_dossier_den_phi_2026_12_02.json"
    dossier = json.loads(dossier_p.read_text(encoding="ascii"))
    dossier["stage3_4"]["filipe_conservation_audit"]["sides"]["away"]["mean_team_fga"] = 75.5
    dossier["stage1_26_layer_context"] = {"l01_schedule": {"posted_home_spread": -4.5, "pinnacle_spread": -4.5}}
    dossier["stage2_simulation"] = {"expected_total": 216.0, "total_line": 220.5, "bookmaker_line": 220.5}
    dossier["stage3_4_conserved_board"] = {"american_odds": -110, "draftkings_odds": -110}
    dossier_p.write_text(json.dumps(dossier, indent=2, ensure_ascii=True), encoding="ascii")

    rep = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False)
    assert rep["passed"] is False
    assert rep["checks"]["filipe_conservation"]["passed"] is False
    assert any("outside_78_98" in v for v in rep["violations"])
    assert rep["checks"]["zero_bookmaker_pre_stage5"]["passed"] is False
    assert any("stage1_26_layer_context" in v for v in rep["violations"])
    assert any("stage2_simulation" in v for v in rep["violations"])
    assert any("stage3_4_conserved_board" in v for v in rep["violations"])


def test_adversarial_stage0_truth_latest_mismatch_fails_strict(tmp_path: Path) -> None:
    _build_valid_fixture_tree(tmp_path)
    stage0_p = tmp_path / "data" / "nba" / "stage0_truth_latest.json"
    stage0 = json.loads(stage0_p.read_text(encoding="ascii"))
    stage0["stage0_receipt_sha256"] = _sha256_str("stale_or_refreshed_stage0_truth_9df18c9")
    stage0_p.write_text(json.dumps(stage0, indent=2, ensure_ascii=True), encoding="ascii")

    out_p = tmp_path / "gate_mismatch.json"
    rep = audit_nba_connected_artifacts(
        tmp_path,
        slate_date="2026-12-02",
        out_path=out_p,
        write_output=True,
        strict=True,
    )
    assert rep["passed"] is False
    assert rep["checks"]["sha256_lineage_chain"]["passed"] is False
    assert "BROKEN_SHA256_LINEAGE:summary:stage0_truth_latest_mismatch" in rep["violations"]
    assert (
        "BROKEN_SHA256_LINEAGE:nba_workflow_dossier_den_phi_2026_12_02.json:stage0_truth_latest_mismatch"
        in rep["violations"]
    )
    assert any("stage0_truth_latest_mismatch" in v for v in rep["violations"])

    rc = gate_main(["--strict", "--date", "2026-12-02", "--repo-root", str(tmp_path), "--out", str(out_p)])
    assert rc == 1

    # Also verify stage0_roster_gate.stage0_receipt_sha256 mismatch is caught even if stage0 matches
    _build_valid_fixture_tree(tmp_path)
    dossier_p = tmp_path / "data" / "engine" / "nba" / "nba_workflow_dossier_den_phi_2026_12_02.json"
    dossier = json.loads(dossier_p.read_text(encoding="ascii"))
    dossier["stage0_roster_gate"] = {"stage0_receipt_sha256": _sha256_str("stale_roster_gate_hash")}
    dossier_p.write_text(json.dumps(dossier, indent=2, ensure_ascii=True), encoding="ascii")

    rep_rg = audit_nba_connected_artifacts(tmp_path, slate_date="2026-12-02", write_output=False, strict=True)
    assert rep_rg["passed"] is False
    assert rep_rg["checks"]["sha256_lineage_chain"]["passed"] is False
    assert (
        "BROKEN_SHA256_LINEAGE:nba_workflow_dossier_den_phi_2026_12_02.json:stage0_truth_latest_mismatch"
        in rep_rg["violations"]
    )
