"""End-to-end FastAPI tests for POST /optimize/dfs-v2 in gse-ml-service."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _sample_pool() -> list[dict]:
    players = []
    for g_idx, (aw, hm) in enumerate((("BUF", "KC"), ("DET", "SF"))):
        for tm, opp in ((aw, hm), (hm, aw)):
            base = f"g{g_idx}_{tm}"
            players.extend([
                {"player_id": f"{base}_qb", "name": f"{tm} QB", "team": tm, "opponent": opp, "positions": ["QB"], "salary": 6400, "projected_points": 21.5, "projected_ownership": 0.14},
                {"player_id": f"{base}_rb1", "name": f"{tm} RB1", "team": tm, "opponent": opp, "positions": ["RB"], "salary": 6200, "projected_points": 17.8, "projected_ownership": 0.16},
                {"player_id": f"{base}_rb2", "name": f"{tm} RB2", "team": tm, "opponent": opp, "positions": ["RB"], "salary": 4500, "projected_points": 11.4, "projected_ownership": 0.06},
                {"player_id": f"{base}_wr1", "name": f"{tm} WR1", "team": tm, "opponent": opp, "positions": ["WR"], "salary": 6700, "projected_points": 18.6, "projected_ownership": 0.17},
                {"player_id": f"{base}_wr2", "name": f"{tm} WR2", "team": tm, "opponent": opp, "positions": ["WR"], "salary": 4900, "projected_points": 13.0, "projected_ownership": 0.08},
                {"player_id": f"{base}_wr3", "name": f"{tm} WR3", "team": tm, "positions": ["WR"], "opponent": opp, "salary": 3800, "projected_points": 9.4, "projected_ownership": 0.04},
                {"player_id": f"{base}_te", "name": f"{tm} TE", "team": tm, "opponent": opp, "positions": ["TE"], "salary": 4300, "projected_points": 11.0, "projected_ownership": 0.07},
                {"player_id": f"{base}_dst", "name": f"{tm} DST", "team": tm, "opponent": opp, "positions": ["DST"], "salary": 3000, "projected_points": 7.6, "projected_ownership": 0.05},
            ])
    return players


def test_dfs_v2_classic_happy_path_deterministic_and_no_probability() -> None:
    payload = {"mode": "CLASSIC", "num_lineups": 3, "seed": 20261120, "players": _sample_pool()}
    res1 = client.post("/optimize/dfs-v2", json=payload)
    res2 = client.post("/optimize/dfs-v2", json=payload)
    assert res1.status_code == 200
    assert res2.status_code == 200
    body1 = res1.json()
    assert body1 == res2.json()
    assert "probability" not in body1
    assert len(body1["lineups"]) == 3
    for lu in body1["lineups"]:
        assert "probability" not in lu
        assert len(lu["slots"]) == 9
        assert lu["total_salary"] <= 50_000


def test_dfs_v2_showdown_and_hygiene_filtering() -> None:
    pool = [p for p in _sample_pool() if p["team"] in ("BUF", "KC")]
    pool.append({"player_id": "ir_1", "name": "Out WR", "team": "BUF", "opponent": "KC", "positions": ["WR"], "salary": 7500, "projected_points": 22.0, "projected_ownership": 0.15, "injury_status": "OUT"})
    res = client.post("/optimize/dfs-v2", json={"mode": "SHOWDOWN", "num_lineups": 2, "players": pool})
    assert res.status_code == 200
    body = res.json()
    assert body["blocked_count"] == 1
    assert len(body["lineups"]) == 2
    for lu in body["lineups"]:
        assert len(lu["slots"]) == 6
        assert lu["slots"][0]["slot"] == "CPT"
        assert all(s["player_id"] != "ir_1" for s in lu["slots"])


def test_dfs_v2_invalid_or_infeasible_returns_422() -> None:
    pool = _sample_pool()[:6]
    res = client.post("/optimize/dfs-v2", json={"mode": "CLASSIC", "num_lineups": 1, "players": pool})
    assert res.status_code == 422
