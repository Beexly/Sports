from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
OPS_DIR = REPO_ROOT / "scripts" / "ops"
if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

import run_week13_sunday_5stage_jev_prep as prep  # noqa: E402


def _base_stage0_payload() -> dict[str, object]:
    return {
        "schema": "gse-unified-stage0-truth-v2",
        "season": 2026,
        "week": 13,
        "confirmed_qb1": {
            "BUF": "Josh Allen",
            "NE": "Drake Maye",
            "LAR": "Matthew Stafford",
            "WSH": "Jayden Daniels",
        },
        "excluded_players": [
            {
                "name": "Joshua Palmer",
                "team": "BUF",
                "position": "WR",
                "status": "IR",
            },
            {
                "name": "Tyler Higbee",
                "team": "LAR",
                "position": "TE",
                "status": "Out",
            },
        ],
        "questionable_players": [
            {
                "name": "Dalton Kincaid",
                "team": "BUF",
                "position": "TE",
                "report_status": "Questionable",
            }
        ],
        "espn_live_injuries": [
            {
                "full_name": "Joshua Palmer",
                "name": "Joshua Palmer",
                "team": "BUF",
                "position": "WR",
                "report_status": "IR",
                "status": "IR",
            },
            {
                "full_name": "Rhamondre Stevenson",
                "name": "Rhamondre Stevenson",
                "team": "NE",
                "position": "RB",
                "report_status": "Questionable",
                "status": "Questionable",
            },
        ],
        "effective_role_snap_share": {"BUF": {"WR2": 0.26}},
    }


def test_dynamic_stage0_qb1_resolution_and_missing_fail_closed(tmp_path: Path) -> None:
    runtime_file = tmp_path / "runtime_stage0.json"
    repo_file = tmp_path / "repo_stage0.json"

    repo_payload = _base_stage0_payload()
    repo_file.write_text(json.dumps(repo_payload), encoding="utf-8")

    # Fallback to repo Stage-0 when runtime is absent, normalizing LAR->LA and WSH->WAS
    truth_repo = prep.load_stage0_truth_w13(runtime_path=runtime_file, repo_path=repo_file)
    assert prep.resolve_stage0_qb1("BUF", truth_repo) == "Josh Allen"
    assert prep.resolve_stage0_qb1("LA", truth_repo) == "Matthew Stafford"
    assert prep.resolve_stage0_qb1("LAR", truth_repo) == "Matthew Stafford"
    assert prep.resolve_stage0_qb1("WAS", truth_repo) == "Jayden Daniels"
    assert prep.resolve_stage0_qb1("WSH", truth_repo) == "Jayden Daniels"

    # Runtime Stage-0 overrides repo Stage-0 immediately when present
    runtime_payload = _base_stage0_payload()
    runtime_payload["confirmed_qb1"] = {
        "BUF": "Mitchell Trubisky",
        "NE": "Drake Maye",
    }
    runtime_file.write_text(json.dumps(runtime_payload), encoding="utf-8")

    truth_rt = prep.load_stage0_truth_w13(runtime_path=runtime_file, repo_path=repo_file)
    assert prep.resolve_stage0_qb1("BUF", truth_rt) == "Mitchell Trubisky"

    inj_res = prep._fetch_team_injuries_and_qb(
        "BUF",
        stage0_truth=truth_rt,
        fetch_live_espn=False,
    )
    assert inj_res["qb1"] == "Mitchell Trubisky"

    # Missing team confirmed_qb1 fails loudly with RuntimeError
    with pytest.raises(RuntimeError, match="confirmed_qb1"):
        prep.resolve_stage0_qb1("SEA", truth_rt)

    # Explicit opt-in emergency fallback emits a loud RuntimeWarning
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fb = prep.resolve_stage0_qb1("SEA", truth_rt, emergency_fallback_qb="Sam Howell")
    assert fb == "Sam Howell"
    assert any("EMERGENCY_QB_FALLBACK" in str(w.message) for w in caught)

    # Missing both Stage-0 files fails loudly with RuntimeError
    with pytest.raises(RuntimeError, match="Stage-0"):
        prep.load_stage0_truth_w13(
            runtime_path=tmp_path / "missing_rt.json",
            repo_path=tmp_path / "missing_repo.json",
        )


