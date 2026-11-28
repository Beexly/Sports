"""Tests for the DFS optimiser: eligibility, cap, exposure, leverage ordering."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import dfs


def rows():
    return [
        {"id": 1, "name": "A", "pos": "QB", "team": "PIT", "salary": 6000, "proj": 20.0},
        {"id": 2, "name": "B", "pos": "RB", "team": "PIT", "salary": 5000, "proj": 18.0},
        {"id": 3, "name": "C", "pos": "RB", "team": "DEN", "salary": 4000, "proj": 12.0},
        {"id": 4, "name": "D", "pos": "WR", "team": "DEN", "salary": 3000, "proj": 15.0},
        {"id": 5, "name": "E", "pos": "TE", "team": "KC", "salary": 2500, "proj": 9.0},
    ]


def test_eligibility_map():
    assert dfs.eligible({"pos": "RB"}, "FLEX")
    assert not dfs.eligible({"pos": "QB"}, "FLEX")
    assert dfs.eligible({"pos": "DST"}, "DST")


def test_build_respects_cap():
    r = rows()
    line, spend = dfs.build(r, ["QB", "RB", "WR"], 12000, "cash")
    assert spend <= 12000


def test_build_respects_team_cap():
    r = rows()
    line, _ = dfs.build(r, ["QB", "RB"], 20000, "cash", max_per_team=1)
    teams = [p["team"] for _, p in line]
    assert len(teams) == len(set(teams))


def test_ownership_sums_to_100():
    r = rows()
    dfs.estimate_ownership(r)
    assert abs(sum(x["own"] for x in r) - 100) < 0.01


def test_leverage_prefers_cheap_projection():
    r = rows()
    dfs.estimate_ownership(r)
    r.append({"id": 9, "name": "Z", "pos": "WR", "team": "SF", "salary": 3000, "proj": 30.0})
    dfs.estimate_ownership(r)
    z = next(x for x in r if x["id"] == 9)
    d = next(x for x in r if x["id"] == 4)
    assert z["lev"] > d["lev"]


def test_no_duplicate_players():
    line, _ = dfs.build(rows(), ["QB", "RB", "RB"], 20000, "gpp")
    ids = [p["id"] for _, p in line]
    assert len(ids) == len(set(ids))


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
