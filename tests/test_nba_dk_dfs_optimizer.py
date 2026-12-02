"""Comprehensive tests for NBA DraftKings Classic & Showdown Optimizer (w3-s03)."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.dfs.nba_dk_classic_and_showdown_optimizer import (  # noqa: E402
    DEFAULT_VERIFICATION_RECEIPT_PATH,
    DK_NBA_CLASSIC_SLOTS,
    DK_NBA_SALARY_CAP,
    NbaDfsRosterContaminationError,
    apply_dk_late_swap,
    audit_aurori_table1_vs_p9_scoring,
    build_nba_50nn_pd_covariance,
    build_pd_floored_covariance,
    compute_dk_nba_fpts_worlds,
    optimize_dk_nba_classic_portfolio,
    optimize_dk_nba_showdown_portfolio,
    sanitize_nba_dfs_pool,
    shrink_projections_tweedie_eb,
)


def _synthetic_classic_pool() -> list[dict]:
    """Build a realistic 24-player, 3-game Classic pool including blocked traps."""
    return [
        # Game 1: BOS @ NYK
        {"player": "Jayson Tatum", "team": "BOS", "opponent": "NYK", "game_id": "G1", "position": "SF/PF", "salary": 9800, "raw_projection": 48.0, "std": 10.5, "games_played": 20, "expected_minutes": 36.0, "status": "ACTIVE"},
        {"player": "Derrick White", "team": "BOS", "opponent": "NYK", "game_id": "G1", "position": "PG/SG", "salary": 7200, "raw_projection": 35.0, "std": 8.0, "games_played": 20, "expected_minutes": 33.0, "status": "ACTIVE"},
        {"player": "Kristaps Porzingis", "team": "BOS", "opponent": "NYK", "game_id": "G1", "position": "C", "salary": 7800, "raw_projection": 37.5, "std": 9.0, "games_played": 12, "expected_minutes": 30.0, "status": "ACTIVE"},
        {"player": "Payton Pritchard", "team": "BOS", "opponent": "NYK", "game_id": "G1", "position": "PG", "salary": 4600, "raw_projection": 23.0, "std": 6.5, "games_played": 20, "expected_minutes": 24.0, "status": "ACTIVE"},
        {"player": "Sam Hauser", "team": "BOS", "opponent": "NYK", "game_id": "G1", "position": "SF", "salary": 3800, "raw_projection": 18.0, "std": 5.5, "games_played": 20, "expected_minutes": 21.0, "status": "ACTIVE"},
        {"player": "Jalen Brunson", "team": "NYK", "opponent": "BOS", "game_id": "G1", "position": "PG", "salary": 9000, "raw_projection": 44.0, "std": 9.8, "games_played": 20, "expected_minutes": 36.0, "status": "ACTIVE"},
        {"player": "Karl-Anthony Towns", "team": "NYK", "opponent": "BOS", "game_id": "G1", "position": "C/PF", "salary": 9200, "raw_projection": 45.5, "std": 10.0, "games_played": 20, "expected_minutes": 35.0, "status": "ACTIVE"},
        {"player": "Mikal Bridges", "team": "NYK", "opponent": "BOS", "game_id": "G1", "position": "SG/SF", "salary": 6400, "raw_projection": 31.0, "std": 7.5, "games_played": 20, "expected_minutes": 36.0, "status": "ACTIVE"},
        {"player": "Josh Hart", "team": "NYK", "opponent": "BOS", "game_id": "G1", "position": "SF/PF", "salary": 6200, "raw_projection": 32.0, "std": 7.8, "games_played": 20, "expected_minutes": 35.0, "status": "ACTIVE"},
        # Game 2: DEN @ LAL (late window)
        {"player": "Nikola Jokic", "team": "DEN", "opponent": "LAL", "game_id": "G2", "position": "C", "salary": 11400, "raw_projection": 59.0, "std": 11.5, "games_played": 20, "expected_minutes": 37.0, "status": "ACTIVE"},
        {"player": "Jamal Murray", "team": "DEN", "opponent": "LAL", "game_id": "G2", "position": "PG/SG", "salary": 7600, "raw_projection": 37.0, "std": 8.5, "games_played": 20, "expected_minutes": 34.0, "status": "ACTIVE"},
        {"player": "Michael Porter Jr.", "team": "DEN", "opponent": "LAL", "game_id": "G2", "position": "SF/PF", "salary": 6100, "raw_projection": 29.5, "std": 7.5, "games_played": 20, "expected_minutes": 32.0, "status": "ACTIVE"},
        {"player": "Christian Braun", "team": "DEN", "opponent": "LAL", "game_id": "G2", "position": "SG/SF", "salary": 4700, "raw_projection": 24.5, "std": 6.0, "games_played": 20, "expected_minutes": 30.0, "status": "ACTIVE"},
        {"player": "LeBron James", "team": "LAL", "opponent": "DEN", "game_id": "G2", "position": "SF/PF", "salary": 9600, "raw_projection": 47.0, "std": 10.2, "games_played": 20, "expected_minutes": 35.0, "status": "ACTIVE"},
        {"player": "Austin Reaves", "team": "LAL", "opponent": "DEN", "game_id": "G2", "position": "PG/SG", "salary": 6800, "raw_projection": 34.0, "std": 7.8, "games_played": 20, "expected_minutes": 34.0, "status": "ACTIVE"},
        {"player": "Rui Hachimura", "team": "LAL", "opponent": "DEN", "game_id": "G2", "position": "PF", "salary": 4900, "raw_projection": 23.5, "std": 6.2, "games_played": 20, "expected_minutes": 29.0, "status": "ACTIVE"},
        {"player": "Gabe Vincent", "team": "LAL", "opponent": "DEN", "game_id": "G2", "position": "PG", "salary": 3600, "raw_projection": 17.5, "std": 5.0, "games_played": 18, "expected_minutes": 20.0, "status": "ACTIVE"},
        # Game 3: OKC @ DAL
        {"player": "Shai Gilgeous-Alexander", "team": "OKC", "opponent": "DAL", "game_id": "G3", "position": "PG", "salary": 10200, "raw_projection": 52.0, "std": 10.0, "games_played": 20, "expected_minutes": 35.0, "status": "ACTIVE"},
        {"player": "Jalen Williams", "team": "OKC", "opponent": "DAL", "game_id": "G3", "position": "SG/SF", "salary": 7400, "raw_projection": 36.5, "std": 8.0, "games_played": 20, "expected_minutes": 33.0, "status": "ACTIVE"},
        {"player": "Isaiah Hartenstein", "team": "OKC", "opponent": "DAL", "game_id": "G3", "position": "C", "salary": 6500, "raw_projection": 32.5, "std": 7.2, "games_played": 16, "expected_minutes": 29.0, "status": "ACTIVE"},
        {"player": "Kyrie Irving", "team": "DAL", "opponent": "OKC", "game_id": "G3", "position": "PG/SG", "salary": 8300, "raw_projection": 40.5, "std": 9.0, "games_played": 20, "expected_minutes": 35.0, "status": "ACTIVE"},
        {"player": "P.J. Washington", "team": "DAL", "opponent": "OKC", "game_id": "G3", "position": "PF/C", "salary": 5600, "raw_projection": 28.0, "std": 7.0, "games_played": 20, "expected_minutes": 31.0, "status": "ACTIVE"},
        {"player": "Klay Thompson", "team": "DAL", "opponent": "OKC", "game_id": "G3", "position": "SG/SF", "salary": 4500, "raw_projection": 22.0, "std": 6.5, "games_played": 20, "expected_minutes": 26.0, "status": "ACTIVE"},
        # Blocked traps that MUST be excluded even with unrealistically high raw_projection / low salary
        {"player": "Trap Out Star", "team": "DAL", "opponent": "OKC", "game_id": "G3", "position": "PG", "salary": 3500, "raw_projection": 75.0, "expected_minutes": 36.0, "status": "OUT"},
        {"player": "Trap IR Star", "team": "LAL", "opponent": "DEN", "game_id": "G2", "position": "C", "salary": 3500, "raw_projection": 75.0, "expected_minutes": 34.0, "status": "IR"},
        {"player": "Trap Book Pulled", "team": "BOS", "opponent": "NYK", "game_id": "G1", "position": "PF", "salary": 3500, "raw_projection": 75.0, "expected_minutes": 34.0, "status": "ACTIVE", "book_pulled": True},
        {"player": "Trap Zero Snap", "team": "OKC", "opponent": "DAL", "game_id": "G3", "position": "SG", "salary": 3500, "raw_projection": 75.0, "expected_minutes": 0.0, "status": "ACTIVE"},
    ]


def _synthetic_showdown_pool() -> list[dict]:
    """Build a 12-player single-game Showdown pool with blocked CPT traps."""
    return [
        {"player": "Nikola Jokic", "team": "DEN", "opponent": "LAL", "game_id": "SD1", "position": "C", "salary": 11400, "raw_projection": 59.0, "std": 11.5, "games_played": 20, "expected_minutes": 37.0, "status": "ACTIVE"},
        {"player": "LeBron James", "team": "LAL", "opponent": "DEN", "game_id": "SD1", "position": "SF/PF", "salary": 9800, "raw_projection": 48.0, "std": 10.2, "games_played": 20, "expected_minutes": 35.0, "status": "ACTIVE"},
        {"player": "Jamal Murray", "team": "DEN", "opponent": "LAL", "game_id": "SD1", "position": "PG/SG", "salary": 8200, "raw_projection": 39.0, "std": 8.5, "games_played": 20, "expected_minutes": 34.0, "status": "ACTIVE"},
        {"player": "Austin Reaves", "team": "LAL", "opponent": "DEN", "game_id": "SD1", "position": "PG/SG", "salary": 7400, "raw_projection": 35.0, "std": 7.8, "games_played": 20, "expected_minutes": 34.0, "status": "ACTIVE"},
        {"player": "Michael Porter Jr.", "team": "DEN", "opponent": "LAL", "game_id": "SD1", "position": "SF/PF", "salary": 6400, "raw_projection": 30.0, "std": 7.4, "games_played": 20, "expected_minutes": 32.0, "status": "ACTIVE"},
        {"player": "Aaron Gordon", "team": "DEN", "opponent": "LAL", "game_id": "SD1", "position": "PF", "salary": 6000, "raw_projection": 28.5, "std": 6.8, "games_played": 18, "expected_minutes": 30.0, "status": "ACTIVE"},
        {"player": "Rui Hachimura", "team": "LAL", "opponent": "DEN", "game_id": "SD1", "position": "PF", "salary": 5200, "raw_projection": 24.5, "std": 6.0, "games_played": 20, "expected_minutes": 29.0, "status": "ACTIVE"},
        {"player": "Christian Braun", "team": "DEN", "opponent": "LAL", "game_id": "SD1", "position": "SG/SF", "salary": 4800, "raw_projection": 24.0, "std": 5.8, "games_played": 20, "expected_minutes": 30.0, "status": "ACTIVE"},
        {"player": "D'Angelo Russell", "team": "LAL", "opponent": "DEN", "game_id": "SD1", "position": "PG", "salary": 4400, "raw_projection": 21.5, "std": 6.2, "games_played": 20, "expected_minutes": 24.0, "status": "ACTIVE"},
        {"player": "Peyton Watson", "team": "DEN", "opponent": "LAL", "game_id": "SD1", "position": "SF", "salary": 3200, "raw_projection": 16.5, "std": 5.0, "games_played": 20, "expected_minutes": 20.0, "status": "ACTIVE"},
        {"player": "Gabe Vincent", "team": "LAL", "opponent": "DEN", "game_id": "SD1", "position": "PG", "salary": 2600, "raw_projection": 13.5, "std": 4.2, "games_played": 18, "expected_minutes": 18.0, "status": "ACTIVE"},
        {"player": "Jaxson Hayes", "team": "LAL", "opponent": "DEN", "game_id": "SD1", "position": "C", "salary": 2000, "raw_projection": 11.0, "std": 4.0, "games_played": 15, "expected_minutes": 14.0, "status": "ACTIVE"},
        # Zero-snap and OUT CPT traps
        {"player": "Zero Snap CPT Trap", "team": "LAL", "opponent": "DEN", "game_id": "SD1", "position": "C", "salary": 3000, "raw_projection": 80.0, "expected_minutes": 0.0, "status": "ACTIVE"},
        {"player": "Out CPT Trap", "team": "DEN", "opponent": "LAL", "game_id": "SD1", "position": "PG", "salary": 3000, "raw_projection": 80.0, "expected_minutes": 35.0, "status": "OUT"},
    ]


def test_aurori_dk_nba_scoring_and_10k_worlds() -> None:
    """Verify exact Aurori Table 1 DK NBA scoring including DD/TD bonuses across 10,000 worlds."""
    # Single statline (no DD): 25 PTS, 3 3PM, 7 REB, 6 AST, 2 STL, 1 BLK, 2 TOV
    # = 25 + 1.5 + 8.75 + 9.0 + 4.0 + 2.0 - 1.0 = 49.25
    s1 = compute_dk_nba_fpts_worlds(25, 3, 7, 6, 2, 1, 2)
    assert float(s1.item()) == pytest.approx(49.25, abs=1e-9)

    # Double-Double: 20 PTS, 0 3PM, 10 REB, 4 AST, 1 STL, 0 BLK, 1 TOV
    # = 20 + 0 + 12.5 + 6.0 + 2.0 + 0 - 0.5 + 1.5 (DD) = 41.5
    s_dd = compute_dk_nba_fpts_worlds(20, 0, 10, 4, 1, 0, 1)
    assert float(s_dd.item()) == pytest.approx(41.5, abs=1e-9)

    # Triple-Double (both +1.5 DD and +3.0 TD stack = +4.5):
    # 30 PTS, 2 3PM, 12 REB, 10 AST, 1 STL, 1 BLK, 3 TOV
    # = 30 + 1.0 + 15.0 + 15.0 + 2.0 + 2.0 - 1.5 + 1.5 + 3.0 = 68.0
    s_td = compute_dk_nba_fpts_worlds(30, 2, 12, 10, 1, 1, 3)
    assert float(s_td.item()) == pytest.approx(68.0, abs=1e-9)

    # Explicit Aurori Table 1 vs p.9 prose typo audit
    audit = audit_aurori_table1_vs_p9_scoring(pts=30, fg3m=2, reb=12, ast=10, stl=1, blk=1, tov=3)
    assert audit["exact_table1_dk_fpts"] == pytest.approx(68.0, abs=1e-4)
    # p.9 typo gave 0.5*12 + 1.25*10 = 18.5 instead of 15.0 + 15.0 = 30.0 (difference = +11.5)
    assert audit["delta_table1_minus_p9_typo"] == pytest.approx(11.5, abs=1e-4)
    assert audit["triple_double_triggered"] is True

    # Vectorized 10,000-world matrix
    rng = np.random.default_rng(7)
    pts_w = rng.integers(5, 42, size=(10000, 8))
    fg3_w = rng.integers(0, 7, size=(10000, 8))
    reb_w = rng.integers(1, 15, size=(10000, 8))
    ast_w = rng.integers(0, 14, size=(10000, 8))
    stl_w = rng.integers(0, 4, size=(10000, 8))
    blk_w = rng.integers(0, 4, size=(10000, 8))
    tov_w = rng.integers(0, 6, size=(10000, 8))
    worlds = compute_dk_nba_fpts_worlds(pts_w, fg3_w, reb_w, ast_w, stl_w, blk_w, tov_w)
    assert worlds.shape == (10000, 8)
    assert np.all(np.isfinite(worlds))


def test_tweedie_eb_shrinkage_cures_optimizers_curse_and_pd_floor() -> None:
    """Verify Tweedie/EB shrinkage trims Optimizer's Curse bias and PD floor enforces lambda_min > 0."""
    rng = np.random.default_rng(12345)
    n_players = 40
    mu_true = np.linspace(18.0, 46.0, n_players)
    se = np.full(n_players, 5.5)

    # Over 200 simulated noisy slates, unshrunk selection suffers Optimizer's Curse (raw > true),
    # whereas Tweedie/EB shrinkage pulls selected expected scores closely toward true realized mean.
    raw_biases = []
    eb_biases = []
    for _ in range(200):
        mu_obs = mu_true + rng.normal(0.0, se)
        mu_eb, diag = shrink_projections_tweedie_eb(mu_obs, proj_se=se)
        assert diag["trap_blocker_10_cured"] is True
        top_raw = np.argsort(-mu_obs)[:8]
        top_eb = np.argsort(-mu_eb)[:8]
        raw_biases.append(float(np.mean(mu_obs[top_raw] - mu_true[top_raw])))
        eb_biases.append(float(np.mean(mu_eb[top_eb] - mu_true[top_eb])))

    mean_raw_curse = float(np.mean(raw_biases))
    mean_eb_curse = float(np.mean(eb_biases))
    assert mean_raw_curse > 3.5  # Severe positive Optimizer's Curse on unshrunk estimates
    assert abs(mean_eb_curse) < mean_raw_curse * 0.65

    # Deliberately indefinite matrix with negative eigenvalues (-0.45)
    indef = np.array(
        [
            [1.0, 0.9, 0.9],
            [0.9, 1.0, -0.5],
            [0.9, -0.5, 1.0],
        ],
        dtype=np.float64,
    )
    assert float(np.min(np.linalg.eigvalsh(indef))) < 0.0
    cov_pd, pd_meta = build_pd_floored_covariance(indef, min_eig_floor=1e-3)
    assert pd_meta["min_eig_before"] < 0.0
    assert pd_meta["min_eig_after"] >= 1e-3 - 1e-9
    assert pd_meta["lambda_min_gt_zero"] is True
    assert pd_meta["cholesky_ok"] is True
    chol = np.linalg.cholesky(cov_pd)
    assert chol.shape == (3, 3)

    # Full NBA 50-NN PD covariance using Bergman kernel
    pool = _synthetic_classic_pool()
    clean_pool, _ = sanitize_nba_dfs_pool(pool)
    cov_nba, cov_meta = build_nba_50nn_pd_covariance(clean_pool, min_eig_floor=1e-3)
    assert cov_nba.shape == (len(clean_pool), len(clean_pool))
    assert cov_meta["pd_floor_meta"]["lambda_min_gt_zero"] is True
    assert cov_meta["pd_floor_meta"]["cholesky_ok"] is True


