from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_predict_nfl_slate_quarantines_untrained_heads_and_calibrates():
    resp = client.post(
        "/predict/nfl-slate",
        json={
            "season": 2026,
            "week": 11,
            "games": [
                {
                    "game_id": "2026_11_TEN_DAL",
                    "matchup": "TEN@DAL",
                    "away_team": "TEN",
                    "home_team": "DAL",
                    "market_total": 55.5,
                    "home_spread": -8.0,
                    "indoor": True,
                    "off_rz_td_aw": 0.62,
                    "off_rz_td_hm": 0.68,
                    "def_rz_td_aw": 0.64,
                    "def_rz_td_hm": 0.65,
                }
            ],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["untrained_experimental_heads_quarantined"] is True
    assert "free_energy" in body["quarantined_heads"]
    g = body["games"][0]
    assert 50.0 <= g["projected_total"] <= 61.0
    assert 0.05 <= g["home_win_prob"] <= 0.95


def test_dfs_optimize_50man_filters_inactives_and_requires_qb_stack():
    players = [
        {"player_id": "qb1", "name": "Dak Prescott", "positions": ["QB"], "team": "DAL", "opponent": "TEN", "game_id": "G1", "salary": 6800, "projected_points": 22.5, "projected_ownership": 0.14},
        {"player_id": "qb2", "name": "Joe Milton III", "positions": ["QB"], "team": "PHI", "opponent": "NYJ", "game_id": "G2", "salary": 4700, "projected_points": 14.0, "projected_ownership": 0.05},
        {"player_id": "rb1", "name": "Christian McCaffrey", "positions": ["RB"], "team": "SF", "opponent": "MIN", "game_id": "G3", "salary": 8500, "projected_points": 21.8, "projected_ownership": 0.25},
        {"player_id": "rb2", "name": "Javonte Williams", "positions": ["RB"], "team": "DAL", "opponent": "TEN", "game_id": "G1", "salary": 5900, "projected_points": 15.2, "projected_ownership": 0.16},
        {"player_id": "rb3", "name": "Jonah Coleman", "positions": ["RB"], "team": "DEN", "opponent": "LV", "game_id": "G4", "salary": 4500, "projected_points": 12.1, "projected_ownership": 0.11},
        {"player_id": "wr1", "name": "CeeDee Lamb", "positions": ["WR"], "team": "DAL", "opponent": "TEN", "game_id": "G1", "salary": 7800, "projected_points": 20.1, "projected_ownership": 0.22},
        {"player_id": "wr2", "name": "George Pickens", "positions": ["WR"], "team": "DAL", "opponent": "TEN", "game_id": "G1", "salary": 6200, "projected_points": 16.4, "projected_ownership": 0.18},
        {"player_id": "wr3", "name": "Demarcus Robinson", "positions": ["WR"], "team": "SF", "opponent": "MIN", "game_id": "G3", "salary": 3200, "projected_points": 9.8, "projected_ownership": 0.04, "injury_status": "ACTIVE"},
        {"player_id": "wr4", "name": "Elic Ayomanor", "positions": ["WR"], "team": "TEN", "opponent": "DAL", "game_id": "G1", "salary": 3900, "projected_points": 10.6, "projected_ownership": 0.08},
        {"player_id": "wr5", "name": "Mike Evans", "positions": ["WR"], "team": "SF", "opponent": "MIN", "game_id": "G3", "salary": 5100, "projected_points": 14.2, "projected_ownership": 0.12},
        {"player_id": "te1", "name": "Gunnar Helm", "positions": ["TE"], "team": "TEN", "opponent": "DAL", "game_id": "G1", "salary": 3100, "projected_points": 8.8, "projected_ownership": 0.07},
        {"player_id": "te2", "name": "Hunter Henry", "positions": ["TE"], "team": "NE", "opponent": "BUF", "game_id": "G5", "salary": 4300, "projected_points": 11.4, "projected_ownership": 0.10},
        {"player_id": "dst1", "name": "Broncos", "positions": ["DST"], "team": "DEN", "opponent": "LV", "game_id": "G4", "salary": 3100, "projected_points": 8.4, "projected_ownership": 0.09},
        {"player_id": "dst2", "name": "49ers", "positions": ["DST"], "team": "SF", "opponent": "MIN", "game_id": "G3", "salary": 3400, "projected_points": 8.9, "projected_ownership": 0.12},
    ]
    resp = client.post(
        "/dfs/optimize",
        json={
            "contest_mode": "50man",
            "num_lineups": 1,
            "out_player_names": ["Demarcus Robinson"],
            "players": players,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["zero_inactive_verified"] is True
    assert data["contest_mode"] == "50MAN"
    assert len(data["lineups"]) == 1
    slots = data["lineups"][0]["slots"]
    names = {s["name"] for s in slots}
    assert "Demarcus Robinson" not in names
    qb_slot = next(s for s in slots if s["slot"] == "QB")
    same_team_pass_catchers = [s for s in slots if s["slot"] in {"WR", "TE", "FLEX"} and s["team"] == qb_slot["team"]]
    assert len(same_team_pass_catchers) >= 1
