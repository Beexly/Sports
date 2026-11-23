import numpy as np
import pytest

from intelligence.dfs.contest_field_simulator import (
    assert_zero_live_inactives_in_csv,
    compute_conditional_tail_stack_synergy,
    compute_qb_starter_projection_prior,
    simulate_opponent_field_lineups,
    solve_50man_league_optimal_lineups,
)


def test_backup_qb_tier_prior_and_naked_ban():
    prior = compute_qb_starter_projection_prior(
        {"name": "Joe Milton III", "salary": 4700, "player_gp": 0, "career_starts": 1},
        team_off_pass_gross=245.0,
        implied_team_total=18.5,
    )
    assert prior["pass_yds_mu"] <= 190.0
    assert prior["allow_unstacked_cash_or_se"] is False


def test_wr_double_stack_positive_in_shootout():
    rng = np.random.default_rng(5)
    z = rng.normal(0, 1, 5000)
    qb = np.clip(20 + 7 * z, 0, 50)
    wr1 = np.clip(18 + 6 * z + rng.normal(0, 3, 5000), 0, 50)
    wr2 = np.clip(14 + 5 * z + rng.normal(0, 3, 5000), 0, 50)
    pool = [
        {"name": "Dak", "position": "QB", "team": "DAL", "matchup": "TEN@DAL", "sim_mean": 20.0},
        {"name": "Lamb", "position": "WR", "team": "DAL", "matchup": "TEN@DAL", "sim_mean": 18.0},
        {"name": "Pickens", "position": "WR", "team": "DAL", "matchup": "TEN@DAL", "sim_mean": 14.0},
    ]
    pairs = compute_conditional_tail_stack_synergy(
        np.column_stack([qb, wr1, wr2]), pool, {"TEN@DAL": 55.5}
    )
    assert pairs[(1, 2)] > 0.0  # Fixes min(0.0, 2.0*corr) penalty


def test_live_espn_inactive_hard_zeroed_in_milp(tmp_path):
    csv_f = tmp_path / "sd.csv"
    csv_f.write_text(
        "CPT,FLEX,FLEX,FLEX,FLEX,FLEX\nBrock Purdy (1),Demarcus Robinson (2),A (3),B (4),C (5),D (6)\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Demarcus Robinson"):
        assert_zero_live_inactives_in_csv(csv_f, {"demarcus robinson"})


def test_50man_simulator_beats_naked_backup_and_excludes_inactives():
    rng = np.random.default_rng(2026)
    n_worlds = 600
    # Synthetic 14-player Classic pool (valid salary <= 50000: 1 QB, 3 RBs, 4 WRs, 2 TEs, 1 DST, plus 1 Out WR, 1 Backup QB)
    players = [
        {"name": "Dak Prescott", "position": "QB", "team": "DAL", "matchup": "TEN@DAL", "salary": 6800, "sim_mean": 23.0, "player_gp": 10},
        {"name": "Joe Milton III", "position": "QB", "team": "PHI", "matchup": "PHI@NYJ", "salary": 4700, "sim_mean": 14.0, "player_gp": 0, "career_starts": 1},
        {"name": "Christian McCaffrey", "position": "RB", "team": "SF", "matchup": "MIN@SF", "salary": 8500, "sim_mean": 22.0, "player_gp": 8},
        {"name": "Javonte Williams", "position": "RB", "team": "DAL", "matchup": "TEN@DAL", "salary": 5900, "sim_mean": 15.0, "player_gp": 9},
        {"name": "Jonah Coleman", "position": "RB", "team": "DEN", "matchup": "LV@DEN", "salary": 4600, "sim_mean": 12.0, "player_gp": 4},
        {"name": "CeeDee Lamb", "position": "WR", "team": "DAL", "matchup": "TEN@DAL", "salary": 7800, "sim_mean": 20.5, "player_gp": 9},
        {"name": "George Pickens", "position": "WR", "team": "DAL", "matchup": "TEN@DAL", "salary": 6200, "sim_mean": 16.5, "player_gp": 9},
        {"name": "Mike Evans", "position": "WR", "team": "SF", "matchup": "MIN@SF", "salary": 5100, "sim_mean": 14.0, "player_gp": 4},
        {"name": "Demarcus Robinson", "position": "WR", "team": "SF", "matchup": "MIN@SF", "salary": 3200, "sim_mean": 8.0, "player_gp": 9},
        {"name": "Elic Ayomanor", "position": "WR", "team": "TEN", "matchup": "TEN@DAL", "salary": 3800, "sim_mean": 10.5, "player_gp": 9},
        {"name": "Hunter Henry", "position": "TE", "team": "NE", "matchup": "BUF@NE", "salary": 4300, "sim_mean": 11.5, "player_gp": 9},
        {"name": "Gunnar Helm", "position": "TE", "team": "TEN", "matchup": "TEN@DAL", "salary": 3100, "sim_mean": 8.5, "player_gp": 9},
        {"name": "49ers", "position": "DST", "team": "SF", "matchup": "MIN@SF", "salary": 3400, "sim_mean": 9.0, "player_gp": 10},
        {"name": "Broncos", "position": "DST", "team": "DEN", "matchup": "LV@DEN", "salary": 3100, "sim_mean": 8.5, "player_gp": 10},
    ]
    z_dal = rng.normal(0, 1, n_worlds)
    cols = []
    for p in players:
        if p["team"] == "DAL" and p["position"] in {"QB", "WR"}:
            cols.append(np.clip(p["sim_mean"] + 5.5 * z_dal + rng.normal(0, 3.0, n_worlds), 0.0, 55.0))
        else:
            cols.append(np.clip(p["sim_mean"] + rng.normal(0, 5.0, n_worlds), 0.0, 48.0))
    worlds = np.column_stack(cols).astype(np.float32)
    own = np.full(len(players), 0.14)
    opp_fields = simulate_opponent_field_lineups(players, own, field_size=49, n_fields=60, seed=11)
    lineups = solve_50man_league_optimal_lineups(
        players,
        worlds,
        opp_fields,
        n_candidates=12,
        live_espn_out_names={"demarcus robinson"},
    )
    assert len(lineups) >= 1
    top = lineups[0]
    names = {s["name"] for s in top["slots"].values()}
    assert "Demarcus Robinson" not in names
    assert "Joe Milton III" not in names  # Naked unstacked low-sal backup excluded vs Dak+WR stack
    assert top["score_50man_objective"] > 0.0