def test_classic_8slot_portfolio_legality_diversity_and_qre() -> None:
    """Verify Classic 8-slot $50k cap, >=2 games, zero blocked players, Hamming diversity, and QRE."""
    pool = _synthetic_classic_pool()
    stage0 = {
        "scratched_players": ["austin reaves"],
        "doubtful_players": ["sam hauser"],
        "book_pulled_star_names": [],
    }
    res = optimize_dk_nba_classic_portfolio(
        pool,
        n_lineups=6,
        salary_cap=DK_NBA_SALARY_CAP,
        max_overlap=5,
        min_distinct_games=2,
        max_per_team=4,
        stage0_truth=stage0,
        n_worlds=2000,
        n_field_lineups=120,
        seed=2026,
    )

    assert res["n_lineups_generated"] >= 4
    cv = res["constraints_verified"]
    assert cv["all_under_salary_cap"] is True
    assert cv["all_exact_8_slots"] is True
    assert cv["all_ge_min_distinct_games"] is True
    assert cv["max_team_players_observed"] <= 4
    assert cv["psd_cholesky_lambda_min_gt_zero"] is True

    banned = {
        "Trap Out Star",
        "Trap IR Star",
        "Trap Book Pulled",
        "Trap Zero Snap",
        "Austin Reaves",
        "Sam Hauser",
    }
    seen_sets = []
    for lu in res["lineups"]:
        assert lu["total_salary"] <= DK_NBA_SALARY_CAP
        assert lu["n_distinct_games"] >= 2
        assert list(lu["slots"].keys()) == list(DK_NBA_CLASSIC_SLOTS)
        assert len(set(lu["players"])) == 8
        assert not (set(lu["players"]) & banned)
        assert lu["p75"] <= lu["p90"] <= lu["p99"]
        assert 0.0 <= lu["top1_pct_rate"] <= 1.0
        assert np.isfinite(lu["expected_roi"])
        pset = frozenset(lu["players"])
        for prev in seen_sets:
            # max_overlap=5 => at least 3 swaps => Hamming distance >= 6
            assert len(pset & prev) <= 5
        seen_sets.append(pset)

    assert res["portfolio_summary"]["min_hamming_distance_across_portfolio"] >= 6
    assert res["newell_mmip_vs_efpip"]["tail_discretization_spec"]["sd_approx_error_le_0_02_verified"] is True