def test_real_stage0_injury_sinkhorn_reallocation_and_fail_closed_schema() -> None:
    truth = _base_stage0_payload()
    realloc = prep.compute_stage0_injury_sinkhorn_reallocation(
        "BUF",
        "LA",
        truth,
        pkt={"away_off_grade": 84.0, "home_off_grade": 78.0},
        eps=0.10,
    )

    assert realloc["combined_mass_moved"] > 0.0
    assert realloc["away"]["scratched_roles"] == ["WR1"]
    assert realloc["away"]["inactive_role_indices"] == [0]
    assert realloc["away"]["active_role_indices"] == [1, 2, 3, 4]
    assert realloc["away"]["mass_moved"] > 0.0
    assert "Joshua Palmer" in realloc["away"]["excluded_skill_players"]
    assert "Dalton Kincaid" in realloc["away"]["questionable_skill_players"]

    # LA normalized from LAR in Stage-0 excluded_players
    assert realloc["home"]["scratched_roles"] == ["TE1"]
    assert realloc["home"]["inactive_role_indices"] == [3]
    assert realloc["home"]["mass_moved"] > 0.0
    assert pytest.approx(sum(realloc["away"]["reallocated_shares"]), abs=1e-3) == 1.0
    assert pytest.approx(sum(realloc["home"]["reallocated_shares"]), abs=1e-3) == 1.0

    # Missing required injury fields fail closed with ValueError
    bad_missing = {"confirmed_qb1": {"BUF": "Josh Allen"}}
    with pytest.raises(ValueError, match="excluded_players"):
        prep.compute_stage0_injury_sinkhorn_reallocation("BUF", "LA", bad_missing)

    # Malformed injury entries (missing team or not a list) fail closed with ValueError
    bad_malformed = _base_stage0_payload()
    bad_malformed["excluded_players"] = [{"name": "Missing Team", "position": "WR"}]
    with pytest.raises(ValueError, match="Malformed Stage-0"):
        prep.compute_stage0_injury_sinkhorn_reallocation("BUF", "LA", bad_malformed)


def test_stage5_conjunction_gate_evaluates_unpriced_and_priced_candidates() -> None:
    aw_stats = {"mean": 27.4, "std": 9.5}
    hm_stats = {"mean": 20.1, "std": 9.2}
    mg_stats = {"mean": 7.3, "std": 12.1}
    tot_stats = {"mean": 47.5, "std": 12.8}

    # 1. Books-free Stage 1-4 run (no live market fair prob) -> PASS / publishAllowed=False
    unpriced = prep.evaluate_stage5_game_candidates(
        game_id="2026_13_BUF_NE",
        away="BUF",
        home="NE",
        cal_aw={"calibrated_prob": 0.64},
        cal_hm={"calibrated_prob": 0.36},
        aw_stats=aw_stats,
        hm_stats=hm_stats,
        mg_stats=mg_stats,
        tot_stats=tot_stats,
        market_lines=None,
    )
    assert unpriced["publishAllowed"] is False
    assert unpriced["decision"] == "PASS_UNPRICED_BOOKS_FREE"
    assert len(unpriced["evaluated_candidates"]) == 2

    # 2. Priced candidate clearing edge + Wilson + structural checks -> publishAllowed=True
    priced_pass = prep.evaluate_stage5_game_candidates(
        game_id="2026_13_BUF_NE",
        away="BUF",
        home="NE",
        cal_aw={"calibrated_prob": 0.64},
        cal_hm={"calibrated_prob": 0.36},
        aw_stats=aw_stats,
        hm_stats=hm_stats,
        mg_stats=mg_stats,
        tot_stats=tot_stats,
        market_lines={"away_ml_fair_prob": 0.54, "home_ml_fair_prob": 0.46},
    )
    assert priced_pass["publishAllowed"] is True
    assert priced_pass["decision"].startswith("QUALIFY_SNIPER_TIER_A")
    assert priced_pass["calibrated_prob"] == pytest.approx(0.64)
    assert priced_pass["wilson_lower_90"] > 0.55

    # 3. Priced candidate below edge / Wilson floor -> publishAllowed=False
    priced_below = prep.evaluate_stage5_game_candidates(
        game_id="2026_13_BUF_NE",
        away="BUF",
        home="NE",
        cal_aw={"calibrated_prob": 0.545},
        cal_hm={"calibrated_prob": 0.455},
        aw_stats=aw_stats,
        hm_stats=hm_stats,
        mg_stats=mg_stats,
        tot_stats=tot_stats,
        market_lines={"away_ml_fair_prob": 0.54, "home_ml_fair_prob": 0.46},
    )
    assert priced_below["publishAllowed"] is False
    assert priced_below["decision"] == "PASS_WILSON_OR_EDGE_FLOOR"

    # 4. Structural guard conflict (high-total dome UNDER without catalyst) blocks publishAllowed
    structural_blocked = prep.evaluate_stage5_game_candidates(
        game_id="2026_13_BUF_NE",
        away="BUF",
        home="NE",
        cal_aw={"calibrated_prob": 0.50},
        cal_hm={"calibrated_prob": 0.50},
        aw_stats=aw_stats,
        hm_stats=hm_stats,
        mg_stats=mg_stats,
        tot_stats=tot_stats,
        market_lines={"away_ml_fair_prob": 0.50, "home_ml_fair_prob": 0.50},
        extra_candidates=[
            {
                "id": "2026_13_BUF_NE|FG|TOTAL|UNDER",
                "market_family": "total",
                "market": "total",
                "direction": "UNDER",
                "line": 53.5,
                "calibrated_prob": 0.62,
                "market_fair_prob": 0.52,
                "has_weather_or_injury_catalyst": False,
            }
        ],
    )
    assert structural_blocked["publishAllowed"] is False
    decisions = {c["id"]: c.get("decision") for c in structural_blocked["evaluated_candidates"]}
    assert decisions["2026_13_BUF_NE|FG|TOTAL|UNDER"] == "PASS_HIGH_TOTAL_SHOOTOUT_UNDER"