def test_showdown_6slot_cpt_15x_both_teams_and_zero_snap_ban() -> None:
    """Verify Showdown 1 CPT + 5 UTIL, 1.5x salary/FP, both teams, game-script stacking, and CPT ban."""
    sd_pool = _synthetic_showdown_pool()
    res = optimize_dk_nba_showdown_portfolio(
        sd_pool,
        n_lineups=5,
        salary_cap=DK_NBA_SALARY_CAP,
        max_overlap=4,
        game_script="underdog_bringback",
        n_worlds=2000,
        n_field_lineups=100,
        seed=99,
    )

    assert res["n_lineups_generated"] >= 3
    cv = res["constraints_verified"]
    assert cv["all_under_salary_cap"] is True
    assert cv["all_both_teams_represented"] is True
    assert cv["all_exact_6_unique_players"] is True
    assert cv["zero_snap_cpt_ban_verified"] is True
    assert cv["psd_cholesky_lambda_min_gt_zero"] is True

    by_name = {p["player"]: p for p in sd_pool}
    for lu in res["lineups"]:
        cpt = lu["cpt"]
        utils = lu["utils"]
        assert cpt["player"] not in ("Zero Snap CPT Trap", "Out CPT Trap")
        assert all(u["player"] not in ("Zero Snap CPT Trap", "Out CPT Trap") for u in utils)
        assert cpt["cpt_salary"] == int(round(1.5 * by_name[cpt["player"]]["salary"]))
        assert lu["total_salary"] == cpt["cpt_salary"] + sum(u["salary"] for u in utils)
        assert lu["total_salary"] <= DK_NBA_SALARY_CAP
        assert len(lu["teams"]) == 2
        # underdog_bringback requires >= 2 per team
        assert all(cnt >= 2 for cnt in lu["team_split"].values())
        assert lu["p75"] <= lu["p90"] <= lu["p99"]

    assert res["bergman_top2_expected_max"] is not None
    assert res["bergman_top2_expected_max"]["expected_max_score"] > 0.0

    # Fail-closed check if caller tries to force a zero-snap/OUT CPT
    with pytest.raises(NbaDfsRosterContaminationError):
        optimize_dk_nba_showdown_portfolio(
            sd_pool,
            n_lineups=1,
            locked_cpt="Zero Snap CPT Trap",
            n_worlds=500,
            n_field_lineups=50,
        )


def test_late_swap_classic_and_showdown() -> None:
    """Verify late-swap locks started players and cleanly swaps out newly scratched late players."""
    pool = _synthetic_classic_pool()
    init_res = optimize_dk_nba_classic_portfolio(
        pool,
        n_lineups=2,
        n_worlds=1000,
        n_field_lineups=80,
        seed=42,
    )
    orig = init_res["lineups"][0]

    # Lock G1 players; scratch one non-G1 player
    g1_players = [orig["slots"][s]["player"] for s in DK_NBA_CLASSIC_SLOTS if orig["slots"][s]["game_id"] == "G1"]
    non_g1 = [orig["slots"][s]["player"] for s in DK_NBA_CLASSIC_SLOTS if orig["slots"][s]["game_id"] != "G1"]
    if not g1_players:
        g1_players = [orig["slots"][s]["player"] for s in DK_NBA_CLASSIC_SLOTS[:3]]
        non_g1 = [orig["slots"][s]["player"] for s in DK_NBA_CLASSIC_SLOTS[3:]]
    scratch_target = non_g1[0]

    updated_pool = []
    for p in pool:
        pc = dict(p)
        if pc["player"] == scratch_target:
            pc["status"] = "OUT"
        updated_pool.append(pc)

    swap_res = apply_dk_late_swap(
        orig,
        updated_pool,
        locked_players=g1_players,
        n_worlds=1000,
    )
    updated_lu = swap_res["updated_lineup"]
    audit = swap_res["swap_audit"]
    assert audit["salary_cap_ok"] is True
    assert scratch_target in audit["swapped_out"]
    assert scratch_target not in updated_lu["players"]
    for s, pname in audit["locked_slots"].items():
        assert updated_lu["slots"][s]["player"] == pname

    # Showdown late-swap: lock CPT and 1 UTIL, scratch another UTIL
    sd_pool = _synthetic_showdown_pool()
    sd_init = optimize_dk_nba_showdown_portfolio(sd_pool, n_lineups=1, n_worlds=1000, n_field_lineups=80, seed=7)
    sd_orig = sd_init["lineups"][0]
    locked_sd = [sd_orig["cpt"]["player"], sd_orig["utils"][0]["player"]]
    sd_scratch = sd_orig["utils"][1]["player"]
    sd_updated = [{**p, "status": "OUT"} if p["player"] == sd_scratch else dict(p) for p in sd_pool]
    sd_swap = apply_dk_late_swap(sd_orig, sd_updated, locked_players=locked_sd, mode="showdown", n_worlds=1000)
    assert sd_swap["swap_audit"]["salary_cap_ok"] is True
    assert sd_swap["updated_lineup"]["cpt"]["player"] == sd_orig["cpt"]["player"]
    assert sd_scratch not in [sd_swap["updated_lineup"]["cpt"]["player"], *(u["player"] for u in sd_swap["updated_lineup"]["utils"])]