def test_load_stage0_qb1_rejects_non_string_and_empty_names(tmp_path: Path) -> None:
    for bad_qb in (42, None, ["Josh Allen"], "", "   "):
        bad_file = tmp_path / "bad_qb_stage0.json"
        payload = _base_stage0_payload()
        payload["confirmed_qb1"] = {"BUF": bad_qb, "NE": "Drake Maye"}
        bad_file.write_text(json.dumps(payload), encoding="utf-8")

        with pytest.raises(RuntimeError, match="confirmed_qb1"):
            prep.load_stage0_truth_w13(
                runtime_path=bad_file,
                repo_path=tmp_path / "missing_repo.json",
            )

    # Direct resolve_stage0_qb1 also rejects non-string QB names with RuntimeError
    with pytest.raises(RuntimeError, match="confirmed_qb1"):
        prep.resolve_stage0_qb1("BUF", {"confirmed_qb1": {"BUF": 42}})


def test_stage0_injury_position_validation_and_non_skill_preservation() -> None:
    # Null, empty, whitespace, and non-string positions must raise ValueError
    for bad_pos in (None, "", "   ", 99, ["WR"]):
        bad_payload = _base_stage0_payload()
        bad_payload["excluded_players"] = [
            {
                "name": "Bad Position Player",
                "team": "BUF",
                "position": bad_pos,
                "status": "Out",
            }
        ]
        with pytest.raises(ValueError, match="requires team, name, and position"):
            prep.compute_stage0_injury_sinkhorn_reallocation("BUF", "LA", bad_payload)

    # Valid non-skill positions (e.g. CB, LB) must still pass validation
    non_skill_payload = _base_stage0_payload()
    non_skill_payload["espn_live_injuries"] = []
    non_skill_payload["excluded_players"] = [
        {
            "name": "Christian Benford",
            "team": "BUF",
            "position": "CB",
            "status": "Out",
        }
    ]
    res = prep.compute_stage0_injury_sinkhorn_reallocation("BUF", "LA", non_skill_payload)
    assert res["away"]["scratched_roles"] == []
    assert res["away"]["excluded_skill_players"] == []


def test_role_share_override_canonicalizes_team_aliases() -> None:
    payload = _base_stage0_payload()
    payload["excluded_players"] = []
    payload["questionable_players"] = []
    payload["espn_live_injuries"] = []
    payload["effective_role_snap_share"] = {
        "LAR": {"TE1": 0.40},
        "WSH": {"WR2": 0.32},
        "JAC": {"RB1": 0.28},
    }

    la_res = prep._reallocate_team_usage_from_stage0("LA", payload)
    was_res = prep._reallocate_team_usage_from_stage0("WAS", payload)
    jax_res = prep._reallocate_team_usage_from_stage0("JAX", payload)

    # SKILL_ROLE_ORDER = ("WR1", "WR2", "WR3", "TE1", "RB1")
    # Default TE1 = 0.22 (tot=1.00); with TE1=0.40, total=1.18 -> 0.40/1.18 ~= 0.3390
    assert la_res["baseline_shares"][3] == pytest.approx(0.40 / 1.18, abs=1e-4)
    # Default WR2 = 0.20; with WR2=0.32, total=1.12 -> 0.32/1.12 ~= 0.2857
    assert was_res["baseline_shares"][1] == pytest.approx(0.32 / 1.12, abs=1e-4)
    # Default RB1 = 0.16; with RB1=0.28, total=1.12 -> 0.28/1.12 = 0.25
    assert jax_res["baseline_shares"][4] == pytest.approx(0.28 / 1.12, abs=1e-4)