def test_verification_receipt_and_pure_ascii() -> None:
    """Verify live DK Lobby verification receipt exists, passes constraints, and all owned files are 7-bit ASCII."""
    assert DEFAULT_VERIFICATION_RECEIPT_PATH.exists()
    receipt = json.loads(DEFAULT_VERIFICATION_RECEIPT_PATH.read_text(encoding="ascii"))
    assert receipt["live_dk_lobby"]["contests_count"] > 0
    assert receipt["live_dk_lobby"]["draft_groups_count"] > 0
    assert receipt["classic_portfolio_summary"]["n_lineups_generated"] >= 3
    assert receipt["showdown_portfolio_summary"]["n_lineups_generated"] >= 3
    assert receipt["classic_portfolio_summary"]["pd_floor_meta"]["lambda_min_gt_zero"] is True
    assert receipt["classic_portfolio_summary"]["constraints_verified"]["all_under_salary_cap"] is True
    assert receipt["showdown_portfolio_summary"]["constraints_verified"]["all_both_teams_represented"] is True
    assert receipt["late_swap_verification"]["swap_audit"]["salary_cap_ok"] is True

    owned_files = [
        REPO_ROOT / "intelligence" / "nba" / "dfs" / "nba_dk_classic_and_showdown_optimizer.py",
        REPO_ROOT / "tests" / "test_nba_dk_dfs_optimizer.py",
        DEFAULT_VERIFICATION_RECEIPT_PATH,
    ]
    for fpath in owned_files:
        raw_bytes = fpath.read_bytes()
        non_ascii = [b for b in raw_bytes if b >= 128]
        assert not non_ascii, f"Non-ASCII bytes found in {fpath}"
